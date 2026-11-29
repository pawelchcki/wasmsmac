#!/usr/bin/env python3
"""Record the original Classic city Support From Here command at 800×600."""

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
from ui import classic_city_viewport_original as city
from ui import classic_datalinks_viewport_original as startup
from ui import classic_disband_viewport_original as stock
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_live_load_viewport_original as baseline
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-support-transfer-viewport.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
CLASSIC, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
TITLE_COLOR, CITY_INK = (137, 166, 166), (53, 61, 115)
HOME, ORIGIN, FIELD, DESTINATION = (23, 21), (26, 20), (28, 20), (30, 20)
MOVER, OLD_HOME, NEW_HOME = 6, 2, 3
BUNKER, IRONHOLM = 'BUNKER 118', 'IRONHOLM'
LOCAL_MENU = ('ACTIVATE UNIT', None, 'SLEEP / BOARD TRANSPORT', 'HOLD', 'DISBAND')
FOREIGN_MENU = LOCAL_MENU + (None, 'SUPPORT FROM HERE', 'ZOOM TO HOME BASE')
STATIONED = (246, 541, 536, 587)
SUPPORT_ART = (580, 482, 776, 533)
# Each roster is centered by the original, with different cell locations for
# one, two and three units. The boxes exclude the surrounding panel frame.
ROSTER_CELLS = {
    1: ((642, 705),),
    2: ((614, 676), (678, 740)),
    3: ((584, 643), (645, 701), (703, 774)),
}


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + stock.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, Path(city.__file__), Path(native.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def map_view(image, ocr, camera, tile, home, moves):
    p = Paint(image, ocr)
    vehicle.campaign(p)
    p.text('rover', 'UNITY ROVER', (34, 469, 109, 485), hud.GREEN_TEXT)
    p.text('home', home, (11, 505, 84, 516), hud.GREEN_TEXT, alternates=('LRONHELM',) if home == IRONHOLM else ())
    p.text('moves', f'MOVES: {moves}', (11, 517, 90, 527), hud.GREEN_TEXT)
    p.text('orders', 'NO ORDERS', (11, 528, 95, 540), hud.GREEN_TEXT)
    x, y = tile
    seen = paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True)
    if seen != f'{x},{y}' and (y != 20 or seen != f'{x},2C'):
        raise VisionError(f'Original support-transfer map tile reads {seen!r}')
    p.text('tile', f'({x},{y})', (183, 510, 239, 529), hud.GREEN_TEXT, verify=False)
    bunker, ironholm = ((388, 226, 477, 244), (56, 247, 137, 271)) if camera == 'bunker' else (
        (617, 139, 731, 168), (265, 176, 379, 196)
    )
    p.text('bunker-caption', BUNKER, bunker, TITLE_COLOR)
    p.text('ironholm-caption', IRONHOLM, ironholm, TITLE_COLOR, alternates=('LRONHELM',))
    for key, label, area in (
        ('unit-pane', 'Selected-unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Selected map tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (138, 533, 546, 597)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    return {**p.location(), 'tile_xy': list(tile), 'camera_view': camera}


def city_layout(image, ocr, name, tab):
    reader = city.controls.Painter(image, ocr)
    p = Paint(image, ocr)
    p.text('city-name', name, (307, 416, 495, 453), TITLE_COLOR, 'city-title', alternates=('LRONHELM',))
    for key, label, area in (
        ('city-title', 'City title panel', (255, 400, 543, 454)),
        ('facilities', 'Facilities pane', (598, 29, 737, 258)),
        ('resources', 'Resource flows', (203, 257, 737, 328)),
        ('production', 'Production pane', (3, 398, 138, 594)),
        ('queue', 'Production queue', (138, 401, 242, 591)),
        ('inhabitants', 'Inhabitants pane', (255, 452, 539, 516)),
        ('support', 'Forces Supported pane', (551, 396, 799, 596)),
        ('city-units', 'Units present pane', (243, 530, 542, 594)),
        ('central-view', 'City central view', (198, 29, 600, 258)),
    ):
        reader.panel(key, label, area)
    for label, x in zip(city.TAB_LABELS, (204, 334, 464), strict=True):
        selected = image.getpixel((x + 6, 244)) in city.original_city.city.SELECTED_TAB
        if selected != (label == tab):
            raise VisionError(f'Original {name} has unexpected {label} focus')
        city.control(reader, f'{label.lower()}-tab', label, (x, 232, x + 130, 256),
                     (x + 17, 235, x + 113, 252), selected)
    for key, label, plate, glyph in (
        ('rename', 'RENAME', (225, 352, 408, 375), (270, 355, 363, 374)),
        ('close-city', 'OK', (408, 352, 590, 375), (482, 355, 519, 375)),
        ('change-production', 'CHANGE', (136, 545, 239, 567), (153, 548, 221, 564)),
    ):
        city.control(reader, key, label, plate, glyph)
    return {'elements': p.elements + reader.elements, 'selected_tab': tab}


def roster(image, ocr, name, tab, count, stationed, flow, turns):
    layout = city_layout(image, ocr, name, tab)
    p = Paint(image, ocr)
    p.text('support-title', 'FORCES SUPPORTED', (588, 407, 768, 427), CITY_INK, 'support')
    p.text('project-name', 'SCOUT PATROL', (15, 467, 129, 491), CITY_INK, 'production')
    mineral_intake, mineral_use = flow
    p.text('mineral-flow', f'{mineral_intake:03d}-{mineral_use:03d}', (341, 285, 398, 303),
           (144, 184, 228), 'resources')
    surplus = mineral_intake - mineral_use
    p.text('mineral-surplus', f'+{surplus:03d}', (613, 285, 648, 303), (176, 212, 235), 'resources')
    p.text('production-turns', f'TURNS: {turns}', (41, 559, 110, 579), (68, 100, 160), 'production')

    def actor(pixel):
        return pixel not in stock.ACTOR_ART

    l, t, r, b = SUPPORT_ART
    cells = ROSTER_CELLS[count]
    for index, (left, right) in enumerate(cells):
        icon = vehicle.stock.spatial.measure_bounds(image, (left, t, right, b), actor)
        p.put(f'supported-{index}', 'image', f'Supported unit icon {index + 1}', icon, 'painted-support-icon', 'support')
    left = l
    for start, end in (*cells, (r, r)):
        if any(map(actor, image.crop((left, t, start, b)).getdata())):
            raise VisionError(f'Unexpected extra support art in original {name}')
        left = end
    present = any(map(actor, image.crop(STATIONED).getdata()))
    if present != stationed:
        raise VisionError(f'Unexpected original {name} stationed-unit art')
    if present:
        icon = vehicle.stock.spatial.measure_bounds(image, STATIONED, actor)
        if icon[2] > 302:
            raise VisionError(f'Unexpected extra stationed units in original {name}')
        p.put('stationed-unit', 'image', 'Stationed Unity Rover', icon, 'painted-unit', 'city-units')
    queue_rows = [paint.bounds(image, (145, y, 236, y + 10), {(36, 91, 110)}) for y in range(436, 521, 12)]
    return {**layout, 'elements': layout['elements'] + p.elements, 'city': name, 'queue_rows': queue_rows,
            'support_icon_count': count, 'stationed_icon_count': int(stationed),
            'mineral_flow': {'intake': mineral_intake, 'consumption': mineral_use, 'surplus': surplus},
            'production_turns': turns}


def city_menu(image, ocr, already_local):
    layout = city_layout(image, ocr, BUNKER, 'SUPPORT')
    p = Paint(image, ocr)
    if already_local:
        p.text('project-name', 'SCOUT PATROL', (15, 467, 129, 491), CITY_INK, 'production')
    else:
        p.text('rover', 'UNITY ROVER', (15, 473, 132, 491), CITY_INK, 'production')
        p.text('home', 'IRONHOLM', (14, 512, 100, 526), hud.GREEN_TEXT, 'production', alternates=('LRONHELM',))
        p.text('movement', 'ALREADY MOVED', (9, 521, 132, 533), vehicle.RED, 'production',
               alternates=('ALREAGY MOVED',))
        p.text('order', 'NO ORDERS', (14, 533, 126, 545), hud.GREEN_TEXT, 'production')
    rows = LOCAL_MENU if already_local else FOREIGN_MENU
    start = 557 - 14 * len(rows)
    p.frame('unit-context', 'Stationed-unit city context menu', (266, start, 419, 559), colors=editor.NORMAL)
    for index, label in enumerate(rows):
        y = start + 14 * index
        box = (269, y, 418, y + 14)
        key = f'context-{index}'
        p.add(key, 'separator' if label is None else 'menuitem', label, box, editor.NORMAL, 'painted-menu-row',
              'unit-context')
        if label is not None:
            p.text(key + '-label', label, (270, y, 417, y + 14), vehicle.MENU_INK, key,
                   alternates=('HOLD ;',) if label == 'HOLD' else ())
    return {**layout, 'elements': layout['elements'] + p.elements, 'home_menu_open': True,
            'can_transfer_support': not already_local}


def expected_states(initial):
    at_field, arrived, rehomed = (deepcopy(initial) for _ in range(3))
    attributes = ('owner', 'x', 'y', 'home_slot', 'moves_spent', 'order', 'prototype_name')
    if tuple(initial['units'][MOVER][key] for key in attributes) != (5, *ORIGIN, OLD_HOME, 0, 0, 'Unity Rover'):
        raise ProtocolError('Original Classic support transfer requires the unspent Ironholm Rover')
    for state, point, spent in ((at_field, FIELD, 3), (arrived, DESTINATION, 6), (rehomed, DESTINATION, 6)):
        state['units'][MOVER].update(x=point[0], y=point[1], moves_spent=spent,
                                     tile_offset_bytes=native.tile_offset(*point, 48, 48))
    before_old, before_new = ([1, 6, 7], [2])
    if (initial['bases'][OLD_HOME]['supported_unit_slots'], initial['bases'][NEW_HOME]['supported_unit_slots']) != (
        before_old, before_new
    ):
        raise ProtocolError('Original Classic support transfer source rosters differ')
    rehomed['units'][MOVER]['home_slot'] = NEW_HOME
    rehomed['bases'][OLD_HOME]['supported_unit_slots'] = [1, 7]
    rehomed['bases'][NEW_HOME]['supported_unit_slots'] = [2, 6]
    return at_field, arrived, rehomed


def tile_flags(driver, world):
    with closing(native.ClassicMemory(driver)) as memory:
        width, height, pointer = (memory.word(a) for a in (native.MAP_WIDTH, native.MAP_HEIGHT, native.MAP_POINTER))
        if (width, height) != (48, 48) or not pointer:
            raise ProtocolError('Original Classic support transfer map dimensions differ')
        occupied = {(unit['x'], unit['y']) for unit in world['units']}
        tiles = []
        for point in (HOME, ORIGIN, FIELD, DESTINATION):
            offset = native.tile_offset(*point, width, height)
            items, = struct.unpack('<I', memory.read(pointer + offset + 8, 4))
            base = bool(items & native.BASE_PRESENT)
            unit = bool(items & native.UNIT_PRESENT)
            if (base, unit) != (point in (HOME, DESTINATION), point in occupied):
                raise ProtocolError(f'Original support transfer map flags differ at {point}')
            tiles.append({'x': point[0], 'y': point[1], 'address_offset_bytes': offset, 'base_present': base,
                          'unit_present': unit})
    return tiles


def route(driver, ocr, folder, initial, spec):
    map_record, = validate_observations(read_json(MAP), read_json(CLASSIC.original_map.CASES)).values()
    source_map = next(step for step in map_record['trace'] if step['id'] == 'map-loaded')
    if initial != source_map['world']:
        raise ProtocolError('Original rehome world differs from the accepted Conquer save')
    middle, arrived, rehomed = expected_states(initial)
    trace = []
    active = ((28, 22), BUNKER, 1)

    def observe(phase, reader, *args, expected=initial, point=None):
        location = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        if world != expected:
            raise ProtocolError(f'Original Classic support transfer actor projection differs at {phase}')
        event = {'id': phase, 'locations': location, 'world': world, 'tiles': tile_flags(driver, world)}
        if point is not None:
            event['input_viewport_point'] = list(point)
        trace.append(event)
        return location

    def click(layout, key):
        element, = (element for element in layout['elements'] if element['id'] == key)
        startup.click(driver, element['bounds'])

    def pick_city(point, double=False):
        startup.stock.click(driver, (0, 0, *startup.SIZE), point, double=double)

    def stationed_menu(phase, city_view, local, expected):
        point = spec['stationed_unit_pick']
        actor, = (e for e in city_view['elements'] if e['id'] == 'stationed-unit')
        left, top, right, bottom = actor['bounds']
        if not (left <= point[0] < right and top <= point[1] < bottom):
            raise ProtocolError('Original measured stationed actor does not contain the input point')
        driver.click(*point)
        return observe(phase, city_menu, local, expected=expected, point=point)

    start = observe('map-loaded', baseline.map_view, False)
    accepted_elements = source_map['locations']['elements']
    if start['elements'][:len(accepted_elements)] != accepted_elements:
        raise ProtocolError('Original Classic support transfer load paint differs from Conquer')
    location = spec['initial_bunker_pick']
    pick_city(location, double=True)
    bunker = observe('bunker-resource-before-arrival', roster, BUNKER, 'RESOURCE', 1, False, (1, 0), 9, point=location)
    click(bunker, 'support-tab')
    bunker = observe('bunker-support-before-arrival', roster, BUNKER, 'SUPPORT', 1, False, (1, 0), 9)
    click(bunker, 'close-city')
    observe('map-after-bunker-before-arrival', map_view, 'bunker', *active)

    CLASSIC.saved.first.press(driver, ['Tab'] * 4)
    observe('unspent-rover', map_view, 'field', ORIGIN, IRONHOLM, 2)
    vehicle.key(driver, 'Right')
    observe('intermediate-field', map_view, 'field', FIELD, IRONHOLM, 1, expected=middle)
    vehicle.key(driver, 'Right')
    observe('rover-arrival', map_view, 'field', *active, expected=arrived)

    location = spec['bunker_arrival_pick']
    pick_city(location)
    at_bunker = observe('bunker-before-rehome', roster, BUNKER, 'SUPPORT', 1, True, (1, 0), 9,
                        expected=arrived, point=location)
    context = stationed_menu('stationed-unit-home-menu', at_bunker, False, arrived)
    click(context, 'context-7')
    ironholm = observe('original-home-city', roster, IRONHOLM, 'SUPPORT', 3, True, (2, 1), 3,
                       expected=arrived)
    click(ironholm, 'close-city')
    observe('map-after-original-home', map_view, 'bunker', *active, expected=arrived)
    location = spec['bunker_return_pick']
    pick_city(location)
    returned = observe('bunker-before-confirm', roster, BUNKER, 'SUPPORT', 1, True, (1, 0), 9,
                       expected=arrived, point=location)
    confirmed_menu = stationed_menu('stationed-unit-transfer-menu', returned, False, arrived)
    if context != confirmed_menu or at_bunker != returned:
        raise ProtocolError('Original city return changed the stationed actor or its support choices')
    click(confirmed_menu, 'context-6')
    updated = observe('bunker-after-confirm', roster, BUNKER, 'SUPPORT', 2, True, (1, 0), 9, expected=rehomed)
    stationed_menu('stationed-unit-local-menu', updated, True, rehomed)
    vehicle.key(driver, 'Escape')
    returned = observe('bunker-after-local-menu-close', roster, BUNKER, 'SUPPORT', 2, True, (1, 0), 9,
                       expected=rehomed)
    click(returned, 'close-city')
    observe('map-after-new-home', map_view, 'bunker', *active, expected=rehomed)
    location = spec['ironholm_return_pick']
    pick_city(location)
    observe('ironholm-after-rehome', roster, IRONHOLM, 'SUPPORT', 2, True, (2, 0), 2,
            expected=rehomed, point=location)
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
            raise ProtocolError('Original Classic support transfer save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, stages[-1]['world'], spec)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic support transfer changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'loaded_map_observation_sha256': sha256(MAP.read_bytes()).hexdigest(),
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
        raise ProtocolError('Expected the original Classic support transfer case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-support-transfer-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic support transfer recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
