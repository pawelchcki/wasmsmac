#!/usr/bin/env python3
"""Measure the original Classic compact Show Fog of War checkbox and upper map paint."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_map_preferences_original as preferences


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-fog.json'
REFERENCE = UI / 'observations/smac-gog-2.0-classic-compact-map-preferences.json'
CLASSIC = preferences.CLASSIC
CAMERA = preferences.camera
FOG = 'SHOW FOG OF WAR.'
VISION_ERROR = preferences.wide.VisionError
# Three physical map row pitches stop above the observed transient paint below y=150.
SAMPLE_BOUNDS = tuple((x, y, x + 80, min(y + 80, 144)) for y in (0, 80) for x in range(0, 800, 80))


def fingerprint():
    digest = sha256(preferences.fingerprint().encode())
    for path in (Path(__file__), CASES, REFERENCE, CLASSIC.source_save.SOURCE_SAVE, CLASSIC.saved.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def frozen_boundary():
    record = read_json(REFERENCE)
    suite = read_json(preferences.CASES)
    case, = suite['cases']
    output = validate_observations(record, suite)[case['id']]
    panel, = [step for step in output['trace'] if step['id'] == 'reopen']
    return record['reference'], output['source'], panel


def read_panel(image, ocr, fog_checked, frozen):
    paint = preferences.panel(image, ocr, 'map', names=True)
    actual = [(row['label'], row['checked']) for row in paint['rows']]
    expected = [(row['label'], fog_checked if row['label'] == FOG else row['checked'])
                for row in frozen['rows']]
    if actual != expected or paint['frame_bounds'] != frozen['frame_bounds']:
        raise VISION_ERROR('Original compact Map Preferences rows or checkbox states differ')
    return paint


def paint_samples(image):
    return [{'bounds': list(box), 'rgb_sha256': sha256(image.crop(box).tobytes()).hexdigest()}
            for box in SAMPLE_BOUNDS]


def read_map(image, ocr, baseline):
    reader = CLASSIC.controls.Painter(image, ocr)
    hud = CLASSIC.controls.hud
    reader.glyph('unit', 'UNITY ROVER', (39, 471, 104, 484), hud.GREEN_TEXT, None, verify=True)
    reader.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573), hud.TEAL_TEXT, None, verify=True)
    # The upper HUD buttons are outside the world sample. Require the map's
    # MENU label, which would be covered by the Preferences panel.
    reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
    samples = paint_samples(image)
    return {
        'elements': reader.elements,
        'samples': samples,
        'changed_sample_bounds': [current['bounds'] for current, initial in zip(samples, baseline)
                                  if current['rgb_sha256'] != initial['rgb_sha256']],
    }


def guard_runtime(metadata, reference):
    for key in ('executable_sha256', 'assets_sha256', 'engine_version'):
        if metadata[key] != reference[key]:
            raise ProtocolError(f'Original compact Fog of War differs from the frozen {key}')


def observe(driver, memory, image, ocr, step, world, frozen, baseline, click):
    actual = CLASSIC.saved.scenario.state(driver)
    camera = CAMERA.read_camera(memory)
    if actual != world:
        raise ProtocolError('Original compact Fog of War changed a guarded scenario field')
    if camera != frozen['camera']:
        raise VISION_ERROR('Original compact Fog of War camera differs from the frozen camera')
    if step['view'] == 'map':
        paint = read_panel(image, ocr, step['fog_checked'], frozen['paint'])
    else:
        paint = read_map(image, ocr, baseline)
    point = {'id': step['id'], 'view': step['view'], 'world': actual, 'camera': camera, 'paint': paint}
    if click:
        point['input_viewport_point'] = click
    return point


def capture(args, folder, spec):
    reference, source_provenance, frozen = frozen_boundary()
    source, destination = folder / 'source', folder / '800'
    source.mkdir()
    destination.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original compact Fog of War requires the frozen OCR version and model')
        saved, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        guard_runtime(source_metadata, reference)
        digest = sha256(saved.read_bytes()).digest()
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        guard_runtime(driver.metadata, reference)
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original compact Fog of War save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(saved, copied)
        preferences.compact.context.load_map(driver, ocr, destination)
        world = prefix[-1]['world']
        if canonical(world) != canonical(frozen['world']) or (count, len(prefix)) != (
                source_provenance['launch_checkpoints'], source_provenance['save_checkpoints']):
            raise ProtocolError('Original compact Fog of War differs from the frozen save boundary')
        memory = CAMERA.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        trace = []
        baseline = []
        for step in spec['steps']:
            click = preferences.perform(driver, step, trace[-1] if trace else None)
            frame = destination / f'{step["id"]}.png'
            point = CLASSIC.settling.settle(driver, ocr, frame, lambda image: observe(
                driver, memory, image, ocr, step, world, frozen, baseline, click))
            trace.append(point)
            if step['id'] == 'before':
                baseline = point['paint']['samples']
        if any(sha256(path.read_bytes()).digest() != digest for path in (saved, copied)):
            raise ProtocolError('Original compact Fog of War changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source_provenance, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic compact Fog of War case')
    case, = request['cases']
    if case['input']['viewport'] != list(CLASSIC.viewport.SIZE):
        raise ProtocolError('Original compact Fog of War requires the physical 800×600 viewport')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-fog-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
