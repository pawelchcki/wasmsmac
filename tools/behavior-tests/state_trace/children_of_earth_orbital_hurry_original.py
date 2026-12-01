#!/usr/bin/env python3
"""Measure original TRACE870 Hurry decline, payment and first transmitter launch."""

import argparse
from contextlib import ExitStack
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
from state_trace import children_of_earth_aerospace_replay_original as aero
from state_trace import children_of_earth_orbital_hurry_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = aero.original, aero.prior, aero.campaign
city, paint, rover, shared = aero.city, aero.paint, aero.rover, aero.shared
CAPITAL = [0, 38]
BLUE, GREY, AMBER = (104, 140, 196), (128, 128, 128), (224, 156, 28)
FACTIONS = ('Gaians', 'Hive', 'University', 'Morganites', 'Spartans', 'Believers', 'Peacekeepers')
FACTION_INKS = ((16, 228, 0), (0, 97, 235), (216, 224, 235), (255, 255, 0), (137, 166, 166), AMBER, (164, 176, 232))
COLUMNS = (('hydroponics', 'Sky Hydroponics', 'Lab', 370), ('nessus', 'Nessus Mining', 'Station', 472),
           ('transmitter', 'Orbital Power', 'Transmitter', 574), ('defense', 'Orbital Defense', 'Pod', 676),
           ('survey', 'Geosynchronous', 'Survey Pod', 778))


def fingerprint():
    checksum = sha256(aero.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        checksum.update(path.read_bytes())
    return checksum.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    manifests = {key: read_json(private(folder / row['name'], row['sha256']))['files']
                 for key, row in fixture['primary_seals'].items()}

    def seal(tip, name, digest):
        if manifests[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE870 comparison differs from its seal')
        return private(folder / name, digest)

    save, source = (fixture[key] for key in ('save', 'campaign'))
    path = seal('870', save['name'], save['sha256'])
    receipt = read_json(seal('870', 'save-870.private.json', save['receipt_sha256']))
    session = read_json(seal('870', 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [870, 2971] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE870 save identity differs')
    worlds, reports = [{key: read_json(seal('880', item['name'], item['sha256']))
                        for key, item in fixture[group].items()} for group in ('primary_worlds', 'primary_reports')]
    for key, report in reports.items():
        if report['checkpoint_sha256'] != fixture['primary_worlds'][key]['sha256']:
            raise ProtocolError('Original Satellite Summary does not bind to source native checkpoint')
    audit, quote = [read_json(seal('880', fixture[key]['name'], fixture[key]['sha256']))
                    for key in ('primary_route', 'primary_quote')]
    if audit['report_inputs'] != {'main': [60, 539], 'hq': [27, 375], 'orbital_and_space_status': [260, 610],
                                   'close': [636, 520]}:
        raise ProtocolError('Original Satellite Summary source inputs differ')
    return path, session, worlds, reports, audit, quote


def load(driver, vision, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, frame, 45, 1)
    backdrop = prior.screenshot(frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, vision)
    name = ''.join(paint.text(image, region, paint.NAVY, vision.vision, compact=True)
                   for region in ((382, 231, 423, 246), (424, 231, 445, 246)))
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or name != save.stem:
        raise VisionError('Original Load does not visibly select TRACE870.SAV')
    shell = paint.shell(image, backdrop, (327, 131, 703, 565))
    selected = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, shell),
                              'contiguous-visible-frame', 'selector'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary_controls = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    year = fixture['years'][0]
    if next(item['label'] for item in summary_controls if item['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Load Summary does not show the sealed TRACE870 date')
    prior.click(driver, summary_controls, 'ok')
    state = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary_controls}}}


def pointer(driver, point, control, xy):
    city.click(driver, point, control, xy)
    point['pointer_input'] = point.pop('input')


def city_view(image, vision):
    items, details = aero.city_paint(image, vision, True)
    items.extend(city.control(image, vision, 'hurry', 'HURRY', (137, 734, 239, 759), (155, 737, 221, 754)))
    return items, details


def hurry(image, vision, full=False):
    items = [prior.glyph(image, vision, 'title', (395, 296, 634, 321), paint.BLUE, 'OPERATIONS DIRECTOR')]
    first, second = (208, 323, 816, 345), (208, 345, 816, 369)
    line, reserve = (paint.text(image, region, paint.BLUE, vision.vision) for region in (first, second))
    terms = re.fullmatch(r'(\d+)\. WE HAVE (\d+) ENERGY CREDITS IN RESERVE\.', reserve)
    if not line.endswith('ORBITAL POWER TRANSMITTER RAPIDLY AT AN ENERGY COST OF') or not terms:
        raise VisionError('Original Orbital Power Transmitter Hurry quote is incomplete')
    for rank, (region, text) in enumerate(((first, line.replace('ONERGY', 'ENERGY')), (second, reserve)), 1):
        items.append(paint.element(f'quote-{rank}', 'text', text, paint.bounds(image, region, {paint.BLUE}), 'glyph-pixels'))
    for index, (identity, label) in enumerate((('never-mind', 'NEVER MIND.'), ('full', f'SPEND {terms[1]} ENERGY CREDITS.'),
                                               ('partial', 'MAKE PARTIAL PAYMENT.'))):
        y = 376 + index * 22
        active = image.getpixel((800, y + 8)) in city.locator.SELECTED
        if active != (index == int(full)):
            raise VisionError('Original Hurry selection has not settled')
        items.extend(city.control(image, vision, identity, label, (210, y - 1, 812, y + 21),
                                  (215, y + 2, 484, y + 19), selected=active))
    items.extend(city.control(image, vision, 'ok', 'OK', (209, 448, 812, 473), (487, 451, 536, 468)))
    return items, {'quote': {'cost': int(terms[1]), 'reserve': int(terms[2])}, 'quote_focus': 'full' if full else 'never-mind'}


def completion(image, vision, focus):
    items = aero.earth.hab.capital_notice(image, vision, 'OPERATIONS DIRECTOR',
                                         'CHILDREN OF EARTH BUILDS ORBITAL POWER TRANSMITTER.')
    if [row['id'] for row in items if row.get('selected')] != [focus]:
        raise VisionError('Original transmitter notice selection has not settled')
    bounds = paint.bounds(image, (181, 470, 511, 495), paint.spatial.CONTROL_FILL)
    items.append(paint.element('popup-control', 'button', 'Don’t Show As Popup', bounds, 'painted-control'))
    return items, {'notice_focus': focus}


def glyph_shape(image, rect, colors):
    x, y, right, bottom = rect
    return [tuple(image.getpixel((i, j)) in colors for i in range(x, right)) for j in range(y, bottom)]


def summary(image, vision):
    items = [prior.glyph(image, vision, 'title', (420, 10, 602, 28), BLUE, 'GAIAN SATELLITE SURVEY')]
    faces = (
        ('satellite-summary', 'SATELLITE SUMMARY', (193, 31, 511, 51), True),
        ('orbital-attack-view', 'ORBITAL ATTACK VIEW', (513, 31, 831, 51), False),
        ('datalinks', 'DATALINKS', (263, 509, 512, 531), False),
        ('close', 'CLOSE', (512, 509, 761, 531), False),
    )
    palette = {(120, 164, 212), BLUE, (103, 91, 181), (28, 80, 99)}
    if image.getpixel((299, 40)) not in {(120, 164, 212), BLUE}:
        raise VisionError('Original Satellite Summary tab is not selected')
    for key, title, area, selected in faces:
        role = 'tab' if area[1] == 31 else 'button'
        items.append(paint.element(key, role, title, paint.bounds(image, area, palette), 'painted-control',
                                   **({'selected': selected} if role == 'tab' else {})))
    for key, upper, lower, x in COLUMNS:
        for rank, (label, y) in enumerate(((upper, 56), (lower, 71)), 1):
            items.append(paint.element(f'{key}-header-{rank}', 'text', label,
                                       paint.bounds(image, (x - 49, y, x + 49, y + 14), {(255, 255, 255)}), 'glyph-pixels'))
    rows = []
    for i, (name, ink) in enumerate(zip(FACTIONS, FACTION_INKS, strict=True)):
        y, identity = 130 + i * 49, f'faction-{i + 1}'
        items.append(prior.glyph(image, vision, identity, (187, y - 9, 278, y + 11), ink, name.upper()))
        values, zero = {}, None
        for key, _, _, x in COLUMNS:
            area = (x - 12, y - 8, x + 13, y + 10)
            colors = {GREY, AMBER} & set(image.crop(area).getdata())
            if len(colors) != 1:
                raise VisionError('Original shown satellite counter uses an unverified palette')
            bounds = paint.bounds(image, area, colors)
            glyph = glyph_shape(image, bounds, colors)
            if key == 'defense':
                slash = [j for j, row in enumerate(glyph) for stop in row[7:10] if stop]
                if (zero is None or any(len(row) != 17 for row in glyph) or not slash or
                        [row[:7] for row in glyph] != zero or [row[10:] for row in glyph] != zero):
                    raise VisionError('Original defense counter does not show two measured zero glyphs')
                value = '0/0'
            else:
                text = paint.text(image, area, next(iter(colors)), vision.vision, compact=True)
                if not text.isdecimal():
                    raise VisionError('Original shown satellite counter is not numeric')
                value = int(text)
                if value == 0:
                    zero = glyph
            items.append(paint.element(f'{identity}-{key}', 'text', str(value), bounds, 'glyph-pixels', identity))
            values[key] = value
        rows.append({'owner_slot': i + 1, 'faction': name, 'counters': values})
    return items, {'satellite_rows': rows, 'selected_tab': 'satellite-summary'}


def menu_view(image, reader, hq):
    menus = rover.menus.observe(image, reader)
    if len(menus['headers']) != 9 or bool(menus['child']) != hq or (hq and menus['child']['parent_index'] != 1):
        raise VisionError('Original HQ cascade has not settled')
    items = [paint.element(row['label'].lower().replace(' ', '-'), 'title', row['label'], row['bounds'], 'painted-menu',
                           selected=row['active']) for row in menus['headers']]
    if hq:
        for row in menus['child']['rows']:
            if 'label' not in row:
                continue
            label = row['label']
            key = 'orbital' if label == 'ORBITAL AND SPACE STATUS...' else f"hq-row-{row['index']}"
            items.extend((paint.element(key, 'option', label, row['bounds'], 'painted-control'),
                          paint.element(key + '-label', 'text', label, row['glyph_bounds'], 'glyph-pixels', key)))
    return items, {}


class Trace(aero.Trace):
    def __init__(self, path, fixture, worlds, reports, reader):
        super().__init__(path, fixture, {}, worlds)
        self.reader, self.reports = reader, reports

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        modal = world['all_faction_diplomacy']['modal']
        if key not in ('unexpected', 'settled-without-completion') and modal != int(
                key.endswith(('-hq', '-summary')) or key in ('quote', 'quote-reopened', 'full-focus', 'completion', 'proceed-focus')):
            raise VisionError('Original TRACE870 modal state has not settled')
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        origin = self.fixture['city']
        base, = (b for b in raw['bases'] if b['owner'] == 1 and [b['x'], b['y']] == CAPITAL)
        queue, = (row for row in world['queues'] if row['base_slot'] == base['runtime_id'])
        capital = aero.city_state(driver, base, queue)
        if capital['name'] != origin['name'] or self.fixture['installed_aerospace_id'] not in capital['facilities']:
            raise ProtocolError('Original TRACE870 has a different capital or aerospace facility')
        roster, _ = aero.route.census.city_roster(driver, raw)
        dust_word, intakes = aero.route.dust.native_values(driver, raw)
        treasury = city.energy.balances(driver)
        camera = rover.map_camera.camera(driver)
        if controller.raw() != raw or city.energy.balances(driver) != treasury:
            raise ProtocolError('Original TRACE870 world changed during a checkpoint')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal,
                 'camera': camera, 'selection': world['active_selection'], 'city': capital, 'cities': roster,
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])},
                 'research': aero.route.route.research.research_rows(raw), 'faction_credits': treasury,
                 'gaian_intakes': [r for r in intakes if r['owner_slot'] == 1], 'dust_word': dust_word,
                 'locations': {'elements': elements}, **details}
        evidence = {'state': world, 'point': point, 'all_city_intakes': intakes}
        if key in self.primary_worlds:
            first = self.primary_worlds[key]
            source = first.get('state', first)
            evidence['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(source), shared.comparable_world(world))
            evidence['uninterrupted_tile_changes'] = shared.changed_tiles(source['world_tiles'], world['world_tiles'])
            point['uninterrupted_city'] = next(row for row in source['queues'] if row['tile'] == CAPITAL)
        if key in self.reports:
            row, = (row for row in self.reports[key]['rows'] if row['owner'] == 1)
            point['uninterrupted_transmitter_count'] = int(row['counters'][2]['ocr'])
        campaign.write_json(self.path / f'{key}.private.json', evidence)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def ready_map(self, driver, key, year, world_map=False):
        result = self.map_point(driver, key, year, world_map=world_map)
        image = prior.screenshot(self.path / f'{key}.png', self)
        face = rover.hud.button_face(image, (8, 528, 120, 548), (20, 536), rover.hud.HUD_BUTTON)
        result['locations']['elements'].extend((paint.element('menu', 'button', 'Menu', face, 'painted-control'),
            prior.glyph(image, self, 'menu-label', (28, 532, 88, 545), rover.hud.ORANGE_TEXT, 'MENU', parent='menu')))
        return result

    def survey(self, driver, start, prefix, year, need_map=False):
        pointer(driver, start, 'menu', (60, 539))
        main = self.measured(driver, prefix + '-main', lambda image: menu_view(image, self.reader, False))
        pointer(driver, main, 'hq', (27, 375))
        hq = self.measured(driver, prefix + '-hq', lambda image: menu_view(image, self.reader, True))
        pointer(driver, hq, 'orbital', (260, 610))
        report = self.measured(driver, prefix + '-summary', lambda image: summary(image, self))
        pointer(driver, report, 'close', (636, 520))
        key = 'returned' if prefix == 'post' else prefix + '-closed'
        return report, self.ready_map(driver, key, year, world_map=need_map)

    def launch(self, driver, point):
        if point['modal'] != 0 or point['selection'] != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original TRACE870 needs the settled map before ordinary Turn Complete')
        pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = campaign.Campaign(driver, self, self.path, self.path)
        frame = self.path / 'launch-poll.png'
        deadline, pending = time.monotonic() + 55, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.28)
                continue
            if raw['turn'] > 872:
                raise ProtocolError('Original TRACE870 advanced past its bounded launch turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    elements, details = completion(prior.screenshot(frame, self), self, 'zoom')
                except VisionError:
                    if time.monotonic() - pending > 6:
                        shutil.copyfile(frame, self.path / 'unexpected.png')
                        self.record(driver, 'unexpected', [], {})
                        return None
                else:
                    shutil.copyfile(frame, self.path / 'completion.png')
                    return self.record(driver, 'completion', elements, details)
            elif raw['turn'] == 872:
                pending = pending or time.monotonic()
                if time.monotonic() - pending > 6:
                    self.record(driver, 'settled-without-completion', [], {})
                    return None
            time.sleep(.28)
        raise ProtocolError('Original TRACE870 launch transition did not settle')


def choice(trace, driver, key, focus=False):
    return trace.measured(driver, key, lambda image: hurry(image, trace, full=focus))


def payment_world(before, slot, stock, energy):
    expected = deepcopy(aero.canonical_world(before))
    base, = (row for row in expected['native']['bases'] if row['runtime_id'] == slot)
    queue, = (row for row in expected['queues'] if row['base_slot'] == slot)
    base['raw_minerals'] = queue['minerals'] = stock
    expected['all_faction_diplomacy']['relationships']['player:1']['energy'] = energy
    return expected


def run_route(driver, trace, fixture, primary_quote):
    point = trace.ready_map(driver, 'loaded', 2971)
    target = fixture['project_id']
    if (point['city']['project'], point['city']['minerals']) != (target, 5):
        raise ProtocolError('Original TRACE870 starting transmitter or minerals differ')
    initial = trace.worlds[-1]
    _, point = trace.survey(driver, point, 'pre', 2971, need_map=True)
    trace.open_capital(driver, point, 'capital-located')
    point['pointer_input'] = point.pop('input')
    trace.trace[-1]['pointer_input'] = trace.trace[-1].pop('input')
    point = trace.measured(driver, 'before-base', lambda image: city_view(image, trace))
    pointer(driver, point, 'hurry', (187, 744))
    first = choice(trace, driver, 'quote')
    pointer(driver, first, 'ok', (510, 460))
    declined = trace.measured(driver, 'declined', lambda image: city_view(image, trace))
    if (any(aero.canonical_world(state) != aero.canonical_world(initial) for state in trace.worlds) or
            declined['faction_credits'] != first['faction_credits'] or declined['city'] != first['city']):
        raise ProtocolError('Original Never Mind unexpectedly altered the observed world')
    pointer(driver, declined, 'hurry', (187, 744))
    point = choice(trace, driver, 'quote-reopened')
    terms = {'cost': primary_quote['quote_energy_cost'], 'reserve': point['faction_credits']['player:1']}
    if point['quote'] != first['quote'] or point['quote'] != terms or terms['cost'] > terms['reserve']:
        return 'quote-differs-or-unaffordable'
    pointer(driver, point, 'full', (510, 408))
    focus = choice(trace, driver, 'full-focus', True)
    if (focus['quote'] != terms or focus['faction_credits'] != declined['faction_credits'] or
            focus['city'] != declined['city'] or aero.canonical_world(trace.worlds[-1]) != aero.canonical_world(initial)):
        raise ProtocolError('Original Hurry focus did not preserve the unconfirmed native terms')
    pointer(driver, focus, 'ok', (510, 460))
    paid = trace.measured(driver, 'paid', lambda image: city_view(image, trace))
    if (paid['faction_credits']['player:1'], paid['city']['minerals'], paid['city']['project']) != (
            terms['reserve'] - terms['cost'], 96, target):
        raise ProtocolError('Original full Hurry payment readback differs')
    original.base.raw_key(driver, 'Escape')
    paid['key_input'] = {'key': 'Escape'}
    point = trace.ready_map(driver, 'paid-map', 2971)
    _, point = trace.survey(driver, point, 'paid', 2971)
    paid_state = payment_world(initial, paid['city']['native_slot'], 96, paid['faction_credits']['player:1'])
    if any(aero.canonical_world(state) != paid_state for state in trace.worlds[-6:]):
        raise ProtocolError('Original Hurry or report changed sampled fields outside the paid treasury and capital stock')
    notice = trace.launch(driver, point)
    if notice is None:
        return 'launch-unobserved'
    pointer(driver, notice, 'proceed', (510, 452))
    focused = trace.measured(driver, 'proceed-focus', lambda image: completion(image, trace, 'proceed'))
    pointer(driver, focused, 'ok', (675, 482))
    settled = trace.ready_map(driver, 'settled', 2972)
    trace.survey(driver, settled, 'post', 2972)
    return 'returned'


def capture(args, fixture, folder):
    save, session, worlds, reports, _, quote = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, worlds, reports, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE870 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE870 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE870 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, trace, folder, save, fixture)
        if raw != worlds['loaded']['state']['native']:
            raise ProtocolError('Original TRACE870 restored a different native world')
        end = run_route(driver, trace, fixture, quote)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': trace.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE870 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE870 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE870 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Orbital Transmitter payment and launch: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE870 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
