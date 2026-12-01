#!/usr/bin/env python3
"""Observe original TRACE970 zero-reserve Robotic Assembly Plant recycling."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import t940_labs_allocation_original as labs
from state_trace import t940_oak_robotic_assembly_original as rocky
from state_trace import t960_maintenance_original as upkeep
from state_trace import t970_oak_sale_contract as contract
from ui import datalinks_locations_original as links
from ui import energy_banks_locations_original as budget
from ui.vision import VisionError

original, prior, campaign = rocky.original, rocky.prior, rocky.campaign
orbital, paint, city, rover = rocky.orbital, rocky.paint, rocky.city, rocky.rover
FACILITY = 19


def fingerprint():
    result = sha256(upkeep.fingerprint().encode())
    dependencies = (contract, rocky, labs, budget, links)
    for path in (SOURCE, contract.CASES, *(Path(module.__file__) for module in dependencies)):
        result.update(path.read_bytes())
    return result.hexdigest()


def sources(folder, fixture):
    pin = fixture['source_seal']
    manifest = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def sealed(name, digest):
        if manifest[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE970 input does not match the owner seal')
        return prior.private_source(folder / name, digest)

    pin, settings = (fixture[key] for key in ('save', 'campaign'))
    save = sealed(pin['name'], pin['sha256'])
    receipt = read_json(sealed('save-970.private.json', pin['receipt_sha256']))
    session = read_json(sealed('session.private.json', settings['session_sha256']))
    source, budget_audit, facilities = (read_json(sealed(fixture[key]['name'], fixture[key]['sha256']))
                                         for key in ('source_world', 'budget_witness', 'facilities_witness'))
    world = source['state']
    if (save.stat().st_size != pin['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != pin[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [970, 3071] or
            any(session[k] != settings[k] for k in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            world['native']['turn'] != pin['native_turn'] or
            world['all_faction_diplomacy']['relationships']['player:1']['energy'] != 0 or
            (len(world['native']['bases']), len(world['native']['units'])) != (40, 513) or
            budget_audit['native_turn'] != pin['native_turn'] or not facilities['bounded_endpoint_match']):
        raise ProtocolError('Original TRACE970 save, reserve or starting city witness differs')
    return save, session, world


def numbers(image, vision, region, colors):
    bounds = paint.bounds(image, region, colors)
    rgb = image.crop(bounds)
    mask = vision.vision.Image.new('L', rgb.size)
    mask.putdata([0 if pixel in colors else 255 for pixel in rgb.getdata()])
    mask = vision.vision.ImageOps.expand(mask, 6, 255)
    readings = [vision.vision.text(mask.resize((mask.width * scale, mask.height * scale),
                                              vision.vision.Image.Resampling.LANCZOS)).strip() for scale in (3, 4, 5, 6, 8)]
    return [int(value) for value in readings if re.fullmatch(r'-?\d+', value)], bounds


def budget_view(image, vision, expected_capital=None):
    title, bounds = budget.lab.text_from_palette(image, vision.vision, (560, 31, 793, 51), budget.BLUE, (4, 5, 6))
    if title not in ('CHILDREN OF EARTH BUDGET', 'RESPLENDENT OAK BUDGET') or (
            expected_capital and title != expected_capital):
        raise VisionError('Original Energy Banks city budget is not settled')
    items = [paint.element('budget-title', 'text', title, bounds, 'glyph-pixels')]
    for identity, area, expected in (('summary-title', (306, 33, 398, 50), 'SUMMARY'),
                                     ('expenditures-title', (39, 575, 210, 592), 'BASE EXPENDITURES'),
                                     ('maintenance-title', (820, 575, 981, 592), 'MAINTENANCE COSTS')):
        label, bounds = budget.lab.text_from_palette(image, vision.vision, area, budget.BLUE, (4, 5, 6))
        if label != expected:
            raise VisionError(f'Original Energy Banks {identity} differs: {label}')
        items.append(paint.element(identity, 'text', label, bounds, 'glyph-pixels'))
    for identity, area, palette in (('summary-pane', (192, 53, 513, 501), {(35, 59, 34)}),
                                    ('city-budget-pane', (513, 53, 832, 501), {(35, 59, 34)}),
                                    ('expenditures-pane', (4, 568, 242, 762), budget.FRAME),
                                    ('maintenance-pane', (781, 569, 1019, 763), budget.FRAME),
                                    ('report-frame', (188, 5, 836, 505), budget.FRAME),
                                    ('allocation-pane', (264, 578, 761, 680), budget.FRAME),
                                    ('navigation-frame', (243, 700, 765, 762), budget.FRAME)):
        items.append(paint.element(identity, 'pane', identity.replace('-', ' '), paint.bounds(image, area, palette), 'painted-frame'))
    items.extend(city.control(image, vision, 'close', 'CLOSE', (512, 508, 762, 534), (605, 511, 667, 529)))
    items.extend(city.control(image, vision, 'datalinks', 'DATALINKS', (262, 508, 512, 534), (339, 511, 437, 529)))
    for key, name, y in (('capital-budget', 'CHILDREN OF EARTH', 598), ('oak-budget', 'RESPLENDENT OAK', 615)):
        bounds = paint.bounds(image, (10, y, 237, y + 15), budget.BRIGHT | budget.DARK)
        ink, _ = budget.lab.text_from_palette(image, vision.vision, (10, y, 150, y + 15), budget.BRIGHT | budget.DARK, (4, 5, 6))
        if ink != name:
            raise VisionError('Original Energy Banks city row differs')
        items.append(paint.element(key, 'option', name, bounds, 'glyph-pixels', 'expenditures-pane',
                                   selected=title == name + ' BUDGET'))
    values = {}
    for key, area in (('reserves', (449, 58, 509, 76)), ('total-income', (449, 86, 509, 102)),
                      ('total-maintenance', (449, 101, 509, 117))):
        readings, bounds = numbers(image, vision, area, budget.BRIGHT)
        if key == 'reserves' and 0 in readings:
            x, y, right, bottom = bounds
            strokes = [sum(image.getpixel((col, row)) in budget.BRIGHT for col in range(x, right))
                       for row in range(y, bottom)]
            if right - x == 7 and strokes == [3, 2, 2, 2, 4, 2, 2, 2, 3]:
                readings = [0]
        if not readings or len(set(readings)) != 1:
            raise VisionError(f'Original Energy Banks {key} value is not legible: {readings}')
        values[key] = readings[0]
        items.append(paint.element(key, 'text', str(readings[0]), bounds, 'glyph-pixels', 'summary-pane'))
    facility_rows = []
    for index, box in enumerate(links.color_bands(image, (512, 50, 832, 500), budget.BRIGHT | budget.DARK,
                                                  minimum_width=6, gap=2)):
        label, bounds = budget.lab.text_from_palette(image, vision.vision, box, budget.BRIGHT | budget.DARK, (4, 5, 6))
        if label.startswith('TOTAL COST:'):
            found = re.fullmatch(r'TOTAL COST: (\d+)', label)
            if not found:
                raise VisionError('Original current-city cost line is illegible')
            values['city-cost'] = int(found[1])
        else:
            facility_rows.append(label)
        items.append(paint.element(f'budget-item-{index}', 'text', label, bounds, 'glyph-pixels', 'city-budget-pane'))
    if 'city-cost' not in values:
        raise VisionError('Original Energy Banks city-cost total is not shown')
    return items, {'budget_title': title, 'painted_budget': values, 'budget_facilities': facility_rows}


def sale_dialog(image, vision, phase, focus):
    market = phase == 'facility-menu'
    expected = 'FACILITY ROBOTIC ASSEMBLY PLANT' if market else 'OPERATIONS DIRECTOR'
    caption = (320, 233, 705, 277) if market else (389, 258, 648, 291)
    items = [prior.glyph(image, vision, 'sale-title', caption, paint.BLUE, expected)]
    if market:
        rows = (('never-mind', 'NEVER MIND.', 399), ('datalinks', 'CONSULT DATALINKS.', 421),
                ('scrap', 'SCRAP AND RECYCLE.', 443),
                ('scrap-all', 'SCRAP AND RECYCLE ROBOTIC ASSEMBLY PLANT AT ALL BASES.', 465))
        ok_top = 501
    else:
        rows = (('never-mind', 'NEVER MIND.', 427), ('scrap', 'SCRAP AND RECYCLE.', 449))
        ok_top = 479
    for identity, label, top in rows:
        selected = image.getpixel((792, top + 8)) in paint.SELECTED_FILL
        if selected != (identity == focus):
            raise VisionError(f'Original {phase} focus is different at {identity}')
        bounds = paint.bounds(image, (181, top, 842, top + 20), paint.spatial.CONTROL_FILL)
        items.extend((paint.element(identity, 'option', label, bounds, 'painted-control', selected=selected),
                      prior.glyph(image, vision, identity + '-label', (185, top + 2, 810, top + 18),
                                  paint.BLACK, label, parent=identity)))
    items.extend(city.control(image, vision, 'ok', 'OK', (180, ok_top, 843, ok_top + 20),
                              (480, ok_top + 2, 543, ok_top + 18)))
    art_top, body_bottom = (273, 373) if market else (294, 350)
    art_background = {(0, 0, 0), (13, 23, 36), (12, 12, 16), (49, 78, 44), (13, 18, 15)}
    items.append(paint.element('illustration', 'image', 'Panel illustration',
                               paint.spatial.measure_bounds(image, (178, art_top, 378, art_top + 120),
                                                            lambda pixel: pixel not in art_background),
                               'painted-icon'))
    items.append(paint.element('body-frame', 'frame', 'Dialog content',
                               paint.bounds(image, (380, art_top, 849, body_bottom), {(49, 78, 44)}),
                               'painted-frame'))
    result = {'sale_view': phase, 'sale_focus': focus}
    if not market:
        lines = links.color_bands(image, (383, 290, 848, 362), {paint.BLUE}, minimum_width=5, gap=2)
        clauses = [paint.text(image, box, paint.BLUE, vision.vision) for box in lines]
        match = re.fullmatch(r'[IL]F SCRAPPED AND RECYCLED, THE ROBOTIC ASSEMBLY PLANT WOULD '
                             r'INCREASE OUR ENERGY RESERVES BY (\d+) CREDITS\.', ' '.join(clauses))
        if not match:
            raise VisionError(f'Original single Robotic Assembly salvage quote is unverified: {clauses!r}')
        result['quoted_energy'] = int(match[1])
        items.extend(paint.element(f'quote-{i}', 'text', label, box, 'glyph-pixels')
                     for i, (box, label) in enumerate(zip(lines, clauses, strict=True), 1))
    return items, result


def click_center(driver, point, identity):
    left, top, right, bottom = next(e['bounds'] for e in point['locations']['elements'] if e['id'] == identity)
    orbital.pointer(driver, point, identity, ((left + right) // 2, (top + bottom) // 2))


class Trace(upkeep.Trace):
    show_oak = rocky.Trace.show_oak
    open_hq = labs.Trace.open_hq

    def record(self, driver, key, elements, details):
        point = super().record(driver, key, elements, details)
        world = self.worlds[-1]
        bases = {label: next(row for row in world['native']['bases']
                             if [row['x'], row['y']] == self.fixture[label]['tile_xy'] and row['owner'] == 1)
                 for label in ('city', 'capital')}
        actors = [dict(unit) for unit in world['native']['units'] if unit['owner'] == 1 or
                  (abs(unit['x'] - 4) <= 2 and abs(unit['y'] - 38) <= 2)]
        rover.production.read_home_bases(driver, actors)
        observations = {}
        with closing(original.NativeMemory(driver)) as memory:
            if prior.opening.project_name(memory, -FACILITY) != original.token('Robotic Assembly Plant'):
                raise ProtocolError('Original Robotic Assembly Plant identity differs')
            for label, base in bases.items():
                slot = base['runtime_id']
                queue, = (r for r in world['queues'] if r['base_slot'] == slot)
                state = rocky.aero.city_state(driver, base, queue)
                if state['name'] != self.fixture[label]['name']:
                    raise ProtocolError('Original Oak or capital native identity differs')
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                ore = rocky.resources.decode_base(memory.read(address, rover.production.BASE_STRIDE))
                observations[label] = {**state, 'mineral_fields': {k: ore[k] for k in rocky.ORE_FIELDS},
                                       'supported_units': [r['runtime_id'] for r in actors if r['owner'] == 1 and r['home_base_id'] == slot]}
        if 'painted_budget' in point and point['painted_budget']['reserves'] != point['faction_credits']['player:1']:
            raise ProtocolError('Original Energy Banks painted and native treasury readings differ')
        point.update(**observations, nearby_actors=[{'native_slot': r['runtime_id'], 'owner_slot': r['owner'],
                                                    'tile_xy': [r['x'], r['y']], 'home_base_slot': r['home_base_id'],
                                                    'design_id': r['prototype_id']}
                                                   for r in actors if abs(r['x'] - 4) <= 2 and abs(r['y'] - 38) <= 2])
        campaign.write_json(self.path / f'{key}.sale.private.json', {'cities': observations, 'nearby_actors': point['nearby_actors']})
        return point

    def show_budget(self, driver, point, phase):
        self.open_hq(driver, point, phase, 'ENERGY BANKS...')
        view = self.measured(driver, phase, lambda im: budget_view(im, self))
        if view['budget_title'] != 'RESPLENDENT OAK BUDGET':
            orbital.pointer(driver, view, 'oak-budget', (95, 622))
            view = self.measured(driver, phase + '-oak', lambda im: budget_view(im, self, 'RESPLENDENT OAK BUDGET'))
        orbital.pointer(driver, view, 'close', (636, 520))
        return self.ready_map(driver, phase + '-closed', 2100 + point['native_turn'], world_map=True)

    def confirmation(self, driver, point, name):
        click_center(driver, point, 'facility-robotic-assembly')
        menu = self.measured(driver, name + '-menu', lambda im: sale_dialog(im, self, 'facility-menu', 'never-mind'))
        click_center(driver, menu, 'scrap')
        focus = self.measured(driver, name + '-menu-scrap', lambda im: sale_dialog(im, self, 'facility-menu', 'scrap'))
        click_center(driver, focus, 'ok')
        return self.measured(driver, name + '-quote', lambda im: sale_dialog(im, self, 'quote', 'never-mind'))


def attest_sale(trace, before, canceled, sold):
    def evidence(point, suffix):
        return read_json(trace.path / f"{point['id']}{suffix}.private.json")

    world = evidence(before, '')['state']
    facilities = evidence(before, '.facilities')
    if world != evidence(canceled, '')['state'] or facilities != evidence(canceled, '.facilities'):
        raise ProtocolError('Original Never Mind changed the native world or city facility census')
    expected_world = deepcopy(world)
    expected_world['all_faction_diplomacy']['relationships']['player:1']['energy'] = sold['faction_credits']['player:1']
    expected_facilities = deepcopy(facilities)
    expected_facilities['treasuries']['player:1']['credits'] = sold['faction_credits']['player:1']
    city, = (row for row in expected_facilities['city_energy'] if row['tile_xy'] == before['city']['tile_xy'])
    city['facilities'].remove(FACILITY)
    if expected_world != evidence(sold, '')['state'] or expected_facilities != evidence(sold, '.facilities'):
        raise ProtocolError('Original same-year sale changed other sampled world or facility fields')
    if (sold['capital'] != before['capital'] or sold['nearby_actors'] != before['nearby_actors'] or
            sold['city']['supported_units'] != before['city']['supported_units']):
        raise ProtocolError('Original sale changed the capital or sampled city support assignments')
    sold['same_year_world_check'] = {
        'world_matches_except_gaian_credits': True,
        'all_city_energy_rows_match_except_oak_facility_19': True,
    }


def run_route(driver, trace):
    point = trace.ready_map(driver, 'MY3071', 3071, world_map=True)
    if point['faction_credits']['player:1'] != 0 or FACILITY not in point['city']['facilities']:
        raise ProtocolError('Original TRACE970 does not have the requested zero-reserve installed Oak facility')
    point = trace.show_budget(driver, point, 'before-budget')
    before = trace.show_oak(driver, point, 'oak-before', True)
    quote = trace.confirmation(driver, before, 'cancel')
    click_center(driver, quote, 'ok')
    canceled = trace.measured(driver, 'sale-canceled', lambda im: rocky.view(im, trace, True))
    if canceled['city'] != before['city'] or canceled['faction_credits'] != before['faction_credits']:
        raise ProtocolError('Original Never Mind changed native installation or credits')
    later = trace.confirmation(driver, canceled, 'sale')
    if later['quoted_energy'] != quote['quoted_energy']:
        raise ProtocolError('Original repeated single-site sale quote is not stable')
    click_center(driver, later, 'scrap')
    focus = trace.measured(driver, 'sale-focused', lambda im: sale_dialog(im, trace, 'quote', 'scrap'))
    click_center(driver, focus, 'ok')
    sold = trace.measured(driver, 'sale-confirmed', lambda im: rocky.view(im, trace, False))
    if FACILITY in sold['city']['facilities'] or sold['faction_credits']['player:1'] != quote['quoted_energy']:
        raise ProtocolError('Original Oak sale does not remove its bit and add the quoted funds')
    attest_sale(trace, before, canceled, sold)
    sold['key_input'] = {'key': 'Escape'}
    original.base.raw_key(driver, 'Escape')
    point = trace.ready_map(driver, 'sold-map', 3071, world_map=True)
    point = trace.show_budget(driver, point, 'after-budget')
    point = trace.advance_one(driver, point, 972)
    if not point:
        return 'first-unrecognized-modal'
    trace.show_budget(driver, point, 'next-budget')
    return 'settled-after-sale'


def capture(args, fixture, folder):
    save, session, source = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE970 runtime differs from its sealed source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE970 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE970 restored a different native world')
        end = run_route(driver, trace)
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'end': end}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(contract.CASES)
    if args.inputs.stat().st_mode & 0o077 or (not args.pilot and load_request() != probe_request(suite)):
        raise ProtocolError('Original TRACE970 sale requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE970 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE970 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE970 facility sale: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE970 sale reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
