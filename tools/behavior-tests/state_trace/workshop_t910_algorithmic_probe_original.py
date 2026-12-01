#!/usr/bin/env python3
"""Observe an original TRACE910 Algorithmic Enhancement design and its production offer."""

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
from state_trace import workshop_t850_silksteel_armor_original as baseline
from ui import workshop_police_chassis_eligibility_original as ability_geometry
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t910-algorithmic-probe.json'
DOCUMENT = HERE / 'workshop-t910-algorithmic-probe-contract.md'
former, free = baseline.former, baseline.free
original, prior, replay, campaign, paint = baseline.original, baseline.prior, baseline.replay, baseline.campaign, baseline.paint
city, picker, glyph = baseline.city, baseline.picker, baseline.glyph
stock, geometry, nested = baseline.stock, baseline.geometry, baseline.nested
TURN, TECH, CAPITAL, OAK, OLD, NEW = 911, 42, 39, 40, 67, 71
SIZE = [1024, 768]
SOURCE_AWARD = 'campaign-my3009-nanominiaturization-award'
SOURCE_MAP = 'campaign-my3011-t910-verified-map'
START = (NEW, 1, 8, 1, 2, 0)
PROBE = (OLD, 1, 21, 1, 2, 0)
ENHANCEMENT = 1 << 28
ENHANCED = (NEW, 1, 21, 1, 2, ENHANCEMENT)
NEW_NAME = 'Enhanced Fusion Speeder Probe T'
PREVIEWS = {
    'fusion-probe': (('FUSION SPEEDER PROBE', 'TEAM'), 'EXAMINING PREVIOUS DESIGN', 1, 32),
    'algorithmic-draft': (('ENHANCED FUSION', 'SPEEDER PROBE TEAM'), 'NEW DESIGN BASED ON OLD', 1, 40),
    'ability-dialog-cancelled': (('ENHANCED FUSION', 'SPEEDER PROBE TEAM'), 'NEW DESIGN BASED ON OLD', 1, 40),
    'algorithmic-applied': (('ENHANCED FUSION', 'SPEEDER PROBE TEAM'), 'EXAMINING PREVIOUS DESIGN', 5, 40),
}
ABILITY_LABELS = (
    ('NO SPECIAL ABILITY', None),
    ('DEEP RADAR: SEES 2 SPACES', 'COST: 1 (LAND)'),
    ('COMM JAMMER: +50% VS. FAST UNITS', 'COST: 2 (ATTACK/DEFENSE)'),
    ('POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT', 'COST: 1'),
    ('ALGORITHMIC ENHANCEMENT: HALVES PROBE TEAM FAILURE', 'COST: 1'),
)


def fingerprint():
    digest = sha256(baseline.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(facility.__file__), Path(ability_geometry.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    source = spec['save']
    if folder.stat().st_mode & 0o077 or (source['filename'], spec['native_turn'], spec['nanominiaturization_technology'],
                                        spec['source_design_slot'], spec['new_design_slot'], spec['city_slot'],
                                        spec['city_tile']) != ('TRACE910.SAV', TURN, TECH, OLD, NEW, OAK, [4, 38]):
        raise ProtocolError('Original TRACE910 case does not match the declared Algorithmic Enhancement source')
    save = replay.private_source(folder / source['filename'], source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt = reads['session.private.json'], reads['save-910.private.json']
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 3011, 910, save.name) or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE910 save and source receipt disagree')
    award = reads[SOURCE_AWARD + '.private.json']['native']
    render = reads[SOURCE_AWARD + '.ocr-lines.private.json']
    labels = ('Nanominiaturization', 'Algorithmic Enhancement')
    measured = [row for row in render['lines'] if row['label'] in labels]
    if (award['turn'], award['players'][0]['id'], render['size'], tuple(row['label'] for row in measured)) != (
            909, 1, SIZE, labels) or TECH not in award['players'][0]['owned_tech_ids']:
        raise ProtocolError('Original Nanominiaturization award receipts disagree')
    unlock = {'native_turn': award['turn'], 'technology': TECH, 'owner': 1,
              'locations': prior.location_set([paint.element(id_, 'text', label, row['bounds'], 'glyph-pixels')
                                                for id_, label, row in zip(('technology-award', 'ability-unlock'), labels, measured,
                                                                           strict=True)])}
    return save, session, reads[SOURCE_MAP + '.private.json'], unlock


def workshop(driver, image, vision, phase):
    if phase == 'workshop':
        return baseline.workshop(driver, image, vision, phase)
    names, status, focus, cost = PREVIEWS[phase]
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    pixels = image.load()
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, vision.vision)
    if buttons.keys() != geometry.geometry.BUTTONS - ({'apply'} if phase == 'algorithmic-applied' else set()):
        raise VisionError('Original Workshop actions differ from the measured phase')
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, local in native.items():
        client = geometry.geometry.translate_rect(local, x, y)
        caption = identity.replace('-', ' ').upper()
        if identity in geometry.geometry.CARDS:
            area = geometry.geometry.card_frame(client)
            if tuple(area) not in cards:
                raise VisionError(f'Original Workshop card {identity} lost its painted outline')
            items.append(paint.element(identity, 'card', caption, area, 'native-rect-and-paint', 'workshop'))
        elif identity in buttons:
            if buttons[identity] != client:
                raise VisionError(f'Original Workshop button {identity} differs from its native rectangle')
            left, top, right, bottom = client
            items.extend((paint.element(identity, 'button', caption, client, 'native-rect-and-paint', 'workshop'),
                          glyph(image, vision, identity + '-label', (left + 3, top + 2, right - 3, bottom - 2),
                                paint.BLACK, caption, identity)))
        else:
            items.append(paint.element(identity, 'button', caption, client, 'native-rect', 'workshop', visible=False))
    color = stock.WORKSHOP_TEXT
    for identity, area, label in (('workshop-title', (380, 580, 651, 616), 'DESIGN WORKSHOP'),
                                   ('draft-status', (350, 650, 671, 673), status),
                                   ('preview-name-1', (371, 209, 653, 225), names[0]),
                                   ('preview-name-2', (371, 225, 653, 241), names[1])):
        items.append(glyph(image, vision, identity, area, color, label))
    parts = (('chassis', (248, 236, 344, 259)), ('weapon-slot', (248, 320, 344, 355)),
             ('armor', (248, 413, 344, 449)), ('reactor', (679, 234, 775, 259)),
             ('ability-1', (680, 318, 775, 355)), ('ability-2', (680, 412, 775, 445)))
    for identity, area in parts:
        items.append(paint.element(identity + '-current-label', 'text', None, paint.bounds(image, area, {color}),
                                   'glyph-pixels', identity))
    preview = {'name': ' '.join(names), 'status': status, 'roster_highlight': focus,
               'cost_minerals': cost, 'prototype_status': 'PROTOTYPE COMPLETE'}
    items.append(glyph(image, vision, 'preview-cost', (420, 241, 604, 257), (255, 0, 0), f'COST: {cost}!'))
    items.append(glyph(image, vision, 'prototype-status', (420, 257, 604, 273), color, 'PROTOTYPE COMPLETE'))
    roster = nested.roster_cells(image, pixels)
    if [row['column'] for row in roster if row['highlighted']] != [focus]:
        raise VisionError('Original Workshop roster focus differs from its settled phase')
    for row in roster:
        column = row['column']
        identity = f'roster-{column}'
        label = '4. FUSION' if column == 1 else '8. ENHANCED' if (column, phase) == (5, 'algorithmic-applied') else None
        items.append(paint.element(identity, 'option', label, row['bounds'], 'painted-frame', 'workshop',
                                   selected=row['highlighted']))
        if row['glyph_bounds'] is not None:
            if label is not None:
                left, top, right, _ = row['bounds']
                ink = glyph(image, vision, identity + '-label', (left + 3, top + 2, right - 3, top + 14),
                            nested.ROSTER_GLYPH, label, identity)
            else:
                ink = paint.element(identity + '-label', 'text', None, row['glyph_bounds'], 'glyph-pixels', identity)
            items.append(ink)
    values = {'preview': preview, 'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}}
    return items, values


def abilities(image, vision, selected):
    source = ability_geometry.ability_picker(image, vision.vision)
    options = [row for row in source if row['role'] == 'option']
    if len(options) != len(ABILITY_LABELS) or [item['row'] for item in options if item['selected']] != [selected]:
        raise VisionError('Original Algorithmic Enhancement picker rows or focus differ')
    items = [row for row in source if not row['id'].startswith('option-')]
    for index, (option, (label, cost)) in enumerate(zip(options, ABILITY_LABELS, strict=True)):
        identity = option['id']
        _, top, _, bottom = option['bounds']
        color = ability_geometry.HOVER_INK if option['hovered'] else paint.BLACK
        items.extend(({**option, 'label': label},
                      glyph(image, vision, identity + '-label', (214, top + 1, 630, bottom), color, label, identity)))
        if cost is not None:
            items.append(glyph(image, vision, identity + '-cost', (630, top + 1, 809, bottom), color, cost, identity,
                               alternate='COST: 2 (ATTACK/DEFENSE}' if index == 2 else None))
    return items, {'ability_picker': {'selected_row': selected, 'labels': [label for label, _ in ABILITY_LABELS],
                                     'algorithmic_enhancement_add_on_cost': 1}}


def native_options(driver):
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1
                or memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original TRACE910 City Change is not open')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + OAK * picker.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, count, visible) != (1, address, 5, 4, 135, 108, 26, 20):
            raise ProtocolError('Original TRACE910 production city identity or native grid differs')
        lists = [former.read_catalogue_list(memory, root + picker.PICKER_FIRST_LIST + index * picker.PICKER_LIST_BYTES, count)
                 for index in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [quote, effect]}
                   for (identity, label), (_, quote), (_, effect) in zip(*lists, strict=True)]
    return {'city_slot': OAK, 'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def catalogue(image, vision, state, selected):
    items, extra = baseline.catalogue(image, vision, state, 0, selected)
    for index in (7, 8):
        left, top, right, _ = city.naval.native_cell_region(index)
        caption = next(row for row in items if row['id'] == f'option-{index}-label')
        caption['bounds'] = paint.bounds(image, (left + 3, top + 5, right - 2, top + 36),
                                         picker.TITLE_COLORS | {(218, 134, 119)})
    return items, extra


def city_view(image, vision):
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK'),
             glyph(image, vision, 'project-turns', (27, 726, 122, 741), (68, 100, 160), 'TURNS: 16'),
             glyph(image, vision, 'mineral-intake', (448, 350, 527, 367), (144, 184, 228), '002-001',
                   alternate='002 - 001'),
             glyph(image, vision, 'mineral-surplus', (722, 351, 757, 367), (176, 212, 235), '+001')]
    for number, name in enumerate(('HOLOGRAM', 'THEATRE')):
        top = 639 + number * 15
        items.append(glyph(image, vision, f'project-name-{number}', (10, top, 136, top + 15), (235, 235, 235), name))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {}


class EnhancedProbeVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.primary = None
        self.trace = []

    def observe(self, driver, phase, painter, modal=0, parts=None):
        frame = self.directory / f'{phase}.png'
        deadline, error = time.monotonic() + 26, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                live = original.native(driver)
                state = free.source.accepted.source.support.original_world(driver, self.controller, live)
                if (live['turn'], state['all_faction_diplomacy']['modal']) != (TURN, modal):
                    raise VisionError('Original TRACE910 year or modal has not settled')
                gaia = live['players'][0]
                if gaia['id'] != 1 or not gaia['is_human'] or TECH not in gaia['owned_tech_ids']:
                    raise ProtocolError('Original Gaian Nanominiaturization readback differs')
                with closing(original.NativeMemory(driver)) as memory:
                    opened = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
                    draft = stock.read_draft(memory, 1) if opened else None
                    address = memory.address(facility.production.BASE_TABLE + CAPITAL * facility.production.BASE_STRIDE)
                    bits = memory.read(address + facility.FACILITY_OFFSET, facility.FACILITY_LENGTH)
                    facilities = [identity for identity in range(1, 70) if bits[identity // 8] & (1 << (identity % 8))]
                wanted = None if parts is None else dict(zip(('slot', *former.PARTS), parts, strict=True), custom_name='')
                if draft != wanted:
                    raise VisionError(f'Original TRACE910 native draft has not settled: {draft}')
                capital, oak = [row for row in state['queues'] if row['owner'] == 1]
                if (capital['base_slot'], capital['tile'], oak['base_slot'], oak['tile']) != (CAPITAL, [0, 38], OAK, [4, 38]):
                    raise ProtocolError('Original TRACE910 native city identities differ')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE910 requires its physical viewport')
                elements, extras = painter(image)
                point = {'id': phase, 'native_turn': TURN, 'modal': modal, 'draft': draft, 'capital': capital, 'oak': oak,
                         'all_faction_energy': city.energy.balances(driver), 'world': prior.traced_world(state),
                         'native_design_registry': state['prototype_registry'], 'capital_installed_facilities': facilities,
                         'viewport_size': SIZE, 'locations': prior.location_set(elements), **extras}
                if phase in ('load-settled', 'workshop-done', 'final-map'):
                    camera = point['camera'] = free.source.rover.map_camera.camera(driver)
                    for ident, base in (('capital', capital), ('oak', oak)):
                        point[ident + '_viewport_point'] = baseline.prior_case.flight.projection(
                            base['tile'], camera, live['map']['width'])
                if phase == 'load-settled':
                    comparison = free.source.cityless.loaded_comparison(state, self.primary)
                    if (not all(comparison['matched_scopes'].values()) or
                            comparison['idle_peer_slot'] != {'sealed': 2, 'reloaded': 0}):
                        raise ProtocolError('Original TRACE910 loaded world differs from the sealed origin')
                    point['primary_comparison'] = comparison
                campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                self.trace.append(point)
                print(f'Observed original TRACE910 {phase}', file=sys.stderr, flush=True)
                return point
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original TRACE910 {phase} did not settle: {error}')


def route(driver, vision):
    def point(label, painter, modal=0, parts=None):
        return vision.observe(driver, label, painter, modal, parts)

    def workshop_point(label, parts):
        return point(label, lambda image: workshop(driver, image, vision, label), 1, parts)

    def map_view(image, final=False):
        items, extra = former.earlier.probe.map_paint(image, vision, 3011)
        color = (16, 228, 0)
        dx, dy = (-192, -96) if final else (0, 0)
        items.extend((glyph(image, vision, 'map-capital', (470 + dx, 423 + dy, 589 + dx, 439 + dy), color,
                            'CHILDREN OF EARTH'),
                      glyph(image, vision, 'map-oak', (662 + dx, 423 + dy, 784 + dx, 439 + dy), color,
                            'RESPLENDENT OAK', alternate='RESPLENUENT OAK')))
        return items, extra

    def key(current, control, name):
        original.base.raw_key(driver, name)
        current['input'] = {'control': control, 'key': name}

    current = point('load-settled', map_view)
    key(current, 'design-workshop', 'u')
    current = workshop_point('workshop', START)
    city.click(driver, current, 'roster-1', (132, 730))
    current = workshop_point('fusion-probe', PROBE)
    city.click(driver, current, 'ability-1', (727, 308))
    current = point('ability-picker', lambda image: abilities(image, vision, 0), 2, PROBE)
    city.click(driver, current, 'option-4', (390, 420))
    current = point('algorithmic-focused', lambda image: abilities(image, vision, 4), 2, PROBE)
    city.click(driver, current, 'ok', (359, 453))
    current = workshop_point('algorithmic-draft', ENHANCED)
    city.click(driver, current, 'ability-1', (727, 308))
    current = point('algorithmic-reopened', lambda image: abilities(image, vision, 0), 2, ENHANCED)
    city.click(driver, current, 'cancel', (663, 453))
    current = workshop_point('ability-dialog-cancelled', ENHANCED)
    city.click(driver, current, 'apply', (295, 499))
    current = workshop_point('algorithmic-applied', ENHANCED)
    city.click(driver, current, 'done', (295, 525))
    current = point('workshop-done', map_view)
    key(current, 'base-locator', 'ctrl+b')
    current = point('base-locator', lambda image: (former.earlier.locator_view(image, vision, 'children'), {}), 1)
    city.click(driver, current, 'oak', (260, 320))
    current = point('locator-oak-selected', lambda image: (former.earlier.locator_view(image, vision, 'oak'), {}), 1)
    city.click(driver, current, 'zoom', (567, 354))
    current = point('oak-city', lambda image: city_view(image, vision))
    city.click(driver, current, 'change', (187, 724))
    current = point('oak-choose-production', lambda image: catalogue(image, vision, native_options(driver), 15), 1)
    city.click(driver, current, 'option-8', (632, 231))
    current = point('oak-enhanced-focus', lambda image: catalogue(image, vision, native_options(driver), 8), 1)
    city.click(driver, current, 'cancel', (665, 515))
    current = point('oak-cancelled', lambda image: city_view(image, vision))
    city.click(driver, current, 'close-city', (648, 524))
    point('final-map', lambda image: map_view(image, final=True))
    return vision.trace


def verify(trace):
    points = {row['id']: row for row in trace}
    origin = trace[0]
    base_world = origin['world']
    before = {row['slot']: row for row in origin['native_design_registry']}
    applied = {'slot': NEW, 'name': NEW_NAME, 'chassis': 1, 'weapon': 21, 'armor': 1, 'reactor': 2,
               'capacity': 0, 'cost': 5, 'abilities': ENHANCEMENT, 'obsolete': 0, 'flags': 261, 'prototyped': True}
    if (NEW in before or (before[OLD]['name'], before[OLD]['flags'], before[OLD]['obsolete']) != (
            'Fusion Speeder Probe Team', 133, 0) or
            (origin['capital']['project'], origin['capital']['minerals'], origin['capital']['waiting'],
             origin['oak']['project'], origin['oak']['minerals'], origin['oak']['waiting']) != (-69, 1, [], -11, 32, []) or
            list(origin['all_faction_energy'].values()) != [714, 153, 24, 110, 14, 17, 17]):
        raise ProtocolError('Original TRACE910 starting design, city, or treasury scope differs')
    after_selection = {**before, OLD: {**before[OLD], 'flags': 5}}
    after_apply = {**after_selection, NEW: applied}
    wanted = before
    native = base_world['native']
    oak_doctors_before = [3, 1, 3, 1]
    oak_doctors_after = [3, 1, 1, 1]
    oak = next(row for row in native['bases'] if row['runtime_id'] == OAK)
    if oak['doctor_codes'] != oak_doctors_before:
        raise ProtocolError('Original TRACE910 Oak specialist codes differ before opening the city')
    native_after_city = {**native, 'bases': [{**row, 'doctor_codes': oak_doctors_after}
                                           if row['runtime_id'] == OAK else row for row in native['bases']]}
    expected_native = native
    for point in trace:
        phase = point['id']
        if phase == 'fusion-probe':
            wanted = after_selection
        if phase == 'algorithmic-applied':
            wanted = after_apply
        if phase == 'oak-city':
            expected_native = native_after_city
        world = point['world']
        expected = {**base_world, 'native': expected_native, 'prototypes': world['prototypes'],
                    'diplomacy': {**base_world['diplomacy'], 'modal': point['modal']}}
        if (world != expected or point['all_faction_energy'] != origin['all_faction_energy'] or
                point['native_design_registry'] != [wanted[slot] for slot in sorted(wanted)] or
                point['capital_installed_facilities'] != [1, 3, 4, 6, 7, 29]):
            raise ProtocolError(f'Original TRACE910 world changed outside the measured Workshop and city changes at {phase}')
    initial = points['oak-choose-production']['production_picker']
    focused = points['oak-enhanced-focus']['production_picker']
    offers = focused['options'][7:9]
    if ({**initial, 'selected': 8} != focused or offers != [
            {'native_id': OLD, 'label': 'Fusion Speeder Probe Team', 'details': ['0 turns', '0-2-2*2']},
            {'native_id': NEW, 'label': NEW_NAME, 'details': ['8 turns', '0-2-2*2']}]):
        raise ProtocolError('Original TRACE910 Oak production inventory or offered Probe details differ')
    return {'applied_design': applied, 'source_flags': [133, 5], 'source_obsolete': before[OLD]['obsolete'],
            'initial_offer_indices': [7, 8], 'offers': offers, 'oak_after_cancel': points['oak-cancelled']['oak'],
            'oak_doctor_codes_on_city_open': {'before': oak_doctors_before, 'after': oak_doctors_after}}


def capture(args, spec, directory):
    save, session, primary, unlock = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE910 replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), EnhancedProbeVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE910 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE910 replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE910 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE910 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 3011)
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        vision.primary = primary
        trace = route(driver, vision)
        outcome = verify(trace)
        for path in (save, copied):
            replay.private_source(path, expected)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        result = {'source_unlock': unlock, 'load': loaded, 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original TRACE910 Algorithmic Enhancement case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE910 case requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE910 adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE910 Algorithmic Enhancement failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
