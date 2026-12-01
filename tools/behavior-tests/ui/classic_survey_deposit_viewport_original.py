#!/usr/bin/env python3
"""Measure a real original Classic Survey Pod deposit at 800×600."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_explore_viewport_original as explore
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-survey-deposit-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
CLASSIC, startup, native, travel = explore.CLASSIC, explore.startup, explore.native, explore.travel
Paint, paint, hud = explore.Paint, explore.group.paint, explore.hud
TARGET = explore.TARGET
TRACKED = (explore.ORIGIN, (26, 18), TARGET, (29, 17), (29, 19))
ROUTE = [dict(tile_xy=list(tile), moves_spent=spent) for tile, spent in zip(TRACKED[:3], (0, 3, 6))]
NOTICE_INK = (232, 212, 140)
MINERAL_ICON_INK = {(144, 184, 228), (120, 164, 212), (136, 144, 216)}


def fingerprint():
    digest = sha256(explore.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def discovery(image, ocr):
    p = Paint(image, ocr)
    line = (134, 344, 672, 361)
    seen = paint.text(image, line, NOTICE_INK, ocr)
    if not all(fragment in seen for fragment in ('SURVEY POD FROM THE UNITY', 'ABUNDANT MINERALS')):
        raise VisionError(f'Original Classic survey notice differs: {seen!r}')
    p.add('survey-notice', 'text', 'Unity survey pod locates abundant minerals', line, {NOTICE_INK}, 'glyph-pixels')
    p.add('explorer-markings', 'image', 'Explorer map markings', (400, 100, 461, 123),
          {explore.SPRITE_WHITE}, 'painted-unit')
    p.add('explorer-bar', 'indicator', 'Explorer map status bar', (401, 76, 412, 102),
          {(0, 255, 0)}, 'painted-status')
    view = CLASSIC.original_map.read_hud(image, ocr, False, False)
    return {**view, 'elements': view['elements'] + p.elements, 'survey_reward': 'mineral deposit'}


def target_map(image, ocr):
    p = Paint(image, ocr)
    explore.campaign(p, 91)
    for identity, label, box in (
        ('unit-pane', 'Selected unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('stack', 'Tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(identity, label, box, colors={hud.GREEN_OUTLINE})
    for key, label, box, color, parent, alternates in (
        ('rover', 'UNITY ROVER', (34, 469, 109, 486), hud.GREEN_TEXT, 'unit-pane', ()),
        ('home', 'IRONHOLM', (11, 505, 84, 516), hud.GREEN_TEXT, 'unit-pane', ('LRONHOLM', 'LRONHELM')),
        ('movement', 'ALREADY MOVED', (11, 515, 126, 532), explore.vehicle.RED, 'unit-pane', ('ALREAGY MOVED',)),
        ('orders', 'NO ORDERS', (10, 527, 128, 542), hud.GREEN_TEXT, 'unit-pane', ()),
        ('elevation', 'ELEV: 170M', (140, 451, 235, 466), hud.GREEN_TEXT, 'tile-pane', ()),
        ('terrain', 'FLAT & MOIST', (140, 465, 236, 479), hud.GREEN_TEXT, 'tile-pane', ()),
        ('bonus', 'MINERALS BONUS', (141, 479, 236, 495), hud.GREEN_TEXT, 'tile-pane', ()),
        ('ironholm-caption', 'IRONHOLM', (151, 303, 224, 321), explore.TITLE_INK, None, ('LRONHELM',)),
        ('bunker-caption', 'BUNKER 118', (487, 275, 570, 292), explore.TITLE_INK, None, ()),
    ):
        p.text(key, label, box, color, parent, alternates)
    if paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '28,18':
        raise VisionError('Original Classic survey bonus is read on a different selected tile')
    p.text('tile', '(28,18)', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    p.add('minerals-icon', 'image', 'Mineral bonus tile-preview icon', (164, 410, 214, 442),
          MINERAL_ICON_INK, 'painted-icon', 'tile-pane')
    p.add('explorer-markings', 'image', 'Reselected Rover sprite markings', (397, 182, 472, 226),
          {explore.SPRITE_WHITE}, 'painted-unit')
    p.add('selected-card', 'selection', 'Explorer tile card', (143, 539, 208, 587),
          {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    return {**p.location(), 'tile_xy': list(TARGET), 'observed_resource': 'minerals bonus'}


def terrain_items(driver, tiles, folder, stage):
    with closing(native.ClassicMemory(driver)) as memory:
        pointer = memory.word(native.MAP_POINTER)
        dimensions = tuple(memory.word(a) for a in (native.MAP_WIDTH, native.MAP_HEIGHT))
        if dimensions != (48, 48) or not pointer:
            raise ProtocolError('Original Classic survey map header differs')
        rows = [memory.read(pointer + tile['address_offset_bytes'], native.TILE_BYTES) for tile in tiles]
        if memory.word(native.MAP_POINTER) != pointer:
            raise ProtocolError('Original Classic survey tile pointer changed during readback')
    (folder / f'{stage}-private-tiles.bin').write_bytes(b''.join(rows))
    return [{**tile, 'items_word': struct.unpack_from('<I', row, 8)[0]}
            for tile, row in zip(tiles, rows, strict=True)]


def route(driver, ocr, folder, initial, spec, prefix):
    if initial != prefix[0]['world']:
        raise ProtocolError('Original survey case starts from a different Conquer save')
    moved = explore.explored_world(initial)
    trace = []
    matched = []

    def observe(stage, reader, *args, expected=initial, active_explore=False, prefix_step=False):
        view = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        (folder / f'{stage}-private-world.json').write_text(canonical(world) + '\n')
        if world != expected:
            raise ProtocolError(f'Original survey actor and city projection differs at {stage}')
        waypoints, tiles = travel.native_observe(driver, world, TRACKED)
        flags = explore.exploration_flags(driver, world)
        active = [row['slot'] for row in flags if row['explore_flag_0x4000']]
        if active != ([explore.EXPLORER] if active_explore else []):
            raise ProtocolError(f'Original Classic survey Explore state differs at {stage}')
        point = {'id': stage, 'locations': view, 'world': world, 'waypoints': waypoints,
                 'tiles': tiles[:3], 'exploration_flags': flags}
        if prefix_step:
            if point != prefix[len(matched)]:
                raise ProtocolError(f'Original Classic survey prefix differs at {stage}')
            matched.append(stage)
        if not prefix_step or stage == 'explore-command':
            if trace:
                baseline = trace[0]['waypoints']
                wanted = [{**row, 'first_waypoint': list(TARGET)} if row['slot'] == explore.EXPLORER else row
                          for row in baseline]
                if waypoints != wanted:
                    raise ProtocolError(f'Original Classic survey waypoints differ at {stage}')
            items = terrain_items(driver, tiles, folder, stage)
            if items[2]['items_word'] != (0x10001000 if prefix_step else 0x10101402):
                raise ProtocolError(f'Original Classic survey target item word differs at {stage}')
            if prefix_step:
                key = view['explore_command']
                point['locations'] = {'elements': [row for row in view['elements']
                                                   if row['id'] == key or row.get('parent') == key]}
            trace.append({**point, 'tiles': items})
        return view

    def choose(layout, key):
        element, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, element['bounds'])

    start = observe('loaded-map', explore.baseline.map_view, False, prefix_step=True)
    CLASSIC.saved.first.press(driver, ['Tab'] * 4)
    observe('unspent-field-rover', explore.field_rover, prefix_step=True)
    choose(start, 'menu')
    root = observe('action-headings', lambda image, _ocr: explore.vehicle.root_menu(image), prefix_step=True)
    heading, = (row for row in root['headers'] if row['label'] == 'ACTION')
    startup.click(driver, heading['bounds'])
    action = observe('explore-command', explore.actions, prefix_step=True)
    target, = (row for row in action['elements'] if row['id'] == action['explore_command'])
    seed = spec['rng_seed_before_explore']
    receipt = travel.seed_before_turn(driver, folder, seed)
    path = explore.sample_dispatch(driver, folder, target['bounds'])
    if path != ROUTE:
        raise ProtocolError('Original survey Explorer visits a different route')
    reported = observe('survey-deposit-reported', discovery, expected=moved, active_explore=True)
    trace[-1]['observed_route'] = path
    marker, = (row for row in reported['elements'] if row['id'] == 'explorer-markings')
    x, y = spec['reselect_point']
    left, top, right, bottom = marker['bounds']
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError('Original survey selection misses the measured Explorer map marking')
    driver.click(x, y)
    observe('deposit-tile-reselected', target_map, expected=moved)
    trace[-1]['input_viewport_point'] = [x, y]
    return trace, len(matched), {'seed': seed, 'checkpoint': 'explore-command', 'readback': receipt}


def capture(args, folder, spec):
    source, compact = folder / 'source', folder / 'compact'
    source.mkdir()
    compact.mkdir()
    original, = validate_observations(read_json(PREFIX), read_json(explore.CASES)).values()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, saved, count, source_meta = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original survey load copy already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        trace, checks, seed = route(driver, ocr, compact, saved[-1]['world'], spec, original['trace'][:4])
        if save.read_bytes() != copy.read_bytes():
            raise ProtocolError('Original survey changed its private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(saved),
                   'executable_sha256': source_meta['executable_sha256'], 'bytes_preserved': True,
                   'same_explore_checkpoints': checks, 'explore_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest()},
        'rng_fixture': seed, 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Classic survey-pod case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-survey-deposit-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original survey recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
