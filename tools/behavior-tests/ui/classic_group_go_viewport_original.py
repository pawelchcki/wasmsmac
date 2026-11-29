#!/usr/bin/env python3
"""Observe the original Classic Group Go To picker and first dispatch at 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_datalinks_viewport_original as startup
from ui import classic_go_home_viewport_original as prior
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui import classic_upgrade_eligibility_viewport_original as menus
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-group-go-viewport.json'
SOURCE = UI / 'observations/smac-gog-classic-go-home-viewport.json'
CLASSIC, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
HOME, INTERMEDIATE, DESTINATION = (23, 21), (22, 24), (22, 26)
MOVERS = (6, 7)
DESTINATIONS = (('BUNKER 118', 4), ('IRONHOLM', 0), ('SPARTA COMMAND', 3))
PREVIEW_AREA = (620, 429, 797, 550)


def fingerprint():
    digest = sha256(prior.fingerprint().encode() + startup.fingerprint().encode())
    for path in (Path(__file__), CASES, SOURCE, Path(native.__file__), Path(menus.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def commands(image, ocr):
    data = menus.action_menu(image, ocr, True)
    entry, = (item for item in data['elements'] if item['role'] == 'menuitem' and item['label'] == 'GROUP GO TO...')
    p = Paint(image, ocr)
    y = entry['bounds'][1]
    p.text('group-command-glyph', 'GROUP GO TO...', (149, y, 302, y + 14), vehicle.MENU_INK, entry['id'])
    p.text('group-command-key', 'J', (320, y, 359, y + 14), vehicle.MENU_INK, entry['id'])
    return {**data, 'elements': data['elements'] + p.elements, 'group_command': entry['id']}


def picker(image, ocr, selected):
    p = Paint(image, ocr)
    p.frame('picker', 'Select Group Destination', (147, 86, 655, 215))
    p.text('title', 'SELECT GROUP DESTINATION', (289, 93, 510, 115), parent='picker')
    p.frame('rows', 'Friendly base list', (154, 121, 641, 183), 'picker')
    rows = []
    for index, (name, distance) in enumerate(DESTINATIONS):
        y = 124 + 19 * index
        focused = image.getpixel((530, y + 7)) in editor.SELECTED
        if focused != (selected == index):
            raise VisionError(f'Original Group Go To destination {name} has unexpected focus')
        entry = p.add(f'row-{index}', 'option', name, (158, y, 639, y + 17),
                      editor.SELECTED if focused else editor.NORMAL, 'painted-selection', 'rows', selected=focused)
        p.text(f'row-{index}-label', name, (162, y + 1, 309, y + 16), editor.BLACK, entry['id'],
               alternates=('LRONHOLM',) if index == 1 else ())
        value = p.text(f'row-{index}-distance', f'DISTANCE: {distance}', (549, y + 1, 636, y + 16),
                       editor.BLACK, entry['id'], alternates=('DISTANCE: O',) if distance == 0 else ())
        rows.append({'city': name, 'distance': distance, 'bounds': entry['bounds'], 'distance_bounds': value['bounds'],
                     'selected': entry['selected']})
    for index, (key, name) in enumerate((('sort-name', 'SORT: NAME'), ('sort-size', 'SORT: SIZE'),
                                        ('sort-dist', 'SORT: DIST'), ('ok', 'OK'), ('cancel', 'CANCEL'))):
        x = 161 + 96 * index
        p.button(key, name, (x, 188, x + 94, 213), 'picker')
    p.frame('preview', 'Destination preview right border', (559, 429, 797, 552), colors={paint.FRAME})
    p.add('preview-water', 'image', 'Destination preview water', PREVIEW_AREA, {(14, 37, 75)},
          'painted-preview', 'preview')
    p.add('preview-land', 'image', 'Destination preview land', PREVIEW_AREA, {(80, 65, 51), (93, 76, 59)},
          'painted-preview', 'preview')
    if selected == 2:
        p.add('preview-marker', 'image', 'Sparta Command view preview marker', PREVIEW_AREA, {(0, 235, 0)},
              'painted-preview', 'preview')
    vehicle.campaign(p)
    return {**p.location(), **vehicle.root_menu(image), 'selected_base': rows[selected]['city'], 'destinations': rows}


def dispatched(image, ocr):
    p = Paint(image, ocr)
    vehicle.campaign(p)
    for key, label, area, color in (
        ('unit', 'FORMERS', (38, 470, 109, 484), hud.GREEN_TEXT),
        ('home', 'SPARTA COMMAND', (7, 493, 134, 505), hud.GREEN_TEXT),
        ('moves', 'MOVES: 1', (7, 505, 105, 517), hud.GREEN_TEXT),
        ('orders', 'NO ORDERS', (7, 517, 105, 529), hud.GREEN_TEXT),
        ('ironholm-caption', 'IRONHOLM', (152, 208, 225, 224), (137, 166, 166)),
    ):
        p.text(key, label, area, color, alternates=('LRONHELM',) if key == 'ironholm-caption' else ())
    if paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True) != '24,24':
        raise VisionError('Original group dispatch did not select the Formers tile')
    p.text('tile-xy', '(24,24)', (184, 509, 239, 530), hud.GREEN_TEXT, verify=False)
    for key, label, area in (
        ('unit-pane', 'Selected-unit pane', (4, 400, 138, 596)), ('tile-pane', 'Selected map tile pane', (138, 400, 243, 533)),
        ('stack', 'Tile stack', (138, 533, 546, 596)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.add('normal-minimap', 'image', 'Normal map minimap', (639, 460, 742, 522), {(14, 37, 75), (80, 65, 51)},
          'painted-map-preview')
    return {**p.location(), **vehicle.root_menu(image), 'tile_xy': [24, 24]}


def native_routes(driver, world, dispatched):
    with closing(native.ClassicMemory(driver)) as memory:
        if memory.word(native.UNIT_COUNT) != len(world['units']):
            raise ProtocolError('Original Group Go To actor count moved during waypoint read')
        rows = []
        for unit in world['units']:
            slot = unit['slot']
            raw = memory.image(native.UNIT_TABLE + slot * native.UNIT_STRIDE, native.UNIT_STRIDE)
            x, y = struct.unpack_from('<hh', raw)
            if (x, y, raw[17]) != (unit['x'], unit['y'], unit['order']):
                raise ProtocolError('Original Group Go To actor moved during waypoint read')
            target = [struct.unpack_from('<h', raw, offset)[0] for offset in (20, 28)]
            if dispatched and slot in MOVERS and target != list(DESTINATION):
                raise ProtocolError(f'Original Group Go To actor {slot} has unexpected first waypoint {target}')
            rows.append({'slot': slot, 'order': raw[17], 'first_waypoint': target})
        width, height, pointer = (memory.word(address) for address in
                                  (native.MAP_WIDTH, native.MAP_HEIGHT, native.MAP_POINTER))
        if (width, height) != (48, 48) or not pointer:
            raise ProtocolError('Original Group Go To native map does not match Conquer')
        tiles = []
        for tile, present in ((HOME, True), (INTERMEDIATE, dispatched), (DESTINATION, True)):
            offset = native.tile_offset(*tile, width, height)
            items, = struct.unpack('<I', memory.read(pointer + offset + 8, 4))
            flags = (bool(items & native.BASE_PRESENT), bool(items & native.UNIT_PRESENT))
            if flags != (tile != INTERMEDIATE, present):
                raise ProtocolError(f'Original Group Go To tile presence differs at {tile}')
            tiles.append({'x': tile[0], 'y': tile[1], 'address_offset_bytes': offset,
                          'base_present': flags[0], 'unit_present': flags[1]})
    return rows, tiles


def projection(start):
    arrived = deepcopy(start)
    first, second = (arrived['units'][slot] for slot in MOVERS)
    if [(u['x'], u['y'], u['home_slot'], u['moves_spent'], u['order']) for u in (first, second)] != [
        (*HOME, 2, 4, 0), (*HOME, 2, 0, 0)
    ]:
        raise ProtocolError('Original Classic Ironholm two-Rover source differs from its verified fixture')
    first.update(x=INTERMEDIATE[0], y=INTERMEDIATE[1], moves_spent=6, order=24,
                 tile_offset_bytes=native.tile_offset(*INTERMEDIATE, 48, 48))
    second['order'] = 24
    return arrived


def route(driver, ocr, folder, prefix):
    start = prefix[-1]['world']
    final = projection(start)
    initial_paths, _ = native_routes(driver, start, False)
    trace = []

    def observe(stage, reader, *args, moved=False):
        geometry = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        if world != (final if moved else start):
            raise ProtocolError(f'Original Group Go To actor projection differs at {stage}')
        paths, tiles = native_routes(driver, world, moved)
        expected = [
            {**row, 'order': 24, 'first_waypoint': list(DESTINATION)}
            if moved and row['slot'] in MOVERS else row for row in initial_paths
        ]
        if paths != expected:
            raise ProtocolError(f'Original Group Go To waypoint projection differs at {stage}')
        trace.append({'id': stage, 'locations': geometry, 'world': world, 'waypoints': paths, 'tiles': tiles})
        return geometry

    def click(layout, key):
        entry, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, entry['bounds'])

    def open_picker(layout, command_stage, picker_stage):
        action, = (row for row in layout['headers'] if row['label'] == 'ACTION')
        startup.click(driver, action['bounds'])
        options = observe(command_stage, commands)
        click(options, options['group_command'])
        return observe(picker_stage, picker, 1)

    stack = observe('source-ironholm-stack', prior.arrived_map, False)
    if stack != prefix[-1]['locations']:
        raise ProtocolError('Original Group Go To Ironholm map differs from frozen home prefix')
    click(prefix[0]['locations'], 'menu')
    root = observe('stack-action-headings', lambda image, _ocr: vehicle.root_menu(image))
    initial = open_picker(root, 'group-command', 'group-picker-open')
    click(initial, 'row-2')
    focused = observe('sparta-focused-for-cancel', picker, 2)
    click(focused, 'cancel')
    canceled = observe('group-canceled', prior.arrived_map, True)
    reopen = open_picker(canceled, 'group-command-reopened', 'group-picker-reopened')
    click(reopen, 'row-2')
    refocused = observe('sparta-focused-for-dispatch', picker, 2)
    if reopen != initial or refocused != focused:
        raise ProtocolError('Original Group Go To chooser did not repeat its default and focused locations')
    click(refocused, 'ok')
    observe('group-dispatched', dispatched, moved=True)
    return trace


def capture(args, folder, spec):
    origin, target = folder / 'source', folder / 'compact'
    origin.mkdir()
    target.mkdir()
    expected = validate_observations(read_json(SOURCE), read_json(prior.CASES))[spec['home_prefix_case']]
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, count, source = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original compact Group Go To private save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        home = folder / 'home-prefix'
        home.mkdir()
        prefix = prior.route(driver, ocr, home, stages[-1]['world'])
        if prefix != expected['trace']:
            raise ProtocolError('Original compact Group Go To home prefix differs from its frozen capture')
        trace = route(driver, ocr, target, prefix)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original compact Group Go To changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'home_prefix_case': spec['home_prefix_case'], 'home_prefix_checkpoints': len(prefix),
            'home_prefix_observation_sha256': sha256(SOURCE.read_bytes()).hexdigest(),
            'executable_sha256': source['executable_sha256'], 'bytes_preserved': True,
        },
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the compact original Classic Group Go To case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-group-go-800-', dir=args.artifacts))
    metadata, record = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic Group Go To recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(record) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': record}])


if __name__ == '__main__':
    main()
