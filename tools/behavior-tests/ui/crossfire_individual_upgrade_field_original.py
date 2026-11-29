#!/usr/bin/env python3
"""Trace individual Scout Patrol Upgrade away from Gaia's Landing."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_individual_upgrade_original as funded
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-individual-upgrade-field.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-individual-upgrade.json'
COMPACT, PAINT, UPGRADE = funded.COMPACT, funded.PAINT, funded.UPGRADE
ALGORITHM = 'ui.crossfire_individual_upgrade_field.v1'


def fingerprint():
    digest = sha256(funded.fingerprint().encode())
    for path in (Path(__file__), CASES, FUNDED):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def references(spec):
    suite = read_json(funded.CASES)
    reference = read_json(FUNDED)
    output, = validate_observations(reference, suite).values()
    original = suite['cases'][0]['input']
    fixture, prefix, opening, transcript = funded.references(original)
    if (reference['repeat'] != 2 or spec['fixture'] != original['fixture']
            or spec['prefix_through'] != original['prefix_through']
            or output['matched_prefix'] != [row['id'] for row in prefix]):
        raise ProtocolError('Original compact field Upgrade requires the matching funded Scout opening')
    metadata = reference['reference']
    for key in ('gaian_source', 'map_sha256', 'executable_sha256', 'assets_sha256', 'engine_version'):
        if metadata[key] != opening[key]:
            raise ProtocolError(f'Original compact field Upgrade source references disagree on {key}')
    points = {row['id']: row['native'] for row in output['trace']}
    baseline, expected_field = points['ready'], deepcopy(points['confirm'])
    expected_field['energy']['1'] += output['native_confirmation'][0]['credits'] - output['native_confirmation'][1]['credits']
    scout = actor(baseline)
    target = spec['field_tile']
    if ((scout['x'], scout['y']) != (19, 67) or target != [21, 67]
            or any([row['x'], row['y']] == target for kind in ('bases', 'units') for row in baseline['world'][kind])):
        raise ProtocolError('Original compact field Upgrade requires the empty east tile beside the home city')
    actor(expected_field).update(scout, x=target[0], y=target[1])
    action = transcript['action']
    if action[0]['label'] != 'OBLITERATE BASE' or action[11]['label'] != 'SET HOME BASE':
        raise ProtocolError('Original compact field Action needs the verified in-base transcript')
    field_rows = [*action[1:11], {'label': 'GO TO HOME BASE', 'shortcut': 'CTRL+H'}, *action[12:]]
    return fixture, prefix, metadata, {'action': field_rows}, baseline, expected_field


def actor(state):
    unit, = [row for row in state['world']['units'] if row['runtime_id'] == 0]
    return unit


def prepare_source(driver, metadata):
    source = UPGRADE.UPGRADE.prepare_source(driver)
    maps = driver.work / 'game/maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    terrain = COMPACT.original.base.arid_map()
    (maps / 'PLANET.MP').write_bytes(terrain)
    digest = sha256(terrain).hexdigest()
    if (source != metadata['gaian_source'] or digest != metadata['map_sha256'] or any(
        driver.metadata[key] != metadata[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')
    )):
        raise ProtocolError('Original compact field Upgrade requires the same executable, map and Gaian source')
    return source, digest


def map_elements(image, vision, step, native):
    phase = step['phase']
    unit = actor(native)
    upgraded = phase == 'upgraded'
    title = 'LASER SQUAD' if upgraded else 'SCOUT PATROL'
    stats_value = '(2-2-1)' if upgraded else '(1-1-1)'
    if step['view'] == 'guide':
        # The right-side guide covers the footer with the native year and bank.
        items = [
            UPGRADE.glyph(image, vision, 'map-menu-button', (22, 359, 108, 379),
                          {PAINT.hud.ORANGE_TEXT}, expected='MENU'),
            UPGRADE.glyph(image, vision, 'movement', (11, 516, 129, 528),
                          {(116, 156, 56)}, expected='MOVES: 1'),
        ]
    else:
        common = {'view': step['view'], 'menu': step['menu'], 'movement': 'MOVES: 1'}
        items = funded.map_paint(image, vision, common, native)
    green = {(116, 156, 56)}
    items.append(UPGRADE.glyph(image, vision, 'unit-title', (14, 470, 127, 484), green,
                              expected=title))
    stats = UPGRADE.glyph(image, vision, 'unit-stats', (45, 484, 105, 496), green)
    stats['label'] = stats['label'].replace('{', '(')
    if stats['label'] != stats_value:
        raise COMPACT.VisionError('Original compact field Upgrade unit statistics differ')
    items.append(stats)
    if step['menu'] != 'action':
        tile = UPGRADE.glyph(image, vision, 'tile-label', (185, 509, 241, 529), green)
        x, y = unit['x'], unit['y']
        if not re.fullmatch(rf'[({{]{x}\s*,\s*{y}\)', tile['label']):
            raise COMPACT.VisionError('Original compact field Upgrade HUD does not show the native actor tile')
        tile['label'] = f'({x}, {y})'
        elevation = 236 if phase == 'base' else 212
        items.extend((
            tile,
            UPGRADE.glyph(image, vision, 'terrain', (145, 465, 240, 477), green, expected='FLAT & ARID'),
            UPGRADE.glyph(image, vision, 'terrain-height', (145, 454, 240, 466), green,
                          expected=f'ELEV: {elevation}M'),
        ))
    if step.get('scout_highlight'):
        measured = bounds(image, (0, 0, 800, 342), {(235, 235, 235)})
        if measured[2] - measured[0] > 30 or measured[3] - measured[1] > 40:
            raise COMPACT.VisionError('Original compact field map contains more than the bounded Scout highlight')
        items.append(element('scout-map-highlight', 'actor-mark', 'Scout Patrol highlight',
                             measured, 'painted-highlight', tile_xy=[unit['x'], unit['y']]))
    return items


def paint_field_menu(image, vision, step, transcript):
    items = funded.paint_menu(image, vision, step['menu'], transcript)
    if step['menu'] == 'action':
        home, = [item for item in items if item['label'] == 'GO TO HOME BASE' and item['role'] == 'option']
        glyph, = [item for item in items if item['parent'] == home['id'] and item['label'] == home['label']]
        COMPACT.text(image, vision, tuple(glyph['bounds']), funded.menu.INK[home['tone']], home['label'])
    return items


def field_guide(image, vision):
    left = 350
    items = funded.unit_guide(image.crop((left, 0, image.width, image.height)), vision)
    for item in items:
        box = item['bounds']
        item['bounds'] = [box[0] + left, box[1], box[2] + left, box[3]]
    connector = bounds(image, (510, 195, 600, 441), {(116, 192, 160)})
    items.append(element('guide-leader', 'connector', 'Scout to Laser Squad guide', connector,
                         'painted-leader-pixels', 'unit-guide'))
    return items


def sample_confirmation(driver, directory):
    production = UPGRADE.UPGRADE.production
    memory = production.creation.stock.startup.NativeMemory(driver)
    try:
        unit_address = memory.address(production.fixture_tools.UNIT_TABLE)
        treasury = UPGRADE.UPGRADE.social.FACTION_ENERGY + UPGRADE.UPGRADE.social.FACTION_STRIDE
        started = time.monotonic()
        seen = []
        process = subprocess.Popen(['xdotool', 'key', '--clearmodifiers', 'Return'], env=driver.env,
                                   stdout=driver.log, stderr=driver.log)
        while time.monotonic() - started < 1.55:
            turn = memory.image_word(0x009A64D4)
            credits = memory.image_word(treasury, signed=True)
            unit = memory.read(unit_address, 52)
            point = {'turn': turn, 'credits': credits,
                     'prototype_id': struct.unpack_from('<h', unit, 10)[0], 'movement_spent': unit[40]}
            if (not seen or point != seen[-1]['state']) and turn == memory.image_word(0x009A64D4):
                seen.append({'elapsed_seconds': time.monotonic() - started, 'state': point})
            time.sleep(.0004)
        if process.wait(timeout=5):
            raise ProtocolError('Original compact field Upgrade confirmation input failed')
    finally:
        memory.close()
    (directory / 'native-confirmation-samples.json').write_text(json.dumps(seen, indent=2) + '\n')
    expected = iter((
        {'turn': 2, 'credits': 112, 'prototype_id': 2, 'movement_spent': 0},
        {'turn': 2, 'credits': 62, 'prototype_id': 65, 'movement_spent': 3},
        {'turn': 3, 'credits': 63, 'prototype_id': 65, 'movement_spent': 0},
    ))
    next_point = next(expected)
    matched = []
    for sample in seen:
        if sample['state'] == next_point:
            matched.append(next_point)
            next_point = next(expected, None)
    if next_point is not None:
        raise ProtocolError('Original compact field Upgrade missed the observed same-year charge or restored move')
    return matched


def checkpoint(driver, image, vision, step, transcript, opening, field, paid):
    native = UPGRADE.read_native(driver)
    view, phase = step['view'], step['phase']
    modal = int(view in ('chooser', 'quote') or step['menu'] == 'action')
    turn = {'base': 1, 'field': 2, 'upgraded': 3}[phase]
    if (native['modal_state'], native['world']['turn']) != (modal, turn):
        raise COMPACT.VisionError('Waiting for the original compact field Upgrade view and year')
    expected = {'base': opening, 'field': field, 'upgraded': paid}[phase]
    if expected is not None:
        if native != dict(expected, modal_state=modal):
            raise ProtocolError('Original compact field Upgrade changed the guarded state')
    else:
        source_city = UPGRADE.gaian_base(field)
        city = UPGRADE.gaian_base(native)
        if (actor(native) != dict(actor(field), prototype_id=65, prototype_name='Laser Squad')
                or native['map_selection'] != field['map_selection'] or native['energy']['1'] != 63
                or native['prototypes'] != field['prototypes'] or native['cities'][0] != field['cities'][0]
                or city != dict(source_city, raw_minerals=15)):
            raise ProtocolError('Original compact field Upgrade did not complete on the same actor and tile')
    if phase != 'base' and any(
        (row['x'], row['y']) == (actor(native)['x'], actor(native)['y']) for row in native['world']['bases']
    ):
        raise ProtocolError('Original compact field Upgrade target now has a base')
    items = map_elements(image, vision, step, native)
    items.extend(paint_field_menu(image, vision, step, transcript))
    detail = {}
    if view == 'chooser':
        detail = funded.chooser_paint(image, vision, step['selection'])
    elif view == 'quote':
        detail = funded.quote_paint(image, vision, step['selection'], native['energy']['1'])
    elif view == 'guide':
        items.extend(field_guide(image, vision))
    items.extend(detail.pop('elements', ()))
    return {'id': step['id'], 'native': native, 'paint': {
        'space': PAINT.spatial.VIEWPORT_SPACE, 'size': list(image.size), 'elements': items, **detail,
    }}


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, reference, transcript, opening, field = references(spec)
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact field Upgrade requires the declared physical viewport')
        source, map_digest = prepare_source(driver, reference)
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        _, actual_opening = funded.prepare_scout(driver, vision, directory, fixture, prefix)
        if actual_opening != opening:
            raise ProtocolError('Original compact field Upgrade did not produce the funded starting Scout')
        trace = []
        paid, edges = None, None
        for step in spec['steps']:
            name = step['id']
            if name == 'field-laser-paid':
                edges = sample_confirmation(driver, directory)
            elif step.get('action') is not None:
                UPGRADE.perform(driver, step, trace[-1]['native'], fixture)
            time.sleep(.65)
            funded.compact.park_pointer(driver, fixture)
            point = COMPACT.settle(
                driver, vision, directory / f'{name}.png',
                lambda image: checkpoint(driver, image, vision, step, transcript, opening, field, paid)
            )
            if name == 'field-laser-paid':
                paid = point['native']
            trace.append(point)
        if COMPACT.small.device(driver) != desktop or edges is None:
            raise ProtocolError('Original compact field Upgrade failed the display or confirmation guard')
        metadata = dict(driver.metadata, contract=ALGORITHM, map_sha256=map_digest, gaian_source=source,
                        funded_reference_sha256=sha256(FUNDED.read_bytes()).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'desktop': desktop, 'matched_prefix': [row['id'] for row in prefix],
                          'native_confirmation': edges, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original compact field Upgrade route')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact field Upgrade algorithm differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-individual-upgrade-field-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact field Upgrade adapter changed during recording')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
