#!/usr/bin/env python3
"""Measure the original Classic Explore Automatically command and map reselect."""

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
from ui import classic_group_go_turn_viewport_original as travel
from ui import classic_group_go_viewport_original as group
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-explore-viewport.json'
MAP = group.prior.MAP
CLASSIC, startup, native = group.CLASSIC, group.startup, group.native
hud, Paint = group.hud, group.Paint
vehicle, stock, baseline = group.vehicle, group.prior.stock, group.prior.baseline
ORIGIN, TARGET = (26, 20), (28, 18)
EXPLORER = 6
EXPLORE_BIT = 0x4000
SPRITE_WHITE = (235, 235, 235)
TITLE_INK = (137, 166, 166)


def fingerprint():
    digest = sha256(group.fingerprint().encode() + baseline.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, Path(travel.__file__), travel.SEED_HELPER):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def field_rover(image, ocr):
    layout = stock.rover_map(image, ocr, ORIGIN, False)
    p = Paint(image, ocr)
    p.add('field-markings', 'image', 'Field Rover sprite markings', (320, 147, 365, 180),
          {SPRITE_WHITE}, 'painted-unit')
    return {**layout, 'elements': layout['elements'] + p.elements}


def actions(image, ocr):
    layout = group.menus.action_menu(image, ocr, False)
    action, = (e for e in layout['elements'] if e['role'] == 'menuitem' and e['label'] == 'EXPLORE AUTOMATICALLY')
    p = Paint(image, ocr)
    y = action['bounds'][1]
    seen = group.paint.text(image, (152, y, 311, y + 14), vehicle.MENU_INK, ocr)
    if not seen.endswith('XPLORE AUTOMATICALLY'):
        raise VisionError(f'Original Classic Explore command label reads {seen!r}')
    p.text('explore-command-glyph', 'EXPLORE AUTOMATICALLY', (149, y, 311, y + 14), vehicle.MENU_INK,
           action['id'], verify=False)
    p.text('explore-shortcut-glyph', '/', (320, y, 359, y + 14), vehicle.MENU_INK, action['id'], verify=False)
    return {**layout, 'elements': layout['elements'] + p.elements, 'explore_command': action['id']}


def campaign(p, energy):
    p.text('year', 'MISSION YEAR 2169', (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text('energy', f'ENERGY: {energy}', (560, 573, 675, 589), hud.TEAL_TEXT,
           alternates=(f'ENEROY: {energy}',))


def reward_notice(image, ocr):
    p = Paint(image, ocr)
    editor = group.editor
    p.frame('reward', 'Operations Director recovery notice', (144, 86, 655, 278), colors={editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (289, 91, 514, 116), parent='reward')
    p.frame('body', 'Recovered supplies message pane', (348, 118, 650, 237), 'reward', {editor.OUTLINE})
    p.lines('Recovered supplies', (350, 118, 647, 235), 3, 'body',
            {0: 'WE HAVE RECOVERED A', 1: 'MANUFACTURING SUPPLIES', 2: '150 ENERGY CREDITS'})
    artwork = vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('illustration', 'image', 'Recovery notice illustration', artwork, 'painted-art', 'reward')
    p.button('ok', 'OK', (149, 248, 649, 275), 'reward')
    campaign(p, 91)
    return {**p.location(), 'reward_energy': 150}


def automated_map(image, ocr):
    p = Paint(image, ocr)
    campaign(p, 241)
    for key, label, box in (
        ('unit', 'UNITY ROVER', (34, 469, 109, 486)), ('home', 'BUNKER 118', (11, 505, 84, 516)),
        ('moves', 'MOVES: 1', (11, 517, 91, 528)), ('orders', 'NO ORDERS', (10, 527, 95, 540)),
    ):
        p.text(key, label, box, hud.GREEN_TEXT)
    if group.paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '28,22':
        raise VisionError('Original Classic does not show the Bunker Rover after acknowledging supplies')
    p.text('tile', '(28,22)', (183, 510, 239, 529), hud.GREEN_TEXT, verify=False)
    for key, label, area in (
        ('unit-pane', 'Selected unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.add('explorer-markings', 'image', 'Explorer sprite markings', (400, 100, 461, 123), {SPRITE_WHITE}, 'painted-unit')
    p.add('explorer-bar', 'indicator', 'Explorer map status bar', (401, 76, 412, 102), {(0, 255, 0)}, 'painted-status')
    p.text('old-home-caption', 'IRONHOLM', (148, 204, 229, 225), TITLE_INK, alternates=('LRONHELM',))
    return {**p.location(), **vehicle.root_menu(image), 'tile_xy': [28, 22]}


def manually_selected(image, ocr):
    p = Paint(image, ocr)
    campaign(p, 241)
    for key, label, area, ink in (
        ('rover', 'UNITY ROVER', (34, 469, 109, 486), hud.GREEN_TEXT),
        ('home', 'IRONHOLM', (11, 505, 84, 516), hud.GREEN_TEXT),
        ('movement', 'ALREADY MOVED', (11, 515, 126, 532), vehicle.RED),
        ('orders', 'NO ORDERS', (10, 527, 128, 542), hud.GREEN_TEXT),
        ('elevation', 'ELEV: 170M', (140, 451, 235, 466), hud.GREEN_TEXT),
        ('terrain', 'FLAT & MOIST', (140, 465, 236, 479), hud.GREEN_TEXT),
        ('ironholm-caption', 'IRONHOLM', (151, 303, 224, 321), TITLE_INK),
        ('bunker-caption', 'BUNKER 118', (487, 275, 570, 292), TITLE_INK),
    ):
        hints = {'home': ('LRONHELM',), 'movement': ('ALREAGY MOVED',), 'ironholm-caption': ('LRONHELM',)}
        p.text(key, label, area, ink, alternates=hints.get(key, ()))
    if group.paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '28,18':
        raise VisionError('Original Classic does not show the reselected Explorer tile')
    p.text('tile', '(28,18)', (183, 510, 239, 529), hud.GREEN_TEXT, verify=False)
    for key, label, area in (
        ('unit-pane', 'Selected unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.add('explorer-markings', 'image', 'Reselected Rover sprite markings', (397, 182, 472, 226),
          {SPRITE_WHITE}, 'painted-unit')
    p.add('selected-card', 'selection', 'Manually selected Rover card', (143, 539, 208, 587),
          {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    p.add('icon-movement-glyphs', 'image', 'Rover card markings', (160, 573, 201, 587),
          {SPRITE_WHITE}, 'painted-glyphs', 'selected-card')
    return {**p.location(), 'tile_xy': list(TARGET)}


def explored_world(start):
    moved = deepcopy(start)
    unit = moved['units'][EXPLORER]
    if (unit['owner'], unit['prototype_name'], unit['x'], unit['y'], unit['home_slot'],
        unit['moves_spent'], unit['order']) != (5, 'Unity Rover', *ORIGIN, 2, 0, 0):
        raise ProtocolError('Original Classic Explore case requires the stock unspent Ironholm Rover')
    x, y = TARGET
    unit.update(x=x, y=y, moves_spent=6, tile_offset_bytes=native.tile_offset(x, y, 48, 48))
    return moved


def exploration_flags(driver, world):
    with closing(native.ClassicMemory(driver)) as memory:
        if memory.word(native.UNIT_COUNT) != len(world['units']):
            raise ProtocolError('Original Classic Explore actor count differs during flag read')
        flags = []
        for unit in world['units']:
            slot = unit['slot']
            raw = memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
            if struct.unpack_from('<hh', raw) != (unit['x'], unit['y']):
                raise ProtocolError('Original Classic Explore actor position differs during flag read')
            state, = struct.unpack_from('<I', raw, 4)
            flags.append({'slot': slot, 'explore_flag_0x4000': bool(state & EXPLORE_BIT)})
        return flags


def sample_dispatch(driver, folder, bounds):
    x, y = startup.stock.center(bounds)
    subprocess.run(['xdotool', 'mousemove', str(x), str(y)], env=driver.env, check=True, timeout=10)
    address = native.UNIT_TABLE + EXPLORER * native.UNIT_STRIDE

    def sample(memory):
        raw = memory.image(address, native.UNIT_STRIDE)
        return (*struct.unpack_from('<hh', raw), raw[17], raw[40])

    with closing(native.ClassicMemory(driver)) as memory:
        before = sample(memory)
        if before != (*ORIGIN, 0, 0):
            raise ProtocolError('Original Classic Explore click does not start with the unspent field Rover')
        samples = [before]
        click = subprocess.Popen(['xdotool', 'click', '1'], env=driver.env)
        deadline = time.monotonic() + 4
        try:
            while time.monotonic() < deadline:
                point = sample(memory)
                if point != samples[-1]:
                    samples.append(point)
                if point[:2] == TARGET and point[3] == 6:
                    break
                time.sleep(.0002)
        finally:
            if click.wait(timeout=10):
                raise ProtocolError('Original Classic Explore click could not be delivered')
    (folder / 'private-explore-position-samples.json').write_text(canonical(samples) + '\n')
    visited = []
    for x, y, _, spent in samples:
        if 0 <= x < 48 and 0 <= y < 48 and (x + y) % 2 == 0:
            tile = [x, y]
            if not visited or visited[-1]['tile_xy'] != tile:
                visited.append({'tile_xy': tile, 'moves_spent': spent})
    if samples[-1][:2] != TARGET or samples[-1][3] != 6:
        raise ProtocolError(f'Original Classic Explore final sample differs: {samples[-1]}')
    return visited


def route(driver, ocr, folder, initial, spec):
    original, = validate_observations(read_json(MAP), read_json(CLASSIC.original_map.CASES)).values()
    loaded = next(step for step in original['trace'] if step['id'] == 'map-loaded')
    if initial != loaded['world']:
        raise ProtocolError('Original Classic Explore starts from a different Conquer save')
    moved = explored_world(initial)
    pending = deepcopy(moved)
    pending['units'][EXPLORER]['order'] = 24
    tracked = (ORIGIN, (26, 18), TARGET)
    initial_paths, _ = travel.native_observe(driver, initial, tracked)
    target_paths = [
        {**row, 'first_waypoint': list(TARGET)} if row['slot'] == EXPLORER else row
        for row in initial_paths
    ]
    trace = []

    def observe(stage, reader, *args, expected=initial, paths=initial_paths, automated=False):
        locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
        if world != expected:
            raise ProtocolError(f'Original Classic Explore actor projection differs at {stage}')
        waypoints, tiles = travel.native_observe(driver, world, tracked)
        if waypoints != paths:
            raise ProtocolError(f'Original Classic Explore waypoint projection differs at {stage}')
        flags = exploration_flags(driver, world)
        if [row['slot'] for row in flags if row['explore_flag_0x4000']] != ([EXPLORER] if automated else []):
            raise ProtocolError(f'Original Classic exploration flag differs at {stage}')
        trace.append({'id': stage, 'locations': locations, 'world': world, 'waypoints': waypoints,
                      'tiles': tiles, 'exploration_flags': flags})
        return locations

    start = observe('loaded-map', baseline.map_view, False)
    accepted = loaded['locations']['elements']
    if start['elements'][:len(accepted)] != accepted:
        raise ProtocolError('Original Classic Explore loaded-map paint differs from Conquer')
    CLASSIC.saved.first.press(driver, ['Tab'] * 4)
    observe('unspent-field-rover', field_rover)
    menu, = (entry for entry in start['elements'] if entry['id'] == 'menu')
    startup.click(driver, menu['bounds'])
    root = observe('action-headings', lambda image, _ocr: vehicle.root_menu(image))
    heading, = (entry for entry in root['headers'] if entry['label'] == 'ACTION')
    startup.click(driver, heading['bounds'])
    command = observe('explore-command', actions)
    element, = (entry for entry in command['elements'] if entry['id'] == command['explore_command'])
    seed = spec['rng_seed_before_explore']
    receipt = travel.seed_before_turn(driver, folder, seed)
    observed_route = sample_dispatch(driver, folder, element['bounds'])
    pending_paths = [{**row, 'order': 24} if row['slot'] == EXPLORER else row for row in target_paths]
    reward = observe('recovered-supplies-notice', reward_notice, expected=pending, paths=pending_paths, automated=True)
    trace[-1]['observed_route'] = observed_route
    ok, = (entry for entry in reward['elements'] if entry['id'] == 'ok')
    startup.click(driver, ok['bounds'])
    view = observe('exploration-applied', automated_map, expected=moved, paths=target_paths, automated=True)

    target, = (entry for entry in view['elements'] if entry['id'] == 'explorer-markings')
    click_x, click_y = spec['reselect_point']
    left, top, right, bottom = target['bounds']
    if not (left <= click_x < right and top <= click_y < bottom):
        raise ProtocolError('Original Classic Explorer input misses the measured sprite markings')
    driver.click(click_x, click_y)
    observe('explorer-reselected', manually_selected, expected=moved, paths=target_paths)
    trace[-1]['input_viewport_point'] = [click_x, click_y]
    return trace, {'seed': seed, 'checkpoint': 'explore-command', 'readback': receipt}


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
            raise ProtocolError('Original Classic Explore save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        trace, rng_fixture = route(driver, ocr, target, stages[-1]['world'], spec)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic Explore changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'loaded_map_observation_sha256': sha256(MAP.read_bytes()).hexdigest(),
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
        raise ProtocolError('Expected the original compact Classic Explore case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-explore-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic Explore recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
