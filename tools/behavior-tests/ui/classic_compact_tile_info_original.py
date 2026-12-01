#!/usr/bin/env python3
"""Read the original Classic Info on This Square result from the live viewport."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_map_camera_original as camera
from ui import classic_map_context_viewport_original as context


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-tile-info.json'
CONTEXT_RECORD = UI / 'observations/smac-gog-2.0-classic-map-context-viewport.json'
CAMERA_RECORD = UI / 'observations/smac-gog-2.0-classic-map-camera.json'
CLASSIC = context.classic
CROSS = context.context
VisionError = CROSS.SETUP.VisionError
TILE_PANE = (145, 454, 241, 531)


def frozen_trace(path, suite_path):
    record = read_json(path)
    suite = read_json(suite_path)
    case, = suite['cases']
    return record['reference'], validate_observations(record, suite)[case['id']], case['input']


def frozen_boundary(spec):
    reference, context_output, context_input = frozen_trace(CONTEXT_RECORD, context.CASES)
    _, camera_output, _ = frozen_trace(CAMERA_RECORD, camera.CASES)
    east = next(point for point in context_output['trace'] if point['id'] == 'east')
    camera_points = {point['id']: point for point in camera_output['trace']}
    opening, east_menu, east_cursor = (camera_points[name] for name in ('map', 'east-menu', 'east-cursor'))
    source = context_output['source']
    if (source['case'] != spec['source_case'] or source['save_checkpoints'] != spec['source_checkpoints']
            or context_output['size'] != spec['viewport']
            or east['input_viewport_point'] != spec['context']['right_click']
            or east_menu['input_viewport_point'] != spec['context']['right_click']
            or east_cursor['camera']['target_tile_xy'] != spec['context']['tile_xy']
            or opening['camera'] != east_menu['camera']
            or opening['world'] != east['world']):
        raise ProtocolError('Original tile info case differs from the frozen context or camera boundary')
    return reference, source, opening, east, context_input['transcripts']['far']


def fingerprint():
    digest = sha256(camera.fingerprint().encode())
    for path in (Path(__file__), CASES, CONTEXT_RECORD, CAMERA_RECORD,
                 CLASSIC.saved.CASES, CLASSIC.source_save.SOURCE_SAVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def spans(values):
    """Yield half-open runs of consecutive coordinates."""
    start = end = None
    for value in values:
        if end is not None and value != end:
            yield start, end
            start = None
        if start is None:
            start = value
        end = value + 1
    if end is not None:
        yield start, end


def read_lines(image, ocr, bounds, colors):
    left, top, right, bottom = bounds
    pixels = image.load()
    return [CROSS.SETUP.text(image, ocr, (left, first, right, end), colors)
            for first, end in spans(y for y in range(top, bottom)
                                    if any(pixels[x, y] in colors for x in range(left, right)))
            if end - first >= 5]


def read_hud_result(image, ocr, tile):
    reader = CLASSIC.controls.Painter(image, ocr)
    hud = CLASSIC.controls.hud
    reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
    reader.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573), hud.TEAL_TEXT, None, verify=True)
    x, y = tile
    lines = read_lines(image, ocr, TILE_PANE, camera.GREEN)
    if not any(re.fullmatch(rf'[({{]\s*{x}\s*,\s*{y}\s*\)', line['label']) for line in lines):
        raise VisionError('Original Classic tile HUD has not painted the inspected coordinates')
    return {'surface': 'tile-hud', 'search_area': list(TILE_PANE), 'tile_xy': tile, 'text': lines,
            'unit_text': read_lines(image, ocr, (11, 470, 126, 539), camera.GREEN),
            'hud_elements': reader.elements}


def read_result(image, ocr, east, transcript, tile):
    try:
        # A hover change can invalidate the unselected-row reader while the
        # context is still open. Check its complete native-painted row surface.
        body = CROSS.surface(image, east['paint']['bounds'][0], len(transcript))
    except VisionError:
        body = None
    if body == east['paint']['bounds']:
        raise VisionError('Original Classic east context is still visible after activation')
    return read_hud_result(image, ocr, tile)


def read_checkpoint(driver, memory, world, read_paint, expected_camera=None):
    actual = CLASSIC.saved.scenario.state(driver)
    if canonical(actual) != canonical(world):
        raise ProtocolError('Original tile info route changed the recorded native world')
    current = camera.read_camera(memory)
    if expected_camera is not None and current != expected_camera:
        raise VisionError('Original tile info route has not reached the frozen camera before activation')
    return {'world': actual, 'camera': current, 'paint': read_paint()}


def capture(args, folder, spec):
    reference, source, opening, east, transcript = frozen_boundary(spec)
    source_folder, destination = folder / 'source', folder / '800'
    source_folder.mkdir()
    destination.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original tile info requires the frozen OCR version and model')
        saved, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source_folder, spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        for metadata in (source_metadata, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Original tile info executable, assets or Wine differ from the frozen reference')
        if (count, len(prefix)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Original tile info save prefix differs from the frozen reference')
        digest = sha256(saved.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original tile info input save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(saved, copied)
        context.load_map(driver, ocr, destination)
        memory = camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)

        def checkpoint(name, reader, expected_camera=None):
            return {'id': name, **CLASSIC.settling.settle(driver, ocr, destination / f'{name}.png',
                lambda image: read_checkpoint(driver, memory, opening['world'],
                                             lambda: reader(image), expected_camera))}

        def read_menu(image):
            actual = CROSS.context_menu(image, east['paint']['bounds'][0], 'far', transcript, None)
            if actual != east['paint']:
                raise VisionError('Original Classic east menu geometry differs from the frozen menu')
            return actual

        before = checkpoint('map', lambda image: CLASSIC.read_hud(image, ocr, False, False), opening['camera'])
        invocation = CROSS.perform(driver, spec['context'], before)
        menu = checkpoint('east', read_menu, opening['camera'])
        menu['input_viewport_point'] = invocation
        click = CROSS.perform(driver, spec['activation'], menu)
        result = checkpoint('tile-info', lambda image: read_result(
            image, ocr, east, transcript, spec['context']['tile_xy']), opening['camera'])
        result['input_viewport_point'] = click
        result['camera_changed'] = result['camera'] != menu['camera']
        if any(sha256(path.read_bytes()).digest() != digest for path in (saved, copied)):
            raise ProtocolError('Original tile info changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source, 'trace': [before, menu, result]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic tile info case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-tile-info-', dir=args.artifacts))
    before = fingerprint()
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original tile info recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
