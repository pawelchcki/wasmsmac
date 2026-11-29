#!/usr/bin/env python3
"""Observe the original Classic Go to Home Base command at physical 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_datalinks_viewport_original as startup
from ui import classic_disband_viewport_original as stock
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_live_load_viewport_original as baseline
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui import classic_upgrade_eligibility_viewport_original as menu
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-go-home-viewport.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
CLASSIC, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
FIELD, HOME = stock.NEXT, stock.IRONHOLM
MOVER = 6
RESIDENT = 7
CARD = (28, 80, 99)
HIGHLIGHT = (226, 203, 176)


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + stock.fingerprint().encode() + menu.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, Path(native.__file__), Path(baseline.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def travel_menu(image, ocr, arrived):
    result = menu.action_menu(image, ocr, arrived)
    chosen = 'SET HOME BASE' if arrived else 'GO TO HOME BASE'
    row, = (item for item in result['elements'] if item['role'] == 'menuitem' and item['label'] == chosen)
    y = row['bounds'][1]
    p = Paint(image, ocr)
    p.text('home-action-glyph', chosen, (149, y, 303, y + 14), vehicle.MENU_INK, row['id'])
    p.text('home-shortcut-glyph', 'CTRL+H' if arrived else 'SHIFT+G', (303, y, 359, y + 14),
           vehicle.MENU_INK, row['id'])
    return {**result, 'elements': result['elements'] + p.elements, 'home_command': row['id']}


def arrived_map(image, ocr, root_open):
    p = Paint(image, ocr)
    vehicle.campaign(p)
    for key, label, area in (
        ('rover', 'UNITY ROVER', (34, 469, 109, 485)),
        ('home', 'IRONHOLM', (11, 505, 84, 516)),
        ('moves', 'MOVES: 0 2/3', (11, 516, 89, 530)),
        ('orders', 'NO ORDERS', (11, 528, 95, 540)),
        ('elevation', 'ELEV: 956M', (143, 451, 232, 466)),
        ('terrain', 'FLAT & MOIST', (143, 465, 232, 477)),
    ):
        alternates = {'home': ('LRONHELM',), 'moves': ('MOVES: O23',)}
        p.text(key, label, area, hud.GREEN_TEXT, alternates=alternates.get(key, ()))
    if paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '23,21':
        raise VisionError('Original Classic arrival tile coordinates differ')
    p.text('tile', '(23,21)', (183, 510, 239, 529), hud.GREEN_TEXT, verify=False)
    p.text('ironholm-marker', 'IRONHOLM', (155, 207, 225, 224), (137, 166, 166), alternates=('LRONHELM',))
    for key, label, area in (
        ('unit-pane', 'Unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (140, 534, 546, 596)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.add('selected-card', 'selection', 'Selected Rover card', (209, 539, 274, 587), {CARD},
          'painted-selection', 'stack', selected=True)
    for key, label, area, color, parent in (
        ('stack-city', 'Ironholm city population marker', (143, 539, 169, 562), HIGHLIGHT, 'stack'),
        ('arriving-rover', 'Arriving Rover card movement and strength glyphs', (224, 573, 271, 587),
         (235, 235, 235), 'selected-card'),
        ('resident-rover', 'Resident Rover card movement and strength glyphs', (289, 573, 337, 587),
         (235, 235, 235), 'stack'),
    ):
        p.add(key, 'image', label, area, {color}, 'painted-glyphs', parent)
    return {**p.location(), **(vehicle.root_menu(image) if root_open else {}), 'tile_xy': list(HOME),
            'rover_stack_slots': [MOVER, RESIDENT]}


def tile_presence(driver, arrived):
    with closing(native.ClassicMemory(driver)) as memory:
        width, height, pointer = (memory.word(address) for address in
                                  (native.MAP_WIDTH, native.MAP_HEIGHT, native.MAP_POINTER))
        if (width, height) != (48, 48) or not pointer:
            raise ProtocolError('Original Classic home travel map dimensions differ')
        points = []
        for xy, expected in ((FIELD, (False, not arrived)), (HOME, (True, True))):
            offset = native.tile_offset(*xy, width, height)
            items, = struct.unpack('<I', memory.read(pointer + offset + 8, 4))
            flags = (bool(items & native.BASE_PRESENT), bool(items & native.UNIT_PRESENT))
            if flags != expected:
                raise ProtocolError(f'Original Classic home travel tile presence differs at {xy}: {flags}')
            points.append({'x': xy[0], 'y': xy[1], 'address_offset_bytes': offset, 'base_present': flags[0],
                           'unit_present': flags[1]})
    return points


def final_state(initial):
    arrived = deepcopy(initial)
    rover = arrived['units'][MOVER]
    resident = arrived['units'][RESIDENT]
    if ((rover['x'], rover['y'], rover['home_slot'], rover['moves_spent'], rover['prototype_name']) != (
        *FIELD, 2, 0, 'Unity Rover') or (resident['x'], resident['y'], resident['home_slot']) != (*HOME, 2)):
        raise ProtocolError('Original Classic original home travel actors differ from the verified fixture')
    rover.update(x=HOME[0], y=HOME[1], tile_offset_bytes=native.tile_offset(*HOME, 48, 48), moves_spent=4)
    return arrived


def sample_travel(driver, folder, bounds):
    x, y = startup.stock.center(bounds)
    subprocess.run(['xdotool', 'mousemove', str(x), str(y)], env=driver.env, check=True, timeout=10)
    address = native.UNIT_TABLE + MOVER * native.UNIT_STRIDE

    def position(memory):
        raw = memory.image(address, native.UNIT_STRIDE)
        return (*struct.unpack_from('<hh', raw), raw[17], raw[40])

    with closing(native.ClassicMemory(driver)) as memory:
        begin = position(memory)
        end = (*HOME, 0, 4)
        if begin != (*FIELD, 0, 0):
            raise ProtocolError('Original Classic home route did not start on the unspent field actor')
        samples = [begin]
        click = subprocess.Popen(['xdotool', 'click', '1'], env=driver.env)
        deadline = time.monotonic() + 4
        try:
            while time.monotonic() < deadline:
                sample = position(memory)
                if sample != samples[-1]:
                    samples.append(sample)
                if sample == end:
                    break
                time.sleep(.0002)
        finally:
            if click.wait(timeout=10):
                raise ProtocolError('Original Go to Home Base click could not be delivered')
    # Preserve the transient original samples privately. The public route
    # tracks occupied cell changes and the settled destination only.
    (folder / 'private-travel-samples.json').write_text(canonical(samples) + '\n')
    valid = [tuple(row[:2]) for row in samples if row[0] >= 0 and row[1] >= 0]
    visited = [point for index, point in enumerate(valid) if not index or point != valid[index - 1]]
    intermediate = (24, 20, 24, 3)
    if visited != [FIELD, intermediate[:2], HOME] or intermediate not in samples or samples[-1] != end:
        raise ProtocolError(f'Original Classic home route samples differ: {visited}')
    return [{'tile_xy': [x, y], 'order': order, 'moves_spent': spent} for x, y, order, spent in
            (begin, intermediate, end)]


def route(driver, ocr, folder, initial):
    map_record, = validate_observations(read_json(MAP), read_json(CLASSIC.original_map.CASES)).values()
    if initial != next(row['world'] for row in map_record['trace'] if row['id'] == 'map-loaded'):
        raise ProtocolError('Original Classic Go to Home Base differs from the accepted Conquer save')
    arrived = final_state(initial)
    trace = []

    def observe(phase, reader, *args, home=False):
        geometry = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        if world != (arrived if home else initial):
            raise ProtocolError(f'Original Classic home travel actor projection differs at {phase}')
        trace.append({'id': phase, 'locations': geometry, 'world': world, 'tiles': tile_presence(driver, home)})
        return geometry

    def root(image, _ocr):
        return vehicle.root_menu(image)

    def click(layout, key):
        entry, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, entry['bounds'])

    def action(geometry, phase, home):
        heading, = (row for row in geometry['headers'] if row['label'] == 'ACTION')
        startup.click(driver, heading['bounds'])
        return observe(phase, travel_menu, home, home=home)

    start = observe('map-loaded', baseline.map_view, False)
    CLASSIC.saved.first.press(driver, ['Tab'] * 4)
    observe('unspent-field-rover', stock.rover_map, FIELD, False)
    click(start, 'menu')
    menu_open = observe('field-menu', root)
    field = action(menu_open, 'go-home-command', False)
    command, = (row for row in field['elements'] if row['id'] == field['home_command'])
    path = sample_travel(driver, folder, command['bounds'])
    reached = observe('ironholm-arrival', arrived_map, True, home=True)
    trace[-1]['observed_route'] = path
    city = action(reached, 'set-home-command', True)
    click(city, city['home_command'])
    observe('ironholm-home-reaffirmed', arrived_map, True, home=True)
    click(start, 'menu')
    observe('map-after-home-menu-closed', arrived_map, False, home=True)
    return trace


def capture(args, folder, spec):
    origin, target = folder / 'source', folder / 'compact'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, count, source = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original compact home travel private save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, stages[-1]['world'])
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original compact home travel changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
                      'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
                                 'executable_sha256': source['executable_sha256'], 'bytes_preserved': True},
                      'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the compact original Classic home travel case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-go-home-800-', dir=args.artifacts))
    metadata, record = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic home travel recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(record) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': record}])


if __name__ == '__main__':
    main()
