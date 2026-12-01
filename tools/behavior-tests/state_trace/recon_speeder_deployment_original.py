#!/usr/bin/env python3
"""Locate the original TRACE710 Recon Speeder and observe its first eastward move."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import children_of_earth_second_city_original as route
from state_trace import recon_speeder_deployment_contract as contract
from ui import energy_market_original as market
from ui.vision import VisionError

original, prior, campaign, rover, paint, city = route.original, route.prior, route.campaign, route.rover, route.paint, route.city
HUD = (116, 156, 56)


def fingerprint():
    digest = sha256((route.fingerprint() + market.fingerprint()).encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, seal, world, market_source = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'source_world', 'primary_market'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name, session_name = 'save-710.private.json', 'session.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session = read_json(private(folder / session_name, source['session_sha256']))
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']
    saved = read_json(private(folder / world['name'], world['sha256']))
    market_state = read_json(private(folder / market_source['name'], market_source['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 710 or receipt['year'] != 2811 or saved['native_turn'] != save['native_turn'] or
            market_state['native_turn'] != save['native_turn'] or market_state['session_sha256'] != source['session_sha256'] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(manifest[key]['sha256'] != expected for key, expected in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256']),
                (world['name'], world['sha256']), (market_source['name'], market_source['sha256'])))):
        raise ProtocolError('Original TRACE710 Save or native-world source differs')
    return path, session, saved['state'], market_state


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
    stem = ''.join(paint.text(image, region, paint.NAVY, vision.vision, compact=True)
                   for region in ((382, 231, 423, 246), (423, 231, 445, 246)))
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem != save.stem:
        raise VisionError('Original Load does not visibly select TRACE710.SAV')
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
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    year = fixture['years'][0]
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Load Summary does not show the sealed TRACE710 date')
    prior.click(driver, summary, 'ok')
    state = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def loaded_map(image, vision):
    items = route.map_view(image, vision, 2811)
    items.extend((prior.glyph(image, vision, 'oak-label', (466, 328, 590, 343), route.MAP_GREEN, 'RESPLENDENT OAK',
                              alternate='RESPLENUENT OAK'),
                  prior.glyph(image, vision, 'oak-production-tag', (432, 342, 625, 369), route.MAP_GREEN,
                              '(GOV: RECYCLING TANKS) -')))
    return items, {}


def context_view(image, vision):
    items = []
    captions = list(route.MENU_ROWS)
    captions[1], captions[5] = 'ACTIVATE UNIT HERE', 'HURRY RECYCLING TANKS'
    for index, label in enumerate(captions):
        top = 313 + 20 * index
        band = (529, top, 782, top + 20)
        identity = 'activate-unit-here' if index == 1 else f'row-{index}'
        if label is None:
            items.append(paint.element(identity, 'separator', None, paint.bounds(image, band, {(9, 0, 0)}), 'painted-separator'))
            continue
        items.append(paint.element(identity, 'option', label, paint.bounds(image, band, paint.spatial.CONTROL_FILL), 'painted-control'))
        shortcut = index in (0, 1, 11, 12, 14)
        right = 687 if shortcut else 715
        items.append(prior.glyph(image, vision, identity + '-label', (535, top + 3, right, top + 19), route.ROW_INK,
                                 label, parent=identity))
        if shortcut:
            bounds = paint.bounds(image, (687, top + 3, 780, top + 19), {route.ROW_INK})
            items.append(paint.element(identity + '-shortcut', 'shortcut', None, bounds, 'glyph-pixels', identity))
    return items, {}


def speeder_hud(image, vision, moved):
    items = route.map_view(image, vision, 2811)
    fields = [('unit-name', (13, 638, 132, 655), 'RECON SPEEDER'),
              ('elevation', (143, 620, 237, 637), f'ELEV: {224 if moved else 248}M'),
              ('terrain', (143, 637, 237, 650), 'FLAT & ARID')]
    if moved:
        fields.extend((('unit-stats', (10, 653, 140, 670), '(2-2-2*2)'),
                       ('unit-morale', (11, 668, 140, 683), 'VERY GREEN (+)'),
                       ('unit-home', (11, 683, 140, 696), 'RESPLENDENT OAK'),
                       ('unit-moves', (11, 696, 140, 709), 'MOVES: 1'),
                       ('unit-orders', (11, 709, 140, 723), 'NO ORDERS'),
                       ('nutrient-bonus', (143, 650, 237, 664), 'NUTRIENT BONUS'),
                       ('farm', (143, 664, 237, 680), 'FARM')))
    items.extend(prior.glyph(image, vision, identity, box, HUD, label) for identity, box, label in fields)
    return items, {}


class Vision(campaign.CampaignVision):
    measured = rover.RoverVision.measured

    def __init__(self, path, fixture, market_reference):
        super().__init__()
        self.path, self.fixture, self.market_reference = path, fixture, market_reference
        self.trace, self.worlds = [], []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        contract.shared.validate_world(contract.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1]
        rover.production.read_home_bases(driver, units)
        actor = self.fixture['actor']
        unit, = (u for u in units if u['runtime_id'] == actor['native_slot'])
        actor_state = {'native_slot': unit['runtime_id'], 'owner_slot': unit['owner'], 'design_id': unit['prototype_id'],
                       'name': unit['prototype_name'], 'home_base_slot': unit['home_base_id'], 'tile_xy': [unit['x'], unit['y']],
                       'damage': unit['damage'],
                       'order': unit['order_code'], 'movement_spent': unit['movement_spent']}
        design, = (d for d in world['prototype_registry'] if d['slot'] == unit['prototype_id'])
        origin = self.fixture['origin_city']
        queue, = (b for b in world['queues'] if b['base_slot'] == origin['native_slot'])
        with closing(original.NativeMemory(driver)) as memory:
            headquarters = []
            for base in raw['bases']:
                slot = base['runtime_id']
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                if slot == origin['native_slot']:
                    name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
                if memory.read(address + city.facility.FACILITY_OFFSET, 1)[0] & (1 << 1):
                    headquarters.append({'native_slot': slot, 'owner_slot': base['owner'], 'tile_xy': [base['x'], base['y']],
                                         'name': memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)})
            if prior.opening.project_name(memory, queue['project']) != original.token('Recycling Tanks'):
                raise ProtocolError('Original Resplendent Oak queue name differs')
        origin_state = {'name': name, 'native_slot': queue['base_slot'], 'owner_slot': queue['owner'], 'tile_xy': queue['tile'],
                        'project': queue['project'], 'minerals': queue['minerals'], 'waiting': queue['waiting'],
                        'project_name': 'Recycling Tanks'}
        group = self.market_reference
        slots = market.market_slots(driver)
        credits = city.energy.balances(driver)
        expected_hq = [{'native_slot': b['native_base_slot'], 'owner_slot': b['owner'], 'tile_xy': b['tile'], 'name': b['name']}
                       for b in group['original_installed_headquarters']]
        if (headquarters != expected_hq or slots != group['faction_market_native_fields'] or credits != group['faction_energy'] or
                controller.raw() != raw or market.market_slots(driver) != slots):
            raise ProtocolError('Original TRACE710 world or sealed market context differs')
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('units', 'bases')}
        camera = rover.map_camera.camera(driver)
        grid = world['world_tiles']
        tiles = []
        for row in grid['tiles']:
            if row[1:3] not in self.fixture['route_tiles']:
                continue
            tile = dict(zip(grid['tile_columns'], row, strict=True))
            tiles.append({'tile_xy': row[1:3], 'territory_owner_slot': tile['territory_owner_slot'],
                          'occupant_slot': tile['occupant_slot'], 'items': tile['items']})
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'actor': actor_state, 'design': design,
                 'origin_city': origin_state, 'route_tiles': tiles, 'market': {'faction_slots': slots, 'headquarters': headquarters},
                 'faction_credits': credits, 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                        'city_count': counts['bases'][p['id']], 'unit_count': counts['units'][p['id']]} for p in raw['players']],
                 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, 'gaian_units_with_home': units})
        self.trace.append(point)
        self.worlds.append(world)
        return point


def run_route(driver, vision, fixture):
    point = vision.measured(driver, 'loaded', lambda image: loaded_map(image, vision))
    tile = fixture['origin_city']['tile_xy']
    hit = route.projected_point(point['camera'], tile, fixture['campaign']['width'])
    if hit != [528, 312] or point['actor']['tile_xy'] != tile or point['actor']['order'] != 2:
        raise ProtocolError('Original TRACE710 save did not restore the idle actor on the measured base')
    route.context.perform(driver, {'right_click': hit}, None)
    point['map_input'] = {'target_tile_xy': tile, 'right_click_viewport_point': hit}
    point = vision.measured(driver, 'context', lambda image: context_view(image, vision))
    city.click(driver, point, 'activate-unit-here', (620, 343))
    point = vision.measured(driver, 'activated', lambda image: speeder_hud(image, vision, False))
    actor = fixture['actor']
    if (point['selection'] != {'mode': 1, 'selected_native_slot': actor['native_slot']} or
            any(point['actor'][key] != value for key, value in actor.items()) or
            (point['actor']['tile_xy'], point['actor']['order'], point['actor']['movement_spent']) != (tile, 0, 0)):
        raise ProtocolError('Original TRACE710 east input requires the active unharmed home-46 Speeder')
    original.base.raw_key(driver, 'KP_Right')
    point['input'] = {'key': 'KP_Right', 'actor': actor['native_slot']}
    vision.measured(driver, 'east', lambda image: speeder_hud(image, vision, True))


def changed_fields(worlds):
    shared = contract.shared
    before, last = worlds[0], worlds[-1]
    a, b = tuple(shared.comparable_world(world) for world in (before, last))
    compare = shared.comparison(a, b)
    if (not all(compare['native_exact'][key] for key in ('turn', 'map', 'players', 'bases')) or
            not compare['other_exact']['queues'] or not compare['other_exact']['prototypes'] or
            not compare['diplomacy_exact']['relationships'] or compare['units']['uninterrupted_only'] or compare['units']['replay_only']):
        raise ProtocolError('Original TRACE710 deployment changed an unrelated world field')
    return {'native_units': compare['units']['changed'], 'native_bases': compare['bases']['changed'],
            'terrain_tiles': [row['tile_xy'] for row in shared.changed_tiles(before['world_tiles'], last['world_tiles'])]}


def capture(args, fixture, folder):
    save, session, reference, market_reference = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), Vision(folder, fixture, market_reference)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE710 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE710 copy has an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE710 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != reference['native']:
            raise ProtocolError('Original TRACE710 did not restore the sealed native world')
        run_route(driver, vision, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                  'load': loaded, 'trace': vision.trace, 'changed_fields': changed_fields(vision.worlds)}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE710 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE710 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE710 artifacts must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Recon Speeder deployment: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE710 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
