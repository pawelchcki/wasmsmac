#!/usr/bin/env python3
"""Observe an original TRACE880 Photon Wall design and its production offer."""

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
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t880-photon-wall.json'
DOCUMENT = HERE / 'workshop-t880-photon-wall-contract.md'
former, free = baseline.former, baseline.free
original, prior, replay, campaign, paint = baseline.original, baseline.prior, baseline.replay, baseline.campaign, baseline.paint
city, picker, glyph = baseline.city, baseline.picker, baseline.glyph
stock, geometry, nested = baseline.stock, baseline.geometry, baseline.nested
TURN, TECH, CAPITAL, OAK, OLD, NEW = 881, 40, 39, 40, 68, 71
SIZE = [1024, 768]
SOURCE_AWARD = 'campaign-my2968-photon-wave-mechanics-award'
SOURCE_MAP = 'campaign-my2981-t880-verified-map'
START = (NEW, 1, 8, 1, 2, 0)
INFANTRY = (OLD, 0, 1, 0, 2, 0)
PHOTON = (NEW, 0, 1, 4, 2, 0)
PREVIEWS = {
    'photon-draft': ('PHOTON GARRISON', 'NEW DESIGN BASED ON OLD', 2),
    'photon-picker-dismissed': ('PHOTON GARRISON', 'DESIGNING NEW UNIT (SLOT #8)', 5),
    'photon-applied': ('PHOTON GARRISON', 'EXAMINING PREVIOUS DESIGN', 5),
}


def fingerprint():
    digest = sha256(baseline.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(facility.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    source = spec['save']
    if folder.stat().st_mode & 0o077 or (source['filename'], spec['native_turn'], spec['photon_wave_mechanics_technology'],
                                        spec['source_design_slot'], spec['new_design_slot'], spec['city_slot'],
                                        spec['city_tile']) != ('TRACE880.SAV', TURN, TECH, OLD, NEW, CAPITAL, [0, 38]):
        raise ProtocolError('Original TRACE880 case does not match the declared Photon Wall source')
    save = replay.private_source(folder / source['filename'], source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt = reads['session.private.json'], reads['save-880.private.json']
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 2981, 880, save.name) or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE880 save and source receipt disagree')
    award = reads[SOURCE_AWARD + '.private.json']['native']
    render = reads[SOURCE_AWARD + '.ocr-lines.private.json']
    labels = ('Photon/Wave Mechanics', 'Photon Wall (5}')
    measured = [row for row in render['lines'] if row['label'] in labels]
    if (award['turn'], award['players'][0]['id'], render['size'], tuple(row['label'] for row in measured)) != (
            868, 1, SIZE, labels) or TECH not in award['players'][0]['owned_tech_ids']:
        raise ProtocolError('Original Photon/Wave Mechanics award receipts disagree')
    unlock = {'native_turn': award['turn'], 'technology': TECH, 'owner': 1,
              'locations': prior.location_set([paint.element(id_, 'text', label, row['bounds'], 'glyph-pixels')
                                                for id_, label, row in zip(('technology-award', 'armor-unlock'), labels, measured,
                                                                           strict=True)])}
    return save, session, reads[SOURCE_MAP + '.private.json'], unlock


def workshop(driver, image, vision, phase):
    if phase in ('workshop', 'laser-infantry'):
        return baseline.workshop(driver, image, vision, phase)
    name, status, focus = PREVIEWS[phase]
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    pixels = image.load()
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, vision.vision)
    if buttons.keys() != geometry.geometry.BUTTONS - ({'apply'} if phase == 'photon-applied' else set()):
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
                                   ('preview-name', (371, 209, 653, 225), name)):
        items.append(glyph(image, vision, identity, area, color, label))
    parts = (('chassis', (248, 236, 344, 259)), ('weapon-slot', (248, 320, 344, 355)),
             ('armor', (248, 413, 344, 449)), ('reactor', (679, 234, 775, 259)),
             ('ability-1', (680, 318, 775, 355)), ('ability-2', (680, 412, 775, 445)))
    for identity, area in parts:
        items.append(paint.element(identity + '-current-label', 'text', None, paint.bounds(image, area, {color}),
                                   'glyph-pixels', identity))
    preview = {'name': name, 'status': status, 'roster_highlight': focus}
    items.append(glyph(image, vision, 'preview-cost', (371, 225, 653, 241), color, 'COST: 24'))
    items.append(glyph(image, vision, 'prototype-status', (371, 241, 653, 257), color, 'PROTOTYPE COST: 24'))
    preview.update(cost_minerals=24, prototype_status='PROTOTYPE COST: 24')
    roster = nested.roster_cells(image, pixels)
    if [row['column'] for row in roster if row['highlighted']] != [focus]:
        raise VisionError('Original Workshop roster focus differs from its settled phase')
    for row in roster:
        column = row['column']
        identity = f'roster-{column}'
        label = '5. LASER' if column == 2 else '8. PHOTON' if (column, phase) == (5, 'photon-applied') else None
        items.append(paint.element(identity, 'option', label, row['bounds'], 'painted-frame', 'workshop',
                                   selected=row['highlighted']))
        if row['glyph_bounds'] is not None:
            if label is not None:
                ink = glyph(image, vision, identity + '-label', row['glyph_bounds'], nested.ROSTER_GLYPH, label, identity)
            else:
                ink = paint.element(identity + '-label', 'text', None, row['glyph_bounds'], 'glyph-pixels', identity)
            items.append(ink)
    values = {'preview': preview, 'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}}
    return items, values


def armor(image, vision, selected):
    layout = baseline.campaign_measure.component_layout(image, vision.vision, 'armor')
    named = {(0, 0): 'NO ARMOR', (0, 1): 'SYNTHMETAL ARMOR', (0, 2): 'PLASMA STEEL ARMOR',
             (0, 3): 'SILKSTEEL ARMOR', (0, 4): 'PHOTON WALL', (2, 0): 'PULSE 3 ARMOR'}
    cells = layout['cells']
    if (len(cells) != 14 or [(row['row'], row['column']) for row in cells if row['highlighted']] != [selected] or
            {(row['row'], row['column']): row['label'] for row in cells if row['label']} != named):
        raise VisionError('Original Armor page labels, cell count or focus differ')
    items = [paint.element('armor-picker', 'panel', 'Armor picker', layout['frame'], 'visible-painted-frame')]
    for row in cells:
        key = row['row'], row['column']
        identity = f'cell-{key[0]}-{key[1]}'
        items.append(paint.element(identity, 'option' if key in named else 'unlabelled-cell', row['label'], row['bounds'],
                                   'visible-painted-frame', 'armor-picker', selected=row['highlighted'],
                                   row=key[0], column=key[1]))
        for index, ink in enumerate(row['glyphs']):
            items.append(paint.element(f'{identity}-label-{index}', 'text', ink['label'], ink['bounds'],
                                       'glyph-pixels', identity))
        if key in named:
            left, _, right, bottom = row['bounds']
            for id2, area, label in (('shielding', (left + 2, bottom - 18, right - 20, bottom - 2), 'SHIELDING'),
                                      ('value', (right - 13, bottom - 18, right - 2, bottom - 2), '5')):
                measured = (glyph(image, vision, f'{identity}-{id2}', area, stock.WORKSHOP_TEXT, label, identity)
                            if key == (0, 4) else paint.element(f'{identity}-{id2}', 'text', None,
                                                                paint.bounds(image, area, {stock.WORKSHOP_TEXT}),
                                                                'glyph-pixels', identity))
                items.append(measured)
    return items, {'armor_picker': {'highlighted_cell': list(selected), 'cell_count': len(cells),
                                   'labelled_cells': list(named.values()), 'photon_shielding': 5}}


def native_options(driver):
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1
                or memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original TRACE880 City Change is not open')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + CAPITAL * picker.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, count, visible) != (1, address, 5, 4, 135, 108, 25, 20):
            raise ProtocolError('Original TRACE880 production city identity or native grid differs')
        lists = [former.read_catalogue_list(memory, root + picker.PICKER_FIRST_LIST + index * picker.PICKER_LIST_BYTES, count)
                 for index in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [quote, effect]}
                   for (identity, label), (_, quote), (_, effect) in zip(*lists, strict=True)]
    return {'city_slot': CAPITAL, 'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def catalogue(image, vision, state, first, selected):
    items, extra = baseline.catalogue(image, vision, state, first, selected)
    if first:
        for index in (21, 22):
            left, top, right, _ = city.naval.native_cell_region(index - first)
            item = next(row for row in items if row['id'] == f'option-{index}-label')
            item['bounds'] = paint.bounds(image, (left + 3, top + 5, right - 2, top + 35),
                                          picker.TITLE_COLORS | {(218, 134, 119)})
    return items, extra


def city_view(image, vision):
    title = glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH')
    items = [title, glyph(image, vision, 'facilities-title', (712, 100, 851, 120), (53, 61, 115), 'BASE FACILITIES'),
             glyph(image, vision, 'aerospace-complex', (717, 193, 845, 207), (59, 111, 128), 'AEROSPACE COMPLEX',
                   'facilities-title')]
    for number, name in enumerate(('STOCKPILE', 'ENERGY')):
        top = 639 + number * 15
        items.append(glyph(image, vision, f'project-name-{number}', (10, top, 136, top + 15), (235, 235, 235), name))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {}


class PhotonVision(campaign.CampaignVision):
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
                    raise VisionError('Original TRACE880 year or modal has not settled')
                gaia = live['players'][0]
                if gaia['id'] != 1 or not gaia['is_human'] or TECH not in gaia['owned_tech_ids']:
                    raise ProtocolError('Original Gaian Photon/Wave Mechanics readback differs')
                with closing(original.NativeMemory(driver)) as memory:
                    opened = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
                    draft = stock.read_draft(memory, 1) if opened else None
                    address = memory.address(facility.production.BASE_TABLE + CAPITAL * facility.production.BASE_STRIDE)
                    bits = memory.read(address + facility.FACILITY_OFFSET, facility.FACILITY_LENGTH)
                    facilities = [identity for identity in range(1, 70) if bits[identity // 8] & (1 << (identity % 8))]
                wanted = None if parts is None else dict(zip(('slot', *former.PARTS), parts, strict=True), custom_name='')
                if draft != wanted:
                    raise VisionError(f'Original TRACE880 native draft has not settled: {draft}')
                capital, oak = [row for row in state['queues'] if row['owner'] == 1]
                if (capital['base_slot'], capital['tile'], oak['base_slot'], oak['tile']) != (CAPITAL, [0, 38], OAK, [4, 38]):
                    raise ProtocolError('Original TRACE880 native city identities differ')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE880 requires its physical viewport')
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
                        raise ProtocolError('Original TRACE880 loaded world differs from the sealed origin')
                    point['primary_comparison'] = comparison
                campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                self.trace.append(point)
                print(f'Observed original TRACE880 {phase}', file=sys.stderr, flush=True)
                return point
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original TRACE880 {phase} did not settle: {error}')


def route(driver, vision):
    def point(label, painter, modal=0, parts=None):
        return vision.observe(driver, label, painter, modal, parts)

    def workshop_point(label, parts):
        return point(label, lambda image: workshop(driver, image, vision, label), 1, parts)

    def picker_point(label, first, selected):
        return point(label, lambda image: catalogue(image, vision, native_options(driver), first, selected), 1)

    def map_view(image, final=False):
        items, extra = former.earlier.probe.map_paint(image, vision, 2981)
        color = (16, 228, 0)
        dx = 192 if final else 0
        items.extend((glyph(image, vision, 'map-capital', (278 + dx, 327, 398 + dx, 343), color, 'CHILDREN OF EARTH'),
                      glyph(image, vision, 'map-oak', (470 + dx, 327, 590 + dx, 343), color, 'RESPLENDENT OAK',
                            alternate='RESPLENUENT OAK')))
        return items, extra

    def key(current, control, name):
        original.base.raw_key(driver, name)
        current['input'] = {'control': control, 'key': name}

    current = point('load-settled', map_view)
    key(current, 'design-workshop', 'u')
    current = workshop_point('workshop', START)
    city.click(driver, current, 'roster-2', (205, 730))
    current = workshop_point('laser-infantry', INFANTRY)
    city.click(driver, current, 'armor', (295, 402))
    current = point('armor-picker', lambda image: armor(image, vision, (0, 0)), 2, INFANTRY)
    city.click(driver, current, 'cell-0-4', (727, 216))
    current = workshop_point('photon-draft', PHOTON)
    city.click(driver, current, 'armor', (295, 402))
    current = point('photon-focused-picker', lambda image: armor(image, vision, (0, 4)), 2, PHOTON)
    key(current, 'dismiss-armor-picker', 'Escape')
    current = workshop_point('photon-picker-dismissed', PHOTON)
    city.click(driver, current, 'apply', (295, 499))
    current = workshop_point('photon-applied', PHOTON)
    city.click(driver, current, 'done', (295, 525))
    current = point('workshop-done', map_view)
    key(current, 'base-locator', 'ctrl+b')
    current = point('base-locator', lambda image: (former.earlier.locator_view(image, vision, 'children'), {}), 1)
    city.click(driver, current, 'zoom', (567, 354))
    current = point('children-city', lambda image: city_view(image, vision))
    city.click(driver, current, 'change', (187, 724))
    current = picker_point('children-choose-production', 5, 23)
    city.click(driver, current, 'scroll-up', (876, 99))
    current = picker_point('capital-first-page', 0, 23)
    city.click(driver, current, 'option-3', (583, 136))
    current = picker_point('capital-photon-focus', 0, 3)
    city.click(driver, current, 'cancel', (665, 515))
    current = point('capital-cancelled', lambda image: city_view(image, vision))
    city.click(driver, current, 'close-city', (648, 524))
    point('final-map', lambda image: map_view(image, final=True))
    return vision.trace


def verify(trace):
    points = {row['id']: row for row in trace}
    origin = trace[0]
    base_world = origin['world']
    before = {row['slot']: row for row in origin['native_design_registry']}
    applied = {'slot': NEW, 'name': 'Photon Garrison', 'chassis': 0, 'weapon': 1, 'armor': 4, 'reactor': 2,
               'capacity': 0, 'cost': 3, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}
    if (NEW in before or (before[OLD]['name'], before[OLD]['flags'], before[OLD]['obsolete']) != ('Laser Infantry', 197, 0)
            or (origin['capital']['project'], origin['capital']['minerals'], origin['capital']['waiting'],
                origin['oak']['project'], origin['oak']['minerals'], origin['oak']['waiting']) != (-69, 1, [], -11, 2, [])
            or list(origin['all_faction_energy'].values()) != [928, 0, 24, 110, 14, 17, 17]):
        raise ProtocolError('Original TRACE880 starting design or city scope differs')
    after_selection = {**before, OLD: {**before[OLD], 'flags': 69}}
    after_apply = {**after_selection, NEW: applied}
    wanted = before
    for point in trace:
        phase = point['id']
        if phase == 'laser-infantry':
            wanted = after_selection
        if phase == 'photon-applied':
            wanted = after_apply
        world = point['world']
        expected = {**base_world, 'prototypes': world['prototypes'],
                    'diplomacy': {**base_world['diplomacy'], 'modal': point['modal']}}
        if (world != expected or point['all_faction_energy'] != origin['all_faction_energy'] or
                point['native_design_registry'] != [wanted[slot] for slot in sorted(wanted)] or
                point['capital_installed_facilities'] != [1, 3, 4, 6, 7, 29]):
            raise ProtocolError(f'Original TRACE880 world changed outside the measured design registry at {phase}')
    pages = [points[phase]['production_picker'] for phase in ('children-choose-production', 'capital-first-page', 'capital-photon-focus')]
    options = pages[-1]['options']
    offers = [options[index] for index in (0, 3)]
    if (any(page['options'] != options for page in pages) or offers != [
            {'native_id': OLD, 'label': 'Laser Infantry', 'details': ['23 turns', '2-1-1*2']},
            {'native_id': NEW, 'label': 'Photon Garrison', 'details': ['23 turns', '2-5-1*2']}]):
        raise ProtocolError('Original TRACE880 production inventories or offered unit details differ')
    orbital_offers = options[21:23]
    if orbital_offers != [
            {'native_id': 65, 'label': 'Sky Hydroponics Lab', 'details': ['95 turns', '+1 Nutrient ALL BASES']},
            {'native_id': 67, 'label': 'Orbital Power Transmitter', 'details': ['95 turns', '+1 Energy ALL BASES']}]:
        raise ProtocolError('Original TRACE880 orbital offers differ in this complete catalogue')
    return {'applied_design': applied, 'source_flags': [197, 69], 'source_obsolete': before[OLD]['obsolete'],
            'initial_offer_indices': [0, 3], 'offers': offers, 'orbital_offers': orbital_offers,
            'capital_after_cancel': points['capital-cancelled']['capital']}


def capture(args, spec, directory):
    save, session, primary, unlock = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE880 replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), PhotonVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE880 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE880 replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE880 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE880 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2981)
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
        raise ProtocolError('Undeclared original TRACE880 Photon Wall case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE880 case requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE880 adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE880 Photon Wall failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
