#!/usr/bin/env python3
"""Observe an original MY2621 capital purchase, full Hurry and facility completion."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_project_chain_replay_original as route
from state_trace import ai_facility_maintenance_original as facility, ai_hurry_energy_original as energy
from state_trace import ai_city_growth_contract as growth, ai_late_recycling_tanks_contract as contract
from ui import base_locator_locations_original as locator, native_widget_tree as widgets
from ui import production_picker_locations_original as picker, workshop_naval_launch_original as naval
from ui.vision import VisionError


original, prior, campaign, paint, shared = route.original, route.prior, route.campaign, route.paint, contract.shared


def adapter_sha256():
    value = sha256(route.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(facility.__file__), Path(energy.__file__),
                 Path(growth.__file__), Path(locator.__file__), Path(picker.__file__), Path(naval.__file__)):
        value.update(path.read_bytes())
    return value.hexdigest()


def inputs(folder, fixture):
    private = prior.private_source
    save, source = fixture['save'], fixture['campaign']
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-520.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2621 or any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late capital data differs from its sealed source')
    references = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
                  for year in fixture['years']}
    receipts = {name: read_json(private(folder / name, digest)) for name, digest in fixture['primary_modal_receipts'].items()}
    return path, session, references, receipts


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
    stem = paint.text(image, (383, 232, 444, 245), paint.NAVY, vision.vision, compact=True)
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem not in ('TRACE520', 'TRACES20'):
        raise VisionError('Original Load does not visibly select the sole verified TRACE520.SAV')
    shell = paint.shell(image, backdrop, (327, 131, 703, 565))
    elements = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, elements, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != 'MISSION YEAR 2621':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    state = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': 2621,
                   'selector': {'id': 'load-selected', 'locations': {'elements': elements}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def control(image, vision, identity, label, face, box, **flags):
    return [paint.element(identity, 'button', label, paint.bounds(image, face, paint.spatial.CONTROL_FILL), 'painted-control', **flags),
            prior.glyph(image, vision, identity + '-label', box, paint.BLACK, label, parent=identity)]


def locator_view(image, vision):
    items = [prior.glyph(image, vision, 'title', locator.TITLE_BOX, paint.BLUE, 'SELECT BASE TO FIND')]
    for i, (identity, label) in enumerate((('gaia', "GAIA’S LANDING"), ('garden', 'GARDEN OF PARADISE'))):
        top = 291 + i * 22
        face = (146, top, 877, top + 22)
        ink = (155, top + 3, 359, top + 17)
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, face, paint.spatial.CONTROL_FILL),
                                    'painted-control', selected=image.getpixel((500, top + 10)) in locator.SELECTED),
                      prior.glyph(image, vision, identity + '-label', ink, paint.BLACK, label,
                                  alternate=label.replace('’', "'"))))
    for name, x, label in locator.BUTTONS:
        items.extend(control(image, vision, name, label, (x, 344, x + 120, 370), (x + 6, 344, x + 115, 362)))
    return items, {}


def city_view(image, vision, phase):
    items = [prior.glyph(image, vision, 'title', (394, 584, 632, 617), (16, 228, 0), "GAIA’S LANDING", alternate="GAIA'S LANDING")]
    for name, y in (('change', 714), ('hurry', 736)):
        items.extend(control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    installed = phase == 'installed'
    intake, surplus = ('001 - 000', '+001') if installed else ('000 - 000', '+000')
    items.extend((prior.glyph(image, vision, 'intake-use', (450, 350, 525, 367), (144, 184, 228), intake),
                  prior.glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367),
                              (232, 212, 140) if installed else (176, 212, 235), surplus)))
    if installed:
        items.append(prior.glyph(image, vision, 'installed-tanks', (716, 137, 817, 153), (59, 111, 128), 'RECYCLING TANKS'))
    project = {'city-initial': 'LASER', 'tanks-queued': 'RECYCLING TANKS', 'hurry-paid': 'RECYCLING TANKS', 'installed': 'STOCKPILE'}[phase]
    items.append(prior.glyph(image, vision, 'current-project-label', (10, 637, 136, 655),
                            (53, 61, 115) if phase == 'city-initial' else (235, 235, 235), project))
    return items, {}


def native_options(driver):
    with closing(original.NativeMemory(driver)) as memory:
        window = memory.address(picker.PICKER_WINDOW)
        if (memory.word(window) != memory.address(picker.PICKER_CLASS) or not memory.word(window + widgets.WIN_VISIBLE) & 1
                or memory.word(window + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original production picker is not visible for Gaia’s Landing')
        owner, city, selected, _, first = struct.unpack('<iIiii', memory.read(window + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(window + picker.PICKER_GRID, 32))
        if (owner, city, cols, rows, first, visible, width, height) != (1, memory.address(facility.production.BASE_TABLE), 5, 4, 0, 20, 135, 108):
            raise ProtocolError('Original production picker native city or page differs')
        if not 0 <= selected < count <= 128:
            raise VisionError('Original production picker focus or total differs')
        node, _, length = struct.unpack('<IIi', memory.read(window + picker.PICKER_FIRST_LIST + 8, 12))
        if length != count:
            raise ProtocolError('Original production picker native list count differs')
        items, visited = [], set()
        for _ in range(min(count, visible)):
            if not node or node in visited:
                raise ProtocolError('Original production picker visible list is incomplete')
            visited.add(node)
            identity, data, node = struct.unpack('<iII', memory.read(node + 4, 12))
            items.append((identity, memory.text(memory.word(data + 4))))
    return items, selected, count


def catalogue(image, vision, driver, selected_expected):
    cards, selected, count = native_options(driver)
    if selected != selected_expected:
        raise VisionError('Original production picker selection has not settled')
    elements = []
    for i, (native_id, label) in enumerate(cards):
        rect = naval.native_cell_region(i)
        x, y, right, _ = rect
        identity = 'recycling-tanks' if (native_id, label) == (3, 'Recycling Tanks') else f'option-{i}'
        label_area = (x + 3, y + 5, right - 2, y + 23)
        elements.extend((paint.element(identity, 'option', label, paint.bounds(image, rect, picker.CARD_EDGE),
                                       'painted-frame', native_id=native_id, selected=i == selected),
                         paint.element(f'{identity}-label', 'text', label, paint.bounds(image, label_area,
                                                                                      picker.TITLE_COLORS | {(218, 134, 119)}),
                                       'glyph-pixels', identity)))
    for name, face in picker.FOOTER:
        x, y, right, bottom = face
        elements.extend(control(image, vision, name, name.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return elements, {'catalogue': {'count': count, 'visible_count': len(cards), 'selected': selected}}


def hurry_quote(image, vision, selected):
    items = [prior.glyph(image, vision, 'title', (398, 298, 625, 316), paint.BLUE, 'OPERATIONS DIRECTOR')]
    first, second = ((208, 323, 816, 345), (208, 345, 816, 369))
    line, reserve = (paint.text(image, region, paint.BLUE, vision.vision) for region in (first, second))
    numbers = re.search(r'RECYCLING TANKS RAPIDLY AT AN ENERGY COST OF (\d+)\. WE$', line)
    held = re.fullmatch(r'HAVE (\d+) ENERGY CREDITS IN RESERVE\.', reserve)
    if numbers is None or held is None:
        raise VisionError('Original Recycling Tanks full Hurry quote is incomplete')
    for idx, (region, text) in enumerate(((first, line), (second, reserve)), 1):
        items.append(prior.glyph(image, vision, f'quote-{idx}', region, paint.BLUE, text))
    choices = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {numbers[1]} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    for i, (identity, label) in enumerate(choices):
        y = 376 + i * 22
        active = image.getpixel((800, y + 8)) in locator.SELECTED
        if active != (i == selected):
            raise VisionError('Original Hurry selection has not settled')
        items.extend(control(image, vision, identity, label, (210, y - 2, 812, y + 22), (216, y + 2, 480, y + 19), selected=active))
    items.extend(control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': int(numbers[1]), 'reserve': int(held[1])}}


class CapitalVision(campaign.CampaignVision):
    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture, self.trace = path, fixture, []

    def record(self, driver, identity, items, details):
        raw = original.native(driver)
        controller = campaign.Campaign(driver, self, self.path, self.path)
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        queue, = (row for row in world['queues'] if row['base_slot'] == 0)
        city = raw['bases'][0]
        if [city['owner'], city['x'], city['y']] != [1, *contract.TILE]:
            raise ProtocolError('Original Gaia’s Landing native identity differs')
        with closing(original.NativeMemory(driver)) as memory:
            address = memory.address(facility.production.BASE_TABLE)
            resources = growth.decode_base(memory.read(address, facility.production.BASE_STRIDE))
            bits = memory.read(address + facility.FACILITY_OFFSET, facility.FACILITY_LENGTH)
            installed = [i for i in range(1,70) if bits[i // 8] & (1 << (i % 8))]
            project_label = facility.opening.project_name(memory, queue['project'])
            name = memory.text(address + 19)
            tank_label = memory.text(memory.image_word(facility.opening.FACILITY_DEFINITIONS + 3 * facility.FACILITY_STRIDE))
        credits = energy.balances(driver)
        if controller.raw() != raw or tank_label != 'Recycling Tanks' or name != "Gaia's Landing":
            raise ProtocolError('Original capital project definitions or world changed while observed')
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'city': {'native_slot': 0, 'owner_slot': 1, 'tile_xy': contract.TILE, 'population': city['population'],
                          'name': name, 'project': queue['project'], 'project_label': project_label,
                          'minerals': queue['minerals'], 'waiting': queue['waiting']},
                 'installed_facilities': installed, 'gaian_credits': credits['player:1'],
                 'mineral_yields': {'intake': resources['mineral_intake'], 'adjusted_intake': resources['mineral_intake_2'],
                                    'surplus': resources['mineral_surplus']}, 'locations': {'elements': items}, **details}
        campaign.write_json(self.path / f'{identity}.private.json', {'state': world, 'faction_credits': credits,
                                                                    'capital_resources': resources, 'observation': point})
        self.trace.append(point)
        return point

    def observe(self, driver, identity, measure):
        frame = self.path / f'{identity}.png'
        deadline, error = time.monotonic() + 30, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            image = prior.screenshot(frame, self)
            try:
                items, details = measure(image)
                return self.record(driver, identity, items, details)
            except VisionError as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original {identity} did not settle: {error}')

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        title, subject = (420, 259, 610, 283), (380, 286, 843, 310)
        try:
            caption = prior.glyph(rgb, self, 'title', title, paint.BLUE, 'OPERATIONS DIRECTOR')
            body = prior.glyph(rgb, self, 'notice', subject, paint.BLUE, 'GAIA’S LANDING BUILDS RECYCLING TANKS.',
                               alternate="GAIA'S LANDING BUILDS RECYCLING TANKS.")
        except VisionError:
            return super().close_known_prompt(driver, rgb)
        items = [caption, body]
        for idn, text, y in (('zoom', 'ZOOM TO BASE CONTROL', 420), ('proceed', 'PROCEED', 442)):
            items.extend(control(rgb, self, idn, text, (181, y - 1, 841, y + 22), (185, y + 2, 421, y + 18),
                                 selected=rgb.getpixel((785, y + 10)) in paint.SELECTED_FILL))
        items.append(prior.glyph(rgb, self, 'popup-label', (193, 474, 505, 490), paint.BLACK, 'DON’T SHOW AS POPUP'))
        items.extend(control(rgb, self, 'ok', 'OK', (513, 470, 840, 494), (651, 475, 699, 489)))
        rgb.save(self.path / 'build-notice.png')
        point = self.record(driver, 'build-notice', items, {})
        click(driver, point, 'ok', (676, 482))
        return True


def click(driver, point, action, xy):
    items = point['locations']['elements']
    target, = (item for item in items if item['id'] == action)
    x, y = xy
    left, top, right, bottom = target['bounds']
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError(f'Original pointer misses the measured {action} control')
    driver.click(x, y)
    point['input'] = {'control': action, 'click_viewport_point': list(xy)}


def route_from_map(driver, vision, controller):
    observe = vision.observe
    original.base.raw_key(driver, 'ctrl+b')
    first = observe(driver, 'locator', lambda image: locator_view(image, vision))
    click(driver, first, 'gaia', (206, 301))
    selected = observe(driver, 'locator-selected', lambda image: locator_view(image, vision))
    click(driver, selected, 'zoom', (567, 354))
    first_city = observe(driver, 'city-initial', lambda image: city_view(image, vision, 'city-initial'))
    click(driver, first_city, 'change', (187, 724))
    first_catalogue = observe(driver, 'picker', lambda image: catalogue(image, vision, driver, 1))
    click(driver, first_catalogue, 'recycling-tanks', (242, 336))
    chosen = observe(driver, 'tanks-highlighted', lambda image: catalogue(image, vision, driver, 10))
    click(driver, chosen, 'ok', (561, 515))
    queued = observe(driver, 'tanks-queued', lambda image: city_view(image, vision, 'tanks-queued'))
    click(driver, queued, 'hurry', (187, 743))
    quote = observe(driver, 'hurry-quote', lambda image: hurry_quote(image, vision, 0))
    click(driver, quote, 'spend', (510, 408))
    selected = observe(driver, 'hurry-selected', lambda image: hurry_quote(image, vision, 1))
    click(driver, selected, 'ok', (510, 460))
    observe(driver, 'hurry-paid', lambda image: city_view(image, vision, 'hurry-paid'))
    original.base.raw_key(driver, 'Escape')
    same_year = controller.screen('before-turn')
    vision.record(driver, 'before-turn', prior.map_hud(same_year, vision, 2621)['elements'], {})
    prior.advance(driver, vision, vision.path, controller, 2622)
    observe(driver, 'installed', lambda image: city_view(image, vision, 'installed'))


def capture(args, fixture, folder):
    save, session, references, receipts = inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), CapitalVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late capital runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original late capital game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original late capital initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != references[2621]['native']:
            raise ProtocolError('Original late capital reloaded a different native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        vision.record(driver, 'loaded', prior.map_hud(controller.screen('loaded'), vision, 2621)['elements'], {})
        route_from_map(driver, vision, controller)
        final = read_json(folder / 'installed.private.json')['state']
        comparison = shared.comparison(shared.comparable_world(references[2622]), shared.comparable_world(final))
        campaign.write_json(folder / 'comparison.private.json', {'comparison': comparison, 'primary_receipts': receipts,
                            'changed_tiles': shared.changed_tiles(references[2622]['world_tiles'], final['world_tiles'])})
        prior.private_source(copied, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original late capital needs the declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original late capital replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late capital artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original late capital recycling trace: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original late capital observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
