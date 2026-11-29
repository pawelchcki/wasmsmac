#!/usr/bin/env python3
"""Observe the original compact Classic Base Operations Governor commands."""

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
from ui import classic_base_operations_original as wide
from ui import classic_city_viewport_original as city
from ui import classic_group_go_turn_viewport_original as travel
from ui import classic_nexus_automate_viewport_original as actors
from ui import classic_report_icons_original as reports
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-baseops-governor-viewport.json'
ICONS = UI / 'observations/smac-gog-classic-report-icons.json'
CLASSIC, startup, baseline, native = actors.CLASSIC, actors.startup, actors.baseline, actors.native
group = actors.nexus.group
Paint, paint, editor = group.Paint, group.paint, group.editor
HQ = reports.headquarters
ROW_ON, ROW_OFF = (0, 235, 0), (59, 90, 51)
TITLE_INK, BLUE, GREEN = (137, 166, 166), HQ.reports.BLUE, HQ.reports.GREEN
IRONHOLM, TARGET_SLOT = (23, 21), 2
GOVERNOR_OFFSET = 56
FACILITY = -3
FACILITY_NAME = 'RECYCLING TANKS'


def fingerprint():
    digest = sha256(actors.fingerprint().encode())
    for path in (Path(__file__), CASES, ICONS, Path(reports.__file__), Path(wide.__file__), Path(city.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def headquarters(image, ocr):
    view = HQ.read_menu(image, True)
    row = view['child']['rows'][9]
    _, top, _, bottom = row['bounds']
    area = (149, top + 2, 326, bottom)
    text = paint.text(image, area, group.vehicle.MENU_INK, ocr)
    if text.rstrip('.') not in ('BASE OPERATIONS STATUS', 'BASE OOERATIONS STATUS'):
        raise VisionError(f'Original Classic Base Operations HQ row reads {text!r}')
    row.update(label='Base Operations Status', glyph_bounds=paint.bounds(image, area, {group.vehicle.MENU_INK}))
    return view


def tab(p, key, name, box, selected, parent):
    left, top, right, bottom = box
    if (p.image.getpixel((left + 8, top + 9)) in editor.SELECTED) != selected:
        raise VisionError(f'Original Classic Base Operations {name} tab focus differs')
    p.add(key, 'tab', name, box, editor.SELECTED if selected else editor.NORMAL, 'painted-control', parent,
          selected=selected)
    p.text(key + '-label', name, (left + 11, top + 2, right - 11, bottom - 3), editor.BLACK, key)


def operations(image, ocr, selected, status):
    view = reports.read_report(image, ocr, 2)
    p = Paint(image, ocr)
    for index, name in enumerate(('PRODUCTION', 'CITIZENS', 'GARRISON')):
        x = 80 + 213 * index
        tab(p, name.lower(), name, (x, 41, x + 213, 66), index == 0, 'report-frame')
    for index, name in enumerate(('GOVERNOR', 'BEST BASES')):
        x = 11 + 113 * index
        tab(p, name.lower().replace(' ', '-'), name, (x, 405, x + 113, 431), index == 0, 'lower-left')
    for index, name in enumerate(wide.GOVERNOR_BUTTONS):
        top = 431 + 22 * index
        p.button(f'governor-action-{index}', name, (11, top, 238, top + 22), 'lower-left')
    rows = []
    for index, name in enumerate(('SPARTA COMMAND', 'IRONHOLM', 'BUNKER 118')):
        top = 68 + 42 * index
        focus = image.getpixel((81, top + 40)) == ROW_ON
        if focus != (name == selected):
            raise VisionError(f'Original Classic Base Operations {name} selection differs')
        key = f'base-row-{index}'
        row = p.add(key, 'row', name, (79, top, 721, top + 43), {ROW_ON if focus else ROW_OFF},
                    'painted-row', 'report-frame', selected=focus)
        rows.append({'id': key, 'city': name, 'bounds': row['bounds'], 'selected': focus})

    project = 'SCOUT PATROL' if not status else FACILITY_NAME
    p.text('ironholm-project', project, (379, 123, 480, 144), GREEN, 'base-row-1')
    p.text('bunker-project', 'SCOUT PATROL', (379, 165, 480, 186), GREEN, 'base-row-2')
    if status:
        color = (232, 212, 140) if status == 'BUILD' else BLUE
        p.text('ironholm-governor-status', status, (125, 134, 347, 151), color, 'base-row-1')
    p.text('budget', 'ENERGY RESERVES: 91', (329, 425, 481, 451), GREEN, 'lower-center',
           alternates=('ENERSY RESERVES: 91',))
    p.text('base-locator', 'BASE LOCATOR', (604, 405, 753, 427), BLUE, 'lower-right')
    p.add('locator-green-mark', 'image', 'Base Locator green paint', (601, 459, 749, 559),
          {ROW_ON}, 'painted-indicator', 'lower-right')
    if selected:
        p.add('locator-outline', 'selection', 'Ironholm locator outline', (601, 459, 749, 559),
              {(255, 255, 255)}, 'painted-outline', 'lower-right', selected=True)
    p.button('datalinks', 'DATALINKS', (162, 341, 394, 364), 'report-frame')
    return {**view, 'elements': view['elements'] + p.elements, 'rows': rows, 'selected_base': selected,
            'ironholm_project': project, 'ironholm_governor_status': status}


def restored_map(image, ocr):
    view = baseline.map_view(image, ocr, False)
    p = Paint(image, ocr)
    p.text('ironholm-caption', 'IRONHOLM', (151, 205, 224, 224), TITLE_INK, alternates=('LRONHELM',))
    p.text('ironholm-new-project', '(RECYCLING TANKS)', (135, 221, 258, 242), TITLE_INK,
           alternates=('(RECYCLING TANKS).',))
    return {**view, 'elements': view['elements'] + p.elements}


def ironholm_city(image, ocr):
    p = Paint(image, ocr)
    for key, label, box in (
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
        p.frame(key, label, box)
    p.text('city-name', 'IRONHOLM', (307, 416, 495, 453), TITLE_INK, 'city-title', alternates=('LRONHELM',))
    p.text('project-name', FACILITY_NAME, (9, 470, 132, 486), (235, 235, 235), 'production',
           alternates=('RFCYCLING TANKS',))
    p.text('turns', 'TURNS: 30', (40, 560, 116, 577), (68, 100, 160), 'production')
    p.text('mineral-flow', '002-001', (341, 285, 398, 303), (144, 184, 228), 'resources')
    p.text('mineral-surplus', '+001', (613, 285, 648, 303), (176, 212, 235), 'resources')
    for index, name in enumerate(city.TAB_LABELS):
        x = 204 + index * 130
        tab(p, name.lower() + '-tab', name, (x, 233, x + 130, 256), index == 0, 'central-view')
    p.button('city-ok', 'OK', (408, 352, 590, 375), 'city-title')
    p.button('rename', 'RENAME', (225, 352, 408, 375), 'city-title')
    p.button('change-production', 'CHANGE', (136, 545, 239, 567), 'queue')
    return {**p.location(), 'city': 'IRONHOLM', 'project': FACILITY_NAME, 'production_turns': 30}


def read_bases(driver, initial):
    with closing(native.ClassicMemory(driver)) as memory:
        width, height, count = (memory.word(a) for a in (native.MAP_WIDTH, native.MAP_HEIGHT, native.BASE_COUNT))
        if (width, height, count) != (48, 48, len(initial['bases'])):
            raise ProtocolError('Original Classic Base Operations map or base count differs')
        bases, governors, records = [], [], []
        for slot in range(count):
            row = memory.image(native.BASE_TABLE + slot * native.BASE_STRIDE, native.BASE_STRIDE)
            x, y, owner, population = struct.unpack_from('<hhBxB', row)
            word, = struct.unpack_from('<I', row, GOVERNOR_OFFSET)
            minerals, = struct.unpack_from('<i', row, 64)
            waiting, project = struct.unpack_from('<ii', row, 76)
            if project == FACILITY and slot == TARGET_SLOT:
                project_name = FACILITY_NAME.title()
            elif 0 <= project < 512:
                label = memory.image(native.PROTOTYPE_TABLE + project * native.PROTOTYPE_STRIDE, 32)
                project_name = native.name(label) if label[0] else None
            else:
                raise ProtocolError(f'Original Classic Base Operations unrecognized signed project {project}')
            bases.append({
                'slot': slot, 'x': x, 'y': y, 'tile_offset_bytes': native.tile_offset(x, y, width, height),
                'name': native.name(row[19:43]), 'owner': owner, 'population': population, 'project': project,
                'minerals': minerals, 'waiting_count': waiting, 'project_name': project_name,
                'supported_unit_slots': [unit['slot'] for unit in initial['units'] if unit['home_slot'] == slot],
            })
            governors.append({'slot': slot, 'word': word, 'active': bool(word & 0x80000000),
                              'build_focus': bool(word & 0x04000000)})
            records.append(row)
    return bases, governors, records


def original_world(driver, initial, unit_baseline, tracked):
    units = actors.actor_records(driver, initial)
    if unit_baseline is not None and units != unit_baseline:
        raise ProtocolError('Original Classic Base Operations changed a unit record')
    bases, governors, records = read_bases(driver, initial)
    players = [
        {**player, 'base_slots': [base['slot'] for base in bases if base['owner'] == player['slot']]}
        for player in initial['players']
    ]
    world = {**initial, 'bases': bases, 'players': players}
    waypoints, tiles = travel.native_observe(driver, world, tracked)
    tiles_by_point = {(tile['x'], tile['y']): tile for tile in tiles}
    for point in initial['focus_tiles']:
        tile = tiles_by_point[tuple(point['xy'])]
        if (tile['base_present'], tile['unit_present']) != (point['has_base'], point['has_unit']):
            raise ProtocolError('Original Classic Base Operations changed a scenario focus tile')
    return world, governors, waypoints, tiles, units, records


def route(driver, ocr, folder, initial, spec):
    report_suite, = validate_observations(read_json(ICONS), read_json(reports.CASES)).values()
    accepted = next(row for row in report_suite['trace'] if row['id'] == 'base-operations')
    if initial != accepted['world']:
        raise ProtocolError('Original Classic Base Operations source differs from the accepted report icons trace')
    tracked = tuple(dict.fromkeys(
        [(row['x'], row['y']) for row in initial['bases']] + [tuple(row['xy']) for row in initial['focus_tiles']]
    ))
    changed = deepcopy(initial)
    changed['bases'][TARGET_SLOT].update(project=FACILITY, project_name=FACILITY_NAME.title())
    trace = []
    unit_baseline, governor_baseline = None, None

    def observe(stage, reader, *args, modified=False, word=None, input_point=None):
        nonlocal unit_baseline, governor_baseline
        locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world, governors, paths, tiles, units, bases = original_world(driver, initial, unit_baseline, tracked)
        (folder / f'{stage}-private-unit-records.bin').write_bytes(b''.join(units))
        (folder / f'{stage}-private-base-records.bin').write_bytes(b''.join(bases))
        if unit_baseline is None:
            unit_baseline, governor_baseline = units, governors
        if world != (changed if modified else initial):
            raise ProtocolError(f'Original Classic Base Operations projection differs at {stage}')
        wanted = deepcopy(governor_baseline)
        if word is not None:
            wanted[TARGET_SLOT].update(word=word, active=bool(word & 0x80000000), build_focus=True)
        if governors != wanted:
            raise ProtocolError(f'Original Classic Base Operations governor words differ at {stage}')
        point = {'id': stage, 'locations': locations, 'world': world, 'governors': governors,
                 'waypoints': paths, 'tiles': tiles}
        if input_point is not None:
            point['input_viewport_point'] = input_point
        trace.append(point)
        return locations

    def click(view, key):
        control, = (element for element in view['elements'] if element['id'] == key)
        startup.click(driver, control['bounds'])

    start = observe('stock-map', baseline.map_view, False)
    click(start, 'menu')
    root = observe('headings', lambda image, _ocr: HQ.read_menu(image, False))
    hq, = (header for header in root['headers'] if header['label'] == 'HQ')
    startup.click(driver, hq['bounds'])
    menu = observe('headquarters', headquarters)
    startup.click(driver, menu['child']['rows'][9]['bounds'])
    opened = observe('base-operations', operations, None, None)
    source_view = accepted['locations']
    if {**source_view, 'elements': opened['elements'][:len(source_view['elements'])],
        'report_icons': opened['report_icons']} != source_view:
        raise ProtocolError('Original Classic Base Operations original report icon projection differs')

    ironholm, = (entry for entry in opened['rows'] if entry['city'] == 'IRONHOLM')
    startup.click(driver, ironholm['bounds'])
    selected = observe('ironholm-focused', operations, 'IRONHOLM', None)
    click(selected, 'governor-action-3')
    changed_view = observe('ironholm-set-to-build', operations, 'IRONHOLM', 'BUILD', modified=True, word=0x84DFBE01)
    click(changed_view, 'governor-action-6')
    off = observe('ironholm-governor-off', operations, 'IRONHOLM', 'GOVERNOR OFF', modified=True, word=0x04DFBE01)
    click(off, 'close')
    observe('updated-map', restored_map, modified=True, word=0x04DFBE01)
    point = spec['ironholm_map_pick']
    startup.stock.click(driver, (0, 0, *startup.SIZE), point, double=True)
    observe('ironholm-production-readback', ironholm_city, modified=True, word=0x04DFBE01, input_point=point)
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
            raise ProtocolError('Original Classic Base Operations destination save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, stages[-1]['world'], spec)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic Base Operations changed its private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': group.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {
            'case': spec['source_case'], 'launch_checkpoints': count, 'save_checkpoints': len(stages),
            'report_icons_observation_sha256': sha256(ICONS.read_bytes()).hexdigest(),
            'executable_sha256': source['executable_sha256'], 'bytes_preserved': True,
        },
        'native_base_record': {'record_bytes': native.BASE_STRIDE, 'governor_word_offset_bytes': GOVERNOR_OFFSET,
                               'signed_project_offset_bytes': 80},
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
        raise ProtocolError('Expected the original Classic Base Operations Governor case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-baseops-governor-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic Base Operations recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
