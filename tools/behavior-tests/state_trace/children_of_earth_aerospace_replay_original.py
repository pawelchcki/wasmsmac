#!/usr/bin/env python3
"""Measure the original TRACE860 Aerospace installation and orbital picker."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_hive_refinery_asteroid_replay_original as route
from state_trace import children_of_earth_aerospace_replay_contract as contract
from state_trace import children_of_earth_perimeter_defense_original as earth
from state_trace import gaian_plant_fungus_replay_original as fungus
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = route.original, route.prior, route.campaign
city, paint, rover = earth.city, earth.paint, earth.rover
shared, picker = route.shared, city.picker
MAP_GREEN = (16, 228, 0)


def fingerprint():
    digest = sha256((route.fingerprint() + earth.fingerprint() + fungus.fingerprint()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, seal, world = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'source_world'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name, session_name = 'save-860.private.json', 'session.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session = read_json(private(folder / session_name, source['session_sha256']))
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']
    saved = read_json(private(folder / world['name'], world['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [860, 2961] or
            saved['native_turn'] != save['native_turn'] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(manifest[key]['sha256'] != expected for key, expected in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256']),
                (world['name'], world['sha256'])))):
        raise ProtocolError('Original TRACE860 save or native-world source differs')
    records = {key: read_json(private(folder / item['name'], item['sha256']))
               for key, item in fixture['primary_records'].items()}
    worlds = {key: read_json(private(folder / item['name'], item['sha256']))
              for key, item in fixture['primary_worlds'].items()}
    continuing = fixture['primary_followup_seal']
    files = read_json(private(folder / continuing['name'], continuing['sha256']))['files']
    if (records['MY2961']['source_checkpoint_sha256'] != world['sha256'] or
            files[path.name]['sha256'] != save['sha256'] or any(
                files[item['name']]['sha256'] != item['sha256']
                for group in ('primary_records', 'primary_worlds') for item in fixture[group].values())):
        raise ProtocolError('Original TRACE860 comparison readings differ from the campaign seals')
    return path, session, saved['state'], records, worlds


def city_state(driver, base, queue):
    slot = base['runtime_id']
    with closing(original.NativeMemory(driver)) as memory:
        address = memory.address(rover.production.BASE_TABLE + slot * rover.production.BASE_STRIDE)
        name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
        bits = memory.read(address + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
        names = {identity: prior.opening.project_name(memory, -identity) for identity in (29, 65, 67)}
        if names != {29: 'aerospace-complex', 65: 'sky-hydroponics-lab', 67: 'orbital-power-transmitter'}:
            raise ProtocolError('Original Aerospace Complex or orbital production ID differs')
        project_name = prior.opening.project_name(memory, queue['project'])
    return {'native_slot': slot, 'name': name, 'owner_slot': queue['owner'], 'tile_xy': queue['tile'],
            'project': queue['project'], 'project_name': project_name, 'waiting': queue['waiting'],
            'minerals': queue['minerals'], 'nutrients': base['raw_nutrients'], 'population': base['population'],
            'workers': base['workers'], 'specialists': base['specialists'],
            'facilities': [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]}


def option_list(memory, address, count):
    node, _, length = struct.unpack('<IIi', memory.read(address + 8, 12))
    if length != count:
        raise VisionError('Original Choose Production options list has not settled')
    result, seen = [], set()
    for _ in range(count):
        if not node or node in seen:
            raise ProtocolError('Original Choose Production options list ended before its count')
        seen.add(node)
        identity, data, node = struct.unpack('<iII', memory.read(node + 4, 12))
        result.append((identity, memory.text(memory.word(data + 4))))
    return result


def native_picker(driver, base_slot):
    with closing(original.NativeMemory(driver)) as memory:
        window = memory.address(picker.PICKER_WINDOW)
        if (memory.word(window) != memory.address(picker.PICKER_CLASS) or
                memory.word(window + city.widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW) or
                not memory.word(window + city.widgets.WIN_VISIBLE) & 1):
            raise VisionError('Original Choose Production picker has not opened')
        owner, base, selected, _, first = struct.unpack('<iIiii', memory.read(window + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, capacity = struct.unpack('<8i', memory.read(window + picker.PICKER_GRID, 32))
        expected = memory.address(rover.production.BASE_TABLE + base_slot * rover.production.BASE_STRIDE)
        if (owner, base, cols, rows, width, height, capacity) != (1, expected, 5, 4, 135, 108, 20):
            raise ProtocolError('Original Children of Earth production window registration differs')
        if not 0 <= selected < count <= 128 or not 0 <= first < count:
            raise VisionError('Original Choose Production selection has not settled')
        lists = [option_list(memory, window + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [primary, secondary]}
                   for (identity, label), (_, primary), (_, secondary) in zip(*lists, strict=True)]
    return {'options': options, 'selected_index': selected, 'first_index': first, 'visible_capacity': capacity}


def measure_picker(driver, image, vision, base_slot, focus=None):
    native = native_picker(driver, base_slot)
    selected, first, capacity = (native[key] for key in ('selected_index', 'first_index', 'visible_capacity'))
    if focus is not None and native['options'][selected]['label'] != focus:
        raise VisionError('Original Choose Production target is not focused')
    items = []
    colors = picker.TITLE_COLORS | {(218, 134, 119)}
    for index, option in enumerate(native['options'][first:first + capacity], first):
        region = city.naval.native_cell_region(index - first)
        x, y, right, _ = region
        identity = f'option-{index}'
        focused = image.getpixel((x + 5, y + 2)) == picker.FOCUS_COLOR
        if focused != (index == selected):
            raise VisionError('Original Choose Production paint and native focus differ')
        items.extend((paint.element(identity, 'option', option['label'], paint.bounds(image, region, picker.CARD_EDGE),
                                   'painted-frame', native_id=option['native_id'], selected=focused),
                      paint.element(f'{identity}-label', 'text', option['label'],
                                    paint.bounds(image, (x + 3, y + 4, right - 2, y + 34), colors),
                                    'glyph-pixels', identity)))
        for line, label in enumerate(option['details']):
            if label:
                top, bottom = ((y + 81, y + 94), (y + 94, y + 105))[line]
                detail = paint.bounds(image, (x + 2, top, right - 2, bottom), {picker.DETAIL_COLOR})
                items.append(paint.element(f'{identity}-detail-{line + 1}', 'text', label, detail,
                                           'glyph-pixels', identity))
        if focused:
            items.append(paint.element(f'{identity}-focus', 'selection-highlight', option['label'],
                                       paint.bounds(image, region, {picker.FOCUS_COLOR}), 'painted-highlight', identity))
    for identity, face in picker.FOOTER:
        x, y, right, bottom = face
        items.extend(city.control(image, vision, identity, identity.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return items, {'catalogue': native}


def city_paint(image, vision, installed=False):
    items = [prior.glyph(image, vision, 'city-title', (325, 584, 695, 617), MAP_GREEN, 'CHILDREN OF EARTH')]
    items.extend(city.control(image, vision, 'change', 'CHANGE', (137, 712, 239, 736), (148, 717, 228, 731)))
    items.extend(city.control(image, vision, 'city-ok', 'OK', (528, 511, 771, 537), (634, 518, 674, 532)))
    for label, region in (('production-pane', (4, 567, 136, 762)), ('queue-pane', (139, 570, 242, 713)),
                          ('facilities-pane', (709, 96, 850, 324))):
        items.append(paint.element(label, 'pane', label.replace('-', ' '),
                                   paint.bounds(image, region, {picker.city.OUTLINE}), 'painted-frame'))
    if installed:
        items.append(prior.glyph(image, vision, 'installed-aerospace', (716, 193, 849, 208), (59, 111, 128),
                                 'AEROSPACE COMPLEX'))
    return items, {}


def notice(image, vision, focus):
    items = earth.hab.capital_notice(image, vision, 'OPERATIONS DIRECTOR', 'CHILDREN OF EARTH BUILDS AEROSPACE COMPLEX.')
    selected = [item['id'] for item in items if item.get('selected')]
    if selected != [focus]:
        raise VisionError('Original facility notice selection has not settled')
    items.append(paint.element('popup-control', 'button', 'Don’t Show As Popup',
                               paint.bounds(image, (181, 470, 511, 495), paint.spatial.CONTROL_FILL), 'painted-control'))
    return items, {'notice_focus': focus}


def canonical_world(state):
    diplomacy = state['all_faction_diplomacy']
    return {**state, 'all_faction_diplomacy': {key: value for key, value in diplomacy.items() if key != 'modal'}}


def verify_queue_only(before, after, slot):
    expected = deepcopy(canonical_world(before))
    base, = (row for row in expected['native']['bases'] if row['runtime_id'] == slot)
    queue, = (row for row in expected['queues'] if row['base_slot'] == slot)
    base['project_id'] = queue['project'] = -67
    if expected != canonical_world(after):
        raise ProtocolError('Original Orbital confirmation changed more than the capital project')


class Trace(campaign.CampaignVision):
    measured = rover.RoverVision.measured

    def __init__(self, path, fixture, records, worlds):
        super().__init__()
        self.path, self.fixture, self.records, self.primary_worlds = path, fixture, records, worlds
        self.trace, self.worlds = [], []

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        modal = world['all_faction_diplomacy']['modal']
        if key != 'unrelated-interruption' and modal != int(any(
                token in key for token in ('picker', 'install-focus', 'completion', 'proceed-focus'))):
            raise VisionError('Original TRACE860 native modal state has not settled')
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        origin = self.fixture['city']
        base, = (b for b in raw['bases'] if [b['x'], b['y']] == origin['tile_xy'] and b['owner'] == origin['owner_slot'])
        queue, = (row for row in world['queues'] if row['base_slot'] == base['runtime_id'])
        target = city_state(driver, base, queue)
        if target['name'] != origin['name']:
            raise ProtocolError('Original TRACE860 capital name differs')
        cities, _ = route.census.city_roster(driver, raw)
        treasury = city.energy.balances(driver)
        camera = rover.map_camera.camera(driver)
        if controller.raw() != raw:
            raise ProtocolError('Original TRACE860 world changed during a checkpoint')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal,
                 'camera': camera, 'selection': world['active_selection'], 'city': target, 'cities': cities,
                 'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']), 'actors': len(raw['units']),
                                   'tiles': len(world['world_tiles']['tiles'])},
                 'research': route.route.research.research_rows(raw), 'faction_credits': treasury,
                 'locations': {'elements': elements}, **details}
        comparison = self.records.get(key)
        if comparison and 'city_queues_and_names' in comparison:
            other, = (row for row in comparison['city_queues_and_names'] if row['tile'] == origin['tile_xy'])
            point['uninterrupted_city'] = {'project': other['project'], 'minerals': other['minerals'],
                                           'facilities': other['installed_facilities']}
        elif comparison and 'base' in comparison:
            point['uninterrupted_city'] = {'project': comparison['base']['project_id'],
                                           'minerals': comparison['base']['raw_minerals'],
                                           'facilities': comparison['installed_facility_ids']}
        receipt = {'state': world, 'point': point}
        if key in self.primary_worlds:
            source = self.primary_worlds[key]
            source = source.get('state', source)
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(source), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(source['world_tiles'], world['world_tiles'])
        campaign.write_json(self.path / f'{key}.private.json', receipt)
        self.trace.append(point)
        self.worlds.append(world)
        return point

    def map_point(self, driver, key, year, world_map=False):
        def measure(image):
            elements, details = earth.map_view(image, self, year)
            if world_map:
                node, = (row for row in fungus.capital.hud_tree.read_tree(driver, {}) if row['id'] == 'world-map')
                if not node['subtree_visible']:
                    raise VisionError('Original TRACE860 World Map is not visible')
                bounds = node['viewport_bounds']
                elements.append(paint.element('world-map', 'map', 'World Map', bounds, 'native-visible-hit-area'))
                try:
                    camera_frame = fungus.capital.minimap.painted_world_frame(image, bounds)
                except VisionError:
                    details['world_map_frame_sampled'] = False
                else:
                    elements.append(paint.element('world-map-camera-frame', 'frame', 'Camera frame', camera_frame,
                                                  'viewport-frame-pixels', 'world-map'))
                    details['world_map_frame_sampled'] = True
            return elements, details
        return self.measured(driver, key, measure)

    def open_capital(self, driver, point, identity):
        city.click(driver, point, 'world-map', (800, 657))
        tile, width = self.fixture['city']['tile_xy'], self.fixture['campaign']['width']

        def located(image):
            elements, details = earth.map_view(image, self, 2100 + point['native_turn'])
            x, y = fungus.capital.projected_point(rover.map_camera.camera(driver), tile, width)
            if not (69 <= x < image.width - 69 and 0 <= y < 480):
                raise VisionError('Original World Map click does not expose the capital inside the viewport')
            elements.append(prior.glyph(image, self, 'city-map-label', (x - 52, y + 17, x + 51, y + 29),
                                        MAP_GREEN, 'CHILDREN OF EARTH', alternate='CHILDRERI OF EARTH'))
            return elements, {'capital_center_xy': [x, y]}

        point = self.measured(driver, identity, located)
        hit = point['capital_center_xy']
        label, = (item for item in point['locations']['elements'] if item['id'] == 'city-map-label')
        left, top, right, _ = label['bounds']
        if not (left <= hit[0] < right and 0 <= top - hit[1] < 55):
            raise VisionError('Original capital glyph and camera-derived tile center do not agree')
        driver.click(*hit)
        point['input'] = {'click_viewport_point': hit, 'target_tile_xy': tile}

    def advance(self, driver, initial, target):
        if initial['selection'] != {'mode': 0, 'selected_native_slot': -1} or initial['modal'] != 0:
            raise ProtocolError('Original Aerospace replay is not on an idle map before Turn Complete')
        city.click(driver, initial, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = campaign.Campaign(driver, self, self.path, self.path)
        frame = self.path / f'advance-{target}-poll.png'
        deadline, pending, stable = time.monotonic() + 55, None, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.3)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE860 advanced past the watched turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    image = prior.screenshot(frame, self)
                    elements, details = notice(image, self, 'zoom')
                except VisionError:
                    if time.monotonic() - pending > 6:
                        shutil.copyfile(frame, self.path / 'unrelated-interruption.png')
                        self.record(driver, 'unrelated-interruption', [], {})
                        return None
                else:
                    shutil.copyfile(frame, self.path / 'completion.png')
                    result = self.record(driver, 'completion', elements, details)
                    if result['modal'] != 1 or 29 not in result['city']['facilities']:
                        raise ProtocolError('Original completion notice lacks the native installed Aerospace facility')
                    return result
            elif raw['turn'] == target:
                if raw == stable:
                    return self.map_point(driver, f'MY{2100 + target}', 2100 + target, world_map=target == 865)
                stable = raw
            time.sleep(.3)
        raise ProtocolError('Original TRACE860 did not reach a settled map or completion notice')


def run_route(driver, vision, fixture):
    initial = vision.map_point(driver, 'MY2961', 2961)
    if (initial['city']['project'], initial['city']['minerals'], 29 in initial['city']['facilities']) != (-29, 59, False):
        raise ProtocolError('Original TRACE860 starting stock or facility differs')
    for year in fixture['years'][1:]:
        if year == 2966:
            baseline = canonical_world(vision.worlds[-1])
            vision.open_capital(driver, initial, 'before-capital-located')
            point = vision.measured(driver, 'before-base', lambda image: city_paint(image, vision))
            city.click(driver, point, 'change', (187, 724))
            point = vision.measured(driver, 'before-picker', lambda image: measure_picker(driver, image, vision,
                                                                                          initial['city']['native_slot']))
            city.click(driver, point, 'cancel', (665, 515))
            point = vision.measured(driver, 'before-cancel', lambda image: city_paint(image, vision))
            original.base.raw_key(driver, 'Escape')
            point['input'] = {'key': 'Escape'}
            initial = vision.map_point(driver, 'before-return', year - 1)
            if any(canonical_world(state) != baseline for state in vision.worlds[-5:]):
                raise ProtocolError('Original pre-installation catalogue and Cancel changed the world')
        result = vision.advance(driver, initial, year - 2100)
        if result is None:
            return 'unrelated-interruption'
        if result['id'] == 'completion':
            break
        initial = result
    else:
        return 'completion-unobserved'
    city.click(driver, result, 'proceed', (510, 452))
    focused = vision.measured(driver, 'proceed-focus', lambda image: notice(image, vision, 'proceed'))
    city.click(driver, focused, 'ok', (675, 482))
    result = vision.map_point(driver, 'MY2966', 2100 + result['native_turn'], world_map=True)
    settled = vision.worlds[-1]
    vision.open_capital(driver, result, 'postinstall-capital-located')
    point = vision.measured(driver, 'postinstall-base', lambda image: city_paint(image, vision, installed=True))
    slot = point['city']['native_slot']
    city.click(driver, point, 'change', (187, 724))
    point = vision.measured(driver, 'postinstall-picker', lambda image: measure_picker(driver, image, vision, slot))
    option, = (item for item in point['locations']['elements']
               if item['role'] == 'option' and (item['native_id'], item['label']) == (67, 'Orbital Power Transmitter'))
    x, y, right, bottom = option['bounds']
    city.click(driver, point, option['id'], ((x + right) // 2, (y + bottom) // 2))
    point = vision.measured(driver, 'postinstall-focus', lambda image: measure_picker(driver, image, vision, slot,
                                                                                      'Orbital Power Transmitter'))
    if any(canonical_world(state) != canonical_world(settled) for state in vision.worlds[-4:]):
        raise ProtocolError('Original orbital picker or focus changed the settled world before confirmation')
    city.click(driver, point, 'ok', (562, 515))
    point = vision.measured(driver, 'confirmed', lambda image: city_paint(image, vision, installed=True))
    if (point['city']['project'], point['city']['minerals']) != (-67, 0) or 29 not in point['city']['facilities']:
        raise ProtocolError('Original confirmation did not leave Orbital Power Transmitter in production')
    original.base.raw_key(driver, 'Escape')
    point['input'] = {'key': 'Escape'}
    vision.map_point(driver, 'returned', 2100 + point['native_turn'])
    for state in vision.worlds[-2:]:
        verify_queue_only(settled, state, slot)
    return 'confirmed'


def capture(args, fixture, folder):
    save, session, reference, records, worlds = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), Trace(folder, fixture, records, worlds)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE860 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE860 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE860 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = route.route.replay.load(driver, vision, folder, save, fixture)
        if raw != reference['native']:
            raise ProtocolError('Original TRACE860 restored a different native world')
        end = run_route(driver, vision, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': vision.trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE860 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE860 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE860 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Aerospace Complex and orbital picker: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE860 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'], primary_followup_seal=case['input']['primary_followup_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
