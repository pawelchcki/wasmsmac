#!/usr/bin/env python3
"""Record original Classic group travel through one ordinary turn at 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_conquer_capture_original as seeded
from ui import classic_group_go_viewport_original as group
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-group-go-turn-viewport.json'
DISPATCH = UI / 'observations/smac-gog-classic-group-go-viewport.json'
SEED_HELPER = UI / 'classic_group_go_turn_seed_win.py'
CLASSIC, startup, native = group.CLASSIC, group.startup, group.native
editor, paint, hud, Paint = group.editor, group.paint, group.hud, group.Paint
DESTINATION, HOME, WAYPOINT = group.DESTINATION, group.HOME, group.INTERMEDIATE
ACTORS = (6, 7)
TITLE_INK = (137, 166, 166)
ROVER_CARD = (28, 80, 99)


def fingerprint():
    digest = sha256(group.fingerprint().encode())
    for path in (Path(__file__), CASES, DISPATCH, Path(seeded.__file__), SEED_HELPER):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def end_button(p):
    p.add('turn-complete', 'button', 'Turn Complete', (555, 396, 799, 431), {hud.ORANGE_TEXT}, 'painted-outline')
    p.text('turn-complete-label', 'TURN COMPLETE', (590, 402, 798, 430), hud.ORANGE_TEXT, 'turn-complete')


def campaign(p, year):
    p.text('year', f'MISSION YEAR {year}', (560, 558, 675, 573), hud.TEAL_TEXT)
    energy = 91 if year == 2169 else 92
    p.text('energy', f'ENERGY: {energy}', (560, 573, 675, 589), hud.TEAL_TEXT,
           alternates=(f'ENEROY: {energy}',))


def pending(image, ocr):
    p = Paint(image, ocr)
    end_button(p)
    layout = group.dispatched(image, ocr)
    return {**layout, 'elements': layout['elements'] + p.elements}


def warning(image, ocr, yes):
    p = Paint(image, ocr)
    p.frame('warning', 'Operations Director warning', (207, 88, 591, 237), colors={editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (294, 92, 506, 116), parent='warning')
    p.frame('choices', 'End Turn message and choices', (231, 119, 568, 210), 'warning', {editor.OUTLINE})
    p.lines('End Turn warning', (239, 120, 560, 159), 2, 'choices', {0: 'HAVE NOT YET MOVED'})
    p.option('cancel', 'CANCEL.', (239, 163, 558, 184), not yes, 'choices', label_right=321)
    p.option('yes', 'YES, END THE TURN.', (239, 185, 558, 206), yes, 'choices', label_right=365)
    p.button('ok', 'OK', (238, 211, 559, 236), 'warning')
    campaign(p, 2169)
    end_button(p)
    return {**p.location(), 'selected': 'yes' if yes else 'cancel'}


def tutorial(image, ocr, rover):
    p = Paint(image, ocr)
    if rover:
        name, frame, text, ends = ('Rover at Sparta Command guide', (8, 475, 447, 593), (19, 494, 432, 552),
                                  (22, 222, 224, 426))
        fragments = {0: 'THIS UNITY ROVER UNIT', 2: 'HOLD'}
    else:
        name, frame, text, ends = ('Formers solar collector guide', (8, 466, 532, 592), (19, 469, 522, 552),
                                  (22, 271, 273, 520))
        fragments = {0: 'SOLAR COLLECTORS', 2: 'SOLAR COLLECTOR HERE'}
    p.frame('guide', name, frame, colors={editor.OUTLINE})
    p.frame('guide-text', 'Guide text pane', (16, text[1] - 3, text[2] + 4, 554), 'guide', {editor.OUTLINE})
    p.lines(name, text, 3, 'guide-text', fragments)
    l1, r1, l2, r2 = ends
    p.button('hide-guide', 'DON’T SHOW AGAIN', (l1, 555, r1, 579), 'guide', alternates=("DON'T SHOW AGAIN",))
    p.button('close-guide', 'CLOSE', (l2, 555, r2, 579), 'guide')
    campaign(p, 2170)
    end_button(p)
    return p.location()


def map_unit(image, ocr, label, home, tile, moves, arrived=False):
    p = Paint(image, ocr)
    campaign(p, 2170)
    end_button(p)
    p.text('unit', label, (35, 469, 108, 486), hud.GREEN_TEXT)
    p.text('home', home, (11, 505, 91, 516), hud.GREEN_TEXT,
           alternates=('LRONHELM',) if home == 'IRONHOLM' else ())
    p.text('moves', f'MOVES: {moves}', (11, 517, 91, 528), hud.GREEN_TEXT)
    p.text('orders', 'NO ORDERS', (11, 528, 95, 540), hud.GREEN_TEXT)
    x, y = tile
    seen = paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True)
    if seen != f'{x},{y}':
        raise VisionError(f'Original Classic group travel selected-tile caption reads {seen!r}')
    p.text('tile', f'({x},{y})', (183, 509, 239, 530), hud.GREEN_TEXT, verify=False)
    for key, title, area in (
        ('unit-pane', 'Selected-unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 243, 533)),
        ('stack', 'Tile stack', (138, 533, 546, 596)),
    ):
        p.frame(key, title, area, colors={hud.GREEN_OUTLINE})
    if arrived:
        p.text('sparta-caption', 'SPARTA COMMAND', (377, 277, 515, 299), TITLE_INK)
        p.add('selected-card', 'selection', 'Selected Rover card at Sparta Command', (209, 539, 274, 587),
              {ROVER_CARD}, 'painted-selection', 'stack', selected=True)
        for index, left in enumerate((224, 289, 355), 1):
            p.add(f'stack-unit-{index}', 'image', f'Sparta Command unit card {index} markings',
                  (left, 541, left + 52, 587), {(235, 235, 235)}, 'painted-glyphs', 'stack')
    return {**p.location(), 'tile_xy': list(tile)}


def native_observe(driver, world, track_tiles):
    occupied = {(unit['x'], unit['y']) for unit in world['units']}
    cities = {(base['x'], base['y']) for base in world['bases']}
    with closing(native.ClassicMemory(driver)) as memory:
        width, height, pointer = (memory.word(a) for a in (native.MAP_WIDTH, native.MAP_HEIGHT, native.MAP_POINTER))
        if (width, height) != (48, 48) or not pointer or memory.word(native.UNIT_COUNT) != len(world['units']):
            raise ProtocolError('Original follow-through map or roster changes during location read')
        targets = []
        for unit in world['units']:
            slot = unit['slot']
            raw = memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
            x, y = struct.unpack_from('<hh', raw)
            if (x, y, raw[17]) != (unit['x'], unit['y'], unit['order']):
                raise ProtocolError('Original follow-through unit changed during location read')
            first = [struct.unpack_from('<h', raw, offset)[0] for offset in (20, 28)]
            targets.append({'slot': slot, 'order': raw[17], 'first_waypoint': first})
        tiles = []
        for point in track_tiles:
            offset = native.tile_offset(*point, width, height)
            items, = struct.unpack('<I', memory.read(pointer + offset + 8, 4))
            base, unit = bool(items & native.BASE_PRESENT), bool(items & native.UNIT_PRESENT)
            if (base, unit) != (point in cities, point in occupied):
                raise ProtocolError(f'Original follow-through map occupancy differs at {point}')
            tiles.append({'x': point[0], 'y': point[1], 'address_offset_bytes': offset,
                          'base_present': base, 'unit_present': unit})
    return targets, tiles


def arrival(world, slot, spent):
    expected = deepcopy(world)
    unit = expected['units'][slot]
    start = WAYPOINT if slot == 6 else HOME
    if (unit['x'], unit['y'], unit['home_slot'], unit['order'], unit['moves_spent']) != (*start, 2, 24, 0):
        raise ProtocolError(f'Original follow-through Rover {slot} does not start with its verified pending route')
    x, y = DESTINATION
    unit.update(x=x, y=y, order=0, moves_spent=spent, tile_offset_bytes=native.tile_offset(x, y, 48, 48))
    return expected


def seed_before_turn(driver, folder, value):
    windows_python = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']).resolve() / 'pythonw.exe'
    receipt = folder / 'rng-fixture-input.json'
    before = seeded.read_world(driver)
    subprocess.run([str(driver.wine), str(windows_python), seeded.rng.win_path(SEED_HELPER),
                    seeded.rng.win_path(receipt), str(value)], env=driver.env,
                   stdout=driver.log, stderr=driver.log, check=True, timeout=20)
    record = read_json(receipt)
    if record.get('seed') != value or record.get('readback') != {'crt': value, 'game': value}:
        raise ProtocolError('Original Classic compact RNG input failed readback')
    if before != seeded.read_world(driver):
        raise ProtocolError('Original Classic compact world changed before actual End Turn confirmation')
    return record['readback']


def route(driver, ocr, folder, dispatch, seed):
    initial = dispatch[-1]['world']
    targets = dispatch[-1]['waypoints']
    tracked = (HOME, WAYPOINT, DESTINATION, (26, 14), (27, 17))
    trace = []

    def observe(phase, reader, *args, expected=None, paths=None):
        locations = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        if expected is None:
            # The new year can paint before original turn processing fully settles.
            for _ in range(8):
                time.sleep(.25)
                next_world = CLASSIC.saved.scenario.state(driver)
                if next_world == world:
                    break
                world = next_world
            else:
                raise ProtocolError('Original Classic next-year actor readback did not settle')
        snapshot = folder / f'{phase}-private-world.json'
        snapshot.write_text(canonical(world) + '\n')
        if expected is not None and world != expected:
            raise ProtocolError(f'Original Classic follow-through actor projection differs at {phase}')
        waypoints, tiles = native_observe(driver, world, tracked)
        if paths is not None and waypoints != paths:
            raise ProtocolError(f'Original Classic follow-through waypoint projection differs at {phase}')
        trace.append({'id': phase, 'locations': locations, 'world': world, 'waypoints': waypoints, 'tiles': tiles})
        return locations

    def click(view, key):
        element, = (e for e in view['elements'] if e['id'] == key)
        startup.click(driver, element['bounds'])

    def onward(phase, reader, *args, expected, paths):
        group.vehicle.key(driver, 'Tab')
        observe(phase, reader, *args, expected=expected, paths=paths)

    panel = observe('dispatch-pending', pending, expected=initial, paths=targets)
    if panel['elements'][:-2] != dispatch[-1]['locations']['elements']:
        raise ProtocolError('Original follow-through start differs from the frozen dispatch map')
    click(panel, 'turn-complete')
    modal = observe('end-turn-warning', warning, False, expected=initial, paths=targets)
    click(modal, 'yes')
    modal = observe('end-turn-confirmation-focused', warning, True, expected=initial, paths=targets)
    receipt = seed_before_turn(driver, folder, seed)
    click(modal, 'ok')

    observe('new-year-unspent-rover', map_unit, 'UNITY ROVER', 'BUNKER 118', (28, 22), 2)
    after_turn = trace[-1]['world']
    current_paths = trace[-1]['waypoints']
    if [player['slot'] for player in after_turn['players']] != list(range(1, 8)):
        raise ProtocolError('Original Classic follow-through lost a faction slot at the year boundary')
    for slot in ACTORS:
        after_actor, start_actor = after_turn['units'][slot], initial['units'][slot]
        if after_actor != {**start_actor, 'moves_spent': 0} or current_paths[slot] != targets[slot]:
            raise ProtocolError(f'Original Classic follow-through route did not survive the year at slot {slot}')

    onward('next-scout', map_unit, 'SCOUT PATROL', 'IRONHOLM', (25, 23), 1,
           expected=after_turn, paths=current_paths)
    onward('formers-guide-before-arrival', tutorial, False, expected=after_turn, paths=current_paths)

    first = arrival(after_turn, 6, 1)
    first_paths = [{**row, 'order': 0} if row['slot'] == 6 else row for row in current_paths]
    onward('first-rover-arrived-with-guide', tutorial, True, expected=first, paths=first_paths)

    both = arrival(first, 7, 3)
    final_paths = [{**row, 'order': 0} if row['slot'] == 7 else row for row in first_paths]
    onward('both-rovers-at-sparta-command', map_unit, 'UNITY ROVER', 'IRONHOLM', DESTINATION, 1, True,
           expected=both, paths=final_paths)
    return trace, {'seed': seed, 'checkpoint': 'end-turn-confirmation-focused', 'readback': receipt}


def capture(args, folder, spec):
    origin, target, home, dispatch_path = (folder / key for key in ('source', 'compact', 'home-prefix', 'dispatch-prefix'))
    for path in (origin, target, home, dispatch_path):
        path.mkdir()
    expected_home = validate_observations(read_json(group.SOURCE), read_json(group.prior.CASES))[
        spec['home_prefix_case']
    ]['trace']
    expected_dispatch = validate_observations(read_json(DISPATCH), read_json(group.CASES))[
        spec['dispatch_case']
    ]['trace']
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, count, source = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic follow-through save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        prefix = group.prior.route(driver, ocr, home, stages[-1]['world'])
        if prefix != expected_home:
            raise ProtocolError('Original Classic follow-through home travel differs from its frozen capture')
        dispatch = group.route(driver, ocr, dispatch_path, prefix)
        if dispatch != expected_dispatch:
            raise ProtocolError('Original Classic follow-through initial group dispatch differs from its frozen capture')
        trace, rng_fixture = route(driver, ocr, target, dispatch, spec['rng_seed_before_end_turn'])
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic follow-through changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': group.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'home_prefix_case': spec['home_prefix_case'], 'home_prefix_checkpoints': len(prefix),
            'group_dispatch_case': spec['dispatch_case'], 'group_dispatch_checkpoints': len(dispatch),
            'group_dispatch_observation_sha256': sha256(DISPATCH.read_bytes()).hexdigest(),
            'executable_sha256': source['executable_sha256'], 'bytes_preserved': True,
        },
        'rng_fixture': rng_fixture, 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the original Classic follow-through case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-group-go-turn-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic follow-through recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
