#!/usr/bin/env python3
"""Trace the original compact map Action Upgrade Unit for the opening Scout."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_ingame_menu_viewport_original as menu
from ui import crossfire_workshop_obsolete_original as compact
from ui.save_load_locations_original import bounds, element


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-individual-upgrade.json'
FUNDED = compact.FUNDED
MENU_CASE = menu.CASES
MENU_RECORD = UI / 'observations/smacx-gog-2.0-crossfire-ingame-menu-viewport.json'
LARGE = UI / 'observations/smacx-gog-2.0-design-workshop-individual-upgrade.json'
UPGRADE, COMPACT, PAINT = compact.funded, compact.COMPACT, compact.PAINT
QUOTE = UPGRADE.large
ALGORITHM = 'ui.crossfire_individual_upgrade.v1'


def fingerprint():
    digest = sha256(compact.fingerprint().encode() + menu.fingerprint().encode())
    for file in (Path(__file__), CASES, FUNDED, MENU_RECORD, LARGE):
        digest.update(file.read_bytes())
    return digest.hexdigest()


def references(spec):
    suite = read_json(UPGRADE.CASES)
    funded = read_json(FUNDED)
    original, = validate_observations(funded, suite).values()
    fixture = suite['cases'][0]['input']
    shared = {name: fixture[name] for name in ('seed', 'viewport', 'video_mode', 'pointer_park')}
    if funded['repeat'] != 2 or spec['fixture'] != shared or spec['prefix_through'] != 'done':
        raise ProtocolError('Original compact individual Upgrade requires the verified opening and authoring controls')
    end = next(i for i, row in enumerate(original['trace']) if row['id'] == 'done') + 1
    menu_record = read_json(MENU_RECORD)
    stock, = validate_observations(menu_record, read_json(MENU_CASE)).values()
    action = next(row['menu']['cascade'] for row in stock['trace'] if row['id'] == 'action')
    transcript = {'action': [None if row.get('separator') else row for row in action['rows']]}
    if menu_record['repeat'] != 2 or read_json(LARGE)['repeat'] != 2:
        raise ProtocolError('Original compact individual Upgrade requires the original menu and larger quote references')
    return fixture, original['trace'][:end], funded['reference'], transcript


def prepare_scout(driver, vision, directory, fixture, prefix):
    setup = directory / 'paired-setup'
    setup.mkdir()
    prior = None
    retained = []
    for step, expected in zip(fixture['steps'][:len(prefix)], prefix, strict=True):
        name = step['id']
        compact.perform(driver, step, prior, fixture)
        point = COMPACT.settle(driver, vision, setup / f'{name}.png',
                               lambda image: UPGRADE.checkpoint(driver, image, vision, step, None))
        prior = point['native']
        if name != expected['id'] or prior != expected['native']:
            raise ProtocolError(f'Original compact individual Upgrade source differs from the original prefix at {name}')
        if name == 'apply':
            retained.append(point)
    return retained, prior


def paint_menu(image, vision, mode, transcript):
    check = {'root': mode != 'closed'}
    if mode == 'action':
        check.update(heading='action', cascade='action')
    state = menu.paint(image, vision, check, transcript)
    root = state['menu']
    if root is None:
        return []
    rows = [element('main-menu', 'menu', 'Main menu', root['bounds'], 'painted-menu')]
    for header in root['headers']:
        name = f"menu-{header['id']}"
        rows.extend((
            element(name, 'option', header['label'], header['bounds'], 'painted-control', 'main-menu',
                    selected=header['selected']),
            element(f'{name}-label', 'text', header['label'], header['glyph_bounds'], 'glyph-pixels', name),
        ))
    cascade = root['cascade']
    if cascade is None:
        return rows
    rows.append(element('action-menu', 'menu', 'Action', cascade['frame_bounds'], 'painted-menu'))
    for row in cascade['rows']:
        if row.get('separator'):
            rows.append(element(f"action-separator-{row['index']}", 'separator', None, row['bounds'],
                                'painted-control', 'action-menu'))
            continue
        name = 'upgrade-command' if row['label'] == 'UPGRADE UNIT' else f"action-option-{row['index']}"
        rows.extend((
            element(name, 'option', row['label'], row['bounds'], 'painted-control', 'action-menu',
                    selected=row['selected'], tone=row['tone']),
            element(f'{name}-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', name),
        ))
        if row['shortcut']:
            rows.append(element(f'{name}-shortcut', 'text', row['shortcut'], row['shortcut_bounds'],
                                'glyph-pixels', name))
    command, = [row for row in rows if row['id'] == 'upgrade-command']
    if command['tone'] != 'light':
        raise COMPACT.VisionError('Original compact Upgrade Unit command does not show enabled ink')
    return rows


def map_paint(image, vision, step, native):
    green = {(116, 156, 56)}
    teal = {PAINT.hud.TEAL_TEXT}
    energy = UPGRADE.glyph(image, vision, 'credits', (559, 575, 680, 589), teal)
    energy['label'] = energy['label'].replace('ENEROY:', 'ENERGY:')
    if energy['label'] != f'ENERGY: {native["energy"]["1"]}':
        raise COMPACT.VisionError('Original compact individual Upgrade treasury paint differs from native credits')
    records = [
        UPGRADE.glyph(image, vision, 'map-menu-button', (22, 359, 108, 379),
                      {PAINT.hud.ORANGE_TEXT}, expected='MENU'),
        UPGRADE.glyph(image, vision, 'year', (559, 559, 680, 574), teal,
                      expected=f'MISSION YEAR {2100 + native["world"]["turn"]}'),
        energy,
    ]
    if 'unit_title' in step:
        unit = UPGRADE.glyph(image, vision, 'unit-title', (14, 470, 127, 484), green,
                             expected=step['unit_title'])
        stats = UPGRADE.glyph(image, vision, 'unit-stats', (45, 484, 105, 496), green)
        stats['label'] = stats['label'].replace('{', '(')
        if stats['label'] != step['stats']:
            raise COMPACT.VisionError('Original compact individual Upgrade unit statistics differ')
        records.extend((unit, stats))
        if step['menu'] != 'action':
            anchor = UPGRADE.glyph(image, vision, 'tile-label', (185, 509, 241, 529), green)
            if not re.fullmatch(r'[({]19\s*,\s*67\)', anchor['label']):
                raise COMPACT.VisionError('Original compact individual Upgrade tile paint differs from source tile')
            anchor['label'] = '(19, 67)'
            records.append(anchor)
    if 'movement' in step:
        records.append(UPGRADE.glyph(image, vision, 'movement', (11, 516, 129, 528),
                                     {(255, 0, 0)} if step['movement'] == 'ALREADY MOVED' else green,
                                     expected=step['movement']))
    if step['view'] in ('map', 'guide'):
        terrain = {(16, 228, 0)}
        records.extend((
            UPGRADE.glyph(image, vision, 'base-label', (372, 226, 488, 247), terrain,
                          expected="GAIA'S LANDING"),
            UPGRADE.glyph(image, vision, 'base-project', (373, 246, 488, 262), terrain,
                          expected='(GOV: COLONY POD)'),
        ))
    return records


def outline(image):
    pixels = image.load()
    green = PAINT.spatial.FRAME_GREEN
    strokes = []
    for y in range(82, 91):
        for match, rows in groupby(range(138, 661), key=lambda x: pixels[x, y] == green):
            segment = list(rows)
            if match and len(segment) >= 480:
                strokes.append((segment[0] - 1, y, segment[-1] + 2))
    if len(strokes) != 1:
        raise COMPACT.VisionError('Original compact individual Upgrade lacks its modal top stroke')
    left, top, right = strokes[0]
    ends = []
    for x in (left, right - 1):
        y = top + 1
        while y < 363 and pixels[x, y] == green:
            y += 1
        ends.append(y)
    if min(ends) - top < 258 or abs(ends[0] - ends[1]) > 4 or max(ends) == 363:
        raise COMPACT.VisionError('Original compact individual Upgrade modal side strokes differ')
    return [left, top, right, max(ends)]


def dialog_panels(image, vision, screen):
    frame_ink = {QUOTE.GREEN_OUTLINE}
    caption = 'OPERATIONS DIRECTOR'
    return [
        element('dialog', 'dialog', caption, outline(image), 'painted-outline'),
        element('title-panel', 'panel', 'Heading', bounds(image, (144, 88, 654, 117), frame_ink),
                'painted-frame', 'dialog'),
        UPGRADE.glyph(image, vision, 'caption', (302, 92, 497, 114),
                      {QUOTE.TEXT_INK}, 'title-panel', caption),
        element('portrait', 'image', 'Operations Director illustration',
                bounds(image, (144, 117, 350, 241), {QUOTE.PORTRAIT_OUTLINE}), 'painted-frame', 'dialog'),
        element('message', 'panel', 'Destination prompt' if screen == 'chooser' else 'Upgrade quote',
                bounds(image, (350, 117, 654, 206), frame_ink), 'painted-frame', 'dialog'),
    ]


def styled_text(image, vision, name, scope, color, parent, expected):
    text = UPGRADE.glyph(image, vision, name, scope, {color}, parent)
    text['label'] = text['label'].replace('{', '(').replace('}', ')').replace('--FOO', '—TOO')
    if text['label'] != expected:
        raise COMPACT.VisionError(f'Waiting for original compact Upgrade text {name}: {text["label"]}')
    return text


def option(image, name, label, top):
    band = (150, top, 648, top + 19)
    selected = image.getpixel((579, top + 9)) in QUOTE.CHOICE_HIGHLIGHT
    item = element(name, 'option', label, bounds(image, band, PAINT.spatial.CONTROL_FILL),
                   'painted-control', 'dialog', selected=selected)
    focus = [
        element('focus', 'selection-highlight', label, bounds(image, band, QUOTE.CHOICE_HIGHLIGHT),
                'painted-highlight', name, selected=True)
    ] if selected else []
    return [item, *focus]


def button(image, vision, name, label, area, label_scope):
    return [
        element(name, 'button', label, bounds(image, area, PAINT.spatial.CONTROL_FILL),
                'painted-control', 'dialog'),
        UPGRADE.glyph(image, vision, f'{name}-label', label_scope, {QUOTE.BLACK_INK}, name, label),
    ]


def chooser_paint(image, vision, selected):
    rows = dialog_panels(image, vision, 'chooser')
    rows.append(styled_text(image, vision, 'prompt', (350, 121, 648, 140), QUOTE.TEXT_INK, 'message',
                            'UPGRADE SCOUT PATROL (1-1-1) UNIT TO WHICH TYPE:'))
    offers = (('SYNTHMETAL GARRISON (1-2-1)', 30), ('LASER SQUAD (2-2-1)', 50), ('LASER INFANTRY (2-1-1)', 30))
    for index, (caption, cost) in enumerate(offers):
        top = 250 + index * 22
        name = f'destination-{index}'
        rows.extend(option(image, name, caption, top))
        rows.extend((
            styled_text(image, vision, f'{name}-name', (155, top + 3, 560, top + 18), QUOTE.BLACK_INK, name, caption),
            styled_text(image, vision, f'{name}-cost', (595, top + 3, 644, top + 17),
                        QUOTE.BLACK_INK, name, f'COST: {cost}'),
        ))
    if [row['id'] for row in rows if row['role'] == 'option' and row['selected']] != [f'destination-{selected}']:
        raise COMPACT.VisionError('Waiting for original compact Upgrade destination focus')
    rows.extend(button(image, vision, 'chooser-ok', 'OK', (149, 320, 398, 345), (257, 324, 293, 340)))
    rows.extend(button(image, vision, 'chooser-cancel', 'CANCEL', (400, 320, 649, 345), (486, 324, 560, 340)))
    return {'elements': rows, 'selection': selected,
            'offers': [{'label': label, 'cost_energy': cost} for label, cost in offers]}


def quote_paint(image, vision, selected, credits):
    rows = dialog_panels(image, vision, 'quote')
    messages = (
        'THIS SCOUT PATROL (1-1-1) UNIT CAN BE UPGRADED',
        'TO THE LASER SQUAD (2-2-1) MODEL AT A COST OF 50',
        f'ENERGY CREDITS. ({credits} CREDITS AVAILABLE).',
    )
    scopes = ((121, 140), (140, 157), (157, 174))
    for index, (message, (top, bottom)) in enumerate(zip(messages, scopes, strict=True)):
        rows.append(styled_text(image, vision, f'quote-line-{index}', (350, top, 648, bottom),
                                QUOTE.TEXT_INK, 'message', message))
    choices = (('decline', 'NEVER MIND—TOO EXPENSIVE.'), ('accept', 'VERY WELL, MAKE THE UPGRADE.'))
    for index, (name, label) in enumerate(choices):
        top = 250 + index * 22
        rows.extend(option(image, name, label, top))
        rows.append(styled_text(image, vision, f'{name}-label', (155, top + 3, 394, top + 18),
                                QUOTE.BLACK_INK, name, label))
    if [row['id'] for row in rows if row['role'] == 'option' and row['selected']] != [choices[selected][0]]:
        raise COMPACT.VisionError('Waiting for original compact Upgrade confirmation focus')
    rows.extend(button(image, vision, 'quote-ok', 'OK', (150, 298, 648, 321), (383, 303, 415, 317)))
    return {'elements': rows, 'cost_energy': 50, 'available_energy': credits, 'selection': selected}


def unit_guide(image, vision):
    city = UPGRADE.city
    body = [
        element('unit-guide', 'dialog', 'Laser Squad guide',
                bounds(image, (7, 443, 446, 594), city.OUTLINE), 'painted-frame'),
        element('guide-body', 'panel', 'Laser Squad guidance', bounds(image, (17, 451, 435, 554),
                {QUOTE.GREEN_OUTLINE}), 'painted-frame', 'unit-guide'),
    ]
    lines = (
        'THIS MORE HEAVILY-ARMED LASER SQUAD UNIT (2-2-1) WILL PROVE USEFUL',
        'FOR ATTACKING ENEMIES AND DEFENDING YOUR TERRITORY. NOTE ITS HIGH',
        'VALUE (THE FIRST NUMBER). INFANTRY UNITS ARE PARTICULARLY',
        'GOOD AT ATTACKING ENEMY BASES, GAINING A +25% ATTACK MODIFIER',
        'WHEN THEY DO SO.',
    )
    for index, line in enumerate(lines):
        top = 463 + 17 * index
        body.append(styled_text(image, vision, f'guide-line-{index}', (22, top, 424, top + 16),
                                QUOTE.TEXT_INK, 'guide-body', line))
    body.extend((
        UPGRADE.glyph(image, vision, 'guide-detail', (22, 498, 71, 514), {(132, 192, 200)}, 'guide-body', 'WEAPON'),
        element('guide-close', 'button', 'CLOSE', bounds(image, (18, 553, 428, 582), PAINT.spatial.CONTROL_FILL),
                'painted-control', 'unit-guide'),
        UPGRADE.glyph(image, vision, 'guide-close-label', (170, 560, 280, 576), {QUOTE.BLACK_INK}, 'guide-close', 'CLOSE'),
    ))
    return body


def native_confirmation(driver, directory):
    production = UPGRADE.UPGRADE.production
    memory = production.creation.stock.startup.NativeMemory(driver)
    try:
        actor = memory.address(production.fixture_tools.UNIT_TABLE)
        treasury = UPGRADE.UPGRADE.social.FACTION_ENERGY + UPGRADE.UPGRADE.social.FACTION_STRIDE
        map_selection = memory.address(production.MAP_MODE)
        seen = []
        started = time.monotonic()
        process = subprocess.Popen(['xdotool', 'key', '--clearmodifiers', 'Return'], env=driver.env,
                                   stdout=driver.log, stderr=driver.log)
        while time.monotonic() - started < 1.55:
            turn = memory.image_word(0x009A64D4)
            credits = memory.image_word(treasury, signed=True)
            unit = memory.read(actor, 52)
            mode, selection = struct.unpack('<ii', memory.read(map_selection, 8))
            point = {'turn': turn, 'credits': credits, 'prototype_id': struct.unpack_from('<h', unit, 10)[0],
                     'movement_spent': unit[40], 'mode': mode, 'selected_unit': selection}
            if (not seen or point != seen[-1]['state']) and turn == memory.image_word(0x009A64D4):
                seen.append({'elapsed_seconds': time.monotonic() - started, 'state': point})
            time.sleep(.0004)
        if process.wait(timeout=5):
            raise ProtocolError('Original compact individual Upgrade confirmation key failed')
    finally:
        memory.close()
    (directory / 'native-confirmation-samples.json').write_text(json.dumps(seen, indent=2) + '\n')
    expected = [
        {'turn': 1, 'credits': 111, 'prototype_id': 2, 'movement_spent': 0, 'mode': 1, 'selected_unit': 0},
        {'turn': 1, 'credits': 61, 'prototype_id': 65, 'movement_spent': 3, 'mode': 1, 'selected_unit': -1},
        {'turn': 2, 'credits': 62, 'prototype_id': 65, 'movement_spent': 0, 'mode': 1, 'selected_unit': 0},
    ]
    wanted = iter(expected)
    next_point = next(wanted)
    observed = []
    for sample in seen:
        point = sample['state']
        if point == next_point:
            observed.append(point)
            next_point = next(wanted, None)
    if next_point is not None:
        raise ProtocolError('Original compact individual Upgrade missed the same-year debit or resumed selection')
    return observed


def validate_game(state, step, baseline, settled):
    turn = state['world']['turn']
    modal = int(step['view'] in ('chooser', 'quote') or step['menu'] == 'action')
    if state['workshop_open'] or (state['modal_state'], turn) != (modal, step['turn']):
        raise COMPACT.VisionError('Waiting for the original compact individual Upgrade view and year')
    if state['map_selection'] != {'mode': 1, 'unit_runtime_id': 0}:
        raise COMPACT.VisionError('Waiting for original compact individual Upgrade actor selection')
    if turn == 1:
        if UPGRADE.map_state(state) != UPGRADE.map_state(baseline):
            raise ProtocolError('Original compact individual Upgrade altered game state before final confirmation')
        return
    if settled is not None:
        if UPGRADE.map_state(state) != settled:
            raise ProtocolError('Original compact individual Upgrade guide dismissal altered the observed world')
        return
    old = next(row for row in baseline['world']['units'] if row['runtime_id'] == 0)
    actual = next(row for row in state['world']['units'] if row['runtime_id'] == 0)
    home = UPGRADE.gaian_base(state)
    if (actual != dict(old, prototype_id=65, prototype_name='Laser Squad')
            or (home['project_id'], home['raw_minerals'], state['energy']['1']) != (0, 14, 62)
            or state['prototypes'] != baseline['prototypes'] or state['cities'][0] != baseline['cities'][0]):
        raise COMPACT.VisionError('Waiting for the original compact individual Upgrade paid actor and city state')


def checkpoint(driver, image, vision, step, baseline, settled, transcript):
    native = UPGRADE.read_native(driver)
    validate_game(native, step, baseline, settled)
    view = step['view']
    elements = map_paint(image, vision, step, native)
    if view != 'guide':
        elements.extend(paint_menu(image, vision, step['menu'], transcript))
    detail = {}
    if view == 'chooser':
        detail = chooser_paint(image, vision, step['selection'])
    elif view == 'quote':
        detail = quote_paint(image, vision, step['selection'], native['energy']['1'])
    elif view == 'guide':
        elements.extend(unit_guide(image, vision))
    elements.extend(detail.pop('elements', ()))
    return {'id': step['id'], 'native': native,
            'paint': {'space': PAINT.spatial.VIEWPORT_SPACE, 'size': list(image.size), 'elements': elements, **detail}}


def capture(args, case, directory):
    spec = case['input']
    fixture, prefix, prior, transcript = references(spec)
    with ExitStack() as cleanup:
        vision = COMPACT.MenuVision()
        cleanup.callback(vision.close)
        driver = COMPACT.small.start_small(args, directory)
        cleanup.callback(driver.close)
        desktop = COMPACT.small.device(driver)
        if desktop != {'current': fixture['viewport'], 'maximum': fixture['viewport']}:
            raise ProtocolError('Original compact individual Upgrade needs the declared physical viewport')
        source = UPGRADE.UPGRADE.prepare_source(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = COMPACT.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        map_digest = sha256(terrain).hexdigest()
        if (source != prior['gaian_source'] or map_digest != prior['map_sha256'] or any(
            driver.metadata[key] != prior[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')
        )):
            raise ProtocolError('Original compact individual Upgrade executable, faction source or map differs')
        COMPACT.small.launch_original(driver, fixture['video_mode'])
        COMPACT.start_world(driver, vision, directory, fixture['seed'])
        trace, baseline = prepare_scout(driver, vision, directory, fixture, prefix)
        settled, edges = None, None
        for step in spec['steps']:
            stage = step['id']
            if stage == 'confirm':
                edges = native_confirmation(driver, directory)
            elif 'action' in step:
                UPGRADE.perform(driver, step, trace[-1]['native'], fixture)
            time.sleep(.65)
            compact.park_pointer(driver, fixture)
            point = COMPACT.settle(
                driver, vision, directory / f'{stage}.png',
                lambda image: checkpoint(driver, image, vision, step, baseline, settled, transcript)
            )
            if stage == 'confirm':
                settled = UPGRADE.map_state(point['native'])
            trace.append(point)
        if COMPACT.small.device(driver) != desktop or edges is None:
            raise ProtocolError('Original compact individual Upgrade failed the display or confirmation guard')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=map_digest, gaian_source=source,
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
        raise ProtocolError('Expected the declared original compact individual Upgrade route')
    case, = request['cases']
    if case['algorithm'] != ALGORITHM:
        raise ProtocolError('Original compact individual Upgrade contract differs')
    digest = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='compact-individual-upgrade-', dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != digest:
        raise ProtocolError('Original compact individual Upgrade adapter changed during capture')
    write_response(dict(metadata, adapter_sha256=digest), [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
