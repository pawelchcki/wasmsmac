#!/usr/bin/env python3
"""Pilot the original Classic other-Rover Activate Unit Here context command."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_go_home_viewport_original as home_route
from ui import classic_map_camera_original as camera
from ui import classic_map_context_viewport_original as context


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-activate-rover.json'
CONTEXT_RECORD = UI / 'observations/smac-gog-2.0-classic-map-context-viewport.json'
CAMERA_RECORD = UI / 'observations/smac-gog-2.0-classic-map-camera.json'
TAB_RECORD = UI / 'observations/smac-gog-classic-go-home-viewport.json'
CLASSIC = context.classic
CROSS = context.context
VEHICLE = home_route.vehicle
VisionError = CROSS.SETUP.VisionError
TILE_SCOPE = (183, 510, 239, 531)


def frozen_trace(path, suite_path):
    record = read_json(path)
    suite = read_json(suite_path)
    case, = suite['cases']
    return record['reference'], validate_observations(record, suite)[case['id']], case['input']


def frozen_boundary(spec):
    reference, menus, menu_case = frozen_trace(CONTEXT_RECORD, context.CASES)
    _, camera_trace, _ = frozen_trace(CAMERA_RECORD, camera.CASES)
    _, tab_route, _ = frozen_trace(TAB_RECORD, home_route.CASES)
    opening = camera_trace['trace'][0]
    stack = next(point for point in menus['trace'] if point['id'] == 'rover-stack')
    tab = next(point for point in tab_route['trace'] if point['id'] == 'unspent-field-rover')
    source = menus['source']
    if (source['case'] != spec['source_case'] or source['save_checkpoints'] != spec['source_checkpoints']
            or menus['size'] != spec['viewport'] or tab_route['size'] != spec['viewport']
            or stack['input_viewport_point'] != spec['context']['right_click']
            or opening['world'] != stack['world'] or opening['world'] != tab['world']):
        raise ProtocolError('Compact Rover boundary differs from the frozen context, camera or Tab route')
    return reference, source, opening, stack, tab, menu_case['transcripts']['stack']


def fingerprint():
    digest = sha256((camera.fingerprint() + home_route.fingerprint()).encode())
    for path in (Path(__file__), CASES, CONTEXT_RECORD, CAMERA_RECORD, TAB_RECORD, home_route.CASES,
                 CLASSIC.saved.CASES, CLASSIC.source_save.SOURCE_SAVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def read_tile(label):
    # The independent Tab reader documents this specific zero/C OCR ambiguity.
    label = label.replace('26,2C', '26,20')
    tile = re.fullmatch(r'[({]?\s*(\d+)\s*,\s*(\d+)\s*\)?', label)
    if tile is None:
        raise VisionError(f'Original Rover HUD has unreadable tile coordinates: {label}')
    return [int(value) for value in tile.groups()]


def match_rover(world, tile, name, home):
    cities = {base['slot']: base['name'].upper() for base in world['bases']}
    if home == 'LRONHELM':
        home = 'IRONHOLM'
    candidates = [unit for unit in world['units']
                  if [unit['x'], unit['y']] == tile and (unit['prototype_name'] or '').upper() == name
                  and cities.get(unit['home_slot']) == home]
    if len(candidates) != 1:
        raise VisionError('Original Rover HUD tile, name and home do not identify one native roster slot')
    return candidates[0]


def selection_hud(image, ocr, world):
    p = VEHICLE.Paint(image, ocr)
    VEHICLE.campaign(p)
    p.text('rover', 'UNITY ROVER', (34, 469, 109, 485), VEHICLE.hud.GREEN_TEXT)
    ink = {VEHICLE.hud.GREEN_TEXT}
    read = CROSS.SETUP.text
    details = {key: read(image, ocr, box, ink) for key, box in (
        ('home', (11, 505, 100, 516)),
        ('moves', (11, 516, 100, 528)),
        ('order', (11, 528, 100, 540)),
        ('elevation', (143, 451, 232, 466)),
        ('terrain', (143, 465, 239, 477)),
    )}
    raw_tile = VEHICLE.paint.text(image, (197, 511, 229, 529), VEHICLE.hud.GREEN_TEXT, ocr, compact=True)
    tile = read_tile(raw_tile)
    original_actor = match_rover(world, tile, 'UNITY ROVER', details['home']['label'])
    return {**p.location(), 'details': details, 'tile_xy': tile, 'tile_ocr': raw_tile,
            'tile_glyph_bounds': VEHICLE.paint.bounds(image, TILE_SCOPE, ink),
            'hud_matched_roster_slot': original_actor['slot'], 'hud_matched_world_actor': original_actor}


def require_menu_closed(image, stack, transcript):
    try:
        body = CROSS.surface(image, stack['paint']['bounds'][0], len(transcript))
    except VisionError:
        return
    if body == stack['paint']['bounds']:
        raise VisionError('Original other-Rover context is still open')


def capture(args, folder, spec):
    reference, source, opening, stack, tab, transcript = frozen_boundary(spec)
    origin, target = folder / 'source', folder / '800'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original Rover differs from the frozen OCR model or version')
        save, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, target)
        cleanup.callback(driver.close)
        for metadata in (source_metadata, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Original Rover differs from the frozen runtime or assets')
        if (count, len(prefix)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Original Rover differs from the frozen launch and save prefix')
        digest = sha256(save.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original Rover save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        context.load_map(driver, ocr, target)
        memory = camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)

        def observe(name, point=None):
            def read(image):
                world = CLASSIC.saved.scenario.state(driver)
                if canonical(world) != canonical(opening['world']):
                    raise ProtocolError('Original Rover context command changed a guarded scenario field')
                current = camera.read_camera(memory)
                if name == 'map' and current != opening['camera']:
                    raise VisionError('Original Rover prefix differs from the frozen camera')
                if name == 'result':
                    require_menu_closed(image, stack, transcript)
                selection = selection_hud(image, ocr, world)
                if name == 'map' and selection['hud_matched_roster_slot'] != 2:
                    raise VisionError('Original Rover has not reached the frozen opening Rover')
                paint = selection
                if name == 'rover-stack':
                    paint = CROSS.context_menu(image, stack['paint']['bounds'][0], 'stack', transcript, None)
                    if paint != stack['paint']:
                        raise VisionError('Original other-Rover menu differs from frozen paint')
                return {'camera': current, 'world': world, 'paint': paint, 'selection_hud': selection}

            result = CLASSIC.settling.settle(driver, ocr, target / f'{name}.png', read)
            if point is not None:
                result['input_viewport_point'] = point
            return {'id': name, **result}

        before = observe('map')
        menu = observe('rover-stack', CROSS.perform(driver, spec['context'], before))
        result = observe('result', CROSS.perform(driver, spec['activation'], menu))
        result['camera_changed'] = result['camera'] != menu['camera']
        if any(sha256(path.read_bytes()).digest() != digest for path in (save, copied)):
            raise ProtocolError('Original Rover changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        tab_candidate = match_rover(tab['world'], tab['locations']['tile_xy'], 'UNITY ROVER', 'IRONHOLM')
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source, 'independent_tab_witness': {'slot': tab_candidate['slot'],
                          'tile_xy': tab['locations']['tile_xy']}, 'trace': [before, menu, result]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original Classic other-Rover case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-activate-rover-', dir=args.artifacts))
    before = fingerprint()
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original compact Rover activation recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
