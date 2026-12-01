#!/usr/bin/env python3
"""Capture the original TRACE680 minimap, Colony Pod and second-city founding."""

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
from state_trace import children_of_earth_perimeter_defense_original as perimeter
from state_trace import children_of_earth_second_city_contract as contract
from state_trace import minimap_pick_original as minimap
from state_trace import third_solar_flares_replay_original as route
from ui import crossfire_map_context_viewport_original as context
from ui import lower_hud_widget_tree_original as hud_tree
from ui import colony_found_menu_original as naming
from ui.vision import VisionError

original, prior, campaign, rover, paint = route.original, route.prior, route.campaign, route.rover, route.paint
city = rover.city
MAP_GREEN = (16, 228, 0)
ROW_INK = (176, 212, 235)
TITLE_INK = (92, 124, 188)
STACK_INK = (120, 164, 212)
MENU_ROWS = (
    'MOVE CURSOR TO HERE', 'ACTIVATE UNITS HERE', None, 'ZOOM TO BASE', 'CHANGE PRODUCTION',
    'HURRY STOCKPILE ENERGY', 'SET TO EXPLORE', 'SET TO DISCOVER', 'SET TO BUILD', 'SET TO CONQUER', None,
    'FIND A UNIT TO MOVE', 'END THE TURN', None, 'INFO ON THIS SQUARE', 'HELP',
)


def fingerprint():
    upstream = route.fingerprint() + perimeter.fingerprint() + hud_tree.fingerprint()
    digest = sha256(upstream.encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(minimap.__file__), Path(context.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, seal, world = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'source_world'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name, session_name = 'save-680.private.json', 'session.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session = read_json(private(folder / session_name, source['session_sha256']))
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']
    saved = read_json(private(folder / world['name'], world['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 680 or receipt['year'] != 2781 or saved['native_turn'] != save['native_turn'] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(manifest[key]['sha256'] != expected for key, expected in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256']),
                (world['name'], world['sha256'])))):
        raise ProtocolError('Original TRACE680 Save or native-world source differs')
    return path, session, saved['state']


def map_view(image, vision, year):
    items = [prior.glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), rover.hud.ORANGE_TEXT, 'TURN COMPLETE'),
             prior.glyph(image, vision, 'map-menu', (16, 526, 105, 551), rover.hud.ORANGE_TEXT, 'MENU')]
    if year is not None:
        items.insert(0, prior.glyph(image, vision, 'mission-year', (785, 725, 901, 741), rover.hud.TEAL_TEXT,
                                   f'MISSION YEAR {year}'))
    return items

def world_map(driver, image, vision):
    nodes = hud_tree.read_tree(driver, {})
    world, = (node for node in nodes if node['id'] == 'world-map')
    if not world['subtree_visible']:
        raise VisionError('Original World Map surface has not opened')
    bounds = world['viewport_bounds']
    elements = map_view(image, vision, 2781)
    elements.extend((paint.element('world-map', 'map', 'World Map', bounds, 'native-visible-hit-area'),
                     paint.element('world-map-camera-frame', 'frame', 'Camera frame',
                                   minimap.painted_world_frame(image, bounds), 'viewport-frame-pixels', 'world-map')))
    return elements, {}


def projected_point(camera, tile, width):
    x, y = tile
    left, top = camera['top_left_tile_xy']
    x_pitch, y_pitch = camera['pixels_per_half_tile_xy']
    left_pixel, top_pixel = camera['pixel_origin_xy']
    return [(x - left) % width * x_pitch + left_pixel, (y - top) * y_pitch + top_pixel]


def context_view(image, vision):
    items = []
    for index, label in enumerate(MENU_ROWS):
        top = 313 + 20 * index
        band = (529, top, 782, top + 20)
        identity = 'activate-units-here' if index == 1 else f'row-{index}'
        if label is None:
            items.append(paint.element(identity, 'separator', None, paint.bounds(image, band, {(9, 0, 0)}), 'painted-separator'))
            continue
        face = paint.bounds(image, band, paint.spatial.CONTROL_FILL)
        items.append(paint.element(identity, 'option', label, face, 'painted-control'))
        right = 687 if index in (0, 1, 11, 12, 14) else 715
        items.append(prior.glyph(image, vision, identity + '-label', (535, top + 3, right, top + 19), ROW_INK,
                                 label, parent=identity))
        if index in (0, 1, 11, 12, 14):
            shortcut = paint.bounds(image, (687, top + 3, 780, top + 19), {ROW_INK})
            items.append(paint.element(identity + '-shortcut', 'shortcut', None, shortcut, 'glyph-pixels', identity))
    return items, {}


def stack_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (209, 191, 813, 218), TITLE_INK, 'SELECT UNIT TO ACTIVATE')]
    expected = (*(['VERY GREEN COLONY POD'] * 2), *(['VERY GREEN (+) RECON ROVER'] * 5), 'VERY GREEN FORMERS')
    for index, label in enumerate(expected):
        y = 40 * index
        item = prior.glyph(image, vision, f'row-{index}', (264, 233 + y, 475, 255 + y), STACK_INK, label)
        item.update(role='option', selected=index == 0)
        items.append(item)
    focus = paint.bounds(image, (208, 224, 264, 262), {perimeter.FOCUS})
    items.append(paint.element('pod-icon-focus', 'selection-highlight', 'Colony Pod', focus, 'painted-highlight', 'row-0'))
    items.extend(city.control(image, vision, 'ok', 'OK', (208, 556, 512, 583), (308, 560, 409, 578)))
    items.extend(city.control(image, vision, 'cancel', 'CANCEL', (512, 556, 814, 583), (628, 560, 697, 578)))
    return items, {}


def name_view(driver, image, vision, reader):
    if not reader.present(image):
        raise VisionError('Original naming form has not opened')
    values = reader.read(driver, image)
    if (values['value'] not in ('RESPLENDENT OAK', 'RESPLENDENT OAL') or values['buttons'] != ['OK', 'CANCEL'] or
            values['caption'] != 'ENTER A NAME FOR YOUR NEW BASE.' or values['label'] != 'NAME:'):
        raise VisionError('Original second-city naming draft differs')
    items = [prior.glyph(image, vision, 'title', (264, 259, 755, 283), paint.BLUE, values['caption']),
             prior.glyph(image, vision, 'name-label', (270, 292, 322, 318), STACK_INK, values['label']),
             paint.element('edit', 'text-field', 'Name', paint.bounds(image, (266, 293, 754, 317), {(100, 81, 63)}),
                           'painted-highlight', selected=True)]
    items.append(paint.element('name-value', 'text', values['value'],
                               paint.bounds(image, (324, 295, 438, 313), {paint.BLACK}), 'glyph-pixels', 'edit'))
    items.extend(city.control(image, vision, 'ok', 'OK', (269, 333, 512, 358), (365, 336, 415, 353)))
    items.extend(city.control(image, vision, 'cancel', 'CANCEL', (512, 333, 755, 358), (594, 336, 674, 353)))
    return items, {'name_draft_ocr': values['value']}


def founded_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (418, 259, 609, 283), paint.BLUE, 'CHIEF LIBRARIAN'),
             prior.glyph(image, vision, 'message', (380, 287, 841, 311), paint.BLUE, 'RESPLENDENT OAK FOUNDED IN 2783.')]
    items.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440)))
    return items, {}


def city_view(image, vision, title):
    items = [prior.glyph(image, vision, 'city-title', (325, 584, 695, 617), MAP_GREEN, title)]
    for name, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'ok', 'OK', (527, 512, 773, 538), (621, 517, 685, 532)))
    return items, {}


def named_map(image, vision, stage):
    year = 2781 if stage == 'located' else 2783
    items = map_view(image, vision, year)
    if stage == 'located':
        items.append(prior.glyph(image, vision, 'origin-city-map-label', (332, 305, 435, 317), MAP_GREEN, 'CHILDREN OF EARTH'))
    else:
        items.extend((prior.glyph(image, vision, 'origin-city-map-label', (479, 329, 581, 342), MAP_GREEN, 'CHILDREN OF EARTH'),
                      prior.glyph(image, vision, 'new-city-map-label', (660, 329, 778, 342), MAP_GREEN, 'RESPLENDENT OAK',
                                  alternate='RESPLENUENT OAK')))
    return items, {}


class Vision(campaign.CampaignVision):
    measured = rover.RoverVision.measured

    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture, self.trace = path, fixture, []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        contract.shared.validate_world(contract.shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        cities = []
        queues = contract.shared.slots(world['queues'], 'base_slot')
        with closing(original.NativeMemory(driver)) as memory:
            for base in raw['bases']:
                if base['owner'] != 1:
                    continue
                slot = base['runtime_id']
                queue = queues[slot]
                address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
                name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
                bits = memory.read(address + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
                cities.append({'native_slot': slot, 'owner_slot': queue['owner'], 'tile_xy': queue['tile'], 'name': name,
                               'population': base['population'], 'workers': base['workers'], 'project': queue['project'],
                               'minerals': queue['minerals'], 'nutrients': base['raw_nutrients'], 'waiting': queue['waiting'],
                               'facilities': [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]})
        units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1]
        rover.production.read_home_bases(driver, units)
        unit_projection = [{'native_slot': unit['runtime_id'], 'owner_slot': 1, 'design_id': unit['prototype_id'],
                            'tile_xy': [unit['x'], unit['y']], 'home_base_slot': unit['home_base_id'],
                            'movement_spent': unit['movement_spent'], 'order': unit['order_code']} for unit in units]
        grid = world['world_tiles']
        route_tiles = []
        for row in grid['tiles']:
            if row[1:3] not in self.fixture['route_tiles']:
                continue
            tile = dict(zip(grid['tile_columns'], row, strict=True))
            route_tiles.append({'tile_xy': row[1:3], 'territory_owner_slot': tile['territory_owner_slot'],
                                'occupant_slot': tile['occupant_slot'], 'items': tile['items']})
        camera = rover.map_camera.camera(driver)
        credits = city.energy.balances(driver)
        if controller.raw() != raw:
            raise ProtocolError('Original TRACE680 world changed during a checkpoint')
        counts = {kind: Counter(row['owner'] for row in raw[kind]) for kind in ('units', 'bases')}
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'gaian_units': unit_projection,
                 'factions': [{'native_slot': p['id'], 'is_human': p['is_human'], 'alive': p['alive'],
                               'city_count': counts['bases'][p['id']], 'unit_count': counts['units'][p['id']]}
                              for p in raw['players']], 'gaian_bases': cities, 'route_tile_locations': route_tiles,
                 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, 'faction_credits': credits,
                                                                'gaian_units_with_home': units})
        self.trace.append(point)
        return point


def advance(driver, vision, point, year, fixture):
    if point['selection'] != {'mode': 0, 'selected_native_slot': -1}:
        raise ProtocolError('Original TRACE680 must reach Turn Complete after spending the Pod move')
    controller = campaign.Campaign(driver, vision, vision.path, vision.path)
    out = vision.path / f'advance-to-{year}'
    out.mkdir(mode=0o700)
    ready = out / 'ready.png'
    prior.opening.wait_turn_complete(driver, vision, ready)
    _, label = prior.map_hud(ready, vision, year - 1)['elements']
    click = fixture['end_turn_click']
    left, top, right, bottom = label['bounds']
    x, y = click
    if not (left <= x < right and top <= y < bottom):
        raise VisionError('Original TRACE680 Turn Complete point misses the measured label')
    point['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': year - 2100}
    route.route.advance(driver, controller, out, year - 2100, click)
    # The observed ready MY2783 frame has no unique painted year in the HUD crop.
    year_label = year if year == 2782 else None
    return vision.measured(driver, f'ready-MY{year}', lambda image: (map_view(image, vision, year_label), {}))


def run_route(driver, vision, fixture):
    measure = vision.measured
    origin, east, destination, _ = fixture['route_tiles']
    width = fixture['campaign']['width']
    point = measure(driver, 'loaded', lambda image: world_map(driver, image, vision))
    city.click(driver, point, 'world-map', fixture['world_map_click'])
    point = measure(driver, 'located', lambda image: named_map(image, vision, 'located'))
    hit = projected_point(point['camera'], origin, width)
    if hit != [384, 288]:
        raise ProtocolError('Original TRACE680 minimap did not expose Children of Earth at the observed point')
    driver.click(*hit)
    point['map_input'] = {'target_tile_xy': origin, 'click_viewport_point': hit}
    point = measure(driver, 'children', lambda image: city_view(image, vision, 'CHILDREN OF EARTH'))
    original.base.raw_key(driver, 'Escape')
    point['input'] = {'key': 'Escape'}
    point = measure(driver, 'recentered', lambda image: (map_view(image, vision, 2781), {}))
    hit = projected_point(point['camera'], origin, width)
    if hit != [528, 312]:
        raise ProtocolError('Original city return did not center the colony stack at its observed point')
    context.perform(driver, {'right_click': hit}, None)
    point['map_input'] = {'target_tile_xy': origin, 'right_click_viewport_point': hit}
    point = measure(driver, 'context', lambda image: context_view(image, vision))
    city.click(driver, point, 'activate-units-here', (620, 343))
    point = measure(driver, 'stack', lambda image: stack_view(image, vision))
    city.click(driver, point, 'row-0', (348, 242))
    point = measure(driver, 'pod-highlight', lambda image: stack_view(image, vision))
    city.click(driver, point, 'ok', (360, 569))
    point = measure(driver, 'pod-active', lambda image: (map_view(image, vision, 2781), {}))
    pod = contract.pod_at(point, origin, 0, True)
    original.base.raw_key(driver, 'KP_Right')
    point['input'] = {'key': 'KP_Right', 'actor': pod['native_slot'], 'target_tile_xy': east}
    point = measure(driver, 'first-east', lambda image: (map_view(image, vision, 2781), {}))
    contract.pod_at(point, east, 3, False)
    point = advance(driver, vision, point, 2782, fixture)
    pod = contract.pod_at(point, east, 0, True)
    original.base.raw_key(driver, 'KP_Right')
    point['input'] = {'key': 'KP_Right', 'actor': pod['native_slot'], 'target_tile_xy': destination}
    point = measure(driver, 'second-east', lambda image: (map_view(image, vision, 2782), {}))
    contract.pod_at(point, destination, 3, False)
    point = advance(driver, vision, point, 2783, fixture)
    pod = contract.pod_at(point, destination, 0, True)
    original.base.raw_key(driver, 'b')
    point['input'] = {'key': 'b', 'actor': pod['native_slot']}
    reader = naming.NamingVision(vision.vision)
    point = measure(driver, 'naming', lambda image: name_view(driver, image, vision, reader))
    city.click(driver, point, 'ok', (390, 344))
    point = measure(driver, 'founded', lambda image: founded_view(image, vision))
    city.click(driver, point, 'ok', (511, 432))
    point = measure(driver, 'new-city', lambda image: city_view(image, vision, 'RESPLENDENT OAK'))
    original.base.raw_key(driver, 'Escape')
    point['input'] = {'key': 'Escape'}
    measure(driver, 'map-return', lambda image: named_map(image, vision, 'returned'))


def capture(args, fixture, folder):
    save, session, reference = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), Vision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE680 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE680 game copy already contains an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE680 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = route.load(driver, vision, folder, save, fixture)
        if raw != reference['native']:
            raise ProtocolError('Original TRACE680 did not restore the sealed native world')
        run_route(driver, vision, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                  'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE680 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE680 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE680 artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Children of Earth second-city replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE680 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
