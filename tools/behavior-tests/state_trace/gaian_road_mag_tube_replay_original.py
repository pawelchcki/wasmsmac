#!/usr/bin/env python3
"""Measure the original TRACE890 road, Mag Tube work and next movement reset."""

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
from state_trace import children_of_earth_orbital_hurry_original as orbital
from state_trace import gaian_plant_fungus_replay_original as fungus
from state_trace import gaian_road_mag_tube_replay_contract as contract
from state_trace import workshop_super_former_original as work
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = orbital.original, orbital.prior, orbital.campaign
city, paint, rover, shared = orbital.city, orbital.paint, orbital.rover, orbital.shared
capital = fungus.capital
HUD = fungus.route.HUD
FARM, ROAD, TUBE = 0x2, 0x4, 0x8
HOVERED_MENU = {(136, 69, 28), (161, 86, 15), (255, 255, 255)}


def fingerprint():
    checksum = sha256((orbital.fingerprint() + work.fingerprint()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        checksum.update(path.read_bytes())
    return checksum.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    manifests = {key: read_json(private(folder / row['name'], row['sha256']))['files']
                 for key, row in fixture['primary_seals'].items()}

    def seal(tip, name, digest):
        if manifests[tip][name]['sha256'] != digest:
            raise ProtocolError('Original TRACE890 comparison differs from its seal')
        return private(folder / name, digest)

    save, source = (fixture[key] for key in ('save', 'campaign'))
    path = seal('890', save['name'], save['sha256'])
    receipt = read_json(seal('890', 'save-890.private.json', save['receipt_sha256']))
    session = read_json(seal('890', 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [890, 2991] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE890 save identity differs')
    worlds = {key: read_json(seal('890' if key == 'loaded' else '900', row['name'], row['sha256']))
              for key, row in fixture['primary_worlds'].items()}
    direct, menus = [{key: read_json(seal('900', item['name'], item['sha256']))
                      for key, item in fixture[group].items()} for group in ('primary_direct', 'primary_menus')]
    for key, record in {**direct, **menus}.items():
        if record.get('source_checkpoint_sha256', record.get('checkpoint_sha256')) != fixture['primary_worlds'][key]['sha256']:
            raise ProtocolError('Original TRACE890 direct read differs from its native checkpoint')
    record = fixture['primary_route']
    audit = read_json(seal('900', record['name'], record['sha256']))
    if audit['native_tile'] != fixture['site'] or audit['controls'] != {
            'original_unit_context': [384, 144], 'activate': [511, 215], 'build_road': [315, 131],
            'build_mag_tube': [315, 151]}:
        raise ProtocolError('Original TRACE890 source controls differ')
    focus = {key: next(stage for stage in audit['stages'] if stage['source'] == fixture['primary_worlds'][key]['name'])
             for key in direct}
    if any((row['source_sha256'], row['direct_sha256']) != (fixture['primary_worlds'][key]['sha256'],
                                                                          fixture['primary_direct'][key]['sha256'])
           for key, row in focus.items()):
        raise ProtocolError('Original road and tube audit differs from its source witnesses')
    return path, session, worlds, focus, menus


def former_hud(image, vision, phase):
    terrain, moves, order, turns = {
        'active': ('FARM', 'MOVES:2', 'NO ORDERS', None),
        'road-applied': ('FARM, ROAD', 'ALREADY MOVED', 'NO ORDERS', None),
        'road-ready': ('FARM, ROAD', 'MOVES:2', 'NO ORDERS', None),
        'tube-assigned': ('FARM, ROAD', 'ALREADY MOVED', 'BUILD MAG TUBE', 3),
        'tube-upkeep': ('FARM, ROAD', 'ALREADY MOVED', 'BUILD MAG TUBE', 2),
        'tube-completed': ('FARM, MAG TUBE', 'ALREADY MOVED', 'NO ORDERS', None),
        'movement-ready': ('FARM, MAG TUBE', 'MOVES:2', 'NO ORDERS', None),
    }[phase]
    values = [('name-first-line', (19, 638, 133, 655), 'FUNGICIDAL FUSION'),
              ('name-second-line', (43, 654, 99, 669), 'FORMERS'),
              ('home', (13, 682, 118, 695), 'CHILDREN OF EARTH'),
              ('moves', (13, 695, 132, 710), moves),
              ('orders', (13, 709, 135, 724), order),
              ('terrain-improvements', (145, 665, 239, 681), terrain)]
    colors = {}
    if turns is not None:
        area = (12, 724, 124, 738)
        values.append(('work-remaining', area, f'TURNS TO GO: {turns}'))
        colors['work-remaining'] = (255, 255, 0) if (255, 255, 0) in image.crop(area).getdata() else (104, 140, 196)
    if moves == 'ALREADY MOVED':
        colors['moves'] = (255, 0, 0)
    return [prior.glyph(image, vision, key, box, colors.get(key, HUD), label,
                        compact=key == 'moves' and moves == 'MOVES:2') for key, box, label in values]


def activate(image, vision, center):
    x, y = center
    region = (x + 1, y + 61, x + 254, y + 81)
    bounds = paint.bounds(image, region, paint.spatial.CONTROL_FILL)
    items = [paint.element('activate', 'option', 'Activate Unit Here', bounds, 'painted-control'),
             prior.glyph(image, vision, 'activate-label', (x + 10, y + 64, x + 188, y + 79), capital.ROW_INK,
                         'ACTIVATE UNIT HERE', parent='activate'),
             prior.glyph(image, vision, 'activate-shortcut', (x + 210, y + 64, x + 249, y + 79), capital.ROW_INK,
                         'A', parent='activate')]
    return items, {'context_target_viewport_point': center}


def terraform_menu(image, reader, child):
    observed = work.terraform_menu(image, reader, child)
    menu = observed['menu']
    items = observed['locations']['elements']
    options = menu['child']
    if options:
        items.extend(paint.element(f"terraform-row-{row['index']}", 'separator', None, row['bounds'], 'painted-control',
                                   'terraform') for row in options['rows'] if row.get('separator'))
    return items, {'menu': menu}


class Trace:
    def __init__(self, driver, vision, menu, folder, saves, fixture, worlds, direct, menus):
        self.driver, self.vision, self.menu, self.folder, self.fixture = driver, vision, menu, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.refs, self.direct, self.menus = worlds, direct, menus
        self.trace, self.worlds = [], []

    @property
    def site(self):
        return self.fixture['site']

    def actor(self, raw):
        capital = self.fixture['city']
        home, = (row['runtime_id'] for row in raw['bases'] if row['owner'] == capital['owner_slot'] and
                 [row['x'], row['y']] == capital['tile_xy'])
        formers = fungus.route.former_records(self.driver, raw, self.fixture)
        matches = [u for u in formers if u['tile_xy'] == self.site and u['home_base_slot'] == home and
                   u['name'] == self.fixture['design']['name']]
        if len(matches) != 1:
            raise ProtocolError('Original TRACE890 site lacks the uniquely identified Former')
        actor, = matches
        native, = (u for u in raw['units'] if u['runtime_id'] == actor['native_slot'])
        return {**actor, 'work': native['work'], 'damage': native['damage']}, formers

    def record(self, key, frame, elements, details):
        raw = self.controller.raw()
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        actor, formers = self.actor(raw)
        sites, _ = orbital.aero.route.census.city_roster(self.driver, raw)
        home = self.fixture['city']
        if not any(row['native_slot'] == actor['home_base_slot'] and
                   all(row[k] == home[k] for k in ('name', 'owner_slot', 'tile_xy')) for row in sites):
            raise ProtocolError('Original TRACE890 Former home city tile or ownership differs')
        all_tiles = orbital.aero.route.tile_rows(world)
        terrain = [{'tile_xy': tile, **all_tiles[tuple(tile)]} for tile in self.fixture['nearby_tiles']]
        target = next(row for row in terrain if row['tile_xy'] == self.site)
        counts = Counter(unit['owner'] for unit in raw['units'])
        camera = rover.map_camera.camera(self.driver)
        credits = city.energy.balances(self.driver)
        if self.controller.raw() != raw or self.actor(raw) != (actor, formers) or city.energy.balances(self.driver) != credits:
            raise ProtocolError('Original TRACE890 world changed during native observation')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'actor': actor, 'gaian_formers': formers,
                 'site': target, 'nearby_terrain': terrain, 'cities': sites,
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(all_tiles)},
                 'research': orbital.aero.route.route.research.research_rows(raw), 'faction_credits': credits,
                 'actor_owner_counts': {str(slot): counts[slot] for slot in range(8)},
                 'locations': {'elements': elements}, **details}
        evidence = {'state': world, 'point': point}
        if key in self.refs:
            source = self.refs[key]
            source = source.get('state', source)
            evidence['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(source), shared.comparable_world(world))
            evidence['uninterrupted_tile_changes'] = shared.changed_tiles(source['world_tiles'], world['world_tiles'])
        if key in self.direct:
            ref = self.direct[key]
            unit = ref['actor']
            point['uninterrupted_focus'] = {'native_turn': ref['native_turn'], 'actor_slot': unit['runtime_id'],
                                            'order': unit['order_code'], 'movement_spent': unit['movement_spent'],
                                            'work': unit['work'], 'selection': ref['selected'],
                                            'items': ref['site']['native_terrain']['items']}
        if key in self.menus:
            point['uninterrupted_menu_equal'] = point['menu'] == self.menus[key]['menu']
        frozen = self.folder / (key + '.png')
        if frame != frozen:
            shutil.copyfile(frame, frozen)
        campaign.write_json(self.folder / (key + '.private.json'), evidence)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def observe(self, key, reader):
        frame = self.folder / f'{key}.png'
        deadline, error = time.monotonic() + 30, None
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            try:
                elements, details = reader(prior.screenshot(frame, self.vision))
                return self.record(key, frame, elements, details)
            except VisionError as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original TRACE890 did not settle at {key}: {error}')

    def map_view(self, image, year, phase=None, world=False):
        elements, details = orbital.aero.earth.map_view(image, self.vision, year)
        hovered = image.getpixel((20, 536)) in HOVERED_MENU
        menu = rover.hud.button_face(image, (8, 528, 120, 548), (20, 536),
                                     HOVERED_MENU if hovered else rover.hud.HUD_BUTTON)
        elements.extend((paint.element('menu', 'button', 'Menu', menu, 'painted-control', highlighted=hovered),
                         prior.glyph(image, self.vision, 'menu-label', (28, 532, 88, 545),
                                     paint.BLACK if hovered else rover.hud.ORANGE_TEXT, 'MENU', parent='menu')))
        if phase:
            elements.extend(former_hud(image, self.vision, phase))
        if world:
            node, = (row for row in capital.hud_tree.read_tree(self.driver, {}) if row['id'] == 'world-map')
            if not node['subtree_visible']:
                raise VisionError('Original TRACE890 World Map is not visible')
            bounds = node['viewport_bounds']
            elements.append(paint.element('world-map', 'map', 'World Map', bounds, 'native-visible-hit-area'))
            try:
                mark = capital.minimap.painted_world_frame(image, bounds)
            except VisionError:
                details['world_map_frame_sampled'] = False
            else:
                elements.append(paint.element('world-map-frame', 'frame', 'Camera frame', mark,
                                               'viewport-frame-pixels', 'world-map'))
                details['world_map_frame_sampled'] = True
        return elements, details

    def click(self, point, action, xy):
        orbital.pointer(self.driver, point, action, xy)

    def advance(self, point, target, phase):
        if point['modal'] != 0 or point['selection'] != {'mode': 0, 'selected_native_slot': -1}:
            raise ProtocolError('Original TRACE890 is not on an idle map before ordinary Turn Complete')
        self.click(point, 'turn-complete-label', self.fixture['end_turn_click'])
        frame = self.folder / f'advance-{target}-poll.png'
        deadline, stable, pending = time.monotonic() + 55, None, None
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            try:
                raw, modal = self.controller.raw(), prior.diplomacy.native_diplomacy(self.driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.28)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE890 advanced beyond the watched year')
            if modal:
                pending = pending or time.monotonic()
                if time.monotonic() - pending > 6:
                    self.record('unrelated-interruption', frame, [], {})
                    return None
            elif raw['turn'] == target:
                pending = None
                if raw == stable:
                    return self.observe(phase, lambda image: self.map_view(image, 2100 + target, phase))
                stable = raw
            time.sleep(.28)
        self.record('unsettled', frame, [], {})
        return None

    def choose(self, point, prefix, expected, pick, location):
        self.click(point, 'menu', (60, 539))
        if prefix == 'post-road':
            without_menu = self.post_road_first_click(point)
            if without_menu is not None:
                self.click(without_menu, 'menu', (60, 539))
        root = self.observe(prefix + '-root', lambda image: terraform_menu(image, self.menu, False))
        self.click(root, 'header-5', (27, 447))
        submenu = self.observe(prefix + '-menu', lambda image: terraform_menu(image, self.menu, True))
        rows = [entry for entry in submenu['menu']['child']['rows'] if entry.get('label', '').startswith('BUILD MAG TUBE')]
        if [row['label'] for row in rows] != expected:
            raise ProtocolError('Original direct Mag Tube availability differs from the observed route boundary')
        row, = (entry for entry in submenu['menu']['child']['rows'] if entry.get('label') == pick and entry['tone'] == 'light')
        self.click(submenu, f"terraform-row-{row['index']}", location)

    def post_road_first_click(self, before):
        frame = self.folder / 'post-road-first-click.png'
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            image = prior.screenshot(frame, self.vision)
            if self.menu.headers(image):
                return None
            time.sleep(.25)
        elements, details = self.map_view(image, 2992, 'road-ready')
        point = self.record('post-road-first-click', frame, elements, {**details, 'menu_visible': False})
        if any(point[field] != before[field] for field in ('actor', 'selection', 'site', 'native_turn', 'modal')):
            raise ProtocolError('Original menu retry requires the same idle Former screen after the first click')
        return point

    def run(self):
        loaded = self.observe('loaded', lambda image: self.map_view(image, 2991, world=True))
        if (loaded['actor']['order'], loaded['actor']['movement_spent'], loaded['site']['items'] & (FARM | ROAD | TUBE)) != (2, 0, FARM):
            raise ProtocolError('Original TRACE890 requires a held Former on the farm before road placement')
        self.click(loaded, 'world-map', (800, 657))
        located = self.observe('site-located', lambda image: self.map_view(image, 2991))
        center = capital.projected_point(located['camera'], self.site, self.fixture['campaign']['width'])
        if center != [384, 144] or located['actor'] != loaded['actor']:
            raise ProtocolError('Original TRACE890 World Map does not expose the verified work tile')
        capital.context.perform(self.driver, {'right_click': center}, None)
        located['pointer_input'] = {'right_click_viewport_point': center, 'target_tile_xy': self.site}
        context = self.observe('context', lambda image: activate(image, self.vision, center))
        self.click(context, 'activate', (511, 215))
        active = self.observe('active', lambda image: self.map_view(image, 2991, 'active'))
        if (active['actor']['order'], active['selection']) != (
                0, {'mode': 1, 'selected_native_slot': active['actor']['native_slot']}):
            raise ProtocolError('Original TRACE890 context did not activate its selected Former')
        self.choose(active, 'pre-road', [], 'BUILD ROAD (1 TURNS)', (315, 131))
        made_road = self.observe('road-applied', lambda image: self.map_view(image, 2991, 'road-applied'))
        if made_road['actor']['native_slot'] != active['actor']['native_slot'] or not made_road['site']['items'] & ROAD:
            raise ProtocolError('Original immediate road readback differs')
        ready = self.advance(made_road, 892, 'road-ready')
        if ready is None:
            return 'unrelated-interruption'
        if (ready['actor']['movement_spent'], ready['selection']) != (
                0, {'mode': 1, 'selected_native_slot': ready['actor']['native_slot']}):
            raise ProtocolError('Original Former did not recover movement before direct tube selection')
        self.choose(ready, 'post-road', ['BUILD MAG TUBE (3 TURNS)'], 'BUILD MAG TUBE (3 TURNS)', (315, 151))
        point = self.observe('tube-assigned', lambda image: self.map_view(image, 2992, 'tube-assigned'))
        if point['actor']['native_slot'] != ready['actor']['native_slot'] or (point['actor']['order'], point['actor']['work']) != (10, 2):
            raise ProtocolError('Original same-year tile assignment or native order differs')
        for target, phase in ((893, 'tube-upkeep'), (894, 'tube-completed'), (895, 'movement-ready')):
            point = self.advance(point, target, phase)
            if point is None:
                return 'unrelated-interruption'
        return 'movement-ready'


def capture(args, fixture, folder):
    save, session, worlds, direct, menus = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, vision, menu = original.base.FactionVision(), campaign.CampaignVision(), work.menus.IngameMenuVision()
        for observer in (setup, vision, menu):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE890 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE890 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE890 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, vision, folder, save, fixture)
        if raw != worlds['loaded']['state']['native']:
            raise ProtocolError('Original TRACE890 restored a different native world')
        trace = Trace(driver, vision, menu, folder, saves, fixture, worlds, direct, menus)
        end = trace.run()
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': trace.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE890 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE890 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE890 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original road-first Mag Tube replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE890 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seals=case['input']['primary_seals'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
