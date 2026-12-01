#!/usr/bin/env python3
"""Observe an original TRACE810 Aerospace Complex production choice."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_facility_maintenance_original as facility
from state_trace import workshop_t700_needlejet_sortie_original as flight
from state_trace import workshop_t770_fungicidal_formers_original as former
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t810-aerospace-production.json'
DOCUMENT = HERE / 'workshop-t810-aerospace-production-contract.md'
original, prior, replay, campaign, paint = former.original, former.prior, former.replay, former.campaign, former.paint
city, picker, glyph, free = former.city, former.picker, former.glyph, former.free
geometry, stock = former.geometry, former.stock
CITY, SITE, TURN, TECH, FORMER, FACILITY, INDEX = 44, [0, 38], 811, 77, 70, 29, 19
SIZE = [1024, 768]
NAME = 'Aerospace Complex'
SATELLITES = ('Sky Hydroponics Lab', 'Nessus Mining Station', 'Orbital Power Transmitter', 'Orbital Defense Pod')
PRIMARY = {'load-settled': 'campaign-my2911-t810-verified-map',
           'aerospace-focused': 'campaign-my2911-orbit-production-aerospace-focused',
           'queued': 'campaign-my2911-orbit-production-aerospace-queued',
           'map-return': 'campaign-my2911-orbit-production-aerospace-map-return'}
FOCUS_RECEIPT = 'campaign-my2911-orbit-production-aerospace-focused.native-picker.private.json'


def fingerprint():
    digest = sha256((former.fingerprint() + facility.fingerprint() + flight.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE810 private input permissions differ')
    source = spec['save']
    if (source['filename'], spec['native_turn'], spec['city_slot'], spec['city_tile'], spec['orbital_spaceflight_technology'],
            spec['source_project'], spec['facility_id']) != ('TRACE810.SAV', TURN, CITY, SITE, TECH, FORMER, FACILITY):
        raise ProtocolError('Original TRACE810 fixture does not match the observed city project')
    save = replay.private_source(folder / source['filename'], source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt, focus = (reads[name] for name in ('session.private.json', 'save-810.private.json', FOCUS_RECEIPT))
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 2911, 810, save.name) or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            focus['checkpoint_sha256'] != spec['recorded_sources'][PRIMARY['aerospace-focused'] + '.private.json'] or
            (focus['native_turn'], focus['owner'], focus['city_slot'], focus['city_tile'], focus['selected_index']) != (
                TURN, 1, CITY, SITE, INDEX)):
        raise ProtocolError('Original TRACE810 save or primary picker receipt is inconsistent')
    catalog = {'first': focus['first_index'], 'visible_cells': focus['visible'], 'selected': focus['selected_index'],
               'options': [{'native_id': row['id'], 'label': row['label'], 'details': row['details']}
                           for row in focus['native_options']]}
    return save, session, {phase: reads[name + '.private.json'] for phase, name in PRIMARY.items()}, catalog


def native_options(driver):
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1 or
                memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original TRACE810 City Change is not visible')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + CITY * picker.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, first, visible, count) != (1, address, 5, 4, 135, 108, 0, 20, 23):
            raise ProtocolError('Original TRACE810 production picker identity or page differs')
        lists = [former.read_catalogue_list(memory, root + picker.PICKER_FIRST_LIST + index * picker.PICKER_LIST_BYTES, count)
                 for index in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [turns, effect]}
                   for (identity, label), (_, turns), (_, effect) in zip(*lists, strict=True)]
    if options[INDEX] != {'native_id': FACILITY, 'label': NAME, 'details': ['55 turns', '+2 Morale:Air']}:
        raise ProtocolError('Original TRACE810 chooser does not offer the measured Aerospace project')
    return {'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def catalogue(image, vision, driver, selected, returning=False):
    state = native_options(driver)
    if state['selected'] != selected:
        raise VisionError('Original TRACE810 production selection has not settled')
    items = []
    for index, option in enumerate(state['options'][:state['visible_cells']]):
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        identity = f'option-{index}'
        label_area = (x + 3, y + 5, right - 2, y + (35 if index in (5, 7) else 23))
        items.extend((paint.element(identity, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['native_id'], selected=index == selected),
                      paint.element(identity + '-label', 'text', option['label'],
                                    paint.bounds(image, label_area, picker.TITLE_COLORS | {(218, 134, 119)}),
                                    'native-text-and-glyphs', identity)))
        for number, (top, bottom) in enumerate(((81, 94), (94, 107))):
            region = (x + 2, y + top, right - 2, y + bottom)
            if index == INDEX and number == 0:
                items.append(glyph(image, vision, 'aerospace-turns', region, picker.DETAIL_COLOR, '55 TURNS', identity))
            else:
                items.append(paint.element(f'{identity}-details-{number}', 'text', option['details'][number],
                                           paint.bounds(image, region, {picker.DETAIL_COLOR}), 'native-text-and-glyphs', identity))
    target = city.naval.native_cell_region(selected)
    items.append(paint.element('focus-outline', 'selection-highlight', state['options'][selected]['label'],
                               paint.bounds(image, target, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{selected}'))
    for identity, area in picker.FOOTER:
        x, y, right, bottom = area
        if identity == 'cancel' and returning:
            items.append(paint.element(identity, 'button', 'CANCEL', paint.bounds(image, area, paint.spatial.CONTROL_FILL),
                                       'painted-control', occluded=True))
        else:
            items.extend(city.control(image, vision, identity, identity.upper(), area, (x + 5, y + 3, right - 5, bottom - 2)))
    if returning:
        white = (255, 255, 255)
        items.extend((paint.element('workshop-cancel-tooltip', 'tooltip', 'Cancel unit design',
                                    paint.bounds(image, (666, 499, 789, 518), {white}), 'painted-outline'),
                      glyph(image, vision, 'workshop-cancel-tooltip-label', (676, 505, 780, 514), white,
                            'CANCEL UNIT DESIGN', 'workshop-cancel-tooltip')))
    for identity, area, colors in (('scroll-track', (860, 84, 891, 505), {(28, 80, 99)}),
                                    ('scroll-up', (865, 88, 887, 109), {(53, 61, 115)}),
                                    ('scroll-thumb', (865, 111, 887, 134), {(53, 61, 115)}),
                                    ('scroll-down', (865, 476, 887, 502), {(53, 61, 115)})):
        items.append(paint.element(identity, 'scrollbar' if identity == 'scroll-track' else 'button', None,
                                   paint.bounds(image, area, colors), 'painted-control'))
    return items, {'production_picker': state}


def workshop(driver, frame, image, vision):
    window, native = geometry.measure_open(driver, frame, vision)
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, views in native.items():
        area = views['painted_bounds']
        is_card = identity in geometry.geometry.CARDS
        caption = identity.replace('-', ' ').upper()
        items.append(paint.element(identity, 'card' if is_card else 'button', caption, area,
                                   'native-rect-and-paint', 'workshop'))
        if not is_card:
            x, y, right, bottom = area
            items.append(glyph(image, vision, identity + '-label', (x + 3, y + 2, right - 3, bottom - 2),
                               paint.BLACK, caption, identity))
    color = stock.WORKSHOP_TEXT
    for identity, bounds, caption in (
            ('workshop-title', (380, 580, 651, 616), 'DESIGN WORKSHOP'),
            ('workshop-status', (286, 643, 744, 676), 'EXAMINING PREVIOUS DESIGN'),
            ('preview-name-1', (380, 203, 644, 224), 'FUNGICIDAL FUSION'),
            ('preview-name-2', (420, 225, 607, 241), 'FORMERS'),
            ('preview-cost', (430, 241, 604, 256), 'COST: 32'),
            ('prototype-status', (424, 257, 604, 274), 'PROTOTYPE COMPLETE')):
        items.append(glyph(image, vision, identity, bounds, color, caption))
    return items, {'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window},
                   'preview': {'name': 'Fungicidal Fusion Formers', 'cost_minerals': 32, 'prototyped': True}}


def city_view(image, vision, queued):
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH'),
             glyph(image, vision, 'mineral-intake', (450, 350, 525, 367), (144, 184, 228), '002 - 001', alternate='002-001'),
             glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367), (176, 212, 235), '+001'),
             glyph(image, vision, 'facilities-title', (712, 98, 846, 120), (53, 61, 115), 'BASE FACILITIES')]
    labels = ('AEROSPACE', 'COMPLEX') if queued else ('FUNGICIDAL', 'FUSION FORMERS')
    turns = 55 if queued else 23
    ink = (235, 235, 235) if queued else (53, 61, 115)
    for index, (area, label) in enumerate(zip(((10, 639, 136, 654), (10, 654, 136, 669)), labels, strict=True)):
        items.append(glyph(image, vision, f'project-name-{index}', area, ink, label))
    items.append(glyph(image, vision, 'project-turns', (29, 726, 116, 741), (68, 100, 160), f'TURNS: {turns}'))
    for i, caption in enumerate(('HEADQUARTERS', 'RECYCLING TANKS', 'PERIMETER DEFENSE', 'RECREATION COMMONS', 'ENERGY BANK')):
        top = 123 + 14 * i
        items.append(glyph(image, vision, f'facility-{i}', (717, top, 845, top + 14), (59, 111, 128), caption,
                           'facilities-title'))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {}


def map_view(image, vision, project):
    items, _ = former.earlier.probe.map_paint(image, vision, 2911)
    if project:
        color = (16, 228, 0)
        items.extend((glyph(image, vision, 'map-capital', (468, 328, 588, 343), color, 'CHILDREN OF EARTH'),
                      glyph(image, vision, 'map-capital-production', (466, 343, 589, 356), color, '(AEROSPACE COMPLEX)', alternate='{AEROSPACE COMPLEX)')))
    return items, {}


def native_city_details(driver, raw):
    facilities = []
    with closing(original.NativeMemory(driver)) as memory:
        table = facility.production.BASE_TABLE
        stride = facility.production.BASE_STRIDE
        for base in raw['bases']:
            address = memory.address(table + base['runtime_id'] * stride)
            bits = memory.read(address + facility.FACILITY_OFFSET, facility.FACILITY_LENGTH)
            ids = [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]
            facilities.append({'base_slot': base['runtime_id'], 'owner': base['owner'], 'tile': [base['x'], base['y']],
                               'facility_ids': ids})
        capital = memory.address(table + CITY * stride)
        name = memory.text(capital + picker.anchors.BASE_NAME_OFFSET)
        project = facility.opening.project_name(memory, -FACILITY)
        opened = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
        draft = stock.read_draft(memory, 1) if opened else None
    if (name, project) != ('Children of Earth', original.token(NAME)):
        raise ProtocolError(f'Original TRACE810 native capital or facility definition differs: {name}, {project}')
    return facilities, draft


class AerospaceVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.trace = []
        self.primary = {}

    def observe(self, driver, phase, painter, modal=0, design=False):
        frame = self.directory / f'{phase}.png'
        deadline, error = time.monotonic() + 26, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                live = original.native(driver)
                state = free.source.accepted.source.support.original_world(driver, self.controller, live)
                if (live['turn'], state['all_faction_diplomacy']['modal']) != (TURN, modal):
                    raise VisionError('Original TRACE810 native year or modal has not settled')
                facilities, draft = native_city_details(driver, live)
                expected = dict(zip(former.PARTS, former.FUNGICIDE, strict=True), slot=FORMER, custom_name='') if design else None
                if draft != expected:
                    raise VisionError(f'Original TRACE810 Workshop draft differs: {draft}')
                coal, oak = [row for row in state['queues'] if row['owner'] == 1]
                if (coal['base_slot'], coal['tile'], oak['base_slot'], oak['tile']) != (CITY, SITE, 45, [4, 38]):
                    raise ProtocolError('Original TRACE810 native city slots or tiles differ')
                gaia = live['players'][0]
                if gaia['id'] != 1 or not gaia['is_human'] or TECH not in gaia['owned_tech_ids']:
                    raise ProtocolError('Original TRACE810 Gaian Orbital Spaceflight eligibility differs')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE810 requires the physical viewport')
                elements, extras = painter(image, frame)
                point = {'id': phase, 'native_turn': TURN, 'modal': modal, 'draft': draft, 'capital': coal, 'oak': oak,
                         'all_city_facilities': facilities, 'all_faction_energy': city.energy.balances(driver),
                         'native_design_registry': state['prototype_registry'], 'world': prior.traced_world(state),
                         'viewport_size': SIZE, 'locations': prior.location_set(elements), **extras}
                if phase in ('load-settled', 'map-return'):
                    point['camera'] = free.source.rover.map_camera.camera(driver)
                if phase == 'map-return':
                    point['capital_viewport_point'] = flight.projection(SITE, point['camera'], live['map']['width'])
                if phase in self.primary:
                    comparison = free.source.cityless.loaded_comparison(state, self.primary[phase])
                    if (not all(comparison['matched_scopes'].values()) or
                            comparison['idle_peer_slot'] != {'sealed': 2, 'reloaded': 0}):
                        raise ProtocolError(f'Original TRACE810 state diverges from its sealed primary at {phase}')
                    point['primary_comparison'] = comparison
                campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                self.trace.append(point)
                return point
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original TRACE810 {phase} did not settle: {error}')


def route(driver, vision):
    def point(label, painter, modal=0, design=False):
        return vision.observe(driver, label, painter, modal, design)

    current = point('load-settled', lambda image, _: map_view(image, vision, False))
    original.base.raw_key(driver, 'ctrl+b')
    current['input'] = {'control': 'base-locator', 'key': 'ctrl+b'}
    current = point('base-locator', lambda image, _: (former.earlier.locator_view(image, vision, 'children'), {}), 1)
    city.click(driver, current, 'zoom', (567, 354))
    current = point('children-city', lambda image, _: city_view(image, vision, False))
    city.click(driver, current, 'change', (187, 724))
    current = point('production-picker', lambda image, _: catalogue(image, vision, driver, 5), 1)
    city.click(driver, current, 'workshop', (459, 515))
    current = point('workshop-open', lambda image, frame: workshop(driver, frame, image, vision), 1, True)
    city.click(driver, current, 'cancel', (727, 525))
    current = point('workshop-cancelled', lambda image, _: catalogue(image, vision, driver, 5, returning=True), 1)
    city.click(driver, current, 'option-19', (782, 445))
    current = point('aerospace-focused', lambda image, _: catalogue(image, vision, driver, 19), 1)
    city.click(driver, current, 'ok', (561, 515))
    current = point('queued', lambda image, _: city_view(image, vision, True))
    city.click(driver, current, 'close-city', (648, 524))
    point('map-return', lambda image, _: map_view(image, vision, True))
    return vision.trace


def verify(trace, primary_catalogue):
    points = {row['id']: row for row in trace}
    origin, offered, returned, focused, queued, closed = (points[key] for key in (
        'load-settled', 'production-picker', 'workshop-cancelled', 'aerospace-focused', 'queued', 'map-return'))
    if (origin['capital']['project'], origin['capital']['minerals'], origin['capital']['waiting'],
            origin['all_faction_energy']['player:1']) != (FORMER, 9, [], 1012):
        raise ProtocolError('Original TRACE810 source city project, minerals or treasury differs')
    expected_capital = {**origin['capital'], 'project': -FACILITY}
    installed, = [row['facility_ids'] for row in origin['all_city_facilities'] if row['base_slot'] == CITY]
    if installed != [1, 3, 4, 6, 7]:
        raise ProtocolError('Original TRACE810 initial installed facilities differ')
    original = origin['world']
    native = original['native']
    queued_native = {**native, 'bases': [{**base, 'project_id': -FACILITY} if base['runtime_id'] == CITY else base
                                        for base in native['bases']]}
    for row in trace:
        world = row['world']
        changed = row['id'] in ('queued', 'map-return')
        capital = expected_capital if changed else origin['capital']
        queues = [capital if selection['base_slot'] == CITY else selection for selection in original['queues']]
        if (row['capital'] != capital or row['oak'] != origin['oak'] or world['native'] != (queued_native if changed else native) or
                world['queues'] != queues or any(world[key] != original[key] for key in ('tiles', 'selection', 'entity_locations')) or
                world['diplomacy'] != {**original['diplomacy'], 'modal': row['modal']} or
                any(row[key] != origin[key] for key in ('all_city_facilities', 'all_faction_energy', 'native_design_registry'))):
            raise ProtocolError(f'Original TRACE810 changed an unrelated city, facility or native actor at {row["id"]}')
    catalogue_state = offered['production_picker']
    if (catalogue_state != returned['production_picker'] or catalogue_state != {**primary_catalogue, 'selected': 5} or
            focused['production_picker'] != primary_catalogue or queued['world'] != closed['world']):
        raise ProtocolError('Original TRACE810 catalogue, Workshop return or city close state differs')
    names = {choice['label'] for choice in catalogue_state['options']}
    satellites = {name: name in names for name in SATELLITES}
    if any(satellites.values()):
        raise ProtocolError('Original TRACE810 unexpectedly offers a satellite in the measured city catalogue')
    return {'native_catalogue_matches_primary': True, 'facility_id': FACILITY, 'capital_after': expected_capital,
            'installed_capital_ids': installed, 'observed_city_satellite_offers': satellites,
            'project_preserved_on_map_return': True}


def capture(args, spec, directory):
    save, session, primary, primary_catalogue = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE810 replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), AerospaceVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE810 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE810 replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE810 profile contains an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        expected = spec['save']['sha256']
        replay.private_source(copied, expected)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE810 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2911)
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        vision.primary = primary
        trace = route(driver, vision)
        outcome = verify(trace, primary_catalogue)
        for path in (save, copied):
            replay.private_source(path, expected)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        result = {'load': loaded, 'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=expected, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE810 Aerospace production case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE810 case requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE810 Aerospace production adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE810 Aerospace production failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
