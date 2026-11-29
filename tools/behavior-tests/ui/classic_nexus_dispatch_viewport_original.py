#!/usr/bin/env python3
"""Observe what the original Classic Nexus automation does after Close at 800×600."""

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
from ui import classic_explore_viewport_original as explore
from ui import classic_group_go_turn_viewport_original as travel
from ui import classic_nexus_automate_viewport_original as automate
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-nexus-dispatch-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-nexus-automate-viewport.json'
CLASSIC, startup, native = automate.CLASSIC, automate.startup, automate.native
nexus = automate.nexus
Paint, hud, vehicle, editor = explore.Paint, explore.hud, explore.vehicle, explore.group.editor
FIRST_ROVER, EXPLORER, RESIDENT = automate.ROVERS
FIRST_STOP, TARGET, HOME = (28, 20), (28, 18), (23, 21)
TRACKED_TILES = (*automate.TILES, FIRST_STOP, (26, 18), TARGET)


def fingerprint():
    digest = sha256(automate.fingerprint().encode() + explore.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX, travel.SEED_HELPER):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def rover_marks(p):
    p.add('first-rover-status', 'indicator', 'Rover at (28,20) status bar', (401, 119, 412, 148),
          {(0, 255, 0)}, 'painted-status')
    p.add('explorer-status', 'indicator', 'Rover at (28,18) status bar', (401, 76, 412, 102),
          {(0, 255, 0)}, 'painted-status')
    p.add('explorer-sprite', 'image', 'Rover at (28,18) sprite markings', (400, 100, 461, 123),
          {explore.SPRITE_WHITE}, 'painted-unit')
    p.text('ironholm-caption', 'IRONHOLM', (148, 204, 229, 225), explore.TITLE_INK, alternates=('LRONHELM',))
    p.text('bunker-caption', 'BUNKER 118', (488, 180, 570, 195), explore.TITLE_INK)


def scout_map(image, ocr):
    p = Paint(image, ocr)
    explore.campaign(p, 241)
    travel.end_button(p)
    rover_marks(p)
    for key, label, box in (
        ('unit', 'SCOUT PATROL', (34, 469, 108, 486)), ('home', 'IRONHOLM', (11, 505, 84, 516)),
        ('moves', 'MOVES: 1', (11, 517, 91, 528)), ('orders', 'NO ORDERS', (10, 527, 95, 540)),
    ):
        p.text(key, label, box, hud.GREEN_TEXT, alternates=('LRONHELM',) if key == 'home' else ())
    if explore.group.paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '25,23':
        raise VisionError('Original Classic Nexus dispatch did not return to the expected Scout tile')
    p.text('tile', '(25,23)', (183, 510, 239, 529), hud.GREEN_TEXT, verify=False)
    for key, label, area in (
        ('unit-pane', 'Selected unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.add('selected-card', 'selection', 'Selected Scout card', (143, 539, 208, 587),
          {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    return {**p.location(), 'tile_xy': [25, 23]}


def formers_guide(image, ocr):
    p = Paint(image, ocr)
    p.frame('guide', 'Formers solar collector guide', (8, 466, 532, 592), colors={editor.OUTLINE})
    p.frame('guide-text', 'Guide text pane', (16, 466, 526, 554), 'guide', {editor.OUTLINE})
    p.lines('Formers solar collector guide', (19, 469, 522, 552), 3, 'guide-text',
            {0: 'SOLAR COLLECTORS', 2: 'SOLAR COLLECTOR HERE'})
    p.button('hide-guide', 'DON’T SHOW AGAIN', (22, 555, 271, 579), 'guide', alternates=("DON'T SHOW AGAIN",))
    p.button('close-guide', 'CLOSE', (273, 555, 520, 579), 'guide')
    explore.campaign(p, 241)
    travel.end_button(p)
    rover_marks(p)
    return p.location()


def snapshot(driver, ocr, folder, stage, reader, *args, tiles):
    locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
    world = CLASSIC.saved.scenario.state(driver)
    records = automate.actor_records(driver, world)
    (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
    (folder / f'{stage}-private-actors.bin').write_bytes(b''.join(records))
    states = [
        {'slot': slot, 'state_word': word, 'alert_bit_0x200': bool(word & automate.ALERT_BIT)}
        for slot, word in enumerate(map(automate.state_word, records))
    ]
    waypoints, native_tiles = travel.native_observe(driver, world, tiles)
    return {'id': stage, 'locations': locations, 'world': world, 'waypoints': waypoints, 'tiles': native_tiles,
            'actor_states': states}, records


def choose(driver, layout, key):
    entry, = (element for element in layout['elements'] if element['id'] == key)
    startup.click(driver, entry['bounds'])


def automation_prefix(driver, ocr, folder, expected, initial, spec):
    stock = None
    trace = []

    def observe(stage, reader, *args, automated=False):
        nonlocal stock
        point, records = snapshot(driver, ocr, folder, stage, reader, *args, tiles=automate.TILES)
        if point != expected[len(trace)] or point['world'] != initial:
            raise ProtocolError(f'Original Classic Nexus dispatch prefix differs at {stage}')
        if stock is None:
            stock = records
        wanted = [automate.set_alert(row) if automated and slot in automate.ROVERS else row
                  for slot, row in enumerate(stock)]
        if records != wanted:
            raise ProtocolError(f'Original Classic Nexus prefix actor bytes differ at {stage}')
        trace.append(point)
        return point['locations']

    initial_map = observe('stock-map', automate.baseline.map_view, False)
    choose(driver, initial_map, 'menu')
    root = observe('menu-headings', lambda image, _ocr: nexus.nexus.classic.read_menu(image, False))
    heading, = (entry for entry in root['headers'] if entry['label'] == 'HQ')
    startup.click(driver, heading['bounds'])
    hq_index = spec['hq_index']
    hq = observe('headquarters', nexus.nexus.read_hq, hq_index)
    startup.click(driver, hq['child']['rows'][hq_index]['bounds'])
    view = observe('nexus-open', nexus.report, 'all', None)
    rover, = (entry for entry in view['rows'] if entry['design'] == 'UNITY ROVER')
    startup.click(driver, rover['bounds'])
    view = observe('unity-rover-selected', nexus.report, 'all', 'UNITY ROVER')
    choose(driver, view, 'automate-units')
    view = observe('automate-unity-rovers', nexus.report, 'all', 'UNITY ROVER', automated=True)
    choose(driver, view, 'automate-units')
    observe('automate-repeated', nexus.report, 'all', 'UNITY ROVER', automated=True)
    return trace[-1]


def sample_close(driver, folder, bounds):
    x, y = startup.stock.center(bounds)
    subprocess.run(['xdotool', 'mousemove', str(x), str(y)], env=driver.env, check=True, timeout=10)

    def row(memory, slot):
        raw = memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
        return (*struct.unpack_from('<hh', raw), raw[40], raw[17])

    with closing(native.ClassicMemory(driver)) as memory:
        latest = {slot: row(memory, slot) for slot in automate.ROVERS}
        if latest != {
            FIRST_ROVER: (28, 22, 3, 0), EXPLORER: (26, 20, 0, 0), RESIDENT: (*HOME, 0, 0),
        }:
            raise ProtocolError('Original Classic Nexus Close source actors differ')
        raw_samples = [(slot, point) for slot, point in latest.items()]
        click = subprocess.Popen(['xdotool', 'click', '1'], env=driver.env)
        deadline = time.monotonic() + 5
        try:
            while time.monotonic() < deadline:
                for slot in latest:
                    point = row(memory, slot)
                    if point != latest[slot]:
                        raw_samples.append((slot, point))
                        latest[slot] = point
                if latest[FIRST_ROVER][:3] == (*FIRST_STOP, 6) and latest[EXPLORER][:3] == (*TARGET, 6):
                    break
                time.sleep(.0002)
        finally:
            if click.wait(timeout=10):
                raise ProtocolError('Original Classic Nexus Close click failed')
    (folder / 'private-close-movement-samples.json').write_text(canonical(raw_samples) + '\n')
    if latest[FIRST_ROVER][:3] != (*FIRST_STOP, 6) or latest[EXPLORER][:3] != (*TARGET, 6):
        raise ProtocolError('Original Classic Nexus Close sampled different movement destinations')
    points, positions = [], {}
    for slot, (x, y, spent, _) in raw_samples:
        if 0 <= x < 48 and 0 <= y < 48 and (x + y) % 2 == 0 and positions.get(slot) != (x, y):
            points.append({'slot': slot, 'tile_xy': [x, y], 'moves_spent': spent})
            positions[slot] = (x, y)
    return points


def dispatch_states(start):
    notice = deepcopy(start)
    for slot, (x, y) in ((FIRST_ROVER, FIRST_STOP), (EXPLORER, TARGET)):
        notice['units'][slot].update(x=x, y=y, order=24, moves_spent=6,
                                     tile_offset_bytes=native.tile_offset(x, y, 48, 48))
    visible = deepcopy(notice)
    visible['units'][EXPLORER]['order'] = 0
    processed = deepcopy(visible)
    processed['units'][RESIDENT].update(order=2, moves_spent=6)
    return notice, visible, processed


def route(driver, ocr, folder, source, seed):
    start = source['world']
    first, _ = snapshot(driver, ocr, folder, 'automated-nexus-before-close', nexus.report, 'all', 'UNITY ROVER',
                        tiles=TRACKED_TILES)
    projection = {**first, 'id': source['id'], 'tiles': first['tiles'][:len(automate.TILES)]}
    if projection != source:
        raise ProtocolError('Original Classic automated row changed before Close')
    trace = [first]
    notice, visible, processed = dispatch_states(start)
    paths_on_notice = [
        {**row, 'first_waypoint': list(TARGET), 'order': 24}
        if row['slot'] in (FIRST_ROVER, EXPLORER) else row for row in source['waypoints']
    ]
    visible_paths = [{**row, 'order': 0} if row['slot'] == EXPLORER else row for row in paths_on_notice]
    processed_paths = [{**row, 'order': 2} if row['slot'] == RESIDENT else row for row in visible_paths]

    def observe(stage, reader, world, paths):
        point, _ = snapshot(driver, ocr, folder, stage, reader, tiles=TRACKED_TILES)
        if point['world'] != world or point['waypoints'] != paths:
            raise ProtocolError(f'Original Classic Nexus dispatch projection differs at {stage}')
        if tuple(row['slot'] for row in point['actor_states'] if row['alert_bit_0x200']) != automate.ROVERS:
            raise ProtocolError(f'Original Classic Nexus automated selection differs after Close at {stage}')
        trace.append(point)
        return point['locations']

    close, = (entry for entry in first['locations']['elements'] if entry['id'] == 'close')
    receipt = travel.seed_before_turn(driver, folder, seed)
    motion = sample_close(driver, folder, close['bounds'])
    response = observe('close-recovered-supplies', explore.reward_notice, notice, paths_on_notice)
    trace[-1]['observed_motion'] = motion
    choose(driver, response, 'ok')
    observe('recovered-supplies-acknowledged', scout_map, visible, visible_paths)
    vehicle.key(driver, 'Tab')
    observe('formers-guide', formers_guide, visible, visible_paths)
    vehicle.key(driver, 'Tab')
    observe('ironholm-rover-processed', scout_map, processed, processed_paths)
    return trace, {'seed': seed, 'checkpoint': 'automated-nexus-before-close', 'readback': receipt}


def capture(args, folder, spec):
    origin, target, prefix_folder = (folder / key for key in ('source', 'compact', 'nexus-prefix'))
    for path in (origin, target, prefix_folder):
        path.mkdir()
    reference = validate_observations(read_json(PREFIX), read_json(automate.CASES))[spec['nexus_source_case']]
    expected = reference['trace'][:spec['nexus_source_checkpoints']]
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, count, source = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic Nexus dispatch save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        dispatch = automation_prefix(driver, ocr, prefix_folder, expected, stages[-1]['world'], spec)
        trace, rng = route(driver, ocr, target, dispatch, spec['rng_seed_before_close'])
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic Nexus dispatch changed its private save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'nexus_case': spec['nexus_source_case'], 'nexus_checkpoints': len(expected),
            'nexus_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
            'executable_sha256': source['executable_sha256'], 'bytes_preserved': True,
        },
        'rng_fixture': rng, 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the original Classic Nexus dispatch case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-nexus-dispatch-800-', dir=args.artifacts))
    metadata, record = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic Nexus dispatch recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(record) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': record}])


if __name__ == '__main__':
    main()
