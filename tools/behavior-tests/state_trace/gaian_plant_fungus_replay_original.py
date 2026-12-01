#!/usr/bin/env python3
"""Measure the original TRACE790 Formers route and Plant Fungus lifecycle."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import children_of_earth_second_city_original as capital
from state_trace import gaian_fungicidal_formers_replay_original as route
from state_trace import gaian_plant_fungus_replay_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = route.original, route.prior, route.campaign
rover, paint, city, shared = route.rover, route.paint, route.city, route.shared
FARM, FUNGUS = contract.FARM, contract.FUNGUS


def fingerprint():
    digest = sha256((route.fingerprint() + capital.fingerprint()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seals = {tip: read_json(private(folder / row['name'], row['sha256']))['files']
             for tip, row in fixture['primary_seals'].items()}

    def sealed(tip, name, digest):
        if seals[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE790 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed('790', source['name'], source['sha256'])
    receipt = read_json(sealed('790', 'save-790.private.json', source['receipt_sha256']))
    session = read_json(sealed('790', 'session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 790 or receipt['year'] != 2891 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE790 save or session receipt differs')
    worlds = {key: read_json(sealed('800', row['name'], row['sha256'])) for key, row in fixture['world_sources'].items()}
    direct = {}
    for key, group in fixture['direct_sources'].items():
        entries = {kind: read_json(sealed('800', row['name'], row['sha256'])) for kind, row in group.items()}
        if entries['native']['source_checkpoint_sha256'] != group['world']['sha256']:
            raise ProtocolError('Original Plant Fungus terrain is not bound to its uninterrupted world')
        direct[key] = entries['native']
    return save, session, worlds, direct


def activate_here(image, vision):
    identity = 'activate-units-here'
    label = prior.glyph(image, vision, identity + '-label', (392, 312, 570, 327), capital.ROW_INK,
                        'ACTIVATE UNITS HERE', parent=identity)
    full = prior.glyph(image, vision, identity + '-shortcut', (594, 312, 633, 327), capital.ROW_INK,
                       'A', parent=identity)
    face = paint.bounds(image, (385, 309, 638, 329), paint.spatial.CONTROL_FILL)
    return [paint.element(identity, 'option', 'Activate Units Here', face, 'painted-control'), label, full]


def unit_picker(image, vision, focused):
    elements = [prior.glyph(image, vision, 'title', (209, 191, 813, 218), capital.TITLE_INK, 'SELECT UNIT TO ACTIVATE')]
    expected = ('VERY GREEN COLONY POD', *(['VERY GREEN (+) RECON ROVER'] * 5),
                'VERY GREEN FUNGICIDAL FUSION FORMERS', 'VERY GREEN FORMERS')
    for index, name in enumerate(expected):
        top = 233 + index * 40
        glyph = prior.glyph(image, vision, f'row-{index}', (264, top, 550, top + 22), capital.STACK_INK, name)
        glyph.update(role='option', selected=index == (6 if focused else 0))
        elements.append(glyph)
    icon_top = 464 if focused else 224
    focus = paint.bounds(image, (208, icon_top, 264, icon_top + 38), {capital.perimeter.FOCUS})
    icon_area = (209, 464, 262, 502)
    icon_inks = set(image.crop(icon_area).getdata()) - {(0, 0, 0), (13, 18, 15)}
    icon = paint.bounds(image, icon_area, icon_inks)
    elements.extend((paint.element('former-icon', 'option', 'Fungicidal Fusion Formers icon',
                                   icon, 'painted-icon-pixels', selected=focused),
                     paint.element('icon-focus', 'selection-highlight', None, focus, 'painted-highlight')))
    elements.extend(city.control(image, vision, 'ok', 'OK', (208, 556, 512, 583), (308, 560, 409, 578)))
    elements.extend(city.control(image, vision, 'cancel', 'CANCEL', (512, 556, 814, 583), (628, 560, 697, 578)))
    return elements


def root_menu(image, reader):
    raw = reader.headers(image)
    if not raw:
        raise VisionError('Original root menu has not opened')
    return root_elements(rover.menus.header_locations(image, raw),
                         paint.bounds(image, (4, 345, 134, 512), rover.menus.HEADER_BACKGROUND))


def root_elements(rows, bounds):
    elements = [paint.element('root', 'menu', 'Menu', bounds, 'painted-menu')]
    for row in rows:
        identity = 'terraform' if row['label'] == 'TERRAFORM' else f"root-{row['index']}"
        elements.extend((paint.element(identity, 'option', row['label'], row['bounds'], 'painted-control', 'root',
                                       selected=row['active']),
                         paint.element(identity + '-label', 'text', row['label'], row['glyph_bounds'],
                                       'glyph-pixels', identity)))
    return elements


def terraform(image, reader):
    observed = rover.menus.observe(image, reader)
    child = observed['child']
    if not child or child['parent_index'] != 5:
        raise VisionError('Original Terraform submenu has not opened')
    rows = {row['label']: row for row in child['rows'] if row.get('label')}
    plant, remove = rows.get('PLANT FUNGUS (6 TURNS)'), rows.get('REMOVE FUNGUS (3 TURNS)')
    if plant is None or remove is None or plant['tone'] != 'light' or remove['tone'] != 'light':
        raise VisionError('Original Terraforms submenu lacks the measured Plant and Remove Fungus rows')
    elements = root_elements(observed['headers'], observed['menu_bounds'])
    elements.append(paint.element('submenu', 'menu', 'Terraform', child['bounds'], 'painted-menu', 'terraform'))
    for row in child['rows']:
        label = row.get('label')
        identity = 'plant-fungus' if row is plant else 'remove-fungus' if row is remove else f"terrain-{row['index']}"
        role = 'option' if label else 'separator'
        flags = {'enabled': row['tone'] == 'light'} if label else {}
        elements.append(paint.element(identity, role, label, row['bounds'], 'painted-control', 'submenu', **flags))
        if label:
            elements.append(paint.element(identity + '-label', 'text', label, row['glyph_bounds'],
                                          'glyph-pixels', identity))
        if row['right_glyph_bounds'] is not None:
            elements.append(paint.element(identity + '-shortcut', 'text', row.get('shortcut'),
                                          row['right_glyph_bounds'], 'glyph-pixels', identity))
    return elements


def replacement(image, vision, proceeding):
    elements = [
        prior.glyph(image, vision, 'title', (271, 256, 753, 281), paint.BLUE, 'PLANETARY ECOLOGIST'),
        prior.glyph(image, vision, 'message-1', (270, 285, 753, 307), paint.BLUE,
                    'A PREVIOUS TERRAIN ENHANCEMENT (FARM) WILL BE REPLACED BY THIS'),
        prior.glyph(image, vision, 'message-2', (270, 308, 601, 328), paint.BLUE,
                    'OPERATION. DO YOU WISH TO CONTINUE?'),
    ]
    for identity, text, y in (('cancel-action', 'CANCEL ACTION.', 339), ('continue', 'CONTINUE.', 361)):
        selected = image.getpixel((700, y + 11)) in paint.SELECTED_FILL
        if selected != (proceeding == (identity == 'continue')):
            raise VisionError('Original replacement confirmation focus differs')
        elements.extend(city.control(image, vision, identity, text, (270, y, 752, y + 21), (275, y + 3, 445, y + 18),
                                     selected=selected))
    elements.extend(city.control(image, vision, 'ok', 'OK', (269, 388, 753, 415), (480, 394, 543, 410)))
    return elements


class Trace:
    def __init__(self, driver, vision, menu, folder, saves, fixture, refs, direct):
        self.driver, self.vision, self.menu, self.folder, self.fixture = driver, vision, menu, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.refs, self.direct, self.points = refs, direct, []

    def actor(self, raw):
        candidates = route.former_records(self.driver, raw, self.fixture)
        actor, = candidates
        original_actor, = (row for row in raw['units'] if row['runtime_id'] == actor['native_slot'])
        if actor['home_base_slot'] != self.fixture['city']['native_slot'] or actor['name'] != self.fixture['design']['name']:
            raise ProtocolError('Original TRACE790 selected Formers home or design differs')
        return {**actor, 'work': original_actor['work'], 'damage': original_actor['damage']}

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        actor = self.actor(raw)
        camera = rover.map_camera.camera(self.driver)
        columns = world['world_tiles']['tile_columns']
        terrain = {tuple(row[1:3]): dict(zip(columns, row, strict=True)) for row in world['world_tiles']['tiles']}
        route_tiles = [{'tile_xy': tile, **terrain[tuple(tile)]} for tile in self.fixture['route_tiles']]
        queue, = (row for row in world['queues'] if row['base_slot'] == self.fixture['city']['native_slot'])
        credits = city.energy.balances(self.driver)
        counts = Counter(unit['owner'] for unit in raw['units'])
        if self.controller.raw() != raw or self.actor(raw) != actor or city.energy.balances(self.driver) != credits:
            raise ProtocolError('Original TRACE790 changed during native readback')
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'actor': actor, 'route_tiles': route_tiles,
                 'home_queue': queue, 'faction_credits': credits, 'research': route.route.research_rows(raw),
                 'playable_actor_counts': {str(slot): counts[slot] for slot in range(1, 8)},
                 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point, 'actor_positions': route.route.positions(raw),
                   'native_actor_counts': dict(counts)}
        ref = self.refs.get(identity)
        if ref is not None:
            base = ref.get('state', ref)
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(base), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(base['world_tiles'], world['world_tiles'])
        if identity in self.direct:
            native = self.direct[identity]
            match, = (row for row in native['fungicidal_formers'] if row['prototype_id'] == actor['design_id'])
            tile, = (row['native_terrain'] for row in native['route_terrain_and_occupants'] if row['tile'] == [0, 32])
            point['uninterrupted_focus'] = {
                'actor_tile_xy': [match['x'], match['y']], 'home_base_slot': match['home_base_id'],
                'order': match['order_code'], 'movement_spent': match['movement_spent'], 'work': match['work'],
                'target_items': tile['items']}
            receipt['uninterrupted_route'] = native
        frozen = self.folder / (identity + '.png')
        if frame != frozen:
            shutil.copyfile(frame, frozen)
        campaign.write_json(self.folder / (identity + '.private.json'), receipt)
        self.points.append(point)
        return point

    def observe(self, identity, measure, guard=lambda raw: True):
        frame = self.folder / (identity + '.png')
        deadline, error = time.monotonic() + 16, None
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            try:
                raw = self.controller.raw()
                if guard(raw):
                    return self.record(identity, raw, frame, measure(prior.screenshot(frame, self.vision)))
            except VisionError as fault:
                error = fault
            time.sleep(.25)
        raise ProtocolError(f'Original TRACE790 {identity} did not settle: {error}')

    def map_view(self, image):
        elements = [prior.glyph(image, self.vision, 'turn-complete-label', (835, 576, 966, 592),
                                rover.hud.ORANGE_TEXT, 'TURN COMPLETE')]
        menu = rover.hud.button_face(image, (8, 528, 120, 548), (20, 536), rover.hud.HUD_BUTTON)
        elements.extend((paint.element('menu', 'button', 'Menu', menu, 'painted-control'),
                         prior.glyph(image, self.vision, 'menu-label', (28, 532, 88, 545), rover.hud.ORANGE_TEXT,
                                     'MENU', parent='menu')))
        return elements

    def pointing(self, point, control, xy):
        city.click(self.driver, point, control, xy)
        point['pointer_input'] = point.pop('input')

    def move(self, point, identity, target, spent):
        actor = point['actor']
        if point['selection'] != {'mode': 1, 'selected_native_slot': actor['native_slot']} or actor['order'] != 0:
            raise ProtocolError('Original TRACE790 north movement needs the active Formers')
        original.base.raw_key(self.driver, 'KP_Up')
        point['key_input'] = {'key': 'KP_Up', 'actor': actor['native_slot'], 'target_tile_xy': target}
        return self.observe(identity, self.map_view, lambda raw: any(
            row['runtime_id'] == actor['native_slot'] and (row['x'], row['y'], row['movement_spent']) == (*target, spent)
            for row in raw['units']))

    def advance(self, target):
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1}:
            return False
        previous = self.points[-1]
        xy = self.fixture['end_turn_click']
        self.pointing(previous, 'turn-complete-label', xy)
        frame = self.folder / f'advance-{target}-poll.png'
        deadline, stable, pending = time.monotonic() + 35, None, None
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            raw = self.controller.raw()
            modal = prior.diplomacy.native_diplomacy(self.driver)['modal']
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE790 advanced beyond its scope')
            if modal:
                pending = pending or time.monotonic()
                if time.monotonic() - pending > 4:
                    self.record('unrelated-interruption', raw, frame, [])
                    return False
            elif raw['turn'] == target:
                pending = None
                if raw == stable:
                    image = prior.screenshot(frame, self.vision)
                    elements = self.map_view(image)
                    if target == 797:
                        elements.append(prior.glyph(image, self.vision, 'xenofungus', (142, 649, 221, 666),
                                                    route.HUD, 'XENOFUNGUS'))
                    self.record(f'MY{2100 + target}', raw, frame, elements)
                    return True
                stable = raw
            time.sleep(.35)
        self.record('unsettled', self.controller.raw(), frame, [])
        return False

    def run(self):
        driver, vision = self.driver, self.vision
        point = self.points[-1]
        self.pointing(point, 'world-map', (800, 657))

        def located(image):
            return self.map_view(image) + [prior.glyph(image, vision, 'capital-label', (332, 305, 435, 317),
                    capital.MAP_GREEN, 'CHILDREN OF EARTH', alternate='CHILDRERI OF EARTH')]

        point = self.observe('capital-located', located)
        xy = capital.projected_point(point['camera'], [0, 38], self.fixture['campaign']['width'])
        if xy != [384, 288] or point['actor']['tile_xy'] != [0, 38] or point['actor']['order'] != 2:
            raise ProtocolError('Original World Map click did not expose the verified held unit stack')
        capital.context.perform(driver, {'right_click': xy}, None)
        point['map_input'] = {'right_click_viewport_point': xy, 'target_tile_xy': [0, 38]}
        point = self.observe('capital-context', lambda image: activate_here(image, vision))
        self.pointing(point, 'activate-units-here', (511, 319))
        point = self.observe('unit-picker', lambda image: unit_picker(image, vision, False))
        self.pointing(point, 'former-icon', (237, 484))
        point = self.observe('former-focused', lambda image: unit_picker(image, vision, True))
        self.pointing(point, 'ok', (360, 569))
        point = self.observe('active', self.map_view)
        point = self.move(point, 'north-1', [0, 36], 3)
        self.move(point, 'north-2', [0, 34], 6)
        if not self.advance(792):
            return 'unrelated-interruption'
        point = self.move(self.points[-1], 'site', [0, 32], 3)
        items = point['route_tiles'][-1]['items']
        if items & (FARM | FUNGUS) != FARM:
            raise ProtocolError('Original Plant Fungus site lacks the observed Farm-only state')
        self.pointing(point, 'menu', (60, 539))
        point = self.observe('root-menu', lambda image: root_menu(image, self.menu))
        self.pointing(point, 'terraform', (27, 447))
        point = self.observe('terraform-menu', lambda image: terraform(image, self.menu))
        self.pointing(point, 'plant-fungus', (315, 231))
        point = self.observe('replace-farm', lambda image: replacement(image, vision, False))
        self.pointing(point, 'continue', (313, 373))
        point = self.observe('replace-farm-focused', lambda image: replacement(image, vision, True))
        self.pointing(point, 'ok', (510, 402))
        self.observe('assigned', self.map_view, lambda raw: any(
            u['owner'] == 1 and u['prototype_id'] == 70 and u['order_code'] == 15 and u['work'] == 2 for u in raw['units']))
        for target in range(793, 798):
            if not self.advance(target):
                return 'unrelated-interruption'
            if self.points[-1]['route_tiles'][-1]['items'] & FUNGUS:
                return 'fungus-planted'
        return 'MY2897'


def capture(args, fixture, folder):
    save, session, refs, direct = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        vision = campaign.CampaignVision()
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE790 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE790 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE790 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = route.load(driver, vision, folder, save, fixture)
        if raw != refs['MY2891']['state']['native']:
            raise ProtocolError('Original TRACE790 restored a different native world')
        trace = Trace(driver, vision, menu, folder, saves, fixture, refs, direct)
        frame = folder / 'reloaded-map.png'
        image = prior.screenshot(frame, vision)
        nodes = capital.hud_tree.read_tree(driver, {})
        node, = (entry for entry in nodes if entry['id'] == 'world-map')
        if not node['subtree_visible']:
            raise ProtocolError('Original TRACE790 World Map is not visible')
        bounds = node['viewport_bounds']
        elements = trace.map_view(image)
        elements.extend((paint.element('world-map', 'map', 'World Map', bounds, 'native-visible-hit-area'),
                         paint.element('world-map-camera-frame', 'frame', 'Camera frame',
                                       capital.minimap.painted_world_frame(image, bounds),
                                       'viewport-frame-pixels', 'world-map')))
        trace.record('MY2891', raw, frame, elements)
        end = trace.run()
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE790 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE790 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE790 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Plant Fungus replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE790 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
