#!/usr/bin/env python3
"""Measure the original Classic world camera and native tile selection at 800×600."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_map_context_viewport_original as context


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-map-camera.json'
CLASSIC = context.classic
CROSS = context.context
CAMERA = 0x0093D298
GREEN = {(116, 156, 56)}
OWNED = {(137, 166, 166)}


def fingerprint():
    digest = sha256(context.fingerprint().encode())
    for path in (Path(__file__), CASES, Path(native.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def read_camera(memory):
    fields = struct.unpack('<11i', memory.image(CAMERA, 44))
    return {
        'zoom_factor': fields[0],
        'target_tile_xy': list(fields[1:3]),
        'top_left_tile_xy': list(fields[3:5]),
        'pixel_origin_xy': list(fields[5:7]),
        'pixels_per_tile_xy': [fields[7], fields[9]],
        'pixels_per_half_tile_xy': [fields[8], fields[10]],
    }


def view_paint(image, vision, world, target):
    zoom = CROSS.zoom
    setup = CROSS.SETUP
    city, = [city for city in world['bases'] if city['name'] == 'Bunker 118']
    native_tile = [city['x'], city['y']]
    if zoom.compact.optional_bounds(image, (11, 470, 126, 539), GREEN):
        raise setup.VisionError('Original Classic view cursor has not cleared the unit detail')
    tile = setup.text(image, vision, (187, 509, 239, 530), GREEN)
    x, y = target
    if not re.fullmatch(rf'[({{]\s*{x}\s*,\s*{y}\s*\)', tile['label']):
        raise setup.VisionError('Original Classic tile HUD differs from the native camera target')
    tile['label'] = f'({x}, {y})'
    depth = setup.text(image, vision, (144, 466, 226, 478), GREEN)
    depth['label'] = depth['label'].replace('GEPTH:', 'DEPTH:')
    if depth['label'] != 'DEPTH: 844M':
        raise setup.VisionError('Original Classic tile depth has not settled')
    stroke = zoom.bounds(image, (384, 190, 484, 242), zoom.CURSOR_STROKE)
    if not (80 < stroke[2] - stroke[0] <= 96 and 30 < stroke[3] - stroke[1] <= 48):
        raise setup.VisionError('Original Classic view cursor is between its visible frames')
    return {
        'view_cursor': {'bounds': stroke, 'label': 'View cursor', 'tile_xy': target},
        'tile_hud': {
            'tile_xy': target, 'coordinates': tile, 'depth': depth,
            'terrain': setup.text(image, vision, (144, 454, 225, 467), GREEN, 'OCEAN SHELF'),
            'bonus': setup.text(image, vision, (144, 477, 228, 488), GREEN, 'MINERALS BONUS'),
        },
        'unit_detail_visible': False,
        'base_name': {**setup.text(image, vision, (300, 228, 385, 244), OWNED, 'BUNKER 118'),
                      'tile_xy': native_tile},
        'base_project': setup.text(image, vision, (282, 242, 391, 259), OWNED, '(GOV: SCOUT PATROL)'),
        'minimap_viewport': {'label': 'Minimap viewport', 'bounds': zoom.bounds(
            image, (663, 462, 750, 507), {(255, 255, 255)})},
    }


def observe(driver, memory, image, ocr, step, world, transcript, input_point):
    live = CLASSIC.saved.scenario.state(driver)
    if live != world:
        raise ProtocolError('Original Classic camera input changed its saved actor or world state')
    camera = read_camera(memory)
    if (camera['zoom_factor'], camera['target_tile_xy'], camera['top_left_tile_xy'],
            camera['pixel_origin_xy'], camera['pixels_per_tile_xy']) != (
            step['zoom'], step['target'], step['top_left'], [0, 0], step['pitch']):
        raise CROSS.SETUP.VisionError('Original Classic camera has not reached the observed boundary')
    if step['view'] == 'map':
        paint = CLASSIC.read_hud(image, ocr, step['zoom'] == 2, False)
    elif step['view'] == 'context':
        paint = CROSS.context_menu(image, step['left'], 'east', transcript, None)
    else:
        paint = view_paint(image, ocr, live, camera['target_tile_xy'])
    point = {'id': step['id'], 'view': step['view'], 'camera': camera, 'paint': paint, 'world': live}
    if input_point:
        point['input_viewport_point'] = input_point
    return point


def capture(args, folder, spec):
    source, destination = folder / 'source', folder / '800'
    source.mkdir()
    destination.mkdir()
    context_case, = read_json(context.CASES)['cases']
    transcript = context_case['input']['transcripts']['far']
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        source_file, source_trace, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        source_sha = sha256(source_file.read_bytes()).digest()
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        loaded = driver.executable.parent / 'saves' / CLASSIC.FILE
        if loaded.exists():
            raise ProtocolError('Unexpected existing Classic camera input save')
        loaded.parent.mkdir(exist_ok=True)
        shutil.copyfile(source_file, loaded)
        context.load_map(driver, ocr, destination)
        memory = native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        trace = []
        world = source_trace[-1]['world']
        for step in spec['steps']:
            input_point = None
            if key := step.get('key'):
                CLASSIC.saved.press(driver, [key], CLASSIC.FILE)
            else:
                input_point = CROSS.perform(driver, step, trace[-1] if trace else None)
            frame = destination / f'{step["id"]}.png'
            settle = CROSS.zoom.settle_lit_cursor if step['view'] == 'cursor' else CLASSIC.settling.settle
            trace.append(settle(driver, ocr, frame, lambda image: observe(
                driver, memory, image, ocr, step, world, transcript, input_point)))
        if any(sha256(path.read_bytes()).digest() != source_sha for path in (source_file, loaded)):
            raise ProtocolError('Original Classic camera route changed the input save bytes')
        provenance = {'case': spec['source_case'], 'executable_sha256': source_metadata['executable_sha256'],
                      'launch_checkpoints': count, 'save_checkpoints': len(source_trace), 'bytes_preserved': True}
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE,
                          'size': list(CLASSIC.viewport.SIZE), 'source': provenance, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared Classic camera route')
    case, = request['cases']
    if case['input']['viewport'] != list(CLASSIC.viewport.SIZE):
        raise ProtocolError('The original Classic camera requires the declared physical 800×600 viewport')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-map-camera-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
