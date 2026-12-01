#!/usr/bin/env python3
"""Observe an original Gaian facility quote and paid annual maintenance."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_facility_maintenance_original as maintenance, original
from ui import classic_scenario_base_facilities_original as editor_paint
from ui import crossfire_scenario_editor_viewport_original as editor
from ui import energy_banks_locations_original as energy
from ui import first_city_locations_original as city, spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-human-maintenance.json'
CONTROL = UI / 'observations/smacx-gog-2.0-energy-banks-locations.json'
SIZE = energy.SIZE
BLUE = {(92, 124, 188)}
CHOICE = {(104, 140, 196), (120, 164, 212)}
FRAME = {(49, 78, 44)}
TARGET = 'RECREATION COMMONS'
BUDGET_ROUTE = ((60, 540), (25, 376), (280, 531))


def fingerprint():
    digest = sha256((energy.opening.fingerprint() + maintenance.fingerprint() + editor.fingerprint()
                     + editor_paint.fingerprint()).encode())
    for path in (Path(__file__), CASES, CONTROL, energy.CASES, Path(energy.__file__), Path(city.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def bounds(image, area, palette):
    return spatial.measure_bounds(image, area, palette.__contains__)


def glyph(image, ocr, name, area, palette, expected, parent=None, alternate=None):
    label, measured = energy.lab.text_from_palette(image, ocr, area, palette, (3, 4, 5, 6))
    if label.replace('’', "'") not in (expected, alternate):
        raise VisionError(f'Original {name} reads {label!r}, expected {expected!r}')
    return element(name, 'text', expected, measured, 'glyph-pixels', parent)


def panel(image, name, label, area, parent=None, palette=FRAME):
    return element(name, 'panel', label, bounds(image, area, palette), 'painted-frame', parent)


def control(image, name, label, area, parent=None, selected=None):
    record = element(name, 'button' if selected is None else 'option', label,
                     bounds(image, area, spatial.CONTROL_FILL), 'painted-control', parent)
    if selected is not None:
        record['selected'] = selected
    return record


def record_value(image, ocr, records, name, area, palette, expected, parent, alternate=None):
    records.append(glyph(image, ocr, name, area, palette, expected, parent, alternate))


def budget(image, ocr, state, paid):
    treasury = state['accounts']['treasuries']['player:1']['credits']
    charge = int(paid)
    fixed = energy.BRIGHT
    ink = energy.DARK
    elements = [
        panel(image, 'report-frame', 'Budget', (188, 5, 836, 505)),
        panel(image, 'summary', 'Summary', (192, 53, 513, 501), 'report-frame', {(35, 59, 34)}),
        panel(image, 'base-budget', "Gaia's Landing Budget", (513, 53, 832, 501), 'report-frame', {(35, 59, 34)}),
        panel(image, 'base-expenditures', 'Base Expenditures', (4, 568, 242, 762)),
        panel(image, 'allocation', 'Gaian Energy Allocation', (264, 578, 761, 680)),
        panel(image, 'maintenance', 'Maintenance Costs', (781, 569, 1019, 763)),
        panel(image, 'navigation', 'Report Navigation', (243, 700, 765, 762)),
    ]
    for name, area, label, parent in (
        ('title', (392, 9, 632, 27), "GAIA'S STEPDAUGHTERS BUDGET", 'report-frame'),
        ('summary-title', (306, 33, 398, 50), 'SUMMARY', 'summary'),
        ('base-title', (585, 33, 788, 50), "GAIA'S LANDING BUDGET", 'base-budget'),
        ('expenditures-title', (39, 575, 210, 592), 'BASE EXPENDITURES', 'base-expenditures'),
        ('allocation-title', (415, 584, 704, 603),
         f'GAIAN ENERGY ALLOCATION, M.Y. {2100 + state["world"]["turn"]}', 'allocation'),
        ('maintenance-title', (820, 575, 981, 592), 'MAINTENANCE COSTS', 'maintenance'),
    ):
        record_value(image, ocr, elements, name, area, energy.BLUE, label, parent)
    for name, top, bottom, label, value, alternate in (
        ('reserves', 58, 75, 'ENERGY RESERVES:', str(treasury), None),
        ('total-income', 86, 102, 'TOTAL INCOME:', '1', None),
        ('total-maintenance', 102, 116, 'TOTAL MAINTENANCE:', f'-{charge}', '“1' if paid else '-O'),
        ('total-loan', 116, 132, 'TOTAL LOAN:', '0', None),
        ('net-income', 142, 159, 'NET INCOME:', '0/YEAR' if paid else '+1/YEAR', 'O/YEAR' if paid else '+LIYEAR'),
    ):
        record_value(image, ocr, elements, f'{name}-label', (196, top, 355, bottom), fixed, label, 'summary')
        record_value(image, ocr, elements, f'{name}-value', (451, top, 507, bottom), fixed, value, 'summary', alternate)
    rows = [('Headquarters', 0)] + ([('Recreation Commons', 1)] if paid else [])
    for index, (label, amount) in enumerate(rows):
        top = 54 + 17 * index
        record_value(image, ocr, elements, f'base-facility-{index}', (515, top, 740, top + 16),
                     ink, label.upper(), 'base-budget')
        record_value(image, ocr, elements, f'base-facility-{index}-cost', (799, top, 829, top + 16),
                     ink, str(amount), 'base-budget')
        top = 595 + 17 * index
        record_value(image, ocr, elements, f'global-facility-{index}', (787, top, 944, top + 16),
                     ink, f'1 {label.upper()}', 'maintenance')
        record_value(image, ocr, elements, f'global-facility-{index}-cost', (949, top, 1013, top + 16),
                     ink, f'-{amount}/YEAR', 'maintenance', '-LIVEAR' if amount else '-OIYEAR')
    top = 88 + 17 * charge
    record_value(image, ocr, elements, 'total-cost-label', (515, top, 740, top + 17), fixed, 'TOTAL COST:', 'base-budget')
    record_value(image, ocr, elements, 'total-cost-value', (799, top, 829, top + 17), fixed, str(charge), 'base-budget')
    record_value(image, ocr, elements, 'city-expenditures-name', (12, 594, 147, 614), fixed,
                 "GAIA'S LANDING", 'base-expenditures')
    elements.append(element('city-expenditures-value', 'text', 'City annual expenditures',
                            bounds(image, (149, 594, 236, 614), fixed), 'glyph-pixels', 'base-expenditures'))
    record_value(image, ocr, elements, 'allocation-reserves', (484, 601, 632, 619), ink,
                 f'ENERGY RESERVES: {treasury}', 'allocation', f'ENERSY RESERVES: {treasury}')
    for index, left in enumerate(range(260, 516, 42)):
        icon = element(f'report-icon-{index}', 'icon', f'Report icon {index + 1}',
                       bounds(image, (left, 711, left + 36, 751), energy.ICONS), 'painted-icon', 'navigation')
        icon['selected'] = (120, 164, 212) in set(image.crop((left, 711, left + 36, 751)).getdata())
        if icon['selected'] != (index == 1):
            raise VisionError('Original Energy Banks navigation focus differs')
        elements.append(icon)
    for name, label, area, ink_area in (
        ('datalinks', 'DATALINKS', (262, 508, 512, 534), (342, 512, 430, 529)),
        ('close', 'CLOSE', (513, 508, 761, 534), (606, 512, 668, 529)),
    ):
        elements.append(control(image, name, label, area))
        record_value(image, ocr, elements, f'{name}-label', ink_area, {(0, 0, 0)}, label, name)
    return {'quoted_income': 1, 'quoted_maintenance': charge, 'quoted_net': 1 - charge,
            'treasury': treasury, 'facilities': dict(rows), 'elements': elements}


def warning(image, ocr):
    elements = [panel(image, 'warning', 'Scenario Editor', (193, 252, 831, 389)),
                glyph(image, ocr, 'warning-title', (436, 260, 596, 282), BLUE, 'SCENARIO EDITOR', 'warning')]
    for label, top in (('NO', 340), ('YES', 362)):
        selected = image.getpixel((700, top + 6)) in CHOICE
        if selected != (label == 'NO'):
            raise VisionError('Original Scenario Editor warning focus changed')
        elements.append(control(image, label.lower(), label, (210, top, 810, top + 21), 'warning', selected))
        elements.append(glyph(image, ocr, label.lower() + '-label', (214, top + 2, 255, top + 18),
                              {(0, 0, 0)}, label, label.lower(), 'YOS'))
    elements.extend((control(image, 'warning-ok', 'OK', (210, 391, 810, 414), 'warning'),
                     glyph(image, ocr, 'warning-ok-label', (494, 393, 529, 412), {(0, 0, 0)}, 'OK', 'warning-ok')))
    return {'elements': elements}


def inventory(image, ocr, selected, installed):
    elements = [panel(image, 'inventory', 'Edit Facilities', (116, 233, 908, 534)),
                glyph(image, ocr, 'inventory-title', (380, 235, 645, 260), BLUE,
                      "EDIT FACILITIES (GAIA'S LANDING)", 'inventory')]
    tooltip_area = (650, 279, 910, 300)
    tooltip = (255, 255, 255) in set(image.crop(tooltip_area).getdata())
    if tooltip:
        elements.append(glyph(image, ocr, 'edit-tooltip', tooltip_area, {(255, 255, 255)},
                              'EDIT: EDIT THIS BASE WHEN CREATING A SCENARIO', 'inventory'))
    for index, name in enumerate(editor_paint.NAMES):
        top = 269 + index * 19
        active = image.getpixel((740, top + 7)) in editor_paint.base.edit.editor.SELECTED
        if active != (index == (5 if selected else 0)):
            raise VisionError(f'Original Facility Editor focus differs at {name}')
        identity = f'facility-{index}'
        status = 'PRESENT' if index == 0 or (index == 5 and installed) else 'NOT AVAILABLE'
        elements.extend((
            control(image, identity, name, (124, top, 876, top + 18), 'inventory', active),
            glyph(image, ocr, f'{identity}-name', (130, top + 2, 650, top + 16), {(0, 0, 0)},
                  name, identity, {1: "CHILDREN'S CRECHE", 6: 'ENERAY BANK'}.get(index)),
        ))
        if not (tooltip and index < 2):
            elements.append(glyph(image, ocr, f'{identity}-status', (760, top + 2, 875, top + 16),
                                  {(0, 0, 0)}, status, identity))
    for identity, area, ink in (
        ('toggle', (123, 507, 510, 534), (282, 511, 354, 530)),
        ('done', (512, 507, 898, 534), (672, 511, 733, 530)),
    ):
        elements.extend((control(image, identity, identity.upper(), area, 'inventory'),
                         glyph(image, ocr, f'{identity}-label', ink, {(0, 0, 0)}, identity.upper(), identity)))
    for identity, area in (
        ('scroll-up', (876, 272, 895, 288)), ('scroll-track', (876, 291, 895, 475)),
        ('scroll-down', (876, 477, 895, 493)),
    ):
        if tooltip and identity == 'scroll-up':
            area = (876, 272, 895, 282)
        pieces = editor_paint.SCROLL | ({(0, 0, 0)} if identity == 'scroll-track' else set())
        elements.append(element(identity, 'control', identity, bounds(image, area, pieces), 'painted-control', 'inventory'))
    return {'recreation_commons_installed': installed, 'elements': elements}


def city_paint(image, ocr):
    result = city.city_elements(image, ocr, "Gaia's Landing")
    result['installed_facility'] = glyph(image, ocr, 'recreation-commons', (715, 138, 846, 152),
                                        editor_paint.FACILITY_INK, TARGET, 'facilities-pane')
    result['elements']['edit-base'] = control(image, 'edit-base', 'EDIT BASE', (713, 292, 848, 321), 'facilities-pane')
    return result


def map_paint(image, ocr):
    return {'elements': [glyph(image, ocr, 'map-base-label', (478, 327, 598, 344), {(16, 228, 0)},
                               "GAIA'S LANDING"),
                         element('turn-complete', 'button', 'Turn Complete',
                                 bounds(image, (781, 570, 1016, 596), {(228, 104, 24)}),
                                 'painted-control'),
                         element('map-menu', 'button', 'Menu', bounds(image, (6, 526, 131, 548),
                                 {(228, 104, 24)}), 'painted-control')]}


def read_state(driver):
    world = original.native(driver)
    identities = original.Identity(world).state(world, 'core')
    for base, raw in zip(identities['bases'], world['bases'], strict=True):
        base['native_slot'] = raw['runtime_id']
    return {'world': world, 'accounts': maintenance.read_maintenance_state(driver, identities),
            'editor': editor.read_native(driver, world)}


def sample(driver, vision, path, read_paint):
    deadline = time.monotonic() + 30
    previous, error = None, None
    while time.monotonic() < deadline:
        driver.snapshot(path)
        state = read_state(driver)
        try:
            with vision.Image.open(path) as png:
                image = png.convert('RGB')
            if image.size != SIZE:
                raise ProtocolError('Original facility budget viewport differs')
            paint = read_paint(image, vision.vision, state)
        except VisionError as fault:
            error, previous = fault, None
            time.sleep(.25)
            continue
        point = {'id': path.stem, 'state': state, 'paint': paint}
        if point == previous:
            return point
        previous = point
        time.sleep(.25)
    raise VisionError(f'Original maintenance evidence {path.stem} did not settle: {error}')


def clicks(driver, *positions):
    for position in positions:
        driver.click(*position)
        time.sleep(.25)


def move_away(driver):
    subprocess.run(['xdotool', 'mousemove', '10', '10'], env=driver.env, check=True, timeout=10)
    time.sleep(.25)


def validate_result(output, baseline):
    trace = {row['id']: row for row in output['trace']}
    first, quoted, held, advanced, paid, closed = (trace[name]['state'] for name in (
        'stock-budget', 'quoted-budget', 'hold-ready', 'ordinary-new-year', 'paid-budget', 'report-closed'))
    for name, state, control_name in (('opening', first, 'first-budget'), ('next year', advanced, 'second-budget')):
        stock = baseline[control_name]
        if state['world'] != stock['world']:
            raise ProtocolError(f'Original maintenance fixture changed the complete native world at {name}')
        reserves = {owner.removeprefix('player:'): ledger['credits']
                    for owner, ledger in state['accounts']['treasuries'].items()}
        expected = deepcopy(stock['reserves'])
        if control_name == 'second-budget':
            expected['1'] -= 1
        if reserves != expected:
            raise ProtocolError(f'Original maintenance credits differ from the stock control at {name}')
    installed = deepcopy(first['accounts']['installed_facilities'])
    gaia = 'base:player:1:19:67:0'
    installed[gaia].append(6)
    for name in ('facility-installed', 'city-with-facility', 'editor-off', 'quoted-budget',
                 'hold-ready', 'ordinary-new-year', 'paid-budget', 'report-closed'):
        if trace[name]['state']['accounts']['installed_facilities'] != installed:
            raise ProtocolError(f'Original facility inventory differs at {name}')
    for name in ('editor-warning', 'facility-unselected', 'facility-selected'):
        if trace[name]['state']['accounts'] != first['accounts']:
            raise ProtocolError(f'Original preparation changed accounts at {name}')
    for name in ('facility-installed', 'city-with-facility', 'editor-off', 'quoted-budget'):
        if trace[name]['state']['world'] != first['world']:
            raise ProtocolError(f'Original editor preparation changed native actors or projects at {name}')
    account = 'player:1'
    starting = first['accounts']['treasuries'][account]
    settled = advanced['accounts']['treasuries'][account]
    if quoted['accounts']['treasuries'] != first['accounts']['treasuries'] or held['accounts']['treasuries'] != quoted['accounts']['treasuries']:
        raise ProtocolError('Original budget quote or Hold charged the fee')
    if (starting['credits'], settled['credits'], starting['facility_maintenance'], settled['facility_maintenance']) != (11, 11, 0, 1):
        raise ProtocolError(f'Original native human maintenance accounting differs: {starting}, {settled}')
    if closed != advanced or paid != advanced:
        raise ProtocolError('Original report navigation changed the settled year')


def capture(driver, observer, vision, directory, case, baseline):
    maps = driver.work / 'game/maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.lower() == '.mp':
            path.unlink()
    map_data = original.base.arid_map()
    (maps / 'PLANET.MP').write_bytes(map_data)
    original.setup(driver, observer, vision, directory, case['input']['seed'])
    points = []

    def record(name, read_paint):
        points.append(sample(driver, vision, directory / f'{name}.png', read_paint))
        (directory / 'maintenance-progress.json').write_text(json.dumps(points, indent=2) + '\n')

    def take_budget(name, installed):
        clicks(driver, *BUDGET_ROUTE)
        record(name, lambda image, ocr, state: budget(image, ocr, state, installed))
        clicks(driver, (635, 520))

    def keyboard(key):
        original.base.raw_key(driver, key)
        time.sleep(.3)

    take_budget('stock-budget', False)
    keyboard('ctrl+k')
    record('editor-warning', lambda image, ocr, state: warning(image, ocr))
    clicks(driver, (231, 372), (511, 403))
    subprocess.run(['xdotool', 'mousemove', '532', '306', 'click', '--repeat', '2', '--delay', '80', '1',
                    'mousemove', '10', '10'], env=driver.env, check=True, timeout=10)
    time.sleep(.35)
    clicks(driver, (779, 306), (599, 519))
    move_away(driver)
    record('facility-unselected', lambda image, ocr, state: inventory(image, ocr, False, False))
    clicks(driver, (260, 373))
    move_away(driver)
    record('facility-selected', lambda image, ocr, state: inventory(image, ocr, True, False))
    clicks(driver, (320, 520))
    move_away(driver)
    record('facility-installed', lambda image, ocr, state: inventory(image, ocr, True, True))
    clicks(driver, (705, 520))
    record('city-with-facility', lambda image, ocr, state: city_paint(image, ocr))
    clicks(driver, (650, 524))
    keyboard('ctrl+k')
    record('editor-off', lambda image, ocr, state: map_paint(image, ocr))
    take_budget('quoted-budget', True)
    original.timing.hold_units(driver)
    record('hold-ready', lambda image, ocr, state: map_paint(image, ocr))
    energy.opening.next_turn(driver, vision, directory, 'advance', 2)
    record('ordinary-new-year', lambda image, ocr, state: map_paint(image, ocr))
    take_budget('paid-budget', True)
    record('report-closed', lambda image, ocr, state: map_paint(image, ocr))
    output = {'space': spatial.VIEWPORT_SPACE, 'size': list(SIZE), 'trace': points}
    if [point['id'] for point in points] != case['input']['checkpoints']:
        raise ProtocolError('Original maintenance checkpoints differ from the declared input')
    validate_result(output, baseline)
    return output, sha256(map_data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original human facility maintenance case')
    case, = request['cases']
    baseline = validate_observations(read_json(CONTROL), read_json(energy.CASES))[case['input']['stock_control']]
    baseline = {point['id']: point for point in baseline['trace']}
    adapter_hash = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original maintenance evidence: {directory}', file=sys.stderr, flush=True)
    with ExitStack() as cleanup:
        observer = original.base.FactionVision()
        cleanup.callback(observer.vision.close)
        vision = original.transport.base.ContextVision()
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        output, map_hash = capture(driver, observer, vision, directory, case, baseline)
        metadata = dict(driver.metadata, contract=case['algorithm'], adapter_sha256=adapter_hash, map_sha256=map_hash,
                        stock_control_sha256=sha256(CONTROL.read_bytes()).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
    if fingerprint() != adapter_hash:
        raise ProtocolError('Original maintenance recorder changed during capture')
    write_response(metadata, [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
