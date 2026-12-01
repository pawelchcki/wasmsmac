#!/usr/bin/env python3
"""Measure original TRACE940 Resplendent Oak Robotic Assembly Plant."""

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
from state_trace import ai_city_growth_contract as resources
from state_trace import t930_children_of_earth_hab_complex_original as route
from state_trace import t940_oak_robotic_assembly_contract as contract
from ui.vision import VisionError

CASES, ORE_FIELDS = contract.CASES, contract.MINERAL_FIELDS
orbital, aero, hab = route.orbital, route.aero, route.hab
original, prior, campaign = route.original, route.prior, route.campaign
paint, city, rover = route.paint, route.city, route.rover
FACILITY = 19
PROJECT = 'Robotic Assembly Plant'
FACILITIES = ('RECYCLING TANKS', 'RECREATION COMMONS', 'HOLOGRAM THEATRE', 'ROBOTIC ASSEMBLY', 'HAB COMPLEX')


def fingerprint():
    result = sha256(route.fingerprint().encode())
    for path in (SOURCE, CASES, Path(resources.__file__), Path(contract.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def source_inputs(folder, fixture):
    pin = fixture['source_seal']
    seal = read_json(prior.private_source(folder / pin['name'], pin['sha256']))['files']

    def checked(name, digest, sealed=False):
        if sealed and seal[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE940 fixture differs from its sealed file')
        return prior.private_source(folder / name, digest)

    pin, settings = (fixture[key] for key in ('save', 'campaign'))
    save = checked(pin['name'], pin['sha256'], True)
    receipt = read_json(checked('save-940.private.json', pin['receipt_sha256'], True))
    session = read_json(checked('session.private.json', settings['session_sha256'], True))
    worlds = {key: read_json(checked(row['name'], row['sha256'], key == 'MY3041'))['state']
              for key, row in fixture['primary_worlds'].items()}
    followup, end = [read_json(checked(fixture[key]['name'], fixture[key]['sha256']))
                     for key in ('primary_audit', 'primary_persistence')]
    if (save.stat().st_size != pin['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != pin[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [940, 3041] or
            any(session[key] != settings[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            [world['native']['turn'] for world in worlds.values()] != [year - 2100 for year in fixture['years']] or
            (followup['oak_slot'], followup['tile'], end['native_turn']) != (40, [4, 38], 943)):
        raise ProtocolError('Original TRACE940 save or primary Robotic Assembly witness differs')
    return save, session, worlds, followup, end


def view(image, vision, installed=False):
    items = [prior.glyph(image, vision, 'city-title', (310, 584, 718, 619), (16, 228, 0), 'RESPLENDENT OAK')]
    for key, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, key, key.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'city-ok', 'OK', (528, 511, 771, 537), (634, 518, 674, 532)))
    for label, region in (('production-pane', (4, 567, 136, 762)), ('queue-pane', (139, 570, 242, 713)),
                          ('facilities-pane', (709, 96, 850, 324))):
        items.append(paint.element(label, 'pane', label.replace('-', ' '),
                                   paint.bounds(image, region, {aero.picker.city.OUTLINE}), 'painted-frame'))
    labels = FACILITIES if installed else (*FACILITIES[:3], FACILITIES[-1])
    for index, label in enumerate(labels):
        top = 125 + 14 * index
        items.append(prior.glyph(image, vision, 'facility-' + label.lower().replace(' ', '-'), (714, top, 845, top + 13),
                                 route.FACILITY_INK, label, parent='facilities-pane'))
    minerals = (449, 352, 513, 369)
    surplus = (712, 352, 766, 369)
    items.append(prior.glyph(image, vision, 'minerals-title', (315, 350, 442, 370), (144, 184, 228), 'MINERALS'))
    intake = paint.text(image, minerals, (144, 184, 228), vision.vision)
    if not re.fullmatch(r'\d{3}\s*-\s*\d{3}', intake):
        raise VisionError(f'Original Oak mineral intake/use is unclear: {intake!r}')
    color = (176, 212, 235) if (176, 212, 235) in image.crop(surplus).getdata() else (232, 212, 140)
    extra = paint.text(image, surplus, color, vision.vision)
    if not re.fullmatch(r'=\s*\+\d{3}\*?', extra):
        raise VisionError(f'Original Oak mineral surplus is unclear: {extra!r}')
    for identity, area, ink, label in (('minerals-in-use', minerals, (144, 184, 228), intake),
                                       ('mineral-surplus', surplus, color, extra)):
        items.append(paint.element(identity, 'text', label, paint.bounds(image, area, {ink}), 'glyph-pixels'))
    first, cost = (int(value) for value in re.findall(r'\d+', intake))
    return items, {'painted_minerals': {'intake': first, 'used': cost, 'surplus': int(re.search(r'\d+', extra)[0])}}


def quote_view(image, vision, focus):
    items = [prior.glyph(image, vision, 'title', (395, 296, 634, 321), paint.BLUE, 'OPERATIONS DIRECTOR')]
    first, second = (208, 323, 816, 345), (208, 345, 816, 369)
    line, tail = (paint.text(image, box, paint.BLUE, vision.vision) for box in (first, second))
    terms = re.fullmatch(r'RESPLENDENT OAK CAN COMPLETE ROBOTIC ASSEMBLY PLANT RAPIDLY AT AN ENERGY COST OF '
                         r'(\d+)\. WE HAVE (\d+) ENERGY CREDITS IN RESERVE\.', f'{line} {tail}')
    if not terms:
        raise VisionError(f'Original Oak Hurry quote is unavailable: {(line, tail)!r}')
    for index, (area, text) in enumerate(((first, line), (second, tail)), 1):
        items.append(paint.element(f'quote-{index}', 'text', text, paint.bounds(image, area, {paint.BLUE}), 'glyph-pixels'))
    for index, (key, label) in enumerate((('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {terms[1]} ENERGY CREDITS.'),
                                          ('partial', 'MAKE PARTIAL PAYMENT.'))):
        y = 376 + index * 22
        selected = image.getpixel((800, y + 8)) in city.locator.SELECTED
        if selected != (index == focus):
            raise VisionError('Original Oak Hurry focus has not settled')
        items.extend(city.control(image, vision, key, label, (210, y, 812, y + 22), (216, y + 2, 480, y + 19), selected=selected))
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': int(terms[1]), 'reserve': int(terms[2])}}


def completion(image, vision, focus):
    items = hab.capital_notice(image, vision, 'OPERATIONS DIRECTOR', 'RESPLENDENT OAK BUILDS ROBOTIC ASSEMBLY PLANT.')
    if [row['id'] for row in items if row.get('selected')] != [focus]:
        raise VisionError('Original Oak facility completion focus has not settled')
    bounds = paint.bounds(image, (181, 470, 511, 495), paint.spatial.CONTROL_FILL)
    items.append(paint.element('popup-control', 'button', 'Don’t Show As Popup', bounds, 'painted-control'))
    return items, {'notice_focus': focus}


class Trace(orbital.Trace):
    def __init__(self, path, fixture, reader, worlds):
        super().__init__(path, fixture, worlds, {}, reader)
        self.events = []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        aero.shared.validate_world(aero.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        settlements = {}
        with closing(original.NativeMemory(driver)) as memory:
            if prior.opening.project_name(memory, -FACILITY) != original.token(PROJECT):
                raise ProtocolError('Original Robotic Assembly Plant ID differs')
            for label in ('city', 'capital'):
                target = self.fixture[label]
                base, = (row for row in raw['bases'] if row['owner'] == 1 and [row['x'], row['y']] == target['tile_xy'])
                slot = base['runtime_id']
                queue, = (row for row in world['queues'] if row['base_slot'] == slot)
                state = aero.city_state(driver, base, queue)
                if (state['name'], slot) != (target['name'], target['native_slot']):
                    raise ProtocolError('Original Oak or capital identity differs')
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                mineral = resources.decode_base(memory.read(address, rover.production.BASE_STRIDE))
                if (mineral['minerals_stored'], mineral['mask']) != (queue['minerals'], base['worked_mask']):
                    raise ProtocolError('Original Oak/Capital mineral counters or worked mask disagree with the census')
                settlements[label] = {**state, 'worked_mask': base['worked_mask'], 'doctor_codes': base['doctor_codes'],
                                      'mineral_fields': {name: mineral[name] for name in ORE_FIELDS}}
        dust, intakes = aero.route.dust.native_values(driver, raw)
        roster, _ = aero.route.census.city_roster(driver, raw)
        credits, camera = city.energy.balances(driver), rover.map_camera.camera(driver)
        projects = aero.route.projects.projects.project_registry(driver)
        if controller.raw() != raw or city.energy.balances(driver) != credits:
            raise VisionError('Original Oak native state has not settled')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], **settlements,
                 'dust_word': dust, 'faction_credits': credits, 'research': aero.route.route.research.research_rows(raw),
                 'project_registry_locations': list(projects), 'city_sites': roster,
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])}, 'locations': {'elements': elements}, **details}
        if 'aisite' in point:
            builder, = (row for row in roster if row['owner_slot'] == 2 and row['name'].upper() == point['aisite'])
            point['ai_builder'] = builder
            point['ai_builder_queue'] = next(row for row in world['queues'] if row['base_slot'] == builder['native_slot'])
        private_point = {'state': world, 'point': point, 'all_city_intakes': intakes}
        if key in self.primary_worlds:
            primary = self.primary_worlds[key]
            private_point['uninterrupted_comparison'] = aero.shared.comparison(aero.shared.comparable_world(primary), aero.shared.comparable_world(world))
            private_point['uninterrupted_changed_tiles'] = aero.shared.changed_tiles(primary['world_tiles'], world['world_tiles'])
        campaign.write_json(self.path / f'{key}.private.json', private_point)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def show_oak(self, driver, point, phase, installed=False):
        orbital.pointer(driver, point, 'world-map', (800, 657))
        target = self.fixture['city']['tile_xy']
        year = point['native_turn'] + 2100

        def locate(image):
            items, _ = aero.earth.map_view(image, self, year)
            center = aero.fungus.capital.projected_point(rover.map_camera.camera(driver), target, self.fixture['campaign']['width'])
            x, y = center
            if not (69 <= x < image.width - 69 and 0 <= y < 480):
                raise VisionError('Original minimap viewport does not expose Oak')
            label = prior.glyph(image, self, 'oak-label', (x - 57, y + 17, x + 57, y + 29), aero.MAP_GREEN, 'RESPLENDENT OAK')
            return [*items, label], {'oak_center_xy': [x, y]}

        located = self.measured(driver, phase + '-located', locate)
        center = located['oak_center_xy']
        left, top, right, _ = next(item['bounds'] for item in located['locations']['elements'] if item['id'] == 'oak-label')
        if not (left <= center[0] < right and 0 <= top - center[1] < 55):
            raise VisionError('Original Oak glyph and camera-derived tile center do not agree')
        driver.click(*center)
        located['pointer_input'] = {'click_viewport_point': center, 'target_tile_xy': target}
        return self.measured(driver, phase, lambda image: view(image, self, installed))

    def advance(self, driver, point, target):
        if point['modal'] != 0 or point['selection'] != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original Oak route needs a settled idle map for Turn Complete')
        orbital.pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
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
                raise ProtocolError('Original Oak advanced beyond its bounded next turn')
            if modal:
                pending = pending or time.monotonic()
                image = prior.screenshot(frame, self)
                try:
                    items, details = completion(image, self, 'zoom')
                    key, ack = 'oak-completion', None
                except VisionError:
                    try:
                        items, details, ack = route.build_notice(image, self)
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
                    raise ProtocolError('Original Oak completion notice stayed open after its control')
                shutil.copyfile(frame, self.path / f'{key}.png')
                current = self.record(driver, key, items, {'toward_native_turn': target, **details})
                self.events.append(key)
                if ack is None:
                    if FACILITY not in current['city']['facilities']:
                        raise ProtocolError('Original Oak facility is absent during the actual completion notice')
                    orbital.pointer(driver, current, 'proceed', (510, 452))
                    focus = self.measured(driver, 'completion-proceed', lambda image: completion(image, self, 'proceed'))
                    orbital.pointer(driver, focus, 'ok', (676, 482))
                else:
                    orbital.pointer(driver, current, 'ok', ack)
                time.sleep(.45)
                stable, pending = None, None
            elif raw['turn'] == target:
                if raw == stable:
                    year = 2100 + target
                    return self.ready_map(driver, f'MY{year}', year, world_map=True)
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original Oak next turn did not settle')


def run_route(driver, trace, fixture):
    point = trace.ready_map(driver, 'MY3041', 3041, world_map=True)
    before = trace.show_oak(driver, point, 'oak-before')
    before_queue = trace.worlds[-1]
    slot = fixture['city']['native_slot']
    if FACILITY in before['city']['facilities']:
        raise ProtocolError('Original Oak already has the prospective facility')
    orbital.pointer(driver, before, 'change', (187, 724))
    pick = trace.measured(driver, 'production-picker', lambda image: aero.measure_picker(driver, image, trace, slot))
    idx, = (i for i, row in enumerate(pick['catalogue']['options']) if (row['native_id'], row['label']) == (FACILITY, PROJECT))
    item, = (row for row in pick['locations']['elements'] if row['id'] == f'option-{idx}')
    left, top, right, bottom = item['bounds']
    orbital.pointer(driver, pick, item['id'], ((left + right) // 2, (top + bottom) // 2))
    pick = trace.measured(driver, 'facility-focused', lambda image: aero.measure_picker(driver, image, trace, slot, PROJECT))
    orbital.pointer(driver, pick, 'ok', (562, 515))
    queued = trace.measured(driver, 'facility-queued', lambda image: view(image, trace))
    baseline = deepcopy(aero.canonical_world(before_queue))
    base, = (row for row in baseline['native']['bases'] if row['runtime_id'] == slot)
    queue, = (row for row in baseline['queues'] if row['base_slot'] == slot)
    base['project_id'] = queue['project'] = -FACILITY
    if queued['city']['project'] != -FACILITY or baseline != aero.canonical_world(trace.worlds[-1]):
        raise ProtocolError('Original Oak choice changed sampled state outside its current project')
    orbital.pointer(driver, queued, 'hurry', (187, 743))
    quote = trace.measured(driver, 'hurry-quote', lambda image: quote_view(image, trace, 0))
    terms = quote['quote']
    if not 0 < terms['cost'] <= terms['reserve'] or terms['reserve'] != quote['faction_credits']['player:1']:
        return 'unaffordable-or-unverified-quote'
    orbital.pointer(driver, quote, 'spend', (510, 408))
    choice = trace.measured(driver, 'hurry-selected', lambda image: quote_view(image, trace, 1))
    if choice['quote'] != terms or aero.canonical_world(trace.worlds[-1]) != baseline:
        raise ProtocolError('Original Oak Hurry focus changed guarded native state before confirmation')
    orbital.pointer(driver, choice, 'ok', (510, 460))
    paid = trace.measured(driver, 'hurry-paid', lambda image: view(image, trace))
    energy = terms['reserve'] - terms['cost']
    if paid['faction_credits']['player:1'] != energy or FACILITY in paid['city']['facilities'] or (
            aero.canonical_world(trace.worlds[-1]) != orbital.payment_world(baseline, slot, paid['city']['minerals'], energy)):
        raise ProtocolError('Original Oak payment differs outside the observed credit and mineral deltas')
    paid['key_input'] = {'key': 'Escape'}
    original.base.raw_key(driver, 'Escape')
    point = trace.ready_map(driver, 'preturn-paid', 3041)
    point = trace.advance(driver, point, 942)
    if point is None or 'oak-completion' not in trace.events or FACILITY not in point['city']['facilities']:
        return 'completion-unobserved'
    installed = trace.show_oak(driver, point, 'oak-installed', True)
    installed['key_input'] = {'key': 'Escape'}
    original.base.raw_key(driver, 'Escape')
    point = trace.ready_map(driver, 'preturn-installed', 3042)
    point = trace.advance(driver, point, 943)
    if point is None:
        return 'persistence-interrupted'
    trace.show_oak(driver, point, 'oak-persistence', True)
    return 'oak-persistence'


def capture(args, fixture, folder):
    save, session, worlds, audit, persistent = source_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader, worlds)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE940 runtime differs from its source')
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
            raise ProtocolError('Original TRACE940 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != worlds['MY3041']['native']:
            raise ProtocolError('Original TRACE940 restored a different native world')
        end = run_route(driver, trace, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        original_minerals = [{key: phase[key] for key in ('native_turn', 'settlements')}
                             for phase in (*audit['same_native_capital_and_oak_mineral_fields'], persistent)]
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'end': end, 'uninterrupted_minerals': original_minerals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE940 Oak replay requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE940 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE940 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Oak Robotic Assembly replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE940 Oak observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], primary_audit=case['input']['primary_audit'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
