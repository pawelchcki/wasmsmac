#!/usr/bin/env python3
"""Observe original TRACE900 Hive Hydroponics production and Satellite Summary."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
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
from state_trace import ai_hive_hydroponics_replay_contract as contract
from state_trace import children_of_earth_orbital_hurry_original as orbital
from state_trace import original_campaign_research as science
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = orbital.original, orbital.prior, orbital.campaign
city, paint, rover, shared = orbital.city, orbital.paint, orbital.rover, orbital.shared
BLUE, GREY, AMBER = orbital.BLUE, orbital.GREY, orbital.AMBER
GREEN = (116, 156, 56)


def fingerprint():
    checksum = sha256(orbital.fingerprint().encode())
    for path in (SOURCE, CASES, Path(science.__file__), Path(contract.__file__)):
        checksum.update(path.read_bytes())
    return checksum.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    manifests = {key: read_json(private(folder / row['name'], row['sha256']))['files']
                 for key, row in fixture['primary_seals'].items()}

    def seal(tip, name, digest):
        if manifests[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE900 input differs from its sealed observation')
        return private(folder / name, digest)

    save, source = (fixture[key] for key in ('save', 'campaign'))
    path = seal('900', save['name'], save['sha256'])
    receipt = read_json(seal('900', 'save-900.private.json', save['receipt_sha256']))
    session = read_json(seal('900', 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [900, 3001] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE900 save identity differs')
    worlds, reports = [{key: read_json(seal('910', item['name'], item['sha256']))
                        for key, item in fixture[group].items()} for group in ('primary_worlds', 'primary_reports')]
    for key, report in reports.items():
        if key in worlds and report['checkpoint_sha256'] != fixture['primary_worlds'][key]['sha256']:
            raise ProtocolError('Original Satellite Summary does not bind to its source native checkpoint')
    item = fixture['primary_route']
    audit = read_json(seal('910', item['name'], item['sha256']))
    direct = {name: read_json(seal('910', item['name'], item['sha256'])) for name, item in fixture['primary_direct'].items()}
    for row in audit['actual_builds']:
        if row['sha256'] != fixture['primary_direct'][row['name']]['sha256'] or row['name'] not in direct:
            raise ProtocolError('Original Hydroponics builder receipt differs')
    item = fixture['primary_research']
    study = read_json(seal('910', item['name'], item['sha256']))
    if study['definitions_name_by_observed_id'] != {'42': 'Nanominiaturization', '73': 'Industrial Nanorobotics', '88': 'Transcendent Thought'}:
        raise ProtocolError('Original sealed research definitions differ')
    return path, session, worlds, reports


def perihelion_notice(image, vision):
    title = 'CHIEF PLANETOLOGIST'
    messages = ('HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD', 'RETURN TO NORMAL LEVELS.')
    elements = [prior.glyph(image, vision, 'title', (396, 255, 626, 282), paint.BLUE, title)]
    for idx, message in enumerate(messages):
        top = 289 + idx * 20
        elements.append(prior.glyph(image, vision, f'message-{idx + 1}', (383, top, 845, top + 20), paint.BLUE, message))
    elements.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439)))
    return elements


def hydroponics_notice(image, vision):
    title = prior.glyph(image, vision, 'title', (396, 255, 626, 282), paint.BLUE, 'OPERATIONS DIRECTOR')
    body = (383, 289, 845, 311)
    message = paint.text(image, body, paint.BLUE, vision.vision)
    match = re.fullmatch(r"(.+) \(HIVE\) BUILDS SKY HYDROPONICS LAB\.", message)
    if not match:
        raise VisionError('Original notice does not name a Hive Hydroponics builder')
    elements = [title, paint.element('message-1', 'text', message, paint.bounds(image, body, {paint.BLUE}), 'glyph-pixels')]
    elements.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439)))
    return elements, match[1]


def research_award(image, vision):
    read = science.breakthrough(image, vision.vision)
    if read['title']['painted_label'] != 'NANOMINIATURIZATION':
        raise VisionError('Original breakthrough is outside the verified award')
    elements = [paint.element(k, 'text', read[k]['painted_label'], read[k]['bounds'], 'glyph-pixels')
                for k in ('headline', 'title')]
    elements.extend((paint.element('ok', 'button', 'OK', read['ok']['control_bounds'], 'painted-control'),
                     paint.element('ok-label', 'text', 'OK', read['ok']['bounds'], 'glyph-pixels', 'ok')))
    return elements


def research_choice(image, vision):
    read = science.chooser(image, vision.vision)
    elements = [paint.element('title', 'text', read['caption']['painted_label'], read['caption']['bounds'], 'glyph-pixels')]
    for card in read['cards']:
        identity = f"card-{card['row']}-{card['column']}"
        x, y, right, _ = card['card_bounds']
        target = False
        try:
            upper, lower = (paint.text(image, area, science.work.TEAL, vision.vision)
                            for area in ((x + 5, y + 5, right - 4, y + 28), (x + 5, y + 32, right - 4, y + 48)))
            target = upper == 'INDUSTRIAL' and lower in ('NANOROBOTICS', 'NANOROROTICS')
        except VisionError:
            pass
        if target:
            identity = 'industrial-nanorobotics'
        title = 'Industrial Nanorobotics' if target else card['title']['painted_label']
        elements.extend((paint.element(identity, 'option', title, card['card_bounds'], 'painted-frame'),
                         paint.element(identity + '-label', 'text', title, card['title']['bounds'], 'glyph-pixels', identity)))
    if len([item for item in elements if item['id'] == 'industrial-nanorobotics']) != 1:
        raise VisionError('Original Industrial Nanorobotics research card is unverified')
    return elements


def survey(image, vision):
    items = [prior.glyph(image, vision, 'title', (420, 10, 602, 28), BLUE, 'GAIAN SATELLITE SURVEY')]
    controls = (
        ('satellite-summary', 'SATELLITE SUMMARY', (193, 31, 511, 51), True),
        ('orbital-attack-view', 'ORBITAL ATTACK VIEW', (513, 31, 831, 51), False),
        ('datalinks', 'DATALINKS', (263, 509, 512, 531), False),
        ('close', 'CLOSE', (512, 509, 761, 531), False),
    )
    palette = {(120, 164, 212), BLUE, (103, 91, 181), (28, 80, 99)}
    if image.getpixel((299, 40)) not in {(120, 164, 212), BLUE}:
        raise VisionError('Original Satellite Summary tab is not selected')
    for key, title, area, selected in controls:
        role = 'tab' if area[1] == 31 else 'button'
        items.append(paint.element(key, role, title, paint.bounds(image, area, palette), 'painted-control',
                                   **({'selected': selected} if role == 'tab' else {})))
    for key, upper, lower, x in orbital.COLUMNS:
        for rank, (label, y) in enumerate(((upper, 56), (lower, 71)), 1):
            items.append(paint.element(f'{key}-header-{rank}', 'text', label,
                                       paint.bounds(image, (x - 49, y, x + 49, y + 14), {(255, 255, 255)}), 'glyph-pixels'))
    rows = []
    for index, (name, ink) in enumerate(zip(orbital.FACTIONS, orbital.FACTION_INKS, strict=True)):
        y, identity = 130 + index * 49, f'faction-{index + 1}'
        items.append(prior.glyph(image, vision, identity, (187, y - 9, 278, y + 11), ink, name.upper()))
        values, zero = {}, None
        for key, _, _, x in orbital.COLUMNS:
            area = (x - 12, y - 8, x + 13, y + 10)
            glyph_colors = {GREY, GREEN, AMBER} & set(image.crop(area).getdata())
            if len(glyph_colors) != 1:
                raise VisionError('Original shown satellite counter uses an unverified palette')
            bounds = paint.bounds(image, area, glyph_colors)
            glyph = orbital.glyph_shape(image, bounds, glyph_colors)
            if key == 'defense':
                slash = sum(sum(row[7:10]) for row in glyph)
                if (zero is None or any(len(row) != 17 for row in glyph) or not slash or
                        [row[:7] for row in glyph] != zero or [row[10:] for row in glyph] != zero):
                    raise VisionError('Original defense counter has no verified zero pair')
                value = '0/0'
            else:
                text = paint.text(image, area, next(iter(glyph_colors)), vision.vision, compact=True)
                if not text.isdecimal():
                    raise VisionError('Original shown satellite counter is not numeric')
                value = int(text)
                if value == 0:
                    zero = glyph
            items.append(paint.element(f'{identity}-{key}', 'text', str(value), bounds, 'glyph-pixels', identity))
            values[key] = value
        rows.append({'owner_slot': index + 1, 'faction': name, 'counters': values})
    return items, {'satellite_rows': rows, 'selected_tab': 'satellite-summary'}


class Trace(orbital.Trace):
    def __init__(self, path, fixture, worlds, reports, reader):
        super().__init__(path, fixture, worlds, reports, reader)
        self.events = []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        modal = world['all_faction_diplomacy']['modal']
        if key != 'unknown-interruption' and modal != int(
                key.endswith(('-hq', '-summary')) or key.startswith('launch-') or key in ('nano-award', 'nano-chooser', 'perihelion-recession')):
            raise VisionError('Original TRACE900 modal state has not settled')
        origin = self.fixture['builder']
        roster, facilities = orbital.aero.route.census.city_roster(driver, raw)
        builder, = (c for c in roster if c['tile_xy'] == origin['tile_xy'])
        if (builder['name'], builder['owner_slot']) != (origin['name'], origin['owner_slot']):
            raise ProtocolError('Original TRACE900 watched site changed original owner or name')
        queue, = (row for row in world['queues'] if row['base_slot'] == builder['native_slot'])
        installed, = (row['installed'] for row in facilities if row['native_slot'] == builder['native_slot'])
        mode = world['active_selection']
        dust_word, intakes = orbital.aero.route.dust.native_values(driver, raw)
        intake, = (row for row in intakes if row['tile_xy'] == origin['tile_xy'])
        alternate = self.fixture['alternate_site']
        alternate_city, = (row for row in roster if row['tile_xy'] == alternate['tile_xy'])
        if any(alternate_city[name] != value for name, value in alternate.items()):
            raise ProtocolError('Original TRACE900 alternate watched site changed owner or name')
        alternate_queue, = (row for row in world['queues'] if row['base_slot'] == alternate_city['native_slot'])
        alternate_intake, = (row for row in intakes if row['native_slot'] == alternate_city['native_slot'])
        camera = rover.map_camera.camera(driver)
        credits = city.energy.balances(driver)
        counts = Counter(unit['owner'] for unit in raw['units'])
        assignments = orbital.aero.route.projects.projects.project_registry(driver)
        terrain = orbital.aero.route.tile_rows(world)[tuple(origin['tile_xy'])]
        with closing(original.NativeMemory(driver)) as memory:
            launch = self.fixture['launch_project']
            if prior.opening.project_name(memory, launch['id']) != original.token(launch['name']):
                raise ProtocolError('Original native Hydroponics definition differs')
            label = prior.opening.project_name(memory, queue['project'])
        if controller.raw() != raw or city.energy.balances(driver) != credits:
            raise ProtocolError('Original TRACE900 world changed during native observation')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal, 'selection': mode, 'camera': camera,
                 'builder': {**builder, 'installed_facilities': installed},
                 'queue': {**queue, 'project_name': label}, 'builder_intake': intake,
                 'alternate_site': {'city': alternate_city, 'queue': alternate_queue, 'intake': alternate_intake},
                 'builder_tile': {'tile_xy': origin['tile_xy'], **terrain}, 'city_sites': roster,
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])},
                 'research': orbital.aero.route.route.research.research_rows(raw), 'faction_credits': credits,
                 'actor_owner_counts': {str(slot): counts[slot] for slot in range(8)}, 'project_registry_locations': list(assignments),
                 'dust_word': dust_word, 'locations': {'elements': elements}, **details}
        if 'reported_builder' in point:
            name = original.token(point['reported_builder'])
            matches = [row for row in roster if row['owner_slot'] == 2 and original.token(row['name']) == name]
            if len(matches) != 1:
                raise ProtocolError('Original Hydroponics notice does not bind to one actual Hive city')
            launcher, = matches
            native_queue, = (row for row in world['queues'] if row['base_slot'] == launcher['native_slot'])
            native_intake, = (row for row in intakes if row['native_slot'] == launcher['native_slot'])
            native_facilities, = (row['installed'] for row in facilities if row['native_slot'] == launcher['native_slot'])
            if native_queue['project'] != self.fixture['launch_project']['id']:
                raise ProtocolError('Original Hydroponics notice does not match the announced builder queue')
            point['launcher'] = {'city': launcher, 'queue': native_queue, 'intake': native_intake,
                                 'facilities': native_facilities}
        evidence = {'state': world, 'point': point, 'all_city_intakes': intakes}
        if key in self.primary_worlds:
            source = self.primary_worlds[key]
            source = source.get('state', source)
            evidence['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(source), shared.comparable_world(world))
            evidence['uninterrupted_tile_changes'] = shared.changed_tiles(source['world_tiles'], world['world_tiles'])
            point['uninterrupted_builder'] = {'native_turn': source['native']['turn'], 'modal': source['all_faction_diplomacy']['modal'],
                                              'queue': next(row for row in source['queues'] if row['tile'] == origin['tile_xy'])}
        if key in self.reports:
            row, = (row for row in self.reports[key]['rows'] if row['owner'] == 2)
            point['uninterrupted_hive_hydroponics'] = int(row['counters'][0]['ocr'])
        campaign.write_json(self.path / f'{key}.private.json', evidence)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def read_report(self, driver, map_point, prefix, year):
        orbital.pointer(driver, map_point, 'menu', (60, 539))
        main = self.measured(driver, prefix + '-main', lambda image: orbital.menu_view(image, self.reader, False))
        orbital.pointer(driver, main, 'hq', (27, 375))
        hq = self.measured(driver, prefix + '-hq', lambda image: orbital.menu_view(image, self.reader, True))
        orbital.pointer(driver, hq, 'orbital', (260, 610))
        report = self.measured(driver, prefix + '-summary', lambda image: survey(image, self))
        orbital.pointer(driver, report, 'close', (636, 520))
        return self.ready_map(driver, prefix + '-closed', year)

    def hold_ready(self, driver, start, controller):
        current = start
        for index in range(1, 13):
            selected = controller.context()
            if selected == {'mode': 0, 'selected_native_slot': -1}:
                return current
            if selected['mode'] != 1 or current['modal'] != 0:
                raise ProtocolError('Original TRACE900 Hold requires a ready actor on the map')
            raw = controller.raw()
            unit, = (u for u in raw['units'] if u['runtime_id'] == selected['selected_native_slot'] and u['owner'] == 1)
            current['key_input'] = {'key': 'h', 'actor_slot': unit['runtime_id'], 'target_tile_xy': [unit['x'], unit['y']]}
            original.base.raw_key(driver, 'h')
            time.sleep(.45)
            current = self.ready_map(driver, f"MY{2100 + raw['turn']}-held-{index}", 2100 + raw['turn'])
        raise ProtocolError('Original TRACE900 ready actor sequence did not settle')

    def advance(self, driver, current, target):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        current = self.hold_ready(driver, current, controller)
        if current['native_turn'] != target - 1 or current['modal'] != 0:
            raise ProtocolError('Original TRACE900 Turn Complete is outside its ordinary boundary')
        orbital.pointer(driver, current, 'turn-complete-label', self.fixture['end_turn_click'])
        frame = self.path / f'advance-{target}-poll.png'
        deadline, pending, stable = time.monotonic() + 70, None, None
        launches = []
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.30)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE900 advanced past the watched year')
            if modal:
                pending = pending or time.monotonic()
                image = prior.screenshot(frame, self)
                event = self.read_event(image, raw)
                if event is not None:
                    key, elements, control, xy, details = event
                    shutil.copyfile(frame, self.path / f'{key}.png')
                    point = self.record(driver, key, elements, {'toward_native_turn': target, **details})
                    if key.startswith('launch-'):
                        launches.append(key)
                    orbital.pointer(driver, point, control, xy)
                    self.events.append(key)
                    pending, stable = None, None
                elif time.monotonic() - pending > 6:
                    shutil.copyfile(frame, self.path / 'unknown-interruption.png')
                    self.record(driver, 'unknown-interruption', [], {'toward_native_turn': target})
                    return None, launches
            elif raw['turn'] == target:
                pending = None
                if raw == stable:
                    return self.ready_map(driver, f'MY{2100 + target}', 2100 + target), launches
                stable = raw
            time.sleep(.30)
        raise ProtocolError('Original TRACE900 did not reach a supported original interruption or settled year')

    def read_event(self, image, raw):
        launch = f"launch-{1 + sum(key.startswith('launch-') for key in self.events)}"
        try:
            items, builder = hydroponics_notice(image, self)
        except VisionError:
            pass
        else:
            previous = next((point for point in reversed(self.trace) if 'reported_builder' in point), None)
            if previous is None or (previous['native_turn'], previous['reported_builder']) != (raw['turn'], builder):
                return launch, items, 'ok', (511, 432), {'reported_builder': builder}
            return None
        candidates = (
            ('nano-award', lambda: research_award(image, self), 'ok', (512, 658)),
            ('nano-chooser', lambda: research_choice(image, self), 'industrial-nanorobotics', (511, 275)),
            ('perihelion-recession', lambda: perihelion_notice(image, self), 'ok', (511, 432)),
        )
        for key, measure, control, xy in candidates:
            if key in self.events or (key == 'nano-chooser' and 'nano-award' not in self.events):
                continue
            if key.startswith('nano') and 42 not in raw['players'][0]['owned_tech_ids']:
                continue
            try:
                return key, measure(), control, xy, {}
            except VisionError:
                continue
        return None

    def run(self, driver):
        current = self.ready_map(driver, 'MY3001', 3001)
        current = self.read_report(driver, current, 'baseline', 3001)
        for year in self.fixture['years'][1:]:
            current, launches = self.advance(driver, current, year - 2100)
            if current is None:
                return 'unknown-interruption'
            for key in launches:
                current = self.read_report(driver, current, f'after-{key}', year)
        self.read_report(driver, current, 'final', self.fixture['years'][-1])
        return 'final-closed'


def capture(args, fixture, folder):
    save, session, worlds, reports = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, worlds, reports, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE900 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE900 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE900 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != worlds['MY3001']['state']['native']:
            raise ProtocolError('Original TRACE900 restored a different native world')
        end = trace.run(driver)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'events': trace.events, 'trace': trace.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE900 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE900 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE900 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Hive Hydroponics replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE900 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    projected = contract.validate(contract.repeat_projection(output), case['input'])
    write_response(metadata, [{'id': case['id'], 'output': projected, 'status': 'ok'}])


if __name__ == '__main__':
    main()
