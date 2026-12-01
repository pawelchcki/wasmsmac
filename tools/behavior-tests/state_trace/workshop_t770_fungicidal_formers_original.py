#!/usr/bin/env python3
"""Observe an original TRACE770 Fungicidal Fusion Formers design and queue selection."""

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
from state_trace import original_campaign_measure as campaign_measure
from state_trace import workshop_t700_needlejet_production_original as earlier
from ui import production_queue_locations_original as queue_geometry
from ui import workshop_special_locations_original as special
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t770-fungicidal-formers.json'
DOCUMENT = HERE / 'workshop-t770-fungicidal-formers-contract.md'
original, prior, replay, campaign, paint = earlier.original, earlier.prior, earlier.replay, earlier.campaign, earlier.paint
city, glyph, picker, free = earlier.city, earlier.glyph, earlier.picker, earlier.free
stock, geometry = campaign_measure.stock, campaign_measure.geometry
CITY, SITE, OLD, DESIGN, TURN = 44, [0, 38], 66, 70, 771
SIZE = [1024, 768]
NAME = 'Fungicidal Fusion Formers'
START = (1, 5, 10, 2, 0)
TOOL = (1, 18, 10, 2, 0)
NO_ARMOR = (1, 18, 0, 2, 0)
FUNGICIDE = (1, 18, 0, 2, 8192)
PARTS = ('chassis_id', 'weapon_id', 'armor_id', 'reactor_id', 'ability_flags')
PRIMARY = {'load-settled': 'campaign-my2871-t770-verified-map',
           'applied': 'campaign-my2871-fusion-former-fungicide-applied',
           'queued': 'campaign-my2871-fusion-former-capital-project-selected',
           'hurry-cancelled': 'campaign-my2871-fusion-former-capital-hurry-cancelled'}


def fingerprint():
    digest = sha256((earlier.fingerprint() + geometry.fingerprint() + queue_geometry.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(campaign_measure.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE770 inputs must remain owner-only')
    source = spec['save']
    if (source['filename'], spec['native_turn'], spec['city_slot'], spec['city_tile'], spec['old_design'], spec['new_design']) != (
            'TRACE770.SAV', TURN, CITY, SITE, OLD, DESIGN):
        raise ProtocolError('Original TRACE770 case does not match the declared city and design')
    save = replay.private_source(folder / source['filename'], source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt = reads['session.private.json'], reads['save-770.private.json']
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 2871, 770, save.name) or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE770 save and source receipt disagree')
    return save, session, {phase: reads[name + '.private.json'] for phase, name in PRIMARY.items()}


def workshop(driver, image, vision, phase):
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    pixels = image.load()
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, vision.vision)
    expected_buttons = geometry.geometry.BUTTONS - ({'apply'} if phase == 'applied' else set())
    if buttons.keys() != expected_buttons:
        raise VisionError('Original Workshop actions differ from the measured draft state')
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, local in native.items():
        client = geometry.geometry.translate_rect(local, x, y)
        caption = identity.replace('-', ' ').upper()
        if identity in geometry.geometry.CARDS:
            area = tuple(geometry.geometry.card_frame(client))
            if area not in cards:
                raise VisionError(f'Original Workshop card {identity} is missing its native painted outline')
            items.append(paint.element(identity, 'card', caption, list(area), 'native-rect-and-paint', 'workshop'))
        elif identity in buttons:
            area = buttons[identity]
            if area != client:
                raise VisionError(f'Original Workshop button {identity} differs from its native rectangle')
            items.append(paint.element(identity, 'button', caption, area, 'native-rect-and-paint', 'workshop'))
            left, top, right, bottom = area
            items.append(glyph(image, vision, identity + '-label', (left + 3, top + 2, right - 3, bottom - 2),
                               paint.BLACK, caption, identity))
        else:
            items.append(paint.element(identity, 'button', caption, client, 'native-rect', 'workshop', visible=False))
    color = stock.WORKSHOP_TEXT
    items.extend((glyph(image, vision, 'workshop-title', (380, 580, 651, 616), color, 'DESIGN WORKSHOP'),
                  glyph(image, vision, 'draft-status', (286, 643, 744, 676), color,
                        'EXAMINING PREVIOUS DESIGN' if phase == 'applied' else 'DESIGNING NEW UNIT (SLOT #7)')))
    label, cost = {'workshop': ('CHAOS SPEEDER', 72), 'terraformer': ('FUSION FORMERS MK2', 56),
                   'unarmored': ('FUSION FORMERS', 24), 'fungicide-preview': (NAME.upper(), 32),
                   'applied': (NAME.upper(), 32)}[phase]
    split = cost == 32
    first = 'FUNGICIDAL FUSION' if split else label
    items.append(glyph(image, vision, 'preview-name-1', (380, 203, 644, 224), color, first))
    if split:
        items.append(glyph(image, vision, 'preview-name-2', (420, 225, 607, 241), color, 'FORMERS'))
    area = (430, 241, 604, 256) if split else (420, 225, 607, 241)
    cost_color = (255, 0, 0) if cost in (72, 56) else color
    cost_label = f'COST: {cost}' + ('!' if cost in (72, 56) else '')
    items.append(glyph(image, vision, 'preview-cost', area, cost_color, cost_label))
    parts = (('chassis', (248, 236, 344, 259)), ('weapon-slot', (248, 320, 344, 355)),
             ('armor', (248, 422, 344, 449)), ('reactor', (679, 234, 775, 259)),
             ('ability-1', (680, 318, 775, 355)), ('ability-2', (680, 412, 775, 445)))
    for identity, area in parts:
        items.append(paint.element(identity + '-current-label', 'text', None, paint.bounds(image, area, {color}),
                                   'glyph-pixels', identity))
    window_view = {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}
    return items, {'preview': {'name': label, 'cost_minerals': cost}, 'workshop_window': window_view}


def weapon_layout(image, vision):
    component = campaign_measure.component
    frame = component.painted_frame(image.load())
    cells = []
    for index in range(20):
        row, column = divmod(index, 5)
        x, y = 243 + 108 * column, 172 + 94 * row
        observed = paint.bounds(image, (x, y, x + 105, min(y + 91, 544)), picker.CARD_EDGE)
        if observed[:2] != [x, y]:
            raise VisionError('Original weapon picker card borders have not settled')
        scope = (x + 4, y + 2, x + 101, y + 24)
        splits = campaign_measure.work.audio.bands(range(scope[1], scope[3]), lambda line: any(
            image.getpixel((column_x, line)) == stock.PICKER_LABEL for column_x in range(scope[0], scope[2])))
        glyphs = []
        for top, bottom in splits:
            region = (scope[0], top, scope[2], bottom)
            ink = paint.bounds(image, region, {stock.PICKER_LABEL})
            try:
                caption, _ = component.read_ink(image, region, stock.PICKER_LABEL, vision.vision)
            except VisionError:
                caption = None
            glyphs.append({'label': caption, 'bounds': ink})
        label = ' '.join(mark['label'] for mark in glyphs) if glyphs and all(mark['label'] for mark in glyphs) else None
        cells.append({'row': row, 'column': column, 'bounds': observed, 'label': label, 'glyphs': glyphs,
                     'highlighted': image.getpixel((x + 1, y)) == (73, 108, 61), 'clipped': row == 3})
    return {'frame': frame, 'cells': cells}


def components(image, vision, kind):
    layout = weapon_layout(image, vision) if kind == 'weapon' else campaign_measure.component_layout(image, vision.vision, kind)
    rows = [paint.element('picker', 'panel', f'{kind.title()} picker', layout['frame'], 'visible-painted-frame')]
    chosen = (3, 3) if kind == 'weapon' else (0, 0)
    known = ('TERRAFORMING UNIT' if kind == 'weapon' else 'NO ARMOR')
    found = False
    for cell in layout['cells']:
        key = cell['row'], cell['column']
        identity = f'cell-{key[0]}-{key[1]}'
        caption = cell['label']
        if key == chosen:
            options = ('TERRAFORMING UNIT', 'TERRAFGRMING UNIT') if kind == 'weapon' else ('NO ARMOR', 'NG ARMOR')
            if caption not in options:
                raise VisionError(f'Original {known} picker cell label differs: {caption}')
            caption, found = known, True
        role = 'option' if cell['glyphs'] else 'unlabelled-cell'
        rows.append(paint.element(identity, role, caption, cell['bounds'], 'visible-painted-frame', 'picker',
                                  selected=cell['highlighted'], row=key[0], column=key[1], clipped=cell.get('clipped', False)))
        for index, ink in enumerate(cell['glyphs']):
            rows.append(paint.element(f'{identity}-label-{index}', 'text', ink['label'], ink['bounds'],
                                      'glyph-pixels', identity))
        if cell['glyphs']:
            x, _, right, bottom = cell['bounds']
            for id2, area in (('metric', (x + 2, bottom - 18, right - 20, bottom - 2)),
                              ('value', (right - 13, bottom - 18, right - 2, bottom - (1 if cell.get('clipped') else 2)))):
                rows.append(paint.element(f'{identity}-{id2}', 'text', None, paint.bounds(image, area, {stock.WORKSHOP_TEXT}),
                                          'glyph-pixels', identity))
    if not found:
        raise ProtocolError(f'Original {kind} picker lost the verified selected component')
    return rows, {'picker': kind}


def abilities(image, vision, expected):
    items = [paint.element('ability-dialog', 'dialog', 'Select Special Ability',
                           special.dialog_outline(image, (192, 280, 832, 489)), 'painted-outline'),
             glyph(image, vision, 'ability-title', (400, 294, 624, 317), paint.BLUE, 'SELECT SPECIAL ABILITY',
                   'ability-dialog')]
    for index, (identity, label, cost) in enumerate((
            ('none', 'NO SPECIAL ABILITY', None), ('super-former', 'SUPER FORMER: TERRAFORM RATE DOUBLED', 'COST: 1'),
            ('deep-radar', 'DEEP RADAR: SEES 2 SPACES', 'COST: 1 (LAND)'),
            ('comm-jammer', 'COMM JAMMER: +50% VS. FAST UNITS', 'COST: 2 (ATTACK/DEFENSE)'),
            ('encryption', 'POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT', 'COST: 1'),
            ('fungicide', 'FUNGICIDE TANKS: CLEAR FUNGUS AT DOUBLE SPEED', 'COST: 1'))):
        top = 327 + index * 19
        selected = image.getpixel((610, top + 8)) in city.locator.SELECTED
        if selected != (identity == expected):
            raise VisionError('Original Special Ability picker focus has not settled')
        items.extend((paint.element(identity, 'option', label,
                                    paint.bounds(image, (208, top - 1, 814, top + 18), paint.spatial.CONTROL_FILL),
                                    'painted-control', selected=selected),
                      glyph(image, vision, identity + '-label', (215, top + 1, 632, top + 17), paint.BLACK, label, identity)))
        if cost:
            area = (639, top + 1, 808, top + 17)
            if identity == 'comm-jammer':
                glyph(image, vision, 'cost-prefix', (639, top + 1, 694, top + 17), paint.BLACK, 'COST: 2')
                items.append(paint.element(identity + '-cost', 'text', cost, paint.bounds(image, area, {paint.BLACK}),
                                           'glyph-pixels', identity))
            else:
                items.append(glyph(image, vision, identity + '-cost', area, paint.BLACK, cost, identity))
    for identity, face, label in (('ok', (208, 451, 511, 475), (330, 454, 390, 472)),
                                  ('cancel', (511, 451, 814, 475), (617, 454, 710, 472))):
        items.extend(city.control(image, vision, identity, identity.upper(), face, label))
    return items, {}


def read_catalogue_list(memory, list_address, count):
    node, _, length = struct.unpack('<IIi', memory.read(list_address + 8, 12))
    if count != length:
        raise ProtocolError('Original production picker linked list length differs from its grid')
    items, visited = [], set()
    for _ in range(count):
        if not node or node in visited:
            raise ProtocolError('Original production picker list ended before its native count')
        visited.add(node)
        identity, data, node = struct.unpack('<iII', memory.read(node + 4, 12))
        items.append((identity, memory.text(memory.word(data + 4))))
    return items


def native_options(driver):
    with closing(queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1 or
                memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original city production picker has not opened')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + CITY * picker.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, first, visible, count) != (1, address, 5, 4, 135, 108, 5, 20, 23):
            raise ProtocolError('Original Children of Earth production picker state differs')
        lists = [read_catalogue_list(memory, root + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [turns, stats]}
                   for (identity, label), (_, turns), (_, stats) in zip(*lists, strict=True)]
    if (options[first] != {'native_id': DESIGN, 'label': NAME, 'details': ['15 turns', '0-1-2*2']} or
            not first <= selected < count):
        raise ProtocolError('Original production picker lacks the verified Formers card or in-page focus')
    return {'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def catalogue(image, vision, driver, expected):
    state = native_options(driver)
    if state['selected'] != expected:
        raise VisionError('Original production picker native focus has not settled')
    first = state['first']
    rendered = state['options'][first:]
    items = []
    for index in range(state['visible_cells']):
        option = rendered[index] if index < len(rendered) else None
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        identity = f'option-{index + first}'
        name = option['label'] if option else None
        items.append(paint.element(identity, 'option' if option else 'empty-cell', name,
                                   paint.bounds(image, area, picker.CARD_EDGE), 'painted-frame',
                                   selected=index + first == expected))
        if not option:
            continue
        label_box = (x + 3, y + 5, right - 2, y + (35 if index in (0, 2, 17) else 23))
        items.append(paint.element(identity + '-label', 'text', name,
                                   paint.bounds(image, label_box, picker.TITLE_COLORS | {(218, 134, 119)}),
                                   'glyph-pixels', identity))
        for number, (top, bottom) in enumerate(((81, 94), (94, 107))):
            details = (x + 2, y + top, right - 2, y + bottom)
            if index == 0 and number == 0:
                items.append(glyph(image, vision, 'formers-turns', details, picker.DETAIL_COLOR, '15 TURNS', identity))
            else:
                items.append(paint.element(f'{identity}-details-{number}', 'text', option['details'][number],
                                           paint.bounds(image, details, {picker.DETAIL_COLOR}), 'native-text-and-glyphs', identity))
    area = city.naval.native_cell_region(expected - first)
    items.append(paint.element('focus-outline', 'selection-highlight', state['options'][expected]['label'],
                               paint.bounds(image, area, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{expected}'))
    for identity, area in picker.FOOTER:
        x, y, right, bottom = area
        items.extend(city.control(image, vision, identity, identity.upper(), area, (x + 5, y + 3, right - 5, bottom - 2)))
    for identity, area, colors in (('scroll-track', (860, 84, 891, 505), {(28, 80, 99)}),
                                    ('scroll-up', (865, 88, 887, 109), {(53, 61, 115)}),
                                    ('scroll-thumb', (865, 280, 887, 310), {(53, 61, 115)}),
                                    ('scroll-down', (865, 476, 887, 502), {(53, 61, 115)})):
        items.append(paint.element(identity, 'scrollbar' if identity == 'scroll-track' else 'button', None,
                                   paint.bounds(image, area, colors), 'painted-control'))
    return items, {'production_picker': state}


def city_view(image, vision, queued, returned=False):
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH'),
             glyph(image, vision, 'mineral-intake', (450, 350, 525, 367), (144, 184, 228), '002 - 000')]
    labels = ('FUNGICIDAL', 'FUSION FORMERS') if queued else ('STOCKPILE', 'ENERGY')
    ink = (53, 61, 115) if queued else (235, 235, 235)
    for index, (area, label) in enumerate(zip(((10, 639, 136, 654), (10, 654, 136, 669)), labels, strict=True)):
        items.append(glyph(image, vision, f'project-name-{index}', area, ink, label))
    if queued:
        items.append(glyph(image, vision, 'project-turns', (29, 726, 116, 741), (68, 100, 160), 'TURNS: 15'))
    for identity, y in (('change', 714), ('hurry', 736)):
        face = (137, y - 2, 239, y + 22)
        if identity == 'change' and returned:
            items.append(paint.element('change', 'button', 'CHANGE', paint.bounds(image, face, paint.spatial.CONTROL_FILL),
                                       'painted-control', occluded=True))
        else:
            items.extend(city.control(image, vision, identity, identity.upper(), face, (148, y + 3, 228, y + 17)))
    if returned:
        tooltip = "HURRIES THIS BASE'S PRODUCTION"
        white = (255, 255, 255)
        items.extend((paint.element('hurry-tooltip', 'tooltip', tooltip, paint.bounds(image, (72, 704, 295, 738), {white}),
                                    'painted-outline', 'hurry'),
                      glyph(image, vision, 'hurry-tooltip-label', (105, 724, 271, 734), white, tooltip, 'hurry-tooltip',
                            alternate="HURRIES THIS BASE'S ORODUCTION")))
    return items, {}


def hurry_quote(image, vision):
    items = [glyph(image, vision, 'hurry-title', (390, 298, 633, 317), paint.BLUE, 'OPERATIONS DIRECTOR'),
             glyph(image, vision, 'hurry-message-1', (207, 325, 812, 345), paint.BLUE,
                   'CHILDREN OF EARTH CAN COMPLETE FUNGICIDAL FUSION FORMERS RAPIDLY AT AN ENERGY COST OF'),
             glyph(image, vision, 'hurry-message-2', (207, 346, 812, 365), paint.BLUE,
                   '210. WE HAVE 841 ENERGY CREDITS IN RESERVE.')]
    for identity, label, top in (('never-mind', 'NEVER MIND.', 376), ('spend', 'SPEND 210 ENERGY CREDITS.', 398),
                                 ('partial', 'MAKE PARTIAL PAYMENT.', 420)):
        selected = image.getpixel((700, top + 8)) in city.locator.SELECTED
        if selected != (identity == 'never-mind'):
            raise VisionError('Original Hurry quote default focus has not settled')
        items.extend((paint.element(identity, 'option', label,
                                    paint.bounds(image, (209, top - 1, 812, top + 21), paint.spatial.CONTROL_FILL),
                                    'painted-control', selected=selected),
                      glyph(image, vision, identity + '-label', (213, top + 2, 420, top + 19), paint.BLACK, label, identity)))
    items.extend(city.control(image, vision, 'ok', 'OK', (209, 448, 812, 473), (487, 451, 535, 468)))
    return items, {'quote': {'cost': 210, 'reserve': 841, 'selected': 'never-mind'}}


class FormerVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.trace = []
        self.primary = {}

    def observe(self, driver, phase, painter, modal=0, desired_draft=None):
        frame = self.directory / f'{phase}.png'
        deadline, error = time.monotonic() + 26, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                live = original.native(driver)
                state = free.source.accepted.source.support.original_world(driver, self.controller, live)
                if (live['turn'], state['all_faction_diplomacy']['modal']) != (TURN, modal):
                    raise VisionError('Original TRACE770 phase or modal calendar has not settled')
                with closing(original.NativeMemory(driver)) as memory:
                    opened = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
                    draft = stock.read_draft(memory, 1) if opened else None
                    address = picker.anchors.BASES_ADDRESS + CITY * picker.anchors.BASE_RECORD_BYTES
                    name = memory.text(memory.address(address + picker.anchors.BASE_NAME_OFFSET))
                wanted = None if desired_draft is None else dict(zip(PARTS, desired_draft, strict=True), slot=DESIGN,
                                                                   custom_name='')
                if draft != wanted:
                    raise VisionError(f'Original TRACE770 native draft differs: {draft}')
                queues = [row for row in state['queues'] if row['owner'] == 1]
                capital, oak = queues
                if (name, capital['base_slot'], capital['tile'], oak['base_slot'], oak['tile']) != (
                        'Children of Earth', CITY, SITE, 45, [4, 38]):
                    raise ProtocolError('Original Gaian native city identities differ')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE770 requires unscaled physical viewport')
                elements, extras = painter(image)
                point = {'id': phase, 'native_turn': TURN, 'modal': modal, 'draft': draft,
                         'capital': capital, 'oak': oak, 'all_faction_energy': city.energy.balances(driver),
                         'native_design_registry': state['prototype_registry'], 'world': prior.traced_world(state),
                         'viewport_size': SIZE, 'locations': prior.location_set(elements), **extras}
                if phase in ('load-settled', 'workshop-done'):
                    point['camera'] = free.source.rover.map_camera.camera(driver)
                if phase in self.primary:
                    comparison = free.source.cityless.loaded_comparison(state, self.primary[phase])
                    if (not all(comparison['matched_scopes'].values()) or
                            comparison['idle_peer_slot'] != {'sealed': 2, 'reloaded': 0}):
                        raise ProtocolError(f'Original TRACE770 state diverges from its sealed primary at {phase}')
                    point['primary_comparison'] = comparison
                campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                self.trace.append(point)
                return point
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original TRACE770 {phase} did not settle: {error}')


def route(driver, vision):
    def point(label, painter, modal=0, draft=None):
        return vision.observe(driver, label, painter, modal, draft)

    def map_view(image):
        return earlier.probe.map_paint(image, vision, 2871)

    current = point('load-settled', map_view)
    original.base.raw_key(driver, 'u')
    current['input'] = {'control': 'design-workshop', 'key': 'u'}
    current = point('workshop', lambda image: workshop(driver, image, vision, 'workshop'), 1, START)
    city.click(driver, current, 'weapon-slot', (295, 311))
    current = point('weapon-picker', lambda image: components(image, vision, 'weapon'), 2, START)
    city.click(driver, current, 'cell-3-3', (618, 496))
    current = point('terraformer', lambda image: workshop(driver, image, vision, 'terraformer'), 1, TOOL)
    city.click(driver, current, 'armor', (295, 402))
    current = point('armor-picker', lambda image: components(image, vision, 'armor'), 2, TOOL)
    city.click(driver, current, 'cell-0-0', (295, 215))
    current = point('unarmored', lambda image: workshop(driver, image, vision, 'unarmored'), 1, NO_ARMOR)
    city.click(driver, current, 'ability-1', (727, 308))
    current = point('ability-picker', lambda image: abilities(image, vision, 'none'), 2, NO_ARMOR)
    city.click(driver, current, 'fungicide', (390, 430))
    current = point('fungicide-focused', lambda image: abilities(image, vision, 'fungicide'), 2, NO_ARMOR)
    city.click(driver, current, 'ok', (359, 463))
    current = point('fungicide-preview', lambda image: workshop(driver, image, vision, 'fungicide-preview'), 1, FUNGICIDE)
    city.click(driver, current, 'apply', (295, 499))
    current = point('applied', lambda image: workshop(driver, image, vision, 'applied'), 1, FUNGICIDE)
    city.click(driver, current, 'done', (295, 525))
    current = point('workshop-done', map_view)
    original.base.raw_key(driver, 'ctrl+b')
    current['input'] = {'control': 'base-locator', 'key': 'ctrl+b'}
    current = point('base-locator', lambda image: (earlier.locator_view(image, vision, 'children'), {}), 1)
    city.click(driver, current, 'zoom', (567, 354))
    current = point('children-city', lambda image: city_view(image, vision, False))
    city.click(driver, current, 'change', (187, 724))
    current = point('production-picker', lambda image: catalogue(image, vision, driver, 21), 1)
    city.click(driver, current, 'option-5', (242, 119))
    current = point('production-focused', lambda image: catalogue(image, vision, driver, 5), 1)
    city.click(driver, current, 'ok', (561, 515))
    current = point('queued', lambda image: city_view(image, vision, True))
    city.click(driver, current, 'hurry', (187, 746))
    current = point('hurry-quote', lambda image: hurry_quote(image, vision), 1)
    original.base.raw_key(driver, 'Escape')
    current['input'] = {'control': 'dismiss-hurry', 'key': 'Escape'}
    point('hurry-cancelled', lambda image: city_view(image, vision, True, returned=True))
    return vision.trace


def verify(trace):
    points = {row['id']: row for row in trace}
    origin, applied, queued, quote, cancelled = [points[key] for key in ('load-settled', 'applied', 'queued', 'hurry-quote',
                                                                         'hurry-cancelled')]
    seen = {row['slot']: row for row in origin['native_design_registry']}
    if DESIGN in seen or seen[OLD]['obsolete'] != 0:
        raise ProtocolError('Original TRACE770 draft has a different starting registry')
    registry = {row['slot']: row for row in applied['native_design_registry']}
    entry = {'slot': DESIGN, 'name': NAME, 'chassis': 1, 'weapon': 18, 'armor': 0, 'reactor': 2, 'capacity': 0,
             'cost': 4, 'abilities': 8192, 'obsolete': 0, 'flags': 269, 'prototyped': True}
    if registry != {**seen, OLD: {**seen[OLD], 'obsolete': 2}, DESIGN: entry}:
        raise ProtocolError('Original TRACE770 Apply did not isolate the new and obsolete design rows')
    source = origin['world']
    start_project = origin['capital']
    if (start_project['project'], start_project['minerals'], start_project['waiting'],
            origin['all_faction_energy']['player:1']) != (-69, 2, [], 841):
        raise ProtocolError('Original TRACE770 production or reserve before Apply differs')
    built = {**start_project, 'project': DESIGN}
    for phase in trace:
        world = phase['world']
        standard = phase['id'] not in ('queued', 'hurry-quote', 'hurry-cancelled')
        native = source['native']
        if not standard:
            natives = [{**row, 'project_id': DESIGN} if row['runtime_id'] == CITY else row for row in native['bases']]
            native = {**native, 'bases': natives}
        expect_capital = start_project if standard else built
        queues = [expect_capital if row['base_slot'] == CITY else row for row in source['queues']]
        if (phase['capital'] != expect_capital or phase['oak'] != origin['oak'] or world['native'] != native or
                world['queues'] != queues or world['entity_locations'] != source['entity_locations'] or
                world['tiles'] != source['tiles'] or world['selection'] != source['selection'] or
                world['diplomacy'] != {**source['diplomacy'], 'modal': phase['modal']} or
                phase['all_faction_energy'] != origin['all_faction_energy']):
            raise ProtocolError(f'Original TRACE770 altered unrelated native state at {phase["id"]}')
    before_apply = trace.index(applied)
    if (any(row['native_design_registry'] != origin['native_design_registry'] for row in trace[:before_apply]) or
            any(row['native_design_registry'] != applied['native_design_registry'] for row in trace[before_apply:])):
        raise ProtocolError('Original draft or confirmation changed the registry outside Apply')
    offered, focused = (points[key]['production_picker'] for key in ('production-picker', 'production-focused'))
    if ({**offered, 'selected': 5} != focused or offered['selected'] != 21 or
            any(option['label'] == 'Fusion Formers' for option in offered['options']) or
            quote['quote'] != {'cost': 210, 'reserve': 841, 'selected': 'never-mind'} or
            cancelled['world'] != queued['world']):
        raise ProtocolError('Original TRACE770 production eligibility or Hurry cancellation differs')
    return {'authored_design': entry, 'obsolete_design': registry[OLD], 'queued_city': built,
            'applied_only_changes_designs': True, 'hurry_quote': quote['quote'], 'hurry_dismissed_without_payment': True}


def capture(args, spec, directory):
    save, session, primary = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE770 replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), FormerVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE770 runtime differs from its sealed game')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE770 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE770 profile contains an unrelated save')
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
            raise ProtocolError('Original TRACE770 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2871)
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        vision.primary = primary
        trace = route(driver, vision)
        outcome = verify(trace)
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
        raise ProtocolError('Undeclared original TRACE770 Fungicidal Fusion Formers case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE770 case requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE770 Fungicidal Fusion Formers adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE770 Fungicidal Fusion Formers failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
