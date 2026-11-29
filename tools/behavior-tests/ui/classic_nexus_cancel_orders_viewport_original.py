#!/usr/bin/env python3
"""Record the original Classic Military Nexus clearing active orders at 800×600."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_group_go_viewport_original as group
from ui import classic_military_nexus_viewport_original as nexus
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-nexus-cancel-orders-viewport.json'
DISPATCH = UI / 'observations/smac-gog-classic-group-go-viewport.json'
CLASSIC, startup, stock = group.CLASSIC, group.startup, group.prior.stock
paint, hud, hq = group.paint, group.hud, nexus.hq
TITLE = 'SPARTAN SECURITY NEXUS'
MOVER_SLOTS = (6, 7)
TITLE_COLOR = (137, 166, 166)
FLAG = (0, 255, 0)
ROWS = (
    ('FORMERS', 'PLANTING/TERRAFORMING', 1),
    ('SCOUT PATROL', 'EXPLORE/DEFENSE, 1/1/1', 2),
    ('UNITY ROVER', 'EXPLORE/DEFENSE, 1/1/2', 3),
)
FILTERS = (
    ('land', 'LAND UNITS', (5, 0, 0), 430),
    ('naval', 'NAVAL UNITS', (0, 0, 0), 444),
    ('air', 'AIR UNITS', (0, 0, 0), 459),
    ('non-combat', 'NON-COMBAT UNITS', (1, 0, 0), 474),
    ('all', 'ALL UNITS', (6, 0, 0), 491),
)


def fingerprint():
    digest = sha256(group.fingerprint().encode() + nexus.fingerprint().encode())
    for path in (Path(__file__), CASES, DISPATCH):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def rows(image, ocr, domain, selected):
    p = group.Paint(image, ocr)
    expected = ROWS if domain == 'all' else ROWS[1:]
    observed = []
    for index in range(6):
        top = 43 + 43 * index
        bottom = top + 40
        palette = image.getpixel((350, top))
        exists = palette in nexus.wide.RANK_COLORS and all(
            image.getpixel((x, y)) == palette for x in (390, 560, 701) for y in (top, bottom)
        )
        if exists != (index < len(expected)):
            raise VisionError('Original compact Spartan Nexus shows an unexpected row count')
        if not exists:
            continue
        name, role, active = expected[index]
        focus = palette == nexus.wide.controls.SELECTED_GREEN
        if focus != (name == selected):
            raise VisionError(f'Original compact Spartan Nexus focus differs for {name}')
        key = f'unit-row-{index}'
        row = p.add(key, 'row', name, (79, top, 721, bottom + 1), {palette}, 'painted-roster-row',
                    'units', selected=focus)
        y1, y2 = top + 9, top + 27
        p.text(key + '-name', name, (150, y1, 405, y2), hq.GREEN, key)
        p.text(key + '-role', role, (409, y1, 546, y2), hq.GREEN, key,
               alternates=('EXPLORE/DEFENSE, 1/1/1.',) if name == 'SCOUT PATROL' else ())
        p.add(key + '-flag', 'image', 'Spartan faction flag', (79, top + 2, 103, top + 23), {FLAG},
              'painted-flag', key)
        sprite = hq.spatial.measure_bounds(image, (85, top + 5, 136, bottom + 1),
                                           lambda rgb: max(rgb) > 100 and rgb != FLAG)
        p.put(key + '-sprite', 'image', name + ' sprite', sprite, 'painted-unit', key)
        for label, value, left, right, color in (
            ('ACTIVE', active, 544, 615, hq.BRIGHT),
            ('PROD', 0, 598, 660, hq.GREEN),
            ('LOST', 0, 659, 705, nexus.RED),
        ):
            caption = f'{value} {label}'
            p.text(f'{key}-{label.lower()}', caption, (left, y1, right, y2), color, key,
                   alternates=(caption + ',', caption + '.'))
        observed.append({'id': key, 'design': name, 'bounds': row['bounds'], 'selected': focus,
                         'active': active, 'production': 0, 'lost': 0})
    return p.elements, observed


def report(image, ocr, domain, selected):
    p = group.Paint(image, ocr)
    p.frame('heading', 'Nexus title pane', (76, 17, 723, 44), colors=nexus.PANEL)
    p.text('title', TITLE, (267, 19, 543, 40), hq.BLUE, 'heading')
    p.frame('units', 'Visible unit roster pane', (76, 41, 723, 337), colors=nexus.PANEL)
    p.frame('footer', 'Nexus footer', (148, 339, 651, 366), colors=nexus.PANEL)
    p.button('datalinks', 'DATALINKS', (151, 341, 399, 363), 'footer')
    p.button('close', 'CLOSE', (401, 341, 648, 363), 'footer')
    p.frame('filters', 'Unit Types filter pane', (3, 399, 243, 596), colors=nexus.PANEL)
    p.text('filters-title', 'UNIT TYPES', (72, 401, 181, 424), hq.BLUE, 'filters')
    for key, label, counts, top in FILTERS:
        name = (11, top, 125, top + 14)
        focused = hq.BRIGHT in set(image.crop(name).getdata())
        if focused != (domain == key):
            raise VisionError(f'Original compact Spartan Nexus filter differs on {label}')
        color = hq.BRIGHT if focused else hq.GREEN
        caption = p.text(key + '-label', label, name, color, 'filters')
        tally = p.text(key + '-counts', '-'.join(map(str, counts)), (178, top, 237, top + 14), color, 'filters')
        p.put(key, 'option', label, paint.union([caption['bounds'], tally['bounds']]),
              'painted-label-and-tally', 'filters', selected=focused, tally=list(counts))
    p.frame('automation', 'Automation controls pane', (554, 398, 797, 596), colors=nexus.PANEL)
    p.text('automation-title', 'AUTOMATE UNITS', (602, 402, 755, 426), hq.BLUE, 'automation')
    for key, label, y in (('select-all', 'SELECT ALL', 431), ('automate-units', 'AUTOMATE UNITS', 453),
                          ('cancel-orders', 'CANCEL ORDERS', 475)):
        p.button(key, label, (562, y, 788, y + 22), 'automation')
    p.frame('summary', 'Spartan Security Nexus summary pane', (260, 406, 542, 520), colors=nexus.PANEL)
    p.text('summary-title', TITLE, (267, 413, 537, 436), hq.BLUE, 'summary')
    p.add('summary-icon', 'image', 'Nexus summary icon', (265, 469, 312, 506),
          {(104, 140, 196), (120, 164, 212), (92, 124, 188), (53, 61, 115)}, 'painted-icon', 'summary')
    p.frame('icons', 'Report icons pane', (250, 533, 545, 593), colors=nexus.PANEL)
    icons = nexus.classic.icons(image, 5)
    icons[5]['label'] = 'Military Command Nexus'
    entries, observed = rows(image, ocr, domain, selected)
    return {'elements': p.elements + entries, 'filter': domain, 'rows': observed, 'report_icons': icons}


def map_formers(image, ocr):
    p = group.Paint(image, ocr)
    group.vehicle.campaign(p)
    for key, label, area in (
        ('unit', 'FORMERS', (38, 470, 109, 484)), ('home', 'SPARTA COMMAND', (7, 493, 134, 505)),
        ('moves', 'MOVES: 1', (7, 505, 105, 517)), ('orders', 'NO ORDERS', (7, 517, 105, 529)),
        ('tile', '(24,24)', (183, 510, 239, 529)),
    ):
        p.text(key, label, area, hud.GREEN_TEXT)
    for key, label, area in (
        ('unit-pane', 'Selected-unit pane', (4, 400, 138, 596)), ('tile-pane', 'Selected map tile pane', (138, 400, 243, 533)),
        ('stack', 'Tile stack', (138, 533, 546, 596)),
    ):
        p.frame(key, label, area, colors={hud.GREEN_OUTLINE})
    p.text('ironholm-caption', 'IRONHOLM', (152, 208, 225, 224), TITLE_COLOR, alternates=('LRONHELM',))
    return {**p.location(), 'tile_xy': [24, 24]}


def expected_after_cancel(source):
    live = deepcopy(source)
    for slot, point, spent in ((6, group.INTERMEDIATE, 6), (7, group.HOME, 0)):
        unit = live['units'][slot]
        fields = (unit['owner'], unit['prototype_name'], unit['x'], unit['y'], unit['home_slot'],
                  unit['moves_spent'], unit['order'])
        if fields != (5, 'Unity Rover', *point, 2, spent, 24):
            raise ProtocolError(f'Original Classic Nexus cancel source actor differs at slot {slot}')
        unit['order'] = 0
    return live


def route(driver, ocr, folder, dispatch, hq_index):
    start = dispatch[-1]['world']
    canceled = expected_after_cancel(start)
    prior_paths = dispatch[-1]['waypoints']
    canceled_paths = [{**row, 'order': 0} if row['slot'] in MOVER_SLOTS else row for row in prior_paths]
    trace = []

    def observe(phase, reader, *args, after=False):
        locations = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        world = CLASSIC.saved.scenario.state(driver)
        if world != (canceled if after else start):
            raise ProtocolError(f'Original Classic Nexus order projection differs at {phase}')
        waypoints, tiles = group.native_routes(driver, world, True)
        if waypoints != (canceled_paths if after else prior_paths) or tiles != dispatch[-1]['tiles']:
            raise ProtocolError(f'Original Classic Nexus destination or map occupancy differs at {phase}')
        trace.append({'id': phase, 'locations': locations, 'world': world, 'waypoints': waypoints, 'tiles': tiles})
        return locations

    def click(view, key):
        element, = (row for row in view['elements'] if row['id'] == key)
        startup.click(driver, element['bounds'])

    def focus(view, name):
        entry, = (row for row in view['rows'] if row['design'] == name)
        startup.click(driver, entry['bounds'])

    root = observe('orders-pending-map', group.dispatched)
    if root != dispatch[-1]['locations']:
        raise ProtocolError('Original Classic Nexus source map differs from frozen dispatch')
    heading, = (row for row in root['headers'] if row['label'] == 'HQ')
    startup.click(driver, heading['bounds'])
    menu = observe('headquarters', nexus.read_hq, hq_index)
    startup.click(driver, menu['child']['rows'][hq_index]['bounds'])
    opened = observe('spartan-nexus-open', report, 'all', None)
    report_counts = {row['design']: row['active'] for row in opened['rows']}
    actors = Counter(unit['prototype_name'].upper() for unit in start['units'] if unit['owner'] == 5)
    if report_counts != actors:
        raise ProtocolError('Original Classic Nexus displayed active counts differ from Spartan actors')

    focus(opened, 'FORMERS')
    control = observe('formers-selected', report, 'all', 'FORMERS')
    click(control, 'cancel-orders')
    unchanged = observe('formers-control-cancel', report, 'all', 'FORMERS')
    if control != unchanged:
        raise ProtocolError('Original Classic Nexus control did not stay on the selected Formers')
    click(unchanged, 'land-label')
    land = observe('land-filter', report, 'land', None)
    focus(land, 'UNITY ROVER')
    before = observe('unity-rover-selected', report, 'land', 'UNITY ROVER')
    click(before, 'cancel-orders')
    cleared = observe('unity-rover-orders-cleared', report, 'land', 'UNITY ROVER', after=True)
    if before != cleared:
        raise ProtocolError('Original Classic Nexus changed the report layout on order cancellation')
    click(cleared, 'close')
    observe('nexus-closed-map', map_formers, after=True)
    group.vehicle.key(driver, 'Tab')
    observe('next-scout', group.prior.baseline.map_view, True, after=True)
    group.vehicle.key(driver, 'Tab')
    observe('next-bunker-rover', group.prior.baseline.map_view, False, after=True)
    group.vehicle.key(driver, 'Tab')
    guide = observe('ironholm-rover-hold-guide', stock.hold_guide, after=True)
    click(guide, 'close-guide')
    observe('former-waiting-rover-no-orders', stock.rover_map, group.HOME, False, after=True)
    return trace


def capture(args, folder, spec):
    origin, target, home, dispatch_path = (folder / key for key in ('source', 'compact', 'home-prefix', 'dispatch-prefix'))
    for path in (origin, target, home, dispatch_path):
        path.mkdir()
    expected_home = validate_observations(
        read_json(group.SOURCE), read_json(group.prior.CASES)
    )[spec['home_prefix_case']]['trace']
    expected_dispatch = validate_observations(
        read_json(DISPATCH), read_json(group.CASES)
    )[spec['dispatch_case']]['trace']
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, count, source = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic Nexus stock save destination already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, target)
        prefix = group.prior.route(driver, ocr, home, stages[-1]['world'])
        if prefix != expected_home:
            raise ProtocolError('Original Classic Nexus home travel differs from its frozen capture')
        dispatch = group.route(driver, ocr, dispatch_path, prefix)
        if dispatch != expected_dispatch:
            raise ProtocolError('Original Classic Nexus group dispatch differs from its frozen capture')
        trace = route(driver, ocr, target, dispatch, spec['hq_index'])
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic Nexus case changed the private source save')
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
        raise ProtocolError('Expected the original Classic Nexus Cancel Orders case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-nexus-cancel-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic Nexus recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
