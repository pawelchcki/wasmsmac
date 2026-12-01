#!/usr/bin/env python3
"""Observe the original TRACE650 Colony Pod, named base and Perimeter Defense."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_hab_complex_original as hab
from state_trace import children_of_earth_perimeter_defense_contract as contract
from state_trace import chiron_preserve_turn_replay_original as replay
from ui import colony_found_menu_original as naming
from ui.vision import VisionError

original, prior, campaign, rover, paint = replay.original, replay.prior, replay.campaign, replay.rover, replay.paint
city = rover.city
ROW_INK = (120, 164, 212)
FOCUS = (116, 192, 160)


def fingerprint():
    upstream = replay.fingerprint() + hab.fingerprint() + naming.fingerprint()
    digest = sha256(upstream.encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    save, source, seal, world = (fixture[key] for key in ('save', 'campaign', 'primary_seal', 'source_world'))
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt_name, session_name = 'save-650.private.json', 'session.private.json'
    receipt = read_json(private(folder / receipt_name, save['receipt_sha256']))
    session = read_json(private(folder / session_name, source['session_sha256']))
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']
    saved = read_json(private(folder / world['name'], world['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 650 or receipt['year'] != 2751 or saved['native_turn'] != save['native_turn'] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            any(manifest[key]['sha256'] != expected for key, expected in ((path.name, save['sha256']),
                (receipt_name, save['receipt_sha256']), (session_name, source['session_sha256']),
                (world['name'], world['sha256'])))):
        raise ProtocolError('Original TRACE650 Save or native-world source differs')
    return path, session, saved['state']


def stack_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (209, 173, 813, 200), (92, 124, 188), 'SELECT UNIT TO ACTIVATE')]
    expected = (*(['VERY GREEN COLONY POD'] * 3), *(['VERY GREEN (+) RECON ROVER'] * 5), 'VERY GREEN FORMERS')
    for index, label in enumerate(expected):
        y = 40 * index
        item = prior.glyph(image, vision, f'row-{index}', (264, 213 + y, 475, 235 + y), ROW_INK, label)
        item.update(role='option', selected=index == 0)
        items.append(item)
    focus = paint.bounds(image, (208, 208, 264, 242), {FOCUS})
    items.append(paint.element('pod-icon-focus', 'selection-highlight', 'Colony Pod', focus, 'painted-highlight', 'row-0'))
    items.extend(city.control(image, vision, 'ok', 'OK', (208, 576, 512, 603), (308, 580, 409, 598)))
    items.extend(city.control(image, vision, 'cancel', 'CANCEL', (512, 576, 814, 603), (628, 580, 697, 598)))
    return items, {}


def name_view(driver, image, vision, reader):
    if not reader.present(image):
        raise VisionError('Original Base Name dialog has not opened')
    values = reader.read(driver, image)
    if values != {'caption': 'ENTER A NAME FOR YOUR NEW BASE.', 'label': 'NAME:', 'value': 'CHILDREN OF EARTH',
                  'buttons': ['OK', 'CANCEL']}:
        raise VisionError('Original Children of Earth naming draft differs')
    items = [prior.glyph(image, vision, 'title', (264, 259, 755, 283), paint.BLUE, values['caption']),
             prior.glyph(image, vision, 'name-label', (270, 292, 322, 318), ROW_INK, 'NAME:'),
             paint.element('edit', 'text-field', 'Name', paint.bounds(image, (266, 293, 754, 317), {(100, 81, 63)}),
                           'painted-highlight', selected=True),
             prior.glyph(image, vision, 'name-value', (324, 295, 437, 313), paint.BLACK, values['value'], parent='edit')]
    items.extend(city.control(image, vision, 'ok', 'OK', (269, 333, 512, 358), (365, 336, 415, 353)))
    items.extend(city.control(image, vision, 'cancel', 'CANCEL', (512, 333, 755, 358), (594, 336, 674, 353)))
    return items, {'suggested_name': values['value']}


def founded_view(image, vision):
    items = [prior.glyph(image, vision, 'title', (418, 259, 609, 283), paint.BLUE, 'CHIEF LIBRARIAN'),
             prior.glyph(image, vision, 'message', (380, 287, 841, 311), paint.BLUE, 'CHILDREN OF EARTH FOUNDED IN 2751.')]
    items.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440)))
    return items, {}


def city_view(image, vision, project):
    items = [prior.glyph(image, vision, 'city-title', (325, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH')]
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    color = (53, 61, 115) if project == 'RECON ROVER' else (235, 235, 235)
    if project == 'PERIMETER DEFENSE':
        items.extend((prior.glyph(image, vision, 'production-label', (10, 637, 136, 655), color, 'PERIMETER'),
                      prior.glyph(image, vision, 'production-label-line-2', (20, 655, 120, 670), color, 'DEFENSE')))
    else:
        items.append(prior.glyph(image, vision, 'production-label', (10, 637, 136, 655), color, project))
    if project == 'STOCKPILE':
        items.append(prior.glyph(image, vision, 'installed-perimeter-defense', (716, 152, 830, 166),
                                 (59, 111, 128), 'PERIMETER DEFENSE'))
    return items, {}


def native_options(driver, base_slot):
    picker = city.picker
    with closing(original.NativeMemory(driver)) as memory:
        window = memory.address(picker.PICKER_WINDOW)
        if (memory.word(window) != memory.address(picker.PICKER_CLASS) or
                memory.word(window + city.widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW) or
                not memory.word(window + city.widgets.WIN_VISIBLE) & 1):
            raise VisionError('Original Choose Production picker has not opened')
        owner, base, selected, _, first = struct.unpack('<iIiii', memory.read(window + picker.PICKER_OWNER, 20))
        cols, rows, visible, width, height, _, _, capacity = struct.unpack('<8i', memory.read(window + picker.PICKER_GRID, 32))
        base_address = memory.address(rover.production.BASE_TABLE + base_slot * rover.production.BASE_STRIDE)
        if (owner, base, cols, rows, first, width, height, capacity) != (1, base_address, 5, 4, 0, 135, 108, 20):
            raise ProtocolError('Original Children of Earth production window registration differs')
        node, _, count = struct.unpack('<IIi', memory.read(window + picker.PICKER_FIRST_LIST + 8, 12))
        if not (0 <= selected < count <= 128 and visible >= capacity and capacity <= count):
            raise VisionError('Original production options have not settled')
        choices, seen = [], set()
        for _ in range(capacity):
            if not node or node in seen:
                raise ProtocolError('Original Choose Production options list ended early')
            seen.add(node)
            item_id, data, node = struct.unpack('<iII', memory.read(node + 4, 12))
            choices.append((item_id, memory.text(memory.word(data + 4))))
    return choices, selected, count


def catalogue(driver, image, vision, focus, base_slot):
    options, selected, total = native_options(driver, base_slot)
    if selected != focus or options[11] != (4, 'Perimeter Defense'):
        raise VisionError('Original Perimeter Defense option or focus differs')
    items = []
    colors = city.picker.TITLE_COLORS | {(218, 134, 119)}
    for index, (native_id, label) in enumerate(options):
        region = city.naval.native_cell_region(index)
        x, y, right, _ = region
        identity = 'perimeter-defense' if index == 11 else f'option-{index}'
        items.append(paint.element(identity, 'option', label, paint.bounds(image, region, city.picker.CARD_EDGE),
                                   'painted-frame', native_id=native_id, selected=index == selected))
        ink = (x + 3, y + 5, right - 2, y + 23)
        if index == 11:
            direction = (218, 134, 119)
            items.append(prior.glyph(image, vision, 'perimeter-label', ink, direction, 'PERIMETER DEFENSE',
                                     alternate='PERIMETER DEEENSE', parent=identity))
            if index == selected:
                items.append(paint.element('perimeter-focus', 'selection-highlight', label,
                    paint.bounds(image, region, {city.naval.WHITE}), 'painted-highlight', identity))
        else:
            items.append(paint.element(f'{identity}-label', 'text', label, paint.bounds(image, ink, colors),
                                       'glyph-pixels', identity))
    for identity, face in city.picker.FOOTER:
        x, y, right, bottom = face
        items.extend(city.control(image, vision, identity, identity.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return items, {'catalogue': {'count': total, 'visible_count': len(options), 'selected': selected}}


def quote_view(image, vision, selected):
    items = [prior.glyph(image, vision, 'title', (395, 296, 634, 321), paint.BLUE, 'OPERATIONS DIRECTOR')]
    first, second = (208, 323, 816, 345), (208, 345, 816, 369)
    line, reserve = (paint.text(image, region, paint.BLUE, vision.vision) for region in (first, second))
    numbers = re.search(r'PERIMETER DEFENSE RAPIDLY AT AN ENERGY COST OF (\d+)\. WE$', line)
    held = re.fullmatch(r'HAVE (\d+) ENERGY CREDITS IN RESERVE\.', reserve)
    if not numbers or not held:
        raise VisionError('Original Perimeter Defense full Hurry quote is incomplete')
    for idx, (region, text) in enumerate(((first, line), (second, reserve)), 1):
        items.append(prior.glyph(image, vision, f'quote-{idx}', region, paint.BLUE, text))
    choices = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {numbers[1]} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    for index, (identity, label) in enumerate(choices):
        y = 376 + index * 22
        active = image.getpixel((800, y + 8)) in city.locator.SELECTED
        if active != (index == selected):
            raise VisionError('Original Hurry selection has not settled')
        items.extend(city.control(image, vision, identity, label, (210, y, 812, y + 22), (216, y + 2, 480, y + 19), selected=active))
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': int(numbers[1]), 'reserve': int(held[1])}}


def completion_view(image, vision):
    return hab.capital_notice(image, vision, 'OPERATIONS DIRECTOR', 'CHILDREN OF EARTH BUILDS PERIMETER DEFENSE.'), {}


def map_view(image, vision, year, found=False):
    items = [prior.glyph(image, vision, 'mission-year', (785, 725, 901, 741), rover.hud.TEAL_TEXT, f'MISSION YEAR {year}'),
             prior.glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), rover.hud.ORANGE_TEXT, 'TURN COMPLETE')]
    if found:
        bounds = replay.founding.map_paint.name_glyph_bounds(image, vision.vision, 'Children of Earth')
        items.append(paint.element('city-map-label', 'text', 'Children of Earth', bounds, 'glyph-pixels'))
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
        units = [dict(unit) for unit in raw['units'] if unit['owner'] == 1]
        rover.production.read_home_bases(driver, units)
        roster = [{'native_slot': unit['runtime_id'], 'owner_slot': 1, 'design_id': unit['prototype_id'],
                   'tile_xy': [unit['x'], unit['y']], 'home_base_slot': unit['home_base_id'],
                   'order': unit['order_code']} for unit in units]
        city_row = next((base for base in raw['bases'] if base['owner'] == 1), None)
        city_state = None
        if city_row is not None:
            base_slot = city_row['runtime_id']
            queue = contract.shared.slots(world['queues'], 'base_slot')[base_slot]
            with closing(original.NativeMemory(driver)) as memory:
                address = memory.address(rover.production.BASE_TABLE + base_slot * rover.production.BASE_STRIDE)
                name = memory.text(address + city.naval.map_anchors.BASE_NAME_OFFSET)
                bits = memory.read(address + city.facility.FACILITY_OFFSET, city.facility.FACILITY_LENGTH)
            city_state = {'native_slot': base_slot, 'owner_slot': queue['owner'], 'tile_xy': queue['tile'], 'name': name,
                          'population': city_row['population'], 'workers': city_row['workers'], 'specialists': city_row['specialists'],
                          'doctor_codes': city_row['doctor_codes'], 'project': queue['project'], 'waiting': queue['waiting'],
                          'minerals': queue['minerals'], 'nutrients': city_row['raw_nutrients'],
                          'facilities': [i for i in range(1, 70) if bits[i // 8] & (1 << (i % 8))]}
        with closing(original.NativeMemory(driver)) as memory:
            if prior.opening.project_name(memory, -4) != original.token('Perimeter Defense'):
                raise ProtocolError('Original native Perimeter Defense ID differs')
        camera = rover.map_camera.camera(driver)
        credits = city.energy.balances(driver)
        if controller.raw() != raw:
            raise ProtocolError('Original TRACE650 world changed during a checkpoint')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': world['active_selection'], 'gaian_units': roster,
                 'factions': [{'native_slot': f['id'], 'is_human': f['is_human'], 'alive': f['alive']} for f in raw['players']],
                 'city': city_state, 'credits': credits['player:1'], 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, 'faction_credits': credits,
                                                                'gaian_units_with_home': units})
        self.trace.append(point)
        return point


def run_route(driver, vision, fixture):
    observe = vision.measured
    point = observe(driver, 'loaded', lambda image: map_view(image, vision, 2751))
    native_origin = fixture['city']['tile_xy']
    if (len(point['gaian_units']) != 9 or any(unit['tile_xy'] != native_origin for unit in point['gaian_units']) or
            point['city'] is not None or point['selection'] != {'mode': 0, 'selected_native_slot': -1}):
        raise ProtocolError('Original TRACE650 activate fixture does not have the idle nine-unit stack')
    original.base.raw_key(driver, 'a')
    point['input'] = {'key': 'a'}
    point = observe(driver, 'activate', lambda image: map_view(image, vision, 2751))
    camera = point['camera']
    x0, y0 = camera['top_left_tile_xy']
    sx, sy = camera['pixels_per_half_tile_xy']
    ox, oy = camera['pixel_origin_xy']
    x, y = native_origin
    hit = [(x - x0) % fixture['campaign']['width'] * sx + ox, (y - y0) * sy + oy]
    if hit != [240, 456]:
        raise ProtocolError('Original TRACE650 camera does not put the stack at its verified hit point')
    driver.click(*hit)
    point['input'] = {'click_viewport_point': hit, 'target_tile_xy': native_origin}
    point = observe(driver, 'stack', lambda image: stack_view(image, vision))
    city.click(driver, point, 'row-0', (344, 223))
    point = observe(driver, 'pod-highlight', lambda image: stack_view(image, vision))
    city.click(driver, point, 'ok', (359, 589))
    point = observe(driver, 'pod-active', lambda image: ([], {}))
    if point['selection'] != {'mode': 1, 'selected_native_slot': 133} or not any(
            u['native_slot'] == 133 and u['design_id'] == 0 and u['tile_xy'] == native_origin for u in point['gaian_units']):
        raise ProtocolError('Original must select the actual Gaian Pod before Build Base')
    original.base.raw_key(driver, 'b')
    point['input'] = {'key': 'b', 'actor': 133}
    reader = naming.NamingVision(vision.vision)
    point = observe(driver, 'name', lambda image: name_view(driver, image, vision, reader))
    city.click(driver, point, 'ok', (390, 344))
    point = observe(driver, 'founded', lambda image: founded_view(image, vision))
    city.click(driver, point, 'ok', (511, 432))
    point = observe(driver, 'city', lambda image: city_view(image, vision, 'RECON ROVER'))
    city.click(driver, point, 'change', (187, 724))
    slot = fixture['city']['native_slot']
    point = observe(driver, 'production-picker', lambda image: catalogue(driver, image, vision, 2, slot))
    city.click(driver, point, 'perimeter-defense', (377, 338))
    point = observe(driver, 'perimeter-highlight', lambda image: catalogue(driver, image, vision, 11, slot))
    city.click(driver, point, 'ok', (562, 515))
    point = observe(driver, 'perimeter-queued', lambda image: city_view(image, vision, 'PERIMETER DEFENSE'))
    city.click(driver, point, 'hurry', (187, 743))
    point = observe(driver, 'hurry-quote', lambda image: quote_view(image, vision, 0))
    city.click(driver, point, 'spend', (510, 409))
    point = observe(driver, 'hurry-selected', lambda image: quote_view(image, vision, 1))
    terms = fixture['perimeter_defense']
    if (point['quote'] != {'cost': terms['cost'], 'reserve': terms['reserve']} or point['credits'] != terms['reserve'] or
            (point['city']['project'], point['city']['minerals']) != (terms['project_id'], 0) or
            terms['facility_id'] in point['city']['facilities']):
        raise ProtocolError('Original full quote, reserve, project or unpaid state differs')
    city.click(driver, point, 'ok', (511, 460))
    point = observe(driver, 'hurry-paid', lambda image: city_view(image, vision, 'PERIMETER DEFENSE'))
    if (point['credits'], point['city']['minerals'], point['city']['facilities']) != (205, 40, [1, 3, 6, 7]):
        raise ProtocolError('Original paid Perimeter Defense stock or reserve differs')
    original.base.raw_key(driver, 'Escape')
    point['input'] = {'key': 'Escape'}
    point = observe(driver, 'preturn', lambda image: map_view(image, vision, 2751))
    city.click(driver, point, 'turn-complete-label', fixture['end_turn_click'])
    point = observe(driver, 'completion', lambda image: completion_view(image, vision))
    if point['native_turn'] != 652 or point['modal'] != 1 or 4 not in point['city']['facilities']:
        raise ProtocolError('Original completion notice does not have installed facility 4')
    city.click(driver, point, 'zoom', (256, 430))
    point = observe(driver, 'zoom-selected', lambda image: completion_view(image, vision))
    if not any(item['id'] == 'zoom' and item['selected'] for item in point['locations']['elements']):
        raise ProtocolError('Original Zoom to Base Control was not selected')
    city.click(driver, point, 'ok', (676, 482))
    point = observe(driver, 'facility-view', lambda image: city_view(image, vision, 'STOCKPILE'))
    original.base.raw_key(driver, 'Escape')
    point['input'] = {'key': 'Escape'}
    point = observe(driver, 'map-return', lambda image: map_view(image, vision, 2752, True))
    city.click(driver, point, 'turn-complete-label', fixture['end_turn_click'])
    observe(driver, 'MY2753', lambda image: map_view(image, vision, 2753))


def capture(args, fixture, folder):
    save, session, reference = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), Vision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE650 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE650 game copy already contains an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE650 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = replay.load(driver, vision, folder, save, fixture)
        if raw != reference['native']:
            raise ProtocolError('Original TRACE650 did not restore the sealed native world')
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
        raise ProtocolError('Original TRACE650 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE650 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE650 artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Children of Earth Perimeter Defense: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE650 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
