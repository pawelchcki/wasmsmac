#!/usr/bin/env python3
"""Measure original TRACE930 Children of Earth Hab Complex through growth."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_city_growth_original as city_growth
from state_trace import sunspot_commlink_quit_replay_original as route
from state_trace import t930_children_of_earth_hab_complex_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
orbital = route.orbital
aero, hab = orbital.aero, orbital.aero.earth.hab
original, prior, campaign = route.original, route.prior, route.campaign
paint, city, rover = route.paint, route.city, route.rover
HAB = 24
NAME = 'Children of Earth'
GROWTH_INK = (68, 100, 160)
FACILITY_INK = (59, 111, 128)
HUD_GREEN = (116, 156, 56)


def fingerprint():
    result = sha256(route.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__), Path(city_growth.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def inputs(folder, fixture):
    source_fixture = read_json(route.CASES)['cases'][0]['input']
    baseline = fixture['primary_worlds']['MY3031']
    if any(fixture[key] != source_fixture[key] for key in ('save', 'source_seal', 'campaign')) or baseline != source_fixture['source_at_save']:
        raise ProtocolError('Original TRACE930 primary save source differs from the verified baseline')
    save, session, source, _ = route.source_inputs(folder, source_fixture)
    seal = fixture['primary_followup_seal']
    files = read_json(prior.private_source(folder / seal['name'], seal['sha256']))['files']

    def sealed(pin):
        if files[pin['name']]['sha256'] != pin['sha256']:
            raise ProtocolError('Original Hab Complex comparison source differs from its seal')
        return read_json(prior.private_source(folder / pin['name'], pin['sha256']))

    audit = sealed(fixture['primary_audit'])
    worlds = {key: sealed(pin)['state'] for key, pin in fixture['primary_worlds'].items()}
    if (files[save.name]['sha256'] != fixture['save']['sha256'] or worlds['MY3031'] != source or
            audit['capital_slot'] != fixture['city']['native_slot'] or audit['tile'] != fixture['city']['tile_xy'] or
            [world['native']['turn'] for world in worlds.values()] != [year - 2100 for year in fixture['years']]):
        raise ProtocolError('Original Hab Complex source identity or chronology differs')
    return save, session, worlds, audit


def city_view(image, vision, phase):
    items, _ = aero.city_paint(image, vision)
    items.extend(city.control(image, vision, 'hurry', 'HURRY', (137, 734, 239, 759), (155, 737, 221, 754)))
    installed = phase in ('installed', 'grown')
    encountered = [('energy-bank', 'ENERGY BANK', (716, 179, 847, 194)),
                   ('aerospace', 'AEROSPACE COMPLEX', (716, 209 if installed else 194, 848, 225 if installed else 210))]
    if installed:
        encountered.append(('installed-hab', 'HAB COMPLEX', (716, 194, 848, 210)))
    for key, text, area in encountered:
        items.append(prior.glyph(image, vision, key, area, FACILITY_INK, text))
    platter = (10, 637, 136, 655)
    project = 'RECON TANK' if phase == 'initial' else 'STOCKPILE' if installed else 'HAB COMPLEX'
    items.append(prior.glyph(image, vision, 'production-label', platter, (53, 61, 115) if phase == 'initial' else (235, 235, 235), project))
    growth_region = (202, 226, 290, 245)
    growth = paint.text(image, growth_region, GROWTH_INK, vision.vision)
    if not re.fullmatch(r'GROWTH: \d+ TURNS?', growth):
        raise VisionError(f'Original city Growth timer has not settled: {growth!r}')
    items.append(paint.element('growth-timer', 'text', growth, paint.bounds(image, growth_region, {GROWTH_INK}), 'glyph-pixels'))
    intake_box = (454, 331, 511, 348)
    intake = paint.text(image, intake_box, HUD_GREEN, vision.vision)
    if not re.fullmatch(r'\d{3}\s*-\s*\d{3}', intake):
        raise VisionError(f'Original city nutrient intake and use are unclear: {intake!r}')
    items.append(paint.element('nutrient-in-out', 'text', intake, paint.bounds(image, intake_box, {HUD_GREEN}), 'glyph-pixels'))
    return items, {'painted_growth_timer': growth, 'painted_nutrient_intake_use': [int(x) for x in re.findall(r'\d+', intake)]}


def completion(image, vision, focus):
    items = hab.capital_notice(image, vision, 'OPERATIONS DIRECTOR', 'CHILDREN OF EARTH BUILDS HAB COMPLEX.')
    if [row['id'] for row in items if row.get('selected')] != [focus]:
        raise VisionError('Original Hab Complex completion choice has not settled')
    bounds = paint.bounds(image, (181, 470, 511, 495), paint.spatial.CONTROL_FILL)
    items.append(paint.element('popup-control', 'button', 'Don’t Show As Popup', bounds, 'painted-control'))
    return items, {'notice_focus': focus}


def build_notice(image, vision):
    formats = ((293, 311, 422, 'near'), (456, 476, 488, 'project'))
    for y, bottom, ok, kind in formats:
        body = (382, y - 3, 845, bottom + 1)
        try:
            text = paint.text(image, body, paint.BLUE, vision.vision)
        except VisionError:
            continue
        match = re.fullmatch(r'(.+) \(HIVE\) BUILDS (.+)\.', text)
        if not match:
            continue
        items = [paint.element('notice', 'text', text, paint.bounds(image, body, {paint.BLUE}), 'glyph-pixels')]
        items.extend(city.control(image, vision, 'ok', 'OK', (179, ok - 4, 845, ok + 24), (486, ok + 2, 539, ok + 18)))
        return items, {'notice_style': kind, 'aisite': match[1], 'ai_project': match[2]}, [511, ok + 10]
    raise VisionError('Original one-button Hive completion notice is unavailable')


class Trace(orbital.Trace):
    def __init__(self, path, fixture, reader, worlds):
        super().__init__(path, fixture, worlds, {}, reader)
        self.events = []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        aero.shared.validate_world(aero.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        target = self.fixture['city']
        capital, = (row for row in raw['bases'] if row['owner'] == 1 and [row['x'], row['y']] == target['tile_xy'])
        slot = capital['runtime_id']
        queue, = (row for row in world['queues'] if row['base_slot'] == slot)
        state = aero.city_state(driver, capital, queue)
        if state['name'] != target['name'] or slot != target['native_slot']:
            raise ProtocolError('Original Hab Complex city identity differs')
        with closing(original.NativeMemory(driver)) as memory:
            if prior.opening.project_name(memory, -HAB) != original.token('Hab Complex'):
                raise ProtocolError('Original Hab Complex facility ID differs')
            offsets = city_growth.read_tile_offsets(memory)
        if offsets[0] != (0, 0) or len(set(offsets)) != 21:
            raise ProtocolError('Original city work offsets are invalid')
        tiles = aero.route.tile_rows(world)
        worked = []
        for bit, (dx, dy) in enumerate(offsets):
            if capital['worked_mask'] & (1 << bit):
                loc = ((capital['x'] + dx) % raw['map']['width'], capital['y'] + dy)
                worked.append({'bit': bit, 'tile_xy': list(loc), **tiles[loc]})
        dust, intakes = aero.route.dust.native_values(driver, raw)
        city_intake, = (row for row in intakes if row['native_slot'] == slot)
        credits = city.energy.balances(driver)
        camera = rover.map_camera.camera(driver)
        projects = aero.route.projects.projects.project_registry(driver)
        roster, _ = aero.route.census.city_roster(driver, raw)
        if controller.raw() != raw or city.energy.balances(driver) != credits:
            raise VisionError('Original Hab Complex checkpoint has not settled')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'city': state,
                 'worked_mask': capital['worked_mask'], 'doctor_codes': capital['doctor_codes'], 'worked_tiles': worked,
                 'city_intake': city_intake, 'dust_word': dust, 'faction_credits': credits,
                 'research': aero.route.route.research.research_rows(raw), 'project_registry_locations': list(projects),
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])}, 'city_sites': roster,
                 'locations': {'elements': elements}, **details}
        if 'aisite' in point:
            builder, = (row for row in roster if row['owner_slot'] == 2 and row['name'].upper() == point['aisite'])
            point['ai_builder'] = builder
            point['ai_builder_queue'] = next(row for row in world['queues'] if row['base_slot'] == builder['native_slot'])
        raw_point = {'state': world, 'point': point, 'all_city_intakes': intakes}
        if key in self.primary_worlds:
            reference = self.primary_worlds[key]
            raw_point['uninterrupted_comparison'] = aero.shared.comparison(aero.shared.comparable_world(reference), aero.shared.comparable_world(world))
            raw_point['uninterrupted_changed_tiles'] = aero.shared.changed_tiles(reference['world_tiles'], world['world_tiles'])
        campaign.write_json(self.path / f'{key}.private.json', raw_point)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def locate_city(self, driver, map_point, name, phase):
        self.open_capital(driver, map_point, name + '-located')
        for point in (map_point, self.trace[-1]):
            point['pointer_input'] = point.pop('input')
        return self.measured(driver, name, lambda image: city_view(image, self, phase))

    def advance(self, driver, start, target):
        if start['modal'] != 0 or start['selection'] != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original Hab Complex needs its settled idle map before ordinary Turn Complete')
        orbital.pointer(driver, start, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = campaign.Campaign(driver, self, self.path, self.path)
        frame = self.path / f'advance-{target}-poll.png'
        deadline, pending, stable = time.monotonic() + 85, None, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.28)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original Hab Complex advanced beyond its bounded next turn')
            if modal:
                pending = pending or time.monotonic()
                image = prior.screenshot(frame, self)
                try:
                    items, details = completion(image, self, 'zoom')
                    key, ack = 'capital-completion', None
                except VisionError:
                    try:
                        items, details, ack = build_notice(image, self)
                        key = f'hive-notice-{len(self.events) + 1}'
                    except VisionError:
                        if time.monotonic() - pending > 6:
                            key = f'unknown-pending-{target}'
                            shutil.copyfile(frame, self.path / f'{key}.png')
                            self.record(driver, key, [], {'toward_native_turn': target})
                            return None
                        time.sleep(.28)
                        continue
                if key in self.events:
                    raise ProtocolError('Original Hab Complex notice repeated without its expected dismissal')
                shutil.copyfile(frame, self.path / f'{key}.png')
                point = self.record(driver, key, items, {'toward_native_turn': target, **details})
                self.events.append(key)
                if ack is None:
                    if HAB not in point['city']['facilities']:
                        raise ProtocolError('Original Hab Complex notice lacks installed facility 24')
                    orbital.pointer(driver, point, 'proceed', (510, 452))
                    focused = self.measured(driver, 'completion-proceed', lambda image: completion(image, self, 'proceed'))
                    orbital.pointer(driver, focused, 'ok', (676, 482))
                else:
                    orbital.pointer(driver, point, 'ok', ack)
                time.sleep(.45)
                stable, pending = None, None
            elif raw['turn'] == target:
                if raw == stable:
                    year = 2100 + target
                    return self.ready_map(driver, f'MY{year}', year, world_map=target in (932, 935))
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original Hab Complex next turn did not settle')


def run_route(driver, trace, fixture):
    point = trace.ready_map(driver, 'MY3031', 3031, world_map=True)
    start = trace.locate_city(driver, point, 'city-before', 'initial')
    before_queue = trace.worlds[-1]
    slot = fixture['city']['native_slot']
    if (start['city']['population'], HAB in start['city']['facilities']) != (7, False):
        raise ProtocolError('Original Hab Complex route requires the capped capital before production')
    orbital.pointer(driver, start, 'change', (187, 724))
    pick = trace.measured(driver, 'production-picker', lambda image: aero.measure_picker(driver, image, trace, slot))
    idx, = (i for i, row in enumerate(pick['catalogue']['options']) if (row['native_id'], row['label']) == (HAB, 'Hab Complex'))
    element, = (row for row in pick['locations']['elements'] if row['id'] == f'option-{idx}')
    left, top, right, bottom = element['bounds']
    orbital.pointer(driver, pick, f'option-{idx}', ((left + right) // 2, (top + bottom) // 2))
    pick = trace.measured(driver, 'hab-focused', lambda image: aero.measure_picker(driver, image, trace, slot, 'Hab Complex'))
    orbital.pointer(driver, pick, 'ok', (562, 515))
    queued = trace.measured(driver, 'hab-queued', lambda image: city_view(image, trace, 'queued'))
    baseline = deepcopy(aero.canonical_world(before_queue))
    for row in baseline['native']['bases']:
        if row['runtime_id'] == slot:
            row['project_id'] = -HAB
    for row in baseline['queues']:
        if row['base_slot'] == slot:
            row['project'] = -HAB
    if queued['city']['project'] != -HAB or baseline != aero.canonical_world(trace.worlds[-1]):
        raise ProtocolError('Original Hab Complex choice changed guarded state outside the capital project')
    orbital.pointer(driver, queued, 'hurry', (187, 743))
    quote = trace.measured(driver, 'hurry-quote', lambda image: hab.quote_view(image, trace, 0))
    terms = quote['quote']
    if not 0 < terms['cost'] <= terms['reserve'] or terms['reserve'] != quote['faction_credits']['player:1']:
        return 'unaffordable-or-unverified-quote'
    orbital.pointer(driver, quote, 'spend', (510, 408))
    choice = trace.measured(driver, 'hurry-selected', lambda image: hab.quote_view(image, trace, 1))
    if choice['quote'] != terms or aero.canonical_world(trace.worlds[-1]) != baseline:
        raise ProtocolError('Original Hurry selection altered guarded native state before confirmation')
    orbital.pointer(driver, choice, 'ok', (510, 460))
    paid = trace.measured(driver, 'hurry-paid', lambda image: city_view(image, trace, 'queued'))
    energy = terms['reserve'] - terms['cost']
    if paid['faction_credits']['player:1'] != energy or HAB in paid['city']['facilities'] or (
            aero.canonical_world(trace.worlds[-1]) != orbital.payment_world(baseline, slot, paid['city']['minerals'], energy)):
        raise ProtocolError('Original full Hab Complex payment differs outside the observed credit and mineral deltas')
    paid['key_input'] = {'key': 'Escape'}
    original.base.raw_key(driver, 'Escape')
    point = trace.ready_map(driver, 'preturn-paid', 3031)
    for year in fixture['years'][1:]:
        point = trace.advance(driver, point, year - 2100)
        if point is None:
            return 'unrelated-interruption'
        if year == 3032:
            if 'capital-completion' not in trace.events or HAB not in point['city']['facilities']:
                return 'completion-unobserved'
            displayed = trace.locate_city(driver, point, 'city-installed', 'installed')
            displayed['key_input'] = {'key': 'Escape'}
            original.base.raw_key(driver, 'Escape')
            point = trace.ready_map(driver, 'preturn-installed', year)
        if point['city']['population'] > start['city']['population']:
            trace.locate_city(driver, point, 'city-grown', 'grown')
            return 'city-grown'
    return 'growth-unobserved'


def capture(args, fixture, folder):
    save, session, worlds, audit = inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader, worlds)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE930 runtime differs from its source')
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
            raise ProtocolError('Original TRACE930 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != worlds['MY3031']['native']:
            raise ProtocolError('Original TRACE930 restored a different native world')
        end = run_route(driver, trace, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        unbroken = [{'native_turn': p['original']['native_turn'], 'project': p['original']['base']['project_id'],
                     'minerals': p['original']['base']['raw_minerals'], 'nutrients': p['original']['base']['raw_nutrients'],
                     'population': p['original']['base']['population'], 'energy': p['original']['faction_energy']['player:1']}
                    for p in audit['chronological_phases']]
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'end': end, 'uninterrupted': unbroken,
            'uninterrupted_new_worked_tile': audit['new_original_worked_tile']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 replay requires its owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE930 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Children of Earth Hab replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE930 Hab Complex observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=[case['input'][key] for key in ('source_seal', 'primary_followup_seal')])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
