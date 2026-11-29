#!/usr/bin/env python3
"""Observe stock Classic Upgrade Unit eligibility at physical 800×600."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_datalinks_viewport_original as startup
from ui import classic_disband_viewport_original as stock
from ui import classic_live_load_viewport_original as baseline
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-upgrade-eligibility-viewport.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
DISBAND = UI / 'observations/smac-gog-classic-disband-viewport.json'
CLASSIC, Paint = startup.classic, vehicle.Paint
editor, paint = vehicle.editor, vehicle.paint
NOTICE_INK = vehicle.STATUS_INK
NOTICE_REGION = (140, 321, 659, 377)
SPENT = 'movement-already-spent'
DESIGN = 'no-superior-prototype'
SCOUT = (25, 23)
CITY_ACTION = (('OBLITERATE BASE', 'B'), *stock.ACTIONS[:10], ('SET HOME BASE', 'CTRL+H'), *stock.ACTIONS[11:])


def fingerprint():
    digest = sha256(stock.fingerprint().encode() + startup.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, DISBAND, Path(baseline.__file__), Path(vehicle.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def action_menu(image, ocr, city):
    if not city:
        layout = stock.action_menu(image, ocr)
        ink = vehicle.MENU_INK
        p = Paint(image, ocr)
        row = next(entry for entry in layout['elements'] if entry['label'] == 'UPGRADE UNIT' and entry['role'] == 'menuitem')
        y = row['bounds'][1]
        p.text('upgrade-verified-glyph', 'UPGRADE UNIT', (149, y, 303, y + 14), ink, row['id'], alternates=('UPORADE UNIT',))
        p.text('upgrade-verified-key', 'CTRL+U', (303, y, 359, y + 14), ink, row['id'])
        layout['elements'].extend(p.elements)
        return {**layout, 'upgrade_id': row['id']}
    p = Paint(image, ocr)
    menu = CLASSIC.reports.menu
    headers = []
    for index, label in enumerate(CLASSIC.HEADERS):
        y = 181 + 18 * index
        selected = label == 'ACTION'
        ink = menu.HEADER_INK['active' if selected else 'normal']
        headers.append({'label': label, 'selected': selected,
                        'bounds': paint.bounds(image, (4, y, 134, y + 18), menu.HEADER_BACKGROUND),
                        'glyph_bounds': paint.bounds(image, (7, y + 3, 92, y + 16), {ink})})
    p.frame('action', 'Original Action cascade', (138, 264, 363, 590), colors=editor.NORMAL)
    for index, item in enumerate(CITY_ACTION):
        y = 265 + 14 * index
        key = f'action-{index}'
        region = (139, y, 362, y + 14)
        if item is None:
            p.add(key, 'separator', None, region, editor.NORMAL, 'painted-menu-row', 'action')
            continue
        label, shortcut = item
        p.add(key, 'menuitem', label, region, editor.NORMAL, 'painted-menu-row', 'action')
        verify = label in {'UPGRADE UNIT', 'SET HOME BASE'}
        p.text(key + '-label', label, (149, y, 303, y + 14), vehicle.MENU_INK, key, verify=verify,
               alternates=('UPORADE UNIT',) if label == 'UPGRADE UNIT' else ())
        p.text(key + '-key', shortcut, (303, y, 359, y + 14), vehicle.MENU_INK, key, verify=verify)
    return {**p.location(), 'headers': headers, 'upgrade_id': 'action-15'}


def selected_map(image, ocr, tile, menu=False):
    if tile in (stock.FIELD, SCOUT):
        return baseline.map_view(image, ocr, tile == SCOUT, menu)
    layout = stock.rover_map(image, ocr, tile, False)
    return {**layout, **(vehicle.root_menu(image) if menu else {})}


def status(image, ocr, tile, message, menu=False):
    read = selected_map(image, ocr, tile, menu)
    lines = startup.paint.color_bands(image, NOTICE_REGION, {NOTICE_INK}, gap=1)
    expected = {None: 0, SPENT: 1, DESIGN: 3}[message]
    if len(lines) != expected:
        raise VisionError(f'Original Classic Upgrade notice line count differs for {message}')
    if message == SPENT:
        fragment = paint.text(image, (215, 359, 491, 373), NOTICE_INK, ocr)
        if 'ALREADY MOVED THIS TURN' not in fragment:
            raise VisionError(f'Original movement warning reads {fragment!r}')
    if message == DESIGN:
        first = paint.text(image, lines[0], NOTICE_INK, ocr)
        last = paint.text(image, lines[-1], NOTICE_INK, ocr)
        if not first.startswith('NO UPGRADE IS POSSIBLE') or 'PROTOTYPE OF A SUPERIOR MODEL' not in first:
            raise VisionError(f'Original design eligibility warning reads {first!r}')
        if 'BEFORE WE CAN UPGRADE' not in last:
            raise VisionError(f'Original design warning has an unexpected final line: {last!r}')
    label = {None: '', SPENT: 'Movement already spent', DESIGN: 'No superior prototype'}[message]
    for index, bounds in enumerate(lines):
        read['elements'].append(paint.element(f'notice-{index}', 'text', f'{label} notice line {index + 1}',
                                              bounds, 'painted-glyph-band', clipped=message == SPENT))
    return {**read, 'notice': message, 'notice_line_count': len(lines)}


def route(driver, ocr, folder, world):
    accepted, = validate_observations(read_json(MAP), read_json(CLASSIC.original_map.CASES)).values()
    opening = next(checkpoint['world'] for checkpoint in accepted['trace'] if checkpoint['id'] == 'map-loaded')
    if opening != world:
        raise ProtocolError('Classic stock Upgrade source differs from the accepted Conquer world')
    stock_states = {
        stock.FIELD: (2, 'Unity Rover', 3), SCOUT: (1, 'Scout Patrol', 0),
        stock.IRONHOLM: (7, 'Unity Rover', 0), stock.NEXT: (6, 'Unity Rover', 0),
    }
    trace = []

    def observe(phase, reader, *args, actor_tile=None):
        layout = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        actual = CLASSIC.saved.scenario.state(driver)
        if actual != world:
            raise ProtocolError(f'Original Classic Upgrade changed its guarded player world at {phase}')
        stage = {'id': phase, 'locations': layout, 'world': actual}
        if actor_tile is not None:
            slot, design, spent = stock_states[actor_tile]
            unit = actual['units'][slot]
            if (unit['x'], unit['y'], unit['prototype_name'], unit['moves_spent']) != (*actor_tile, design, spent):
                raise ProtocolError(f'Original Classic selected Upgrade actor is outside the scoped fixture at {phase}')
            stage['selected_unit_slot'] = slot
        trace.append(stage)
        return layout

    def root(image, _ocr):
        return vehicle.root_menu(image)

    def click(layout, key):
        entry, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, entry['bounds'])

    def request_menu(phase, city=False):
        driver.click(63, 370)
        menu = observe(phase + '-root', root)
        item, = (head for head in menu['headers'] if head['label'] == 'ACTION')
        startup.click(driver, item['bounds'])
        commands = observe(phase + '-action', action_menu, city)
        click(commands, commands['upgrade_id'])

    observe('partly-spent-rover', selected_map, stock.FIELD, actor_tile=stock.FIELD)
    request_menu('spent-field')
    observe('spent-movement-notice', status, stock.FIELD, SPENT, True, actor_tile=stock.FIELD)
    vehicle.key(driver, 'Tab')
    observe('unspent-field-scout', selected_map, SCOUT, actor_tile=SCOUT)
    vehicle.key(driver, 'ctrl+u')
    observe('scout-prototype-notice', status, SCOUT, DESIGN, actor_tile=SCOUT)
    CLASSIC.saved.first.press(driver, ['Tab', 'Tab'])
    guide = observe('home-rover-hold-guide', stock.hold_guide, actor_tile=stock.IRONHOLM)
    click(guide, 'close-guide')
    observe('unspent-home-rover', selected_map, stock.IRONHOLM, actor_tile=stock.IRONHOLM)
    request_menu('owned-city', True)
    observe('home-rover-prototype-notice', status, stock.IRONHOLM, DESIGN, True, actor_tile=stock.IRONHOLM)
    vehicle.key(driver, 'Tab')
    observe('unspent-field-rover', selected_map, stock.NEXT, actor_tile=stock.NEXT)
    vehicle.key(driver, 'ctrl+u')
    observe('field-rover-prototype-notice', status, stock.NEXT, DESIGN, actor_tile=stock.NEXT)
    observe('field-notice-cleared', status, stock.NEXT, None, actor_tile=stock.NEXT)
    return trace


def capture(args, folder, spec):
    source_dir, target = folder / 'source', folder / 'compact'
    source_dir.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, source, count, attr = CLASSIC.source_save.source_capture(args, ocr, source_dir, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        destination = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if destination.exists():
            raise ProtocolError('Original Classic Upgrade private save already exists')
        destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, destination)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, source[-1]['world'])
        if destination.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Classic Upgrade changed its private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
                      'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(source),
                                 'executable_sha256': attr['executable_sha256'], 'bytes_preserved': True},
                      'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected one declared original Classic Upgrade eligibility case')
    case, = suite['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-upgrade-eligibility-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if before != fingerprint():
        raise ProtocolError('Original Classic Upgrade eligibility recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
