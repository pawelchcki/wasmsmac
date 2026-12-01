#!/usr/bin/env python3
"""Sample two original Classic minimap edge clicks and signed native camera state."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_map_camera_original as camera
from ui import classic_natural_landmark_original as landmark
from ui.vision import VisionError


CLASSIC = camera.CLASSIC
UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-minimap-seam-pilot.json'
OPENING = UI / 'observations/smac-gog-2.0-classic-map-camera.json'
# Search scopes in physical pixels. Neither is asserted to be a widget rectangle.
TERRAIN_SEARCH = (650, 464, 735, 512)
STROKE_SEARCH = (556, 432, 795, 544)
LAND = (80, 65, 51)
WATER = (14, 37, 75)
WHITE = (255, 255, 255)
ANCHORS = {'menu', 'commlink', 'globe', 'map-display', 'year', 'credits-digits'}


def fingerprint():
    digest = sha256(camera.fingerprint().encode() + landmark.fingerprint().encode())
    for path in (Path(__file__), CASES, OPENING):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def edge_witnesses(image):
    """Independently qualify short inward strokes at the frozen terrain edges."""
    left, top, right, bottom = TERRAIN_SEARCH
    pixels = image.load()
    terrain = {(x, y): pixels[x, y]
               for y in range(top, bottom) for x in range(left, right)
               if pixels[x, y] in (LAND, WATER)}
    if set(terrain.values()) != {LAND, WATER}:
        raise VisionError('Original compact minimap terrain palette is incomplete')
    bounds = [min(x for x, _ in terrain), min(y for _, y in terrain),
              max(x for x, _ in terrain) + 1, max(y for _, y in terrain) + 1]
    witnesses = {}
    # Operator-measured candidate pixels provide search anchors. Every click
    # still requires its own live palette evidence at and inward of its point.
    for name, anchor_x, anchor_y, inward in (('west', 651, 497, 1), ('east', 714, 489, -1)):
        candidates = []
        for offset in range(8):
            x = anchor_x + inward * offset
            for y in range(468, 503):
                stroke = [(x + inward * step, y) for step in range(3)]
                if any(point not in terrain for point in stroke):
                    continue
                support = []
                for dy in (-1, 1):
                    if not 468 <= y + dy < 503:
                        continue
                    for shift in (0, 1):
                        pair = [(x + inward * (shift + step), y + dy) for step in range(2)]
                        if all(point in terrain for point in pair):
                            support.append(pair)
                if support:
                    candidates.append((offset, abs(y - anchor_y), -len(support), y, stroke, support[0]))
        if not candidates:
            raise VisionError(f'Original compact minimap {name} edge lacks a qualified local terrain stroke')
        _, _, _, y, stroke, support = min(candidates)
        x, _ = stroke[0]
        witnesses[name] = {
            'point': [x, y], 'rgb': list(terrain[x, y]), 'inward_x_direction': inward,
            'inward_stroke_points': [list(point) for point in stroke],
            'adjacent_stroke_points': [list(point) for point in support],
        }
    return {'terrain_paint_bounds': bounds, 'edge_witnesses': witnesses}


def white_strokes(image):
    """Keep long painted runs individually, including disconnected fragments."""
    left, top, right, bottom = STROKE_SEARCH
    pixels = image.load()
    strokes = {'horizontal': [], 'vertical': []}
    for axis, outer, inner, minimum in (
        ('horizontal', range(top, bottom), range(left, right), 12),
        ('vertical', range(left, right), range(top, bottom), 8),
    ):
        for fixed in outer:
            def white(moving):
                point = (moving, fixed) if axis == 'horizontal' else (fixed, moving)
                return pixels[point] == WHITE
            for painted, segment in groupby(inner, white):
                if not painted:
                    continue
                run = list(segment)
                if len(run) >= minimum:
                    first, end = run[0], run[-1] + 1
                    bounds = ([first, fixed, end, fixed + 1] if axis == 'horizontal'
                              else [fixed, first, fixed + 1, end])
                    strokes[axis].append(bounds)
    return strokes


def transition(before, after, width):
    old_x = before['target_tile_xy'][0] % width
    new_x = after['target_tile_xy'][0] % width
    direct = new_x - old_x
    short = (direct + width // 2) % width - width // 2
    opposite = (min(old_x, new_x) < width // 4
                and max(old_x, new_x) >= 3 * width // 4 and abs(direct) > width / 2)
    if before == after:
        branch = 'no-native-camera-change'
    elif before['target_tile_xy'] == after['target_tile_xy']:
        branch = 'native-camera-change-with-same-target'
    elif opposite:
        branch = 'opposite-edge-targets-with-shorter-wrapped-x-distance'
    else:
        branch = 'target-changed-without-opposite-edge-evidence'
    return {'branch': branch, 'normalized_x_endpoints': [old_x, new_x],
            'direct_x_delta_tiles': direct,
            'short_wrapped_x_delta_tiles': short if abs(direct) != width / 2 else None}


def map_anchors(image, ocr):
    controls = CLASSIC.controls
    hud = controls.hud
    reader = controls.Painter(image, ocr)
    for identity, caption, area, seed, glyph in (
        ('menu', 'MENU', (0, 348, 132, 390), (20, 370), (22, 359, 108, 379)),
        ('commlink', 'COMMLINK', (667, 348, 800, 391), (695, 373), (684, 360, 791, 381)),
    ):
        bounds = hud.button_face(image, area, seed, hud.HUD_BUTTON)
        reader.elements.append(controls.paint.element(identity, 'button', caption, bounds, 'painted-control'))
        reader.glyph(f'{identity}-label', caption, glyph, hud.ORANGE_TEXT, identity, verify=True)
    reader.add('globe', 'button', 'Globe icon', (677, 554, 737, 594),
               {controls.rules.BLUE_TEXT, controls.TEXT}, 'painted-pixels')
    reader.add('map-display', 'button', 'Map display icon', (733, 554, 800, 597),
               {controls.DARK_TEXT}, 'painted-pixels')
    reader.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573),
                 hud.TEAL_TEXT, 'campaign', verify=True)
    reader.glyph('credits-digits', '91', (604, 575, 625, 586),
                 hud.TEAL_TEXT, 'credits', verify=True)
    return {element['id']: element['bounds'] for element in reader.elements if element['id'] in ANCHORS}


def capture(args, folder, spec):
    opening_case, = read_json(camera.CASES)['cases']
    archive = validate_observations(read_json(OPENING), read_json(camera.CASES))[opening_case['id']]
    opening = archive['trace'][0]
    live_width = opening["world"]["map_dimensions"][0]
    expected_anchors = {item['id']: item['bounds'] for item in opening['paint']['elements']
                        if item['id'] in ANCHORS}
    source, destination = folder / 'source', folder / 'compact'
    source.mkdir()
    destination.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        source_file, source_trace, launches, source_meta = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        if canonical(source_trace[-1]['world']) != canonical(opening['world']):
            raise ProtocolError('Original Classic fixture world differs from the frozen compact camera opening')
        provenance = {'case': spec['source_case'], 'launch_checkpoints': launches,
                      'save_checkpoints': len(source_trace),
                      'executable_sha256': source_meta['executable_sha256'], 'bytes_preserved': True}
        if provenance != archive['source']:
            raise ProtocolError('Original Classic fixture provenance differs from the frozen compact camera opening')
        source_digest = sha256(source_file.read_bytes()).digest()
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        if driver.metadata['executable_sha256'] != provenance['executable_sha256']:
            raise ProtocolError('Original Classic compact executable differs from the frozen camera opening')
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original Classic minimap fixture')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(source_file, copied)
        camera.context.load_map(driver, ocr, destination)
        memory = camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        baseline_terrain = landmark.terrain(driver)
        if len(baseline_terrain) != 1152:
            raise ProtocolError('Original Classic minimap fixture terrain census is incomplete')
        terrain_hash = sha256(canonical(sorted(baseline_terrain.items())).encode()).hexdigest()

        def verify_bytes():
            if any(sha256(path.read_bytes()).digest() != source_digest for path in (source_file, copied)):
                raise ProtocolError('Original Classic minimap route changed fixture bytes')

        def sample(stage, first=False):
            def read(image):
                anchors = map_anchors(image, ocr)
                if anchors != expected_anchors:
                    raise VisionError('Original Classic minimap map controls differ from frozen compact anchors')
                live = CLASSIC.saved.scenario.state(driver)
                if canonical(live) != canonical(opening['world']) or landmark.terrain(driver) != baseline_terrain:
                    raise ProtocolError('Original Classic minimap input changed native world or terrain')
                native = camera.read_camera(memory)
                if any(native[key] != opening['camera'][key] for key in
                       ('zoom_factor', 'pixels_per_tile_xy', 'pixels_per_half_tile_xy')):
                    raise VisionError('Original Classic minimap changed the opening zoom or pitch')
                if first and (native != opening['camera'] or
                              CLASSIC.read_hud(image, ocr, False, False) != opening['paint']):
                    raise VisionError('Original Classic minimap opening differs from the frozen compact camera opening')
                try:
                    minimap = edge_witnesses(image)
                except VisionError as error:
                    if first:
                        raise
                    minimap = {'terrain_paint_bounds': None, 'edge_witnesses': None,
                               'edge_witness_status': str(error)}
                return {'camera': native, 'world': live, 'map_anchors': anchors,
                        'terrain_cell_count': len(baseline_terrain), 'terrain_sha256': terrain_hash,
                        'minimap': {**minimap, 'white_strokes': white_strokes(image)}}
            observed = CLASSIC.settling.settle(driver, ocr, destination / f'{stage}.png', read)
            verify_bytes()
            return {'id': stage, **observed}

        trace = [sample('map-before-minimap-clicks', first=True)]
        stop = 'both-edge-clicks-sampled'
        (destination / 'settled-prefix.json').write_text(canonical(trace) + '\n')
        for edge in spec['edges']:
            before = trace[-1]
            witnesses = before['minimap']['edge_witnesses']
            if witnesses is None:
                stop = 'next-edge-unavailable'
                break
            witness = witnesses[edge]
            input_event = {'kind': 'left-click', 'edge': edge, **witness}
            (destination / f'{edge}-input.json').write_text(canonical(input_event) + '\n')
            driver.click(*witness['point'])
            # Allow the original to repaint before looking for adjacent equal samples.
            time.sleep(1)
            after = sample(f'after-{edge}-minimap-click')
            after['input'] = input_event
            after['camera_transition'] = transition(before['camera'], after['camera'], live_width)
            trace.append(after)
            (destination / 'settled-prefix.json').write_text(canonical(trace) + '\n')

        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': provenance, 'stop': stop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic minimap seam pilot')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-minimap-seam-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
