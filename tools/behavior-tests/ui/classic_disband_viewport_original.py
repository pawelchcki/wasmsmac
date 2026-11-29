#!/usr/bin/env python3
"""Observe the stock original Classic field and city Disband controls at 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_city_viewport_original as city
from ui import classic_datalinks_viewport_original as startup
from ui import classic_live_load_viewport_original as baseline
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-disband-viewport.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
CLASSIC, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
ACTOR_ART = {(0, 0, 0), (12, 12, 16), (13, 23, 36)}
FIELD, IRONHOLM, NEXT = (28, 22), (23, 21), (26, 20)
CITY_NAME = 'IRONHOLM'
MOTION = {
    IRONHOLM: ('ELEV: 956M', 'FLAT & MOIST'),
    NEXT: ('ELEV: 928M', 'ROLLING & MOIST'),
}
ACTIONS = (
    ('DESTROY ENHANCEMENTS', 'D'), ('DISBAND UNIT', 'SHIFT+D'), None,
    ('AUTOMATE UNIT', 'SHIFT+A'), ('EXPLORE AUTOMATICALLY', '/'), ('PATROL', 'P'), None,
    ('GO TO BASE...', 'G'), ('GROUP GO TO...', 'J'), ('ASSEMBLE GROUP', 'SHIFT+J'), ('GO TO HOME BASE', 'SHIFT+G'),
    None, ('ACTIVATE (MOVE NOW)', 'A'), ('WAIT (MOVE LATER)', 'W'), ('UPGRADE UNIT', 'CTRL+U'),
    ('DESIGNATE DEFENDER', 'CTRL+D'), None, ('SENTRY/BOARD TRANSPORT', 'L'),
    ('PLACE UNIT "ON ALERT"', 'SHIFT+L'), ('HOLD 10 TURNS', 'SHIFT+H'), ('HOLD THIS POSITION', 'H'), ('SKIP TURN', 'SPACE'),
)


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + baseline.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, Path(city.__file__), Path(vehicle.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def action_menu(image, ocr):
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
    p.frame('action', 'Original Action cascade', (138, 264, 363, 576), colors=editor.NORMAL)
    for index, entry in enumerate(ACTIONS):
        y = 265 + 14 * index
        key = f'action-{index}'
        region = (139, y, 362, y + 14)
        if entry is None:
            p.add(key, 'separator', None, region, editor.NORMAL, 'painted-menu-row', 'action')
            continue
        label, shortcut = entry
        p.add(key, 'menuitem', label, region, editor.NORMAL, 'painted-menu-row', 'action')
        p.text(key + '-label', label, (149, y, 303, y + 14), vehicle.MENU_INK, key, verify=index == 1)
        p.text(key + '-key', shortcut, (303, y, 359, y + 14), vehicle.MENU_INK, key, verify=index == 1)
    return {**p.location(), 'headers': headers}


def confirmation(image, ocr, field, choice):
    p = Paint(image, ocr)
    p.frame('modal', 'Confirm Disband', (143, 86, 655, 348))
    p.text('title', 'CONFIRM DISBAND', (322, 93, 478, 114), parent='modal')
    p.frame('message', 'Disband message', (349, 118, 649, 148), 'modal')
    p.text('message-text', 'REALLY DISBAND UNITY ROVER?', (354, 120, 541, 142), parent='message')
    art = vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('art', 'image', 'Disband illustration', art, 'painted-art', 'modal')
    p.option('never-mind', 'NEVER MIND.', (153, 250, 644, 269), choice == 'never-mind', 'modal', 270)
    p.option('confirmed', 'CONFIRMED.', (153, 272, 644, 291), choice == 'confirmed', 'modal', 270)
    if field:
        p.option('overload', 'ACTIVATE SELF-DESTRUCT OVERLOAD SEQUENCE!', (153, 294, 644, 313),
                 False, 'modal', 442)
    top = 320 if field else 298
    p.button('ok', 'OK', (152, top, 645, top + 25), 'modal')
    vehicle.campaign(p)
    return {**p.location(), **(vehicle.root_menu(image) if field else {}),
            'context': 'field' if field else 'owned-city', 'choice': choice}


def hold_guide(image, ocr):
    p = Paint(image, ocr)
    p.frame('guide', 'Ironholm Hold guide', (6, 473, 445, 594))
    p.frame('text-pane', 'Hold guide text pane', (16, 492, 431, 555), 'guide')
    p.lines('Hold guide', (22, 496, 425, 548), 3, 'text-pane', {0: 'THIS UNITY ROVER UNIT'})
    p.button('hide-guide', "DON'T SHOW AGAIN", (23, 554, 223, 580), 'guide')
    p.button('close-guide', 'CLOSE', (225, 554, 425, 580), 'guide')
    p.add('pointer', 'line', 'Hold guide pointer to Ironholm', (183, 184, 232, 474),
          {(116, 192, 160)}, 'painted-connector', 'guide')
    vehicle.campaign(p)
    return {**p.location(), 'tile_xy': list(IRONHOLM)}


def rover_map(image, ocr, location, recentered):
    p = Paint(image, ocr)
    vehicle.campaign(p)
    x, y = location
    for key, label, area in (
        ('rover', 'UNITY ROVER', (34, 469, 109, 485)),
        ('home', CITY_NAME, (11, 505, 84, 516)),
        ('moves', 'MOVES: 2', (11, 517, 90, 527)),
        ('orders', 'NO ORDERS', (11, 528, 95, 540)),
        ('elevation', MOTION[location][0], (143, 451, 232, 466)),
        ('terrain', MOTION[location][1], (143, 465, 232, 477)),
    ):
        alternates = {'home': ('LRONHELM',), 'elevation': ('ELEV: 328M',) if location == NEXT else ()}
        p.text(key, label, area, hud.GREEN_TEXT, alternates=alternates.get(key, ()))
    observed = paint.text(image, (197, 511, 229, 529), hud.GREEN_TEXT, ocr, compact=True)
    if observed != f'{x},{y}' and (location, observed) != (NEXT, '26,2C'):
        raise VisionError(f'Original Ironholm Rover tile differs: {observed!r}')
    p.text('tile', f'({x},{y})', (183, 510, 239, 529), hud.GREEN_TEXT, verify=False)
    label_area = (405, 231, 477, 247) if recentered else (155, 207, 225, 224)
    p.text('ironholm-marker', CITY_NAME, label_area, (137, 166, 166), alternates=('LRONHELM',))
    for key, label, area in (
        ('unit-pane', 'Unit pane', (4, 400, 138, 596)),
        ('tile-pane', 'Tile pane', (138, 400, 242, 533)),
        ('stack', 'Selected tile occupants', (140, 534, 546, 596)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    return {**p.location(), 'tile_xy': list(location)}


def ironholm(image, ocr, tab, recycled):
    p = Paint(image, ocr)
    for key, label, area in (
        ('city-title', 'City name panel', (255, 402, 542, 455)),
        ('facilities', 'Base Facilities', (599, 29, 738, 255)),
        ('center', 'City central map', (202, 30, 598, 231)),
        ('resources', 'Current resource flows', (202, 258, 736, 345)),
        ('production', 'City production pane', (4, 398, 137, 596)),
        ('queue', 'Production queue', (138, 402, 244, 545)),
        ('units-present', 'Units present', (244, 533, 545, 598)),
        ('support-pane', 'Forces Supported', (552, 396, 799, 597)),
    ):
        p.frame(key, label, area)
    p.text('city-name', CITY_NAME, (315, 414, 486, 449), (137, 166, 166), 'city-title')
    p.text('project', 'SCOUT PATROL', (19, 469, 130, 487), (53, 61, 115), 'production')
    phase = p.text('turns', f'TURNS: {0 if recycled else 3}', (40, 560, 115, 577), (68, 100, 160), 'production',
                   alternates=('TURNS: O', 'TURNS: ©') if recycled else ())
    p.add('stock', 'indicator', 'Mineral stock grid', (18, 488, 128, 562),
          {(231, 235, 231), (176, 212, 235), (120, 164, 212), (92, 124, 188)}, 'painted-grid', 'production')
    red = {(255, 0, 0), (212, 24, 24)}
    if recycled:
        p.add('stock-extra', 'indicator', 'Additional mineral stock row', (18, 524, 129, 563), red,
              'painted-grid', 'production')
    elif any(color in red for _, color in image.crop((18, 524, 129, 563)).getcolors(4500)):
        raise VisionError('Original Ironholm extra mineral row appeared before Disband')
    p.text('mineral-flow', '002-000' if recycled else '002-001', (341, 285, 398, 303), (144, 184, 228), 'resources')
    p.text('mineral-surplus', '+002' if recycled else '+001', (613, 285, 649, 303), (176, 212, 235), 'resources')
    for index, label in enumerate(city.TAB_LABELS):
        x = 205 + index * 130
        y = 234
        selected = image.getpixel((x + 7, y + 10)) in editor.SELECTED
        if selected != (label == tab):
            raise VisionError(f'Original Ironholm tab {label} focus differs')
        p.add(label.lower(), 'tab', label, (x, y, x + 130, y + 21), editor.SELECTED if selected else editor.NORMAL,
              'painted-control', 'center', selected=selected)
        p.text(label.lower() + '-label', label, (x + 21, y + 1, x + 112, y + 15), editor.BLACK, label.lower())
    p.button('close', 'OK', (409, 348, 590, 378), 'city-title')
    p.button('rename', 'RENAME', (226, 348, 407, 378), 'city-title')
    p.text('support-title', 'FORCES SUPPORTED', (588, 407, 768, 427), (53, 61, 115), 'support-pane')
    boxes = ((625, 484, 655, 523), (685, 487, 728, 531)) if recycled else (
        (592, 484, 628, 523), (654, 489, 695, 531), (724, 489, 766, 531)
    )
    for index, area in enumerate(boxes):
        bounds = vehicle.stock.spatial.measure_bounds(image, area, lambda color: color not in ACTOR_ART)
        p.put(f'supported-{index}', 'image', 'Scout Patrol' if index == 0 else 'Unity Rover', bounds,
              'painted-support-icon', 'support-pane')
    if recycled:
        for area in ((249, 542, 302, 580), (729, 484, 766, 531)):
            if any(color not in ACTOR_ART for _, color in image.crop(area).getcolors(4096)):
                raise VisionError('Original Ironholm still paints an extra stationed or supported unit')
    else:
        p.add('support-marker', 'indicator', 'Support roster marker', (702, 517, 723, 535), red,
              'painted-icon', 'support-pane')
        size = vehicle.stock.spatial.measure_bounds(image, (245, 536, 303, 588), lambda color: color not in ACTOR_ART)
        p.put('stationed-rover', 'image', 'Stationed Unity Rover', size, 'painted-unit', 'units-present')
    return {**p.location(), 'selected_tab': tab, 'observed_supported_count': len(boxes),
            'mineral_flow': {'intake': 2, 'consumption': 0 if recycled else 1, 'surplus': 2 if recycled else 1},
            'production_turns': int(phase['label'][-1])}


def expected_recycling(original):
    state = deepcopy(original)
    target = state['units'][7]
    identity = (target['prototype_name'], target['x'], target['y'], target['home_slot'], target['moves_spent'])
    if identity != ('Unity Rover', *IRONHOLM, 2, 0) or state['bases'][2]['minerals'] != 6:
        raise ProtocolError('Original Conquer Ironholm recycling target differs from the declared fixture')
    former = state['units'].pop()
    if former['slot'] != 8 or former['prototype_name'] != 'Formers':
        raise ProtocolError('Original Conquer replacement slot is not the observed survivor')
    state['units'][7] = dict(former, slot=7)
    state['bases'][0]['supported_unit_slots'] = [0, 7]
    state['bases'][2].update(minerals=15, supported_unit_slots=[1, 6])
    owner = state['players'][4]
    owner['unit_slots'].remove(8)
    return state


def route(driver, ocr, folder, original):
    accepted, = validate_observations(read_json(MAP), read_json(CLASSIC.original_map.CASES)).values()
    initial = next(step['world'] for step in accepted['trace'] if step['id'] == 'map-loaded')
    if original != initial:
        raise ProtocolError('Original compact Disband source differs from the accepted Conquer map')
    recycled = expected_recycling(original)
    trace = []

    def observe(phase, reader, *args, after=False, point=None):
        layout = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        if world != (recycled if after else original):
            raise ProtocolError(f'Original Classic Disband has unexpected live world at {phase}')
        row = {'id': phase, 'locations': layout, 'world': world}
        if point:
            row['input_viewport_point'] = point
        trace.append(row)
        return layout

    def click(layout, key):
        row, = (entry for entry in layout['elements'] if entry['id'] == key)
        startup.click(driver, row['bounds'])

    def root(image, _ocr):
        return vehicle.root_menu(image)

    def open_city(phase, tab, point, after=False):
        startup.stock.click(driver, (0, 0, *startup.SIZE), point, double=True)
        return observe(phase, ironholm, tab, after, after=after, point=point)

    opening = observe('map-loaded', baseline.map_view, False)
    click(opening, 'menu')
    menu = observe('menu-open', root)
    action = next(head for head in menu['headers'] if head['label'] == 'ACTION')
    startup.click(driver, action['bounds'])
    commands = observe('field-action-menu', action_menu)
    click(commands, 'action-1')
    field = observe('field-disband', confirmation, True, 'never-mind')
    click(field, 'confirmed')
    draft = observe('field-confirmed-draft', confirmation, True, 'confirmed')
    click(draft, 'never-mind')
    cancel = observe('field-never-mind', confirmation, True, 'never-mind')
    click(cancel, 'ok')
    observe('field-canceled', baseline.map_view, False, True)

    CLASSIC.saved.first.press(driver, ['Tab', 'Tab', 'Tab'])
    guide = observe('ironholm-hold-guide', hold_guide)
    click(guide, 'close-guide')
    observe('ironholm-rover', rover_map, IRONHOLM, False)
    vehicle.key(driver, 'Shift+d')
    city_default = observe('owned-city-disband', confirmation, False, 'never-mind')
    click(city_default, 'ok')
    returned = observe('hold-guide-after-city-cancel', hold_guide)
    click(returned, 'hide-guide')
    observe('city-canceled', rover_map, IRONHOLM, False)

    before = open_city('ironholm-resource-before', 'RESOURCE', [193, 188])
    click(before, 'support')
    support = observe('ironholm-support-before', ironholm, 'SUPPORT', False)
    click(support, 'close')
    observe('ironholm-rover-recentered', rover_map, IRONHOLM, True)
    vehicle.key(driver, 'Shift+d')
    again = observe('owned-city-reopened', confirmation, False, 'never-mind')
    click(again, 'confirmed')
    approve = observe('owned-city-confirmed', confirmation, False, 'confirmed')
    click(approve, 'ok')
    observe('rover-recycled', rover_map, NEXT, True, after=True)
    after = open_city('ironholm-support-after', 'SUPPORT', [432, 205], True)
    click(after, 'resource')
    observe('ironholm-resource-after', ironholm, 'RESOURCE', True, after=True)
    return trace


def capture(args, folder, spec):
    origin, target = folder / 'source', folder / 'compact'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, source, count, meta = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic Disband private save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, source[-1]['world'])
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic Disband changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(source),
                   'executable_sha256': meta['executable_sha256'], 'bytes_preserved': True},
        'original_map_sha256': sha256(MAP.read_bytes()).hexdigest(), 'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the compact original Classic Disband case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-disband-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original compact Disband recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
