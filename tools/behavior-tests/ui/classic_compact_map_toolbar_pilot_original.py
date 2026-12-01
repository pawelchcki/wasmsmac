#!/usr/bin/env python3
"""Measure a single click per original Classic compact map toolbar icon."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_minimap_seam_pilot_original as minimap
from ui.vision import VisionError


CLASSIC = minimap.CLASSIC
CAMERA = minimap.camera
CASES = Path(__file__).with_name('cases') / 'classic-compact-map-toolbar-pilot.json'
# Physical search regions. These rectangles are instrumentation scopes.
REGIONS = {
    'upper-map': (0, 0, 800, 348),
    'lower-left': (0, 348, 556, 600),
    'lower-right': (556, 348, 800, 600),
}
SURFACE = (556, 432, 795, 544)


def fingerprint():
    digest = sha256(minimap.fingerprint().encode())
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def palette_bounds(image, scope, colors):
    from PIL import Image

    crop = image.crop(scope)
    mask = Image.new('L', crop.size)
    mask.putdata([255 if pixel in colors else 0 for pixel in crop.getdata()])
    bounds = mask.getbbox()
    return absolute_box(bounds, scope)


def absolute_box(bounds, scope):
    if bounds is None:
        return None
    return [value + scope[index % 2] for index, value in enumerate(bounds)]


def toolbar_paint(image):
    controls = CLASSIC.controls
    return {
        'globe': palette_bounds(image, (677, 554, 737, 594), {controls.rules.BLUE_TEXT, controls.TEXT}),
        'map-display': palette_bounds(image, (733, 554, 800, 597), {controls.DARK_TEXT}),
    }


def measured_click(image, observed, expected, control):
    paint = toolbar_paint(image)
    if paint != expected or observed != expected:
        raise ProtocolError('Original Classic toolbar icon paint differs from frozen opening')
    left, top, right, bottom = paint[control]
    return {'kind': 'left-click', 'control': control, 'painted_bounds': paint[control],
            'point': [(left + right) // 2, (top + bottom) // 2]}


def post_paint(before, after):
    from PIL import ImageChops

    if before.size != after.size or before.size != tuple(CLASSIC.viewport.SIZE):
        raise ProtocolError('Original toolbar comparison requires a physical 800×600 image pair')
    changes = {name: absolute_box(ImageChops.difference(before.crop(scope), after.crop(scope)).getbbox(), scope)
               for name, scope in REGIONS.items()}
    return {
        'changed_pixel_bounds': changes,
        'paint_comparison': 'changed-pixels-measured' if any(changes.values()) else 'no-painted-change-measured',
        'toolbar_glyph_bounds': toolbar_paint(after),
        'lower_pane_paint': {
            'land_bounds': palette_bounds(after, SURFACE, {minimap.LAND}),
            'water_bounds': palette_bounds(after, SURFACE, {minimap.WATER}),
            'white_strokes': minimap.white_strokes(after),
        },
        'surface_identity': 'unqualified',
    }


def exact_result(measured):
    """Project the qualified result without changing the private measurement."""
    paint = measured['paint']
    bounds = paint['changed_pixel_bounds']
    return {**measured, 'paint': {
        key: paint[key] for key in ('toolbar_glyph_bounds', 'lower_pane_paint', 'surface_identity')
    } | {'changed_pixel_bounds': {'lower-right': bounds['lower-right']}}}


def capture(args, folder, spec):
    opening_case, = read_json(CAMERA.CASES)['cases']
    archive = validate_observations(read_json(minimap.OPENING), read_json(CAMERA.CASES))[opening_case['id']]
    opening = archive['trace'][0]
    expected = {item['id']: item['bounds'] for item in opening['paint']['elements']
                if item['id'] in spec['controls']}
    source = folder / 'source'
    source.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        source_file, source_trace, launches, source_meta = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        provenance = {'case': spec['source_case'], 'launch_checkpoints': launches,
                      'save_checkpoints': len(source_trace),
                      'executable_sha256': source_meta['executable_sha256'], 'bytes_preserved': True}
        if provenance != archive['source'] or canonical(source_trace[-1]['world']) != canonical(opening['world']):
            raise ProtocolError('Original Classic toolbar fixture differs from frozen compact opening')
        source_digest = sha256(source_file.read_bytes()).digest()
        branches = {}
        metadata = None
        baseline_terrain = None
        for control in spec['controls']:
            destination = folder / control
            destination.mkdir()
            with ExitStack() as branch_cleanup:
                driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
                branch_cleanup.callback(driver.close)
                branch_metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
                if (branch_metadata['executable_sha256'] != provenance['executable_sha256']
                        or (metadata is not None and metadata != branch_metadata)):
                    raise ProtocolError('Original Classic toolbar executable or runtime metadata differs')
                metadata = branch_metadata
                copied = driver.executable.parent / 'saves' / CLASSIC.FILE
                if copied.exists():
                    raise ProtocolError('Unexpected existing original Classic toolbar fixture')
                copied.parent.mkdir(exist_ok=True)
                shutil.copyfile(source_file, copied)
                CAMERA.context.load_map(driver, ocr, destination)
                memory = CAMERA.native.ClassicMemory(driver)
                branch_cleanup.callback(memory.close)
                terrain = minimap.landmark.terrain(driver)
                if len(terrain) != 1152 or (baseline_terrain is not None and terrain != baseline_terrain):
                    raise ProtocolError('Original Classic toolbar terrain census differs between openings')
                baseline_terrain = terrain
                terrain_hash = sha256(canonical(sorted(terrain.items())).encode()).hexdigest()

                def read_state():
                    world = CLASSIC.saved.scenario.state(driver)
                    if canonical(world) != canonical(opening['world']) or minimap.landmark.terrain(driver) != terrain:
                        raise ProtocolError('Original Classic toolbar action changed guarded native world or terrain')
                    if any(sha256(path.read_bytes()).digest() != source_digest for path in (source_file, copied)):
                        raise ProtocolError('Original Classic toolbar action changed fixture save bytes')
                    return {'camera': CAMERA.read_camera(memory), 'world': world,
                            'terrain_cell_count': len(terrain), 'terrain_sha256': terrain_hash,
                            'fixture_bytes_preserved': True}

                def read_opening(image):
                    state = read_state()
                    paint = CLASSIC.read_hud(image, ocr, False, False)
                    if paint != opening['paint'] or state['camera'] != opening['camera']:
                        raise VisionError('Original Classic toolbar opening differs from frozen map')
                    return {**state, 'paint': paint, 'toolbar_glyph_bounds': toolbar_paint(image)}

                opening_frame = destination / 'opening.png'
                before = CLASSIC.settling.settle(driver, ocr, opening_frame, read_opening)
                with ocr.Image.open(opening_frame) as image:
                    baseline = image.convert('RGB')
                event = measured_click(baseline, before['toolbar_glyph_bounds'], expected, control)
                (destination / 'guarded-click.json').write_text(canonical(event) + '\n')
                driver.click(*event['point'])
                time.sleep(1)  # Observer settle window, not a game timing measurement.

                measured = None

                def read_result(image):
                    nonlocal measured
                    state = read_state()
                    measured = {**state, 'camera_changed': state['camera'] != before['camera'],
                                'paint': post_paint(baseline, image)}
                    return exact_result(measured)

                after = CLASSIC.settling.settle(driver, ocr, destination / 'after-click.png', read_result)
                private_branch = {'opening': before, 'input': event, 'after_click': measured}
                (destination / 'measured-branch.json').write_text(canonical(private_branch) + '\n')
                branches[control] = {**private_branch, 'after_click': after}
                (destination / 'settled-branch.json').write_text(canonical(branches[control]) + '\n')
    return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                      'source': provenance, 'branches': branches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic toolbar pilot')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-map-toolbar-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
