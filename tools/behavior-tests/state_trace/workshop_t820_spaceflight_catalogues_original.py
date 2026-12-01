#!/usr/bin/env python3
"""Observe two original TRACE820 city production catalogues and cancellation."""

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
from state_trace import workshop_t810_aerospace_production_original as earlier
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t820-spaceflight-catalogues.json'
DOCUMENT = HERE / 'workshop-t820-spaceflight-catalogues-contract.md'
former, flight, free = earlier.former, earlier.flight, earlier.free
original, prior, replay, campaign, paint = earlier.original, earlier.prior, earlier.replay, earlier.campaign, earlier.paint
city, picker, glyph = earlier.city, earlier.picker, earlier.glyph
TURN, TECH, SIZE = 821, 66, [1024, 768]
OAK, CAPITAL = 45, 44
NATIVE_CITIES = {'oak': {'slot': OAK, 'tile': [4, 38]}, 'capital': {'slot': CAPITAL, 'tile': [0, 38]}}
CATALOGUES = {OAK: (27, 22, '26 turns'), CAPITAL: (24, 19, '45 turns')}
SOURCE = 'campaign-my2921-orbit-'
PRIMARY = {'load-settled': 'campaign-my2921-t820-verified-map',
           'oak-picker': SOURCE + 'oak-picker', 'oak-cancelled': SOURCE + 'oak-picker-cancelled',
           'capital-picker': SOURCE + 'capital-picker', 'capital-cancelled': SOURCE + 'capital-picker-cancelled',
           'final-map': SOURCE + 'both-catalogues-map-return'}


def fingerprint():
    digest = sha256(earlier.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    source = spec['save']
    if folder.stat().st_mode & 0o077 or (source['filename'], spec['native_turn'], spec['advanced_spaceflight_technology'],
                                        spec['cities']) != ('TRACE820.SAV', TURN, TECH, NATIVE_CITIES):
        raise ProtocolError('Original TRACE820 case does not match the two sealed city observations')
    save = replay.private_source(folder / source['filename'], source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt = reads['session.private.json'], reads['save-820.private.json']
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 2921, 820, save.name) or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE820 save and source receipt disagree')
    catalogues = {}
    for name, city_row in NATIVE_CITIES.items():
        phase = f'{name}-picker'
        native = reads[PRIMARY[phase] + '.native-picker.private.json']
        slot = city_row['slot']
        if (native['city_slot'], native['city_tile'], native['native_turn'], native['owner'], native['selected_index'],
                native['first_index'], native['visible'], len(native['native_options']), native['checkpoint_sha256']) != (
                slot, city_row['tile'], TURN, 1, 19, 0, 20, CATALOGUES[slot][0],
                spec['recorded_sources'][PRIMARY[phase] + '.private.json']):
            raise ProtocolError('Original TRACE820 primary city catalogue receipt disagrees')
        catalogues[slot] = {'selected': 19, 'first': 0, 'visible_cells': 20, 'city_slot': slot,
                            'options': [{'native_id': row['id'], 'label': row['label'], 'details': row['details']}
                                        for row in native['native_options']]}
    return save, session, {phase: reads[name + '.private.json'] for phase, name in PRIMARY.items()}, catalogues


def native_options(driver, slot):
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1 or
                memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original TRACE820 City Change is not visible')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + slot * picker.anchors.BASE_RECORD_BYTES)
        expected_count, space_index, turns = CATALOGUES[slot]
        if (owner, active, cols, rows, width, height, count, visible) != (1, address, 5, 4, 135, 108, expected_count, 20):
            raise ProtocolError('Original TRACE820 production picker city identity or geometry differs')
        lists = [former.read_catalogue_list(memory, root + picker.PICKER_FIRST_LIST + index * picker.PICKER_LIST_BYTES, count)
                 for index in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [quote, effect]}
                   for (identity, label), (_, quote), (_, effect) in zip(*lists, strict=True)]
    if options[space_index] != {'native_id': 29, 'label': earlier.NAME, 'details': [turns, '+2 Morale:Air']}:
        raise ProtocolError('Original TRACE820 picker lacks its observed Aerospace project')
    return {'city_slot': slot, 'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def catalogue(image, vision, driver, slot, first):
    state = native_options(driver, slot)
    selected = 19
    if (state['first'], state['selected']) != (first, selected):
        raise VisionError('Original TRACE820 production page or native focus has not settled')
    items = []
    visible = state['options'][first:first + state['visible_cells']]
    names = ('Fungicidal Fusion Formers', 'Fusion Speeder Probe Team', '(Relocate) Headquarters')
    for index, option in enumerate(visible):
        absolute = index + first
        area = city.naval.native_cell_region(index)
        left, top, right, _ = area
        identity = f'option-{absolute}'
        label_area = (left + 3, top + 5, right - 2, top + (35 if option['label'] in names else 23))
        items.extend((paint.element(identity, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['native_id'], selected=absolute == selected),
                      paint.element(identity + '-label', 'text', option['label'], paint.bounds(
                          image, label_area, picker.TITLE_COLORS | {(218, 134, 119)}), 'native-text-and-glyphs', identity)))
        for number, (a, b) in enumerate(((81, 94), (94, 107))):
            region = (left + 2, top + a, right - 2, top + b)
            if number == 0 and option['label'] in (earlier.NAME, 'Command Center'):
                value = option['details'][0].upper()
                items.append(glyph(image, vision, identity + '-turns', region, picker.DETAIL_COLOR, value, identity))
            else:
                items.append(paint.element(f'{identity}-details-{number}', 'text', option['details'][number],
                                           paint.bounds(image, region, {picker.DETAIL_COLOR}), 'native-text-and-glyphs', identity))
    focus = city.naval.native_cell_region(selected - first)
    items.append(paint.element('focus-outline', 'selection-highlight', state['options'][selected]['label'],
                               paint.bounds(image, focus, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{selected}'))
    for identity, area in picker.FOOTER:
        x, y, right, bottom = area
        items.extend(city.control(image, vision, identity, identity.upper(), area, (x + 5, y + 3, right - 5, bottom - 2)))
    thumb = (865, 222, 887, 251) if first else (865, 111, 887, 134)
    for identity, area, colors in (('scroll-track', (860, 84, 891, 505), {(28, 80, 99)}),
                                    ('scroll-up', (865, 88, 887, 109), {(53, 61, 115)}),
                                    ('scroll-thumb', thumb, {(53, 61, 115)}),
                                    ('scroll-down', (865, 476, 887, 502), {(53, 61, 115)})):
        kind = 'scrollbar' if identity in ('scroll-track', 'scroll-thumb') else 'button'
        items.append(paint.element(identity, kind, None, paint.bounds(image, area, colors), 'painted-control'))
    return items, {'production_picker': state}


def city_view(image, vision, slot):
    is_oak = slot == OAK
    title = 'RESPLENDENT OAK' if is_oak else 'CHILDREN OF EARTH'
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), title),
             glyph(image, vision, 'mineral-intake', (450, 350, 525, 367), (144, 184, 228), '002 - 001', alternate='002-001'),
             glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367), (176, 212, 235), '+001'),
             glyph(image, vision, 'facilities-title', (712, 98, 846, 120), (53, 61, 115), 'BASE FACILITIES')]
    labels = ('HAB COMPLEX',) if is_oak else ('AEROSPACE', 'COMPLEX')
    turns = 26 if is_oak else 45
    for index, label in enumerate(labels):
        top = 639 + index * 15
        items.append(glyph(image, vision, f'project-name-{index}', (10, top, 136, top + 15), (235, 235, 235), label))
    items.append(glyph(image, vision, 'project-turns', (29, 726, 116, 741), (68, 100, 160), f'TURNS: {turns}'))
    facilities = ('RECYCLING TANKS', 'RECREATION COMMONS') if is_oak else (
        'HEADQUARTERS', 'RECYCLING TANKS', 'PERIMETER DEFENSE', 'RECREATION COMMONS', 'ENERGY BANK')
    for i, caption in enumerate(facilities):
        top = 123 + 14 * i
        items.append(glyph(image, vision, f'facility-{i}', (717, top, 845, top + 14), (59, 111, 128), caption,
                           'facilities-title'))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {}


def map_view(image, vision, center=None):
    items, _ = former.earlier.probe.map_paint(image, vision, 2921)
    if center is not None:
        oak_x, capital_x = (528, 336) if center == OAK else (720, 528)
        ink = (16, 228, 0)
        for identity, x, label, project, alt_label, alt_project in (
                ('oak', oak_x, 'RESPLENDENT OAK', '(GOV: HAB COMPLEX)', 'RESPLENUENT OAK', None),
                ('capital', capital_x, 'CHILDREN OF EARTH', '(AEROSPACE COMPLEX)', None, '{AEROSPACE COMPLEX)')):
            items.extend((glyph(image, vision, 'map-' + identity, (x - 61, 328, x + 61, 342), ink, label, alternate=alt_label),
                          glyph(image, vision, 'map-' + identity + '-project', (x - 61, 343, x + 61, 357), ink,
                                project, alternate=alt_project)))
    return items, {}


class CatalogueVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.trace = []
        self.primary = {}

    def observe(self, driver, phase, painter, modal=0):
        frame = self.directory / f'{phase}.png'
        deadline, error = time.monotonic() + 26, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                live = original.native(driver)
                state = free.source.accepted.source.support.original_world(driver, self.controller, live)
                if (live['turn'], state['all_faction_diplomacy']['modal']) != (TURN, modal):
                    raise VisionError('Original TRACE820 native year or modal has not settled')
                facilities, draft = earlier.native_city_details(driver, live)
                capital, oak = [row for row in state['queues'] if row['owner'] == 1]
                if (capital['base_slot'], capital['tile'], oak['base_slot'], oak['tile'], draft) != (
                        CAPITAL, [0, 38], OAK, [4, 38], None):
                    raise ProtocolError('Original TRACE820 native city identities or open surface differ')
                gaia = live['players'][0]
                if gaia['id'] != 1 or not gaia['is_human'] or not {TECH, 77} <= set(gaia['owned_tech_ids']):
                    raise ProtocolError('Original TRACE820 Advanced Spaceflight and Orbital Spaceflight readback differs')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE820 requires the physical viewport')
                elements, extras = painter(image)
                point = {'id': phase, 'native_turn': TURN, 'modal': modal, 'capital': capital, 'oak': oak,
                         'all_city_facilities': facilities, 'all_faction_energy': city.energy.balances(driver),
                         'native_design_registry': state['prototype_registry'], 'world': prior.traced_world(state),
                         'viewport_size': SIZE, 'locations': prior.location_set(elements), **extras}
                if phase in ('load-settled', 'oak-map', 'final-map'):
                    camera = point['camera'] = free.source.rover.map_camera.camera(driver)
                    if phase != 'load-settled':
                        point['oak_viewport_point'] = flight.projection(oak['tile'], camera, live['map']['width'])
                        point['capital_viewport_point'] = flight.projection(capital['tile'], camera, live['map']['width'])
                if phase in self.primary:
                    comparison = free.source.cityless.loaded_comparison(state, self.primary[phase])
                    if (not all(comparison['matched_scopes'].values()) or
                            comparison['idle_peer_slot'] != {'sealed': 2, 'reloaded': 0}):
                        raise ProtocolError(f'Original TRACE820 differs from its sealed primary at {phase}')
                    point['primary_comparison'] = comparison
                campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                self.trace.append(point)
                return point
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original TRACE820 {phase} did not settle: {error}')


def route(driver, vision):
    def point(label, painter, modal=0):
        return vision.observe(driver, label, painter, modal)

    def map_point(label, center=None):
        return point(label, lambda image: map_view(image, vision, center))

    def locate(current, name, selected):
        original.base.raw_key(driver, 'ctrl+b')
        current['input'] = {'control': 'base-locator', 'key': 'ctrl+b'}
        return point(name, lambda image: (former.earlier.locator_view(image, vision, selected), {}), 1)

    def select_city(current, name, selection, xy, slot):
        city.click(driver, current, selection, xy)
        chosen = point(name, lambda image: (former.earlier.locator_view(image, vision, selection), {}), 1)
        city.click(driver, chosen, 'zoom', (567, 354))
        return point('oak-city' if slot == OAK else 'capital-city', lambda image: city_view(image, vision, slot))

    current = map_point('load-settled')
    current = locate(current, 'first-locator', 'children')
    current = select_city(current, 'locator-oak-selected', 'oak', (260, 320), OAK)
    city.click(driver, current, 'change', (187, 724))
    current = point('oak-picker', lambda image: catalogue(image, vision, driver, OAK, 0), 1)
    city.click(driver, current, 'scroll-down', (876, 488))
    current = point('oak-scrolled', lambda image: catalogue(image, vision, driver, OAK, 5), 1)
    city.click(driver, current, 'scroll-up', (876, 99))
    current = point('oak-page-restored', lambda image: catalogue(image, vision, driver, OAK, 0), 1)
    city.click(driver, current, 'cancel', (665, 515))
    current = point('oak-cancelled', lambda image: city_view(image, vision, OAK))
    city.click(driver, current, 'close-city', (648, 524))
    current = map_point('oak-map', OAK)
    current = locate(current, 'second-locator', 'oak')
    current = select_city(current, 'locator-capital-selected', 'children', (260, 301), CAPITAL)
    city.click(driver, current, 'change', (187, 724))
    current = point('capital-picker', lambda image: catalogue(image, vision, driver, CAPITAL, 0), 1)
    city.click(driver, current, 'cancel', (665, 515))
    current = point('capital-cancelled', lambda image: city_view(image, vision, CAPITAL))
    city.click(driver, current, 'close-city', (648, 524))
    map_point('final-map', CAPITAL)
    return vision.trace


def verify(trace, sealed_catalogues):
    points = {row['id']: row for row in trace}
    origin = points['load-settled']
    oak, capital = origin['oak'], origin['capital']
    if (oak['project'], oak['minerals'], oak['waiting'], capital['project'], capital['minerals'], capital['waiting'],
            origin['all_faction_energy']['player:1']) != (-24, 38, [], -29, 19, [], 1052):
        raise ProtocolError('Original TRACE820 starting projects, minerals, queues or reserve differ')
    installed = {row['base_slot']: row['facility_ids'] for row in origin['all_city_facilities']}
    if (installed[OAK], installed[CAPITAL]) != ([3, 6], [1, 3, 4, 6, 7]):
        raise ProtocolError('Original TRACE820 installed capital or Oak facilities differ')
    world = origin['world']
    for row in trace:
        if (row['world'] != {**world, 'diplomacy': {**world['diplomacy'], 'modal': row['modal']}} or
                any(row[key] != origin[key] for key in ('all_city_facilities', 'all_faction_energy', 'native_design_registry',
                                                       'oak', 'capital'))):
            raise ProtocolError(f'Original TRACE820 changed unrelated native state at {row["id"]}')
    for name, slot, first in (('oak-picker', OAK, 0), ('oak-scrolled', OAK, 5), ('oak-page-restored', OAK, 0),
                              ('capital-picker', CAPITAL, 0)):
        if points[name]['production_picker'] != {**sealed_catalogues[slot], 'first': first}:
            raise ProtocolError(f'Original TRACE820 native catalogue differs from its sealed source at {name}')
    if (points['oak-map']['oak_viewport_point'], points['oak-map']['capital_viewport_point'],
            points['final-map']['oak_viewport_point'], points['final-map']['capital_viewport_point']) != (
                [528, 312], [336, 312], [720, 312], [528, 312]):
        raise ProtocolError('Original TRACE820 city projection differs from the measured map route')
    options = {}
    for slot, label in ((OAK, 'oak'), (CAPITAL, 'capital')):
        native = sealed_catalogues[slot]
        count, index, _ = CATALOGUES[slot]
        inventory = {row['label'] for row in native['options']}
        satellites = {name: name in inventory for name in earlier.SATELLITES}
        if any(satellites.values()):
            raise ProtocolError('Original TRACE820 shows a different satellite availability in its audited catalogue')
        options[label] = {'count': count, 'aerospace_native_index': index, 'aerospace': native['options'][index],
                          'aerospace_visible_on_open': index < native['visible_cells'], 'satellite_offers': satellites}
    return {'verified_complete_catalogues': options, 'queues_after_both_cancels': [capital, oak],
            'oak_page_first_indices': [0, 5, 0], 'all_faction_energy_preserved': True}


def capture(args, spec, directory):
    save, session, primary, sealed_catalogues = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE820 replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), CatalogueVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE820 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE820 replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE820 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE820 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2921)
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        vision.primary = primary
        trace = route(driver, vision)
        outcome = verify(trace, sealed_catalogues)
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
        raise ProtocolError('Undeclared original TRACE820 two-city catalogue case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE820 case requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE820 production catalogue adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE820 two-city production catalogues failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
