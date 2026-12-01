#!/usr/bin/env python3
"""Replay an original Workshop design through its first field construction."""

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
from state_trace import ai_late_recycling_tanks_original as city
from state_trace import ai_late_rover_formers_contract as contract, ai_production_original as production
from state_trace import original_campaign_research as research
from ui import crossfire_first_contact_viewport_original as map_camera, ingame_menu_locations_original as menus
from ui import map_hud_locations_original as hud
from ui import workshop_sea_former_original as workshop, workshop_trace_original as design
from ui.vision import VisionError

original, prior, campaign, paint, shared = city.original, city.prior, city.campaign, city.paint, contract.shared


def fingerprint():
    digest = sha256((city.adapter_sha256() + workshop.fingerprint()).encode())
    for module in (contract, production, map_camera, menus, menus.glyphs, research, research.work, hud):
        digest.update(Path(module.__file__).read_bytes())
    for path in (SOURCE, contract.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    save, source, seal = (fixture[key] for key in ('save', 'campaign', 'primary_seal'))
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-530.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2631 or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late Workshop source identity differs')
    route = read_json(private(folder / seal['name'], seal['sha256']))
    if (route['saves']['preceding_save_sha256'], route['exact_auxiliary_proofs']) != (save['sha256'], fixture['primary_modal_receipts']):
        raise ProtocolError('Original late Workshop sealed route differs')
    for name, digest in fixture['primary_modal_receipts'].items():
        private(folder / name, digest)
    worlds = {year: read_json(private(folder / f'my{year}.private.json',
                                    fixture['primary_world_sha256'][str(year)]))['state'] for year in fixture['years']}
    return path, session, worlds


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
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL or stem not in ('TRACE530', 'TRACES30'):
        raise VisionError('Original Load does not visibly select the sealed TRACE530.SAV')
    selected = [paint.element('selector', 'dialog', 'Load', paint.shell(image, backdrop, (327, 131, 703, 565)),
                              'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != 'MISSION YEAR 2631':
        raise ProtocolError('Original Load Summary does not show the sealed save date')
    prior.click(driver, summary, 'ok')
    loaded = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return loaded, {'fresh_native_turn': fresh['turn'], 'requested_year': 2631,
                    'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                    'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


def design_state(driver):
    with closing(original.NativeMemory(driver)) as memory:
        modal = memory.image_word(design.MODAL_STATE, signed=True)
        visible = memory.image_word(design.DESIGN_WINDOW + design.WINDOW_STATE) & 1
        draft = design.read_draft(memory, 1) if visible else None
        registered = next((row for row in design.read_prototypes(memory, 1) if row['slot'] == 67), None)
    return modal, draft, registered


def workshop_view(driver, image, vision, phase):
    modal, draft, registered = design_state(driver)
    picker = phase if phase in ('chassis', 'weapon') else 'workshop'
    if modal != (1 if picker == 'workshop' else 2) or draft is None or bool(registered) != (phase == 'applied'):
        raise VisionError('Original Workshop draft or modal is still settling')
    render, items = workshop.design_paint(image, vision, picker, {'modal_state': modal, 'draft': draft})
    for item in items:
        if picker == 'chassis' and item['id'] in ('cell-0-1', 'cell-0-1-name') and item['label'] in ('SPEECER', 'SPEEDER'):
            item['label'] = 'SPEEDER'
    if picker == 'weapon':
        for item in items:
            if item['role'] == 'option':
                item['selected'] = item['row'] * 5 + item['column'] == draft['weapon_id']
    expected = {'workshop': ('MISSILE SQUAD', 16), 'speeder': ('MISSILE ROVER', 40),
                'former-draft': ('ROVER FORMERS', 40), 'applied': ('ROVER FORMERS', 40)}
    if phase in expected and (render['preview_name'], render['cost_minerals']) != expected[phase]:
        raise VisionError('Original Workshop preview and quote differ')
    return items, {'workshop_status': render['status'],
                   'preview': {key: render[key] for key in ('preview_name', 'cost_minerals') if key in render}}


def city_view(image, vision, label):
    items = [prior.glyph(image, vision, 'title', (394, 584, 632, 617), (16, 228, 0), 'GAIA’S LANDING',
                         alternate="GAIA'S LANDING")]
    for name, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22), (148, y + 3, 228, y + 17)))
    color = (53, 61, 115) if label == 'ROVER FORMERS' else (235, 235, 235)
    items.append(prior.glyph(image, vision, 'current-project-label', (10, 637, 136, 655), color, label))
    return items, {}


def native_catalogue(driver):
    picker = city.picker
    with closing(original.NativeMemory(driver)) as memory:
        owner = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(owner) != memory.address(picker.PICKER_CLASS) or not memory.word(owner + widgets.WIN_VISIBLE) & 1
                or memory.word(owner + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original city production catalogue has not opened')
        faction, base, current, _, first = struct.unpack('<iIiii', memory.read(owner + picker.PICKER_OWNER, 20))
        cols, rows, total, width, height, _, _, visible = struct.unpack('<8i', memory.read(owner + picker.PICKER_GRID, 32))
        if (faction, base, cols, rows, width, height, visible) != (1, memory.address(city.facility.production.BASE_TABLE),
                                                                 5, 4, 135, 108, 20):
            raise ProtocolError('Original capital production catalogue identity differs')
        if not (first == 0 and 0 <= current < total <= 128 and visible <= total):
            raise VisionError('Original production catalogue page and focus have not settled')
        node, _, count = struct.unpack('<IIi', memory.read(owner + picker.PICKER_FIRST_LIST + 8, 12))
        if count != total:
            raise ProtocolError('Original capital product option list count differs')
        indices, visited = [], set()
        for _ in range(visible):
            if not node or node in visited:
                raise ProtocolError('Original capital product option list ended early')
            visited.add(node)
            index, _, node = struct.unpack('<iII', memory.read(node + 4, 12))
            indices.append(index)
    return indices, current, total


def catalogue(image, vision, driver, expected):
    options, selected, total = native_catalogue(driver)
    if selected != expected or options[5] != 67:
        raise VisionError('Original production page or selected Rover Formers is still settling')
    elements = []
    for index, native_id in enumerate(options):
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        identity = 'rover-formers' if index == 5 else f'option-{index}'
        label = 'Rover Formers' if index == 5 else None
        ink = (x + 3, y + 5, right - 2, y + 23)
        elements.append(paint.element(identity, 'option', label, paint.bounds(image, area, city.picker.CARD_EDGE),
                                      'painted-frame', native_id=native_id, selected=index == selected))
        if label:
            elements.append(prior.glyph(image, vision, f'{identity}-label', ink, (232, 212, 140), 'ROVER FORMERS',
                                        parent=identity))
        else:
            title_colors = city.picker.TITLE_COLORS | {(218, 134, 119)}
            elements.append(paint.element(f'{identity}-label', 'text', None, paint.bounds(image, ink, title_colors),
                                          'glyph-pixels', identity))
    if selected == 5:
        outline = paint.bounds(image, (176, 177, 309, 283), {city.naval.WHITE})
        if outline != [177, 178, 307, 281]:
            raise VisionError('Original Rover Formers card native and painted focus disagree')
        elements.append(paint.element('rover-focus-outline', 'selection-highlight', 'Rover Formers', outline,
                                      'painted-highlight', 'rover-formers'))
    for name, face in city.picker.FOOTER:
        x, y, right, bottom = face
        elements.extend(city.control(image, vision, name, name.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return elements, {'catalogue': {'count': total, 'visible_count': len(options), 'selected': selected}}


def quote_view(image, vision, selected):
    items = [prior.glyph(image, vision, 'title', (398, 298, 625, 316), paint.BLUE, 'OPERATIONS DIRECTOR')]
    first, second = ((208, 323, 816, 345), (208, 345, 816, 369))
    line, reserve = (paint.text(image, region, paint.BLUE, vision.vision) for region in (first, second))
    numbers = re.search(r'ROVER FORMERS RAPIDLY AT AN ENERGY COST OF (\d+)\. WE HAVE$', line)
    held = re.fullmatch(r'(\d+) ENERGY CREDITS IN RESERVE\.', reserve)
    if not numbers or not held:
        raise VisionError('Original Rover Formers full Hurry quote is incomplete')
    for idx, (region, text) in enumerate(((first, line), (second, reserve)), 1):
        items.append(prior.glyph(image, vision, f'quote-{idx}', region, paint.BLUE, text))
    choices = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {numbers[1]} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    for i, (identity, label) in enumerate(choices):
        y = 376 + i * 22
        active = image.getpixel((800, y + 8)) in city.locator.SELECTED
        if active != (i == selected):
            raise VisionError('Original Hurry selection has not settled')
        items.extend(city.control(image, vision, identity, label, (210, y - 2, 812, y + 22),
                                  (216, y + 2, 480, y + 19), selected=active))
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': int(numbers[1]), 'reserve': int(held[1])}}


def chooser(image, vision):
    card_blue, teal = research.work.CARD_BLUE, research.work.TEAL
    items = [prior.glyph(image, vision, 'title', (380, 132, 665, 157), card_blue, 'SELECT RESEARCH GOAL')]
    for identity, label, left, right in (('progenitor', 'PROGENITOR PSYCH', 34, 346),
                                        ('superconductor', 'SUPERCONDUCTOR', 352, 668),
                                        ('loyalty', 'DOCTRINE: LOYALTY', 674, 990)):
        color = image.getpixel((left + 10, 158))
        if color not in ((35, 59, 34), (73, 108, 61)) or any(
                image.getpixel((x, y)) != color for y in (158, 635) for x in range(left + 8, right - 8)):
            raise VisionError('Original research card border has not settled')
        items.extend((paint.element(identity, 'option', label,
                                    paint.bounds(image, (left, 158, right, 636), {color}), 'painted-frame',
                                    highlighted=color == (73, 108, 61)),
                      prior.glyph(image, vision, f'{identity}-label', (left + 4, 163, right - 5, 193), teal, label,
                                  parent=identity)))
    return items, {}


def menu_view(image, reader, submenu):
    if submenu:
        observed = menus.observe(image, reader)
        child = observed['child']
        headers, root = observed['headers'], observed['menu_bounds']
        if not child or child['parent_index'] != 5:
            raise VisionError('Original Terraform submenu has not opened')
    else:
        raw = reader.headers(image)
        if not raw or any(row['active'] for row in raw):
            raise VisionError('Original unselected root menu has not opened')
        headers = menus.header_locations(image, raw)
        root = paint.bounds(image, (4, 345, 134, 512), menus.HEADER_BACKGROUND)
        child = None
    elements = [paint.element('root', 'panel', 'Menu', root, 'painted-inset-bounds')]
    for row in headers:
        key = 'terraform' if row['label'] == 'TERRAFORM' else f"root-{row['index']}"
        elements.extend((paint.element(key, 'option', row['label'], row['bounds'], 'painted-control', 'root',
                                       selected=row['active']),
                         paint.element(f'{key}-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', key)))
    if child:
        elements.append(paint.element('submenu', 'panel', 'Terraform', child['bounds'], 'painted-control'))
        for row in child['rows']:
            label = row.get('label')
            key = 'build-road' if label == 'BUILD ROAD (1 TURNS)' else f"terrain-{row['index']}"
            kind = 'option' if label else 'separator'
            options = {'enabled': row['tone'] == 'light'} if label else {}
            elements.append(paint.element(key, kind, label, row['bounds'], 'painted-control', 'submenu', **options))
            if label:
                elements.append(paint.element(f'{key}-label', 'text', label, row['glyph_bounds'], 'glyph-pixels', key))
            if row['right_glyph_bounds'] is not None:
                elements.append(paint.element(f'{key}-shortcut', 'text', row.get('shortcut'), row['right_glyph_bounds'],
                                              'glyph-pixels', key))
        if not any(item['id'] == 'build-road' and item['enabled'] for item in elements):
            raise VisionError('Original Build Road command is not visibly available')
    return elements, {}


class RoverVision(campaign.CampaignVision):
    def __init__(self, path, fixture, menu):
        super().__init__()
        self.path, self.fixture, self.menu, self.trace = path, fixture, menu, []
        self.pending_technology = True

    def record(self, driver, key, elements, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        queue, = (row for row in world['queues'] if row['base_slot'] == 0)
        if (queue['owner'], queue['tile']) != (1, contract.CAPITAL):
            raise ProtocolError('Original Gaia’s Landing native identity differs')
        timeline = world['active_selection']
        rover = [dict(unit) for unit in raw['units'] if unit['owner'] == 1 and unit['prototype_id'] == 67]
        if len(rover) > 1:
            raise ProtocolError('Original replay has more than one Gaian Rover Formers')
        production.read_home_bases(driver, rover)
        former = None
        if rover:
            unit, = rover
            former = {'native_slot': unit['runtime_id'], 'design_id': 67, 'owner_slot': 1,
                      'home_base_slot': unit['home_base_id'], 'tile_xy': [unit['x'], unit['y']],
                      'movement_spent': unit['movement_spent'], 'order_code': unit['order_code'],
                      'damage': unit['damage'], 'work': unit['work'],
                      'active_selection': timeline == {'mode': 1, 'selected_native_slot': unit['runtime_id']}}
        tile, = (row for row in world['world_tiles']['tiles'] if row[1:3] == contract.ROAD_TILE)
        item_index = world['world_tiles']['tile_columns'].index('items')
        modal, draft, registered = design_state(driver)
        credits = city.energy.balances(driver)
        player = raw['players'][0]
        if controller.raw() != raw or world['all_faction_diplomacy']['modal'] != modal:
            raise ProtocolError('Original Workshop world changed during a checkpoint')
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal, 'draft': draft, 'design': registered,
                 'city': {'native_slot': 0, 'owner_slot': queue['owner'], 'tile_xy': queue['tile'],
                          'project': queue['project'], 'minerals': queue['minerals'], 'waiting': queue['waiting']},
                 'former': former, 'gaian_credits': credits['player:1'],
                 'target_tile': {'tile_xy': tile[1:3], 'items': tile[item_index]},
                 'research': {'owned': player['owned_tech_ids'], 'target': player['research_target'],
                              'accumulated': player['research_accumulated']}, 'locations': {'elements': elements}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'faction_credits': credits, 'observation': point,
                                                                'former_raw': rover})
        self.trace.append(point)
        return point

    def measured(self, driver, key, reader):
        frame = self.path / f'{key}.png'
        deadline, error = time.monotonic() + 30, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                items, details = reader(prior.screenshot(frame, self))
                return self.record(driver, key, items, details)
            except VisionError as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original {key} did not settle: {error}')

    def map(self, driver, key, year):
        def measure(image):
            items = [
                prior.glyph(image, self, 'mission-year', (785, 725, 901, 741), hud.TEAL_TEXT, f'MISSION YEAR {year}'),
                prior.glyph(image, self, 'turn-complete-label', (835, 576, 966, 592), hud.ORANGE_TEXT, 'TURN COMPLETE'),
            ]
            menu = hud.button_face(image, (8, 528, 120, 548), (20, 536), hud.HUD_BUTTON)
            items.extend((
                paint.element('menu', 'button', 'Menu', menu, 'painted-control'),
                prior.glyph(image, self, 'menu-label', (28, 532, 88, 545), hud.ORANGE_TEXT, 'MENU', parent='menu'),
            ))
            return items, {'camera': map_camera.camera(driver)}

        return self.measured(driver, key, measure)

    def close_known_prompt(self, driver, image):
        if not self.pending_technology:
            return super().close_known_prompt(driver, image)
        rgb = image.convert('RGB')
        try:
            detected = research.breakthrough(rgb, self.vision)
        except VisionError:
            return super().close_known_prompt(driver, image)
        if detected['title']['painted_label'] != 'ADVANCED MILITARY ALGORITHMS':
            raise ProtocolError('Original replay yielded a different technology award')
        items = [paint.element(key, 'text', detected[key]['painted_label'], detected[key]['bounds'], 'glyph-pixels')
                 for key in ('headline', 'title')]
        items.extend((paint.element('ok', 'button', 'OK', detected['ok']['control_bounds'], 'painted-control'),
                      paint.element('ok-label', 'text', 'OK', detected['ok']['bounds'], 'glyph-pixels', 'ok')))
        rgb.save(self.path / 'breakthrough.png')
        point = self.record(driver, 'breakthrough', items, {})
        city.click(driver, point, 'ok', (512, 658))
        selected = self.measured(driver, 'technology-chooser', lambda image: chooser(image, self))
        city.click(driver, selected, 'superconductor', (510, 392))
        self.pending_technology = False
        return True


def run_route(driver, vision, controller):
    def observe_workshop(phase):
        return vision.measured(driver, phase, lambda image: workshop_view(driver, image, vision, phase))

    original.base.raw_key(driver, 'u')
    point = observe_workshop('workshop')
    city.click(driver, point, 'chassis', (295, 215))
    point = observe_workshop('chassis')
    city.click(driver, point, 'cell-0-1', (403, 217))
    point = observe_workshop('speeder')
    city.click(driver, point, 'equipment', (295, 315))
    point = observe_workshop('weapon')
    city.click(driver, point, 'cell-3-3', (618, 496))
    point = observe_workshop('former-draft')
    city.click(driver, point, 'apply', (295, 499))
    point = observe_workshop('applied')
    city.click(driver, point, 'done', (295, 525))
    vision.map(driver, 'workshop-done', 2631)

    original.base.raw_key(driver, 'ctrl+b')
    point = vision.measured(driver, 'locator', lambda image: city.locator_view(image, vision))
    city.click(driver, point, 'gaia', (206, 301))
    first = point.pop('input')
    city.click(driver, point, 'zoom', (567, 354))
    point['inputs'] = [first, point.pop('input')]
    point = vision.measured(driver, 'capital', lambda image: city_view(image, vision, 'STOCKPILE'))
    city.click(driver, point, 'change', (187, 724))
    picker_path = vision.path / 'picker-open.png'
    prior.persistence.wait_text(driver, vision, picker_path, (523, 506, 597, 523), 'OK')
    original.base.raw_key(driver, 'Home')
    point = vision.measured(driver, 'first-page', lambda image: catalogue(image, vision, driver, 0))
    point['arrived_by_key'] = 'Home'
    city.click(driver, point, 'rover-formers', (242, 232))
    point = vision.measured(driver, 'former-focus', lambda image: catalogue(image, vision, driver, 5))
    city.click(driver, point, 'ok', (561, 515))
    point = vision.measured(driver, 'queued', lambda image: city_view(image, vision, 'ROVER FORMERS'))
    city.click(driver, point, 'hurry', (187, 743))
    point = vision.measured(driver, 'quote', lambda image: quote_view(image, vision, 0))
    city.click(driver, point, 'spend', (510, 408))
    point = vision.measured(driver, 'quote-selected', lambda image: quote_view(image, vision, 1))
    city.click(driver, point, 'ok', (510, 460))
    vision.measured(driver, 'paid', lambda image: city_view(image, vision, 'ROVER FORMERS'))

    original.base.raw_key(driver, 'Escape')
    vision.map(driver, 'before-turn', 2631)
    prior.advance(driver, vision, vision.path, controller, 2632)
    point = vision.map(driver, 'birth', 2632)
    if not point['former'] or not point['former']['active_selection'] or point['former']['tile_xy'] != contract.CAPITAL:
        raise ProtocolError('Original did not select the new Rover Formers at Gaia’s Landing')
    original.base.raw_key(driver, 'KP_Right')
    point['key'] = 'KP_Right'
    time.sleep(.45)
    point = vision.map(driver, 'east', 2632)
    if not point['former']['active_selection'] or point['former']['tile_xy'] != contract.ROAD_TILE:
        raise ProtocolError('Original Rover Formers did not reach the east tile')
    city.click(driver, point, 'menu', (60, 539))
    point = vision.measured(driver, 'root-menu', lambda image: menu_view(image, vision.menu, False))
    city.click(driver, point, 'terraform', (27, 445))
    point = vision.measured(driver, 'terraform-menu', lambda image: menu_view(image, vision.menu, True))
    if point['target_tile']['items'] & contract.ROAD_MASK:
        raise ProtocolError('Original target already has a road before the Build Road command')
    city.click(driver, point, 'build-road', (230, 111))
    deadline = time.monotonic() + 10
    while prior.diplomacy.native_diplomacy(driver)['modal'] and time.monotonic() < deadline:
        time.sleep(.2)
    vision.map(driver, 'road', 2632)
    prior.advance(driver, vision, vision.path, controller, 2633)
    vision.map(driver, 'retained', 2633)


def capture(args, fixture, folder):
    save, session, references = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, menu = original.base.FactionVision(), menus.glyphs.IngameMenuVision()
        vision = RoverVision(folder, fixture, menu)
        cleanup.callback(setup.vision.close)
        cleanup.callback(menu.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[name] != session[name] for name in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late Workshop runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original late Workshop game copy already has a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original late Workshop initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        if raw != references[2631]['native']:
            raise ProtocolError('Original late Workshop reloaded a different native world')
        controller = campaign.Campaign(driver, vision, folder, saves)
        vision.map(driver, 'loaded', 2631)
        run_route(driver, vision, controller)
        comparisons = {}
        for phase, year in (('loaded', 2631), ('birth', 2632), ('retained', 2633)):
            observed = read_json(folder / f'{phase}.private.json')['state']
            reference = references[year]
            comparisons[phase] = {'comparison': shared.comparison(shared.comparable_world(reference), shared.comparable_world(observed)),
                                  'changed_tiles': shared.changed_tiles(reference['world_tiles'], observed['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', comparisons)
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
        raise ProtocolError('Original late Workshop requires its declared owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original late Workshop replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late Workshop artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original late Workshop trace: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original Workshop observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'full-painted-trace.private.json', output)
    output = contract.validate(output, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
