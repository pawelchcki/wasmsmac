#!/usr/bin/env python3
"""Observe an original TRACE950 Super Formers draft and city production."""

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
from protocol import ProtocolError, fingerprint as world_fingerprint, load_request, probe_request, write_response
from state_trace import workshop_clean_support_original as clean
from state_trace import workshop_t930_paradrop_artillery_presets_original as preset
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t950-super-former-stock.json'
DOCUMENT = HERE / 'workshop-t950-super-former-stock-contract.md'
SAVE, SOURCE_MAP = 'TRACE950.SAV', 'campaign-my3051-t950-verified-map.private.json'
TURN, CAPITAL, OAK, OLD, NEW = 951, 38, 39, 70, 72
SIZE, PRICE, RESERVE = preset.SIZE, 96, 101
START = (NEW, 1, 8, 1, 2, 0)
OLD_FORMER = (OLD, 1, 18, 0, 2, 8192)
SUPER_SPEEDER = (NEW, 1, 18, 0, 2, 1)
SUPER_FUSION = (NEW, 0, 18, 0, 2, 1)
SUPER_FISSION = (NEW, 0, 18, 0, 1, 1)
DESIGN_ROW = {'slot': NEW, 'name': 'Super Formers', 'chassis': 0, 'weapon': 18, 'armor': 0, 'reactor': 1,
              'capacity': 0, 'cost': 3, 'abilities': 1, 'obsolete': 0, 'flags': 269, 'prototyped': True}
ABILITY_ROWS = (
    ('NO SPECIAL ABILITY', None),
    ('SUPER FORMER: TERRAFORM RATE DOUBLED', 'COST: 1'),
    ('DEEP RADAR: SEES 2 SPACES', 'COST: 1 (LAND)'),
    ('COMM JAMMER: +50% VS. FAST UNITS', 'COST: 2 (ATTACK/DEFENSE)'),
    ('POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT', 'COST: 1'),
    ('FUNGICIDE TANKS: CLEAR FUNGUS AT DOUBLE SPEED', 'COST: 1'),
)
original, prior, replay, campaign, paint = preset.original, preset.prior, preset.replay, preset.campaign, preset.paint
city, stock, glyph, geometry, former, earlier = preset.city, preset.stock, preset.glyph, preset.geometry, preset.former, preset.earlier
special, hover = preset.special, preset.hover


def fingerprint():
    digest = sha256(preset.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(clean.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    source = spec['save']
    if folder.stat().st_mode & 0o077 or (source['filename'], spec['native_turn'], spec['clean_reactor_prerequisite'],
                                        spec['super_former_prerequisite'], spec['source_design_slot'],
                                        spec['new_design_slot'], spec['city_slot']) != (SAVE, TURN, 50, 62, OLD, NEW, OAK):
        raise ProtocolError('Original TRACE950 fixture differs from its guarded source')
    save = replay.private_source(folder / SAVE, source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt = reads['session.private.json'], reads['save-950.private.json']
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 3051, 950, SAVE) or any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE950 save and seal disagree')
    return save, session, reads[SOURCE_MAP]


def workshop(driver, image, vision, phase):
    if phase == 'workshop':
        return preset.workshop(driver, image, vision, phase)
    variants = {
        'existing-former': (('FUNGICIDAL FUSION', 'FORMERS'), 32, 'EXAMINING PREVIOUS DESIGN'),
        'super-speeder': (('SUPER FUSION FORMERS',), 32, 'NEW DESIGN BASED ON OLD'),
        'super-fusion': (('SUPER FORMERS',), 32, 'DESIGNING NEW UNIT (SLOT #9)'),
        'super-fission': (('SUPER FORMERS',), 24, 'DESIGNING NEW UNIT (SLOT #9)'),
        'super-applied': (('SUPER FORMERS',), 24, 'EXAMINING PREVIOUS DESIGN'),
    }
    labels, cost, status = variants[phase]
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    pixels = image.load()
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, vision.vision)
    if buttons.keys() != geometry.geometry.BUTTONS:
        raise VisionError('Original Former Workshop buttons have not settled')
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, local in native.items():
        client = geometry.geometry.translate_rect(local, x, y)
        caption = identity.replace('-', ' ').upper()
        if identity in geometry.geometry.CARDS:
            frame = geometry.geometry.card_frame(client)
            if tuple(frame) not in cards:
                raise VisionError('Original Former component lacks its measured frame')
            items.append(paint.element(identity, 'card', caption, frame, 'native-rect-and-paint', 'workshop'))
        else:
            if client != buttons[identity]:
                raise VisionError('Original Former native and painted action bounds differ')
            left, top, right, bottom = client
            items.extend((paint.element(identity, 'button', caption, client, 'native-rect-and-paint', 'workshop'),
                          glyph(image, vision, identity + '-label', (left + 3, top + 2, right - 3, bottom - 2),
                                paint.BLACK, caption, identity)))
    color = stock.WORKSHOP_TEXT
    for index, name in enumerate(labels):
        top = 205 + 16 * index
        items.append(glyph(image, vision, f'name-{index}', (367, top, 658, top + 19), color, name, 'workshop'))
    shift = 16 * (len(labels) - 1)
    for identity, area, label in (('cost', (367, 225 + shift, 658, 241 + shift), f'COST: {cost}'),
                                  ('prototype', (367, 241 + shift, 658, 257 + shift), 'PROTOTYPE COMPLETE'),
                                  ('draft-status', (350, 650, 678, 674), status)):
        items.append(glyph(image, vision, identity, area, color, label, 'workshop', alternate=label.replace(')', '}')))
    for identity, area in (('chassis', (248, 236, 344, 259)), ('weapon-slot', (248, 320, 344, 355)),
                           ('armor', (248, 413, 344, 449)), ('reactor', (679, 220, 775, 259)),
                           ('ability-1', (680, 318, 775, 355)), ('ability-2', (680, 412, 775, 445))):
        items.append(paint.element(identity + '-current-label', 'text', None, paint.bounds(image, area, {color}),
                                   'glyph-pixels', identity))
    for row in hover.nested.roster_cells(image, pixels):
        identity = f"roster-{row['column']}"
        items.append(paint.element(identity, 'option', None, row['bounds'], 'painted-frame', 'workshop',
                                   selected=row['highlighted']))
        if row['glyph_bounds'] is not None:
            items.append(paint.element(identity + '-label', 'text', None, row['glyph_bounds'], 'glyph-pixels', identity))
    return [*items, *preset.presets(image, vision)], {'preview': {'name': ' '.join(labels), 'cost_minerals': cost,
            'prototype_status': 'PROTOTYPE COMPLETE'}, 'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}}


def abilities(image, vision, selected):
    outline = special.dialog_outline(image, (192, 276, 832, 495))
    _, top, _, bottom = outline
    source = list(special.NESTED.runs(range(top + 35, bottom - 38), lambda y: image.getpixel((213, y)) in
                                     preset.spatial.CONTROL_FILL, (15, 17)))
    if len(source) != len(ABILITY_ROWS):
        raise VisionError('Original Former ability row count differs')
    items = [paint.element('abilities', 'dialog', 'Select Special Ability', outline, 'painted-outline'),
             glyph(image, vision, 'ability-title', (404, top + 9, 613, top + 28), special.BLUE,
                   'SELECT SPECIAL ABILITY', 'abilities')]
    for index, ((upper, lower), (label, cost)) in enumerate(zip(source, ABILITY_ROWS, strict=True)):
        identity = f'ability-{index}'
        chosen = image.getpixel((610, upper + 4)) in preset.choices.aircraft.abilities.SELECTED_FILL
        if chosen != (index == selected):
            raise VisionError('Original Former ability focus differs')
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, (208, upper, 813, lower),
                                                                            preset.spatial.CONTROL_FILL),
                                    'painted-control', 'abilities', selected=chosen),
                      glyph(image, vision, identity + '-label', (214, upper + 1, 617, lower), paint.BLACK, label, identity)))
        if cost:
            items.append(glyph(image, vision, identity + '-cost', (617, upper + 1, 810, lower), paint.BLACK, cost, identity,
                               alternate=cost.replace(')', '}')))
    items.extend(special.buttons(image, vision.vision, (
        ('ok', (208, bottom - 34, 511, bottom - 6), (332, bottom - 27, 382, bottom - 10)),
        ('cancel', (511, bottom - 34, 815, bottom - 6), (617, bottom - 27, 710, bottom - 10)),
    )))
    return items, {'ability_picker': {'offered': [label for label, _ in ABILITY_ROWS], 'selected': selected}}


def native_options(driver):
    p = hover.picker
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(p.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(p.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1
                or memory.word(root + widgets.WIN_PARENT) != memory.address(p.BASE_WINDOW)):
            raise VisionError('Original TRACE950 City Change is not open')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + p.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + p.PICKER_GRID, 32))
        address = memory.address(p.anchors.BASES_ADDRESS + OAK * p.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, count, visible) != (1, address, 5, 4, 135, 108, 26, 20):
            raise ProtocolError('Original TRACE950 production picker has unexpected city identity or native grid')
        lists = [former.read_catalogue_list(memory, root + p.PICKER_FIRST_LIST + index * p.PICKER_LIST_BYTES, count)
                 for index in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [quote, effect]}
                   for (identity, label), (_, quote), (_, effect) in zip(*lists, strict=True)]
    return {'city_slot': OAK, 'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def chassis(image, vision):
    aircraft = preset.choices.aircraft
    pixels = image.load()
    frame = aircraft.COMPONENT.painted_frame(pixels)
    labels = (('INFANTRY', 'LAND', '1'), ('SPEEDER', 'LAND', '2'), ('HOVERTANK', 'LAND', '3'),
              ('FOIL', 'SEA', '4'), ('CRUISER', 'SEA', '6'), ('NEEDLEJET', 'AIR', '8'),
              (None, None, None), (None, None, None), ('MISSILE', 'AIR', '12'))
    items = [paint.element('picker-frame', 'panel', 'Chassis picker', frame, 'visible-painted-frame')]
    for (row, column, box), (label, domain, movement) in zip(aircraft.COMPONENT.cell_frames(pixels, frame),
                                                            labels, strict=True):
        left, top, right, bottom = box
        identity = f'cell-{row}-{column}'
        actual, ink = aircraft.chassis_label(image, vision.vision, (left + 3, top + 2, right - 3, top + 20))
        if actual != label and (label, actual) != ('SPEEDER', 'SPEECER'):
            raise VisionError('Original Former chassis cell caption differs')
        items.append(paint.element(identity, 'option', label, box, 'visible-painted-frame', 'picker-frame',
                                   row=row, column=column, selected=(row, column) == (0, 1),
                                   highlighted=pixels[left + 1, top] == preset.spatial.FRAME_GREEN))
        if label:
            items.extend((paint.element(identity + '-label', 'text', label, ink, 'glyph-pixels', identity),
                          glyph(image, vision, identity + '-domain', (left + 2, bottom - 18, right - 20, bottom - 2),
                                stock.WORKSHOP_TEXT, domain, identity),
                          glyph(image, vision, identity + '-movement', (right - 14, bottom - 19, right, bottom - 2),
                                stock.WORKSHOP_TEXT, movement, identity)))
    return items, {}


def mineral_fields(driver):
    fields = ('mineral_intake', 'mineral_intake_2', 'mineral_surplus', 'minerals_stored')
    with closing(original.NativeMemory(driver)) as memory:
        address = clean.units.BASE_TABLE + clean.units.BASE_STRIDE * OAK
        return {key: memory.image_word(address + clean.growth.RESOURCE_FIELDS[key], signed=True) for key in fields}


def city_view(image, vision, turns, support=False, born=False):
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK'),
             glyph(image, vision, 'mineral-caption', (344, 350, 447, 368), (144, 184, 228), 'MINERALS')]
    operands = '003-002' if born else '003-001'
    surplus = '+001' if born else '+002'
    surplus_ink = (232, 212, 140) if turns is None else (176, 212, 235)
    items.extend((glyph(image, vision, 'mineral-consumption', (449, 351, 512, 368), (144, 184, 228), operands,
                        alternate=operands.replace('-', ' - ')),
                  glyph(image, vision, 'mineral-surplus', (725, 351, 757, 368), surplus_ink, surplus)))
    project = ('STOCKPILE', 'ENERGY') if turns is None else ('SUPER FORMERS',)
    project_color = (235, 235, 235) if turns is None else (53, 61, 115)
    for index, name in enumerate(project):
        top = 639 + index * 15
        items.append(glyph(image, vision, f'project-name-{index}', (10, top, 136, top + 15), project_color, name))
    if turns is not None:
        items.append(glyph(image, vision, 'project-turns', (27, 726, 122, 741), (68, 100, 160), f'TURNS: {turns}',
                           alternate='TURNS: O' if turns == 0 else None))
    for index, label in enumerate(('RESOURCE', 'SUPPORT', 'PSYCH')):
        left = 317 + index * 130
        selected = image.getpixel((left + 8, 308)) in city.locator.SELECTED
        if selected != (index == int(support)):
            raise VisionError('Original city resource or Support tab has different focus')
        items.extend(city.control(image, vision, label.lower(), label, (left - 1, 298, left + 130, 320),
                                  (left + 7, 300, left + 122, 318), selected=selected))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    items.append(glyph(image, vision, 'forces-title', (802, 573, 993, 594), (53, 61, 115), 'FORCES SUPPORTED', 'forces'))
    items.append(paint.element('forces', 'panel', 'Forces Supported', paint.bounds(image, (782, 568, 1018, 764),
                                                                               {clean.city.CITY.OUTLINE}), 'painted-frame'))
    painted = {'intake': 3, 'consumption': 2 if born else 1, 'surplus': 1 if born else 2}
    if support:
        images = ((815, 640, 860, 670), (877, 640, 925, 670), (940, 640, 987, 670), (816, 688, 860, 713)) if born else (
            (815, 662, 860, 688), (877, 662, 925, 688), (940, 662, 987, 690))
        for index, area in enumerate(images):
            art = preset.spatial.measure_bounds(image, area, lambda rgb: max(rgb) >= 100)
            items.append(paint.element(f'supported-{index}', 'unit-icon', 'Super Formers' if index == 3 else None, art,
                                       'painted-unit-art', 'forces'))
        badge_areas = ((866, 661, 884, 679), (805, 707, 822, 723)) if born else ((866, 683, 884, 702),)
        for index, area in enumerate(badge_areas):
            badge = preset.spatial.measure_bounds(image, area, lambda rgb: rgb[0] > 130 and rgb[1] < 100 and rgb[2] < 110)
            items.append(paint.element(f'paid-support-{index}', 'marker', None, badge, 'painted-support-marker', 'forces'))
        items.append(paint.element('support-map', 'panel', 'Supported-unit map',
                                   paint.bounds(image, (342, 126, 675, 295), {(79, 41, 41)}), 'painted-map'))
        items.append(paint.element('support-map-greens', 'marker', 'Gaian markers',
                                   paint.bounds(image, (485, 195, 534, 226), {(0, 235, 0), (16, 228, 0)}),
                                   'painted-location-marker', 'support-map'))
    return items, {'painted_project_turns': turns, 'painted_minerals': painted, 'support_tab': support}


def hurry(image, vision, eligible, selected=False):
    if eligible:
        rows = [list(special.NESTED.runs(range(195, 829), lambda x: image.getpixel((x, y)) == special.OUTLINE,
                                         (600, 634))) for y in (289, 479)]
        if rows != [[(200, 822)], [(200, 823)]]:
            raise VisionError('Original full Hurry stepped dialog outline differs')
        outline = [rows[0][0][0], 289, rows[1][0][1], 480]
        quote = (PRICE, RESERVE)
        lines = (f'RESPLENDENT OAK CAN COMPLETE SUPER FORMERS RAPIDLY AT AN ENERGY COST OF {PRICE}. WE HAVE',
                f'{RESERVE} ENERGY CREDITS IN RESERVE.')
        options = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {PRICE} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    else:
        outline = special.dialog_outline(image, (195, 289, 829, 485))
        quote = (144, 119)
        lines = ('RESPLENDENT OAK CAN COMPLETE SUPER FORMERS RAPIDLY AT AN ENERGY COST OF 144. WE',
                 'HAVE 119 ENERGY CREDITS IN RESERVE.')
        options = (('never-mind', 'NEVER MIND.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    shift = 0 if eligible else 11
    items = [paint.element('hurry', 'dialog', 'Operations Director', outline, 'painted-outline'),
             glyph(image, vision, 'hurry-title', (390, 298 + shift, 633, 317 + shift), paint.BLUE, 'OPERATIONS DIRECTOR')]
    for index, line in enumerate(lines):
        y = 325 + 21 * index + shift
        items.append(glyph(image, vision, f'hurry-line-{index}', (207, y, 824, y + 20), paint.BLUE, line))
    for index, (identity, label) in enumerate(options):
        top = 376 + index * 22 + shift
        active = image.getpixel((800, top + 8)) in city.locator.SELECTED
        if active != (index == int(selected)):
            raise VisionError('Original Super Formers full Hurry focus differs')
        items.extend(city.control(image, vision, identity, label, (210, top - 2, 812, top + 22),
                                  (216, top + 2, 480, top + 19), selected=active))
    offset = 0 if eligible else -11
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448 + offset, 815, 472 + offset),
                              (481, 452 + offset, 538, 469 + offset)))
    return items, {'quote': {'cost': quote[0], 'reserve': quote[1], 'full_bought_option': eligible,
                             'selected': 'spend' if selected else 'never-mind'}}


def notice(image, vision, identity):
    labels = {
        'society-nessus': 'SOCIETY GRID (HIVE) BUILDS NESSUS MINING STATION.',
        'uhq-power': 'U.N. HEADQUARTERS (HIVE) BUILDS ORBITAL POWER TRANSMITTER.',
        'society-power': 'SOCIETY GRID (HIVE) BUILDS ORBITAL POWER TRANSMITTER.',
        'energy-grid': 'SPARTA COMMAND (HIVE) BUILDS THE PLANETARY ENERGY GRID.',
    }
    grid = identity == 'energy-grid'
    items = [paint.element('notice', 'dialog', 'Operations Director',
                           paint.bounds(image, (168, 175 if grid else 250, 856, 548), {(73, 108, 61)}), 'painted-outline'),
             glyph(image, vision, 'notice-title', (397, 185 if grid else 260, 627, 209 if grid else 282), paint.BLUE,
                   'OPERATIONS DIRECTOR', 'notice'),
             glyph(image, vision, 'notice-label', (384, 454 if grid else 289, 844, 481 if grid else 313),
                   paint.BLUE, labels[identity], 'notice')]
    shift = 66 if grid else 0
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 419 + shift, 843, 445 + shift),
                              (489, 423 + shift, 534, 441 + shift)))
    return items, {'notice': identity}


def map_view(image, vision, year, nearby, born=False):
    items, _ = earlier.probe.map_paint(image, vision, year)
    if nearby:
        color = (16, 228, 0)
        for identity, area, label in (('capital-map-label', (278, 327, 398, 343), 'CHILDREN OF EARTH'),
                                       ('oak-map-label', (469, 327, 589, 343), 'RESPLENDENT OAK'),
                                       ('oak-project-label', (474, 343, 582, 357), '(SUPER FORMERS)')):
            items.append(paint.element(identity, 'text', label, paint.bounds(image, area, {color}), 'native-text-and-glyphs'))
    if born:
        ink = earlier.probe.UNIT_INK
        for identity, area, label in (('unit-name', (12, 636, 138, 652), 'SUPER FORMERS'),
                                       ('unit-stats', (12, 651, 138, 667), '(0-1-1, SUPER)'),
                                       ('unit-home', (12, 666, 138, 681), 'RESPLENDENT OAK'),
                                       ('unit-moves', (12, 681, 138, 695), 'MOVES: 1'),
                                       ('unit-orders', (12, 695, 138, 709), 'NO ORDERS')):
            items.append(glyph(image, vision, identity, area, ink, label, alternate=label.replace(')', '}')))
        items.append(glyph(image, vision, 'birth-notice', (269, 576, 655, 609), (60, 148, 124),
                           'RESPLENDENT OAK BUILDS SUPER FORMERS.'))
    return items, {}


class FormerVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.trace = []

    def observe(self, driver, phase, painter, modal=0, parts=None, turn=TURN, project=False):
        frame = self.directory / f'{phase}.png'
        deadline, error, previous = time.monotonic() + 28, None, None
        time.sleep(.45)
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                live = original.native(driver)
                state = hover.free.source.accepted.source.support.original_world(driver, self.controller, live)
                if (live['turn'], state['all_faction_diplomacy']['modal']) != (turn, modal):
                    raise VisionError('Original TRACE950 year or modal has not settled')
                human = live['players'][0]
                if (human['id'], human['is_human'], 50 in human['owned_tech_ids'], 62 in human['owned_tech_ids']) != (1, True, False, True):
                    raise ProtocolError('Original TRACE950 Gaian technology gates differ')
                with closing(original.NativeMemory(driver)) as memory:
                    opened = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
                    draft = stock.read_draft(memory, 1) if opened else None
                wanted = None if parts is None else dict(zip(('slot', *former.PARTS), parts, strict=True), custom_name='')
                if draft != wanted:
                    raise VisionError(f'Original TRACE950 draft has not settled: {draft}')
                capital, oak = [row for row in state['queues'] if row['owner'] == 1]
                if (capital['base_slot'], capital['tile'], oak['base_slot'], oak['tile']) != (CAPITAL, [0, 38], OAK, [4, 38]):
                    raise ProtocolError('Original TRACE950 native city identities differ')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE950 requires its physical viewport')
                elements, extras = painter(image)
                minerals = mineral_fields(driver)
                homed = [row['runtime_id'] for row in live['units'] if row['owner'] == 1 and row.get('home_base_id') == OAK]
                point = {'id': phase, 'native_turn': turn, 'modal': modal, 'draft': draft, 'capital': capital, 'oak': oak,
                         'all_faction_energy': city.energy.balances(driver), 'world': prior.traced_world(state),
                         'native_design_registry': state['prototype_registry'], 'oak_native_minerals': minerals,
                         'oak_homed_actor_slots': homed, 'viewport_size': SIZE, 'locations': prior.location_set(elements), **extras}
                if project:
                    camera = point['camera'] = hover.free.source.rover.map_camera.camera(driver)
                    projection = hover.baseline.prior_case.flight.projection
                    point['oak_viewport_point'] = projection(oak['tile'], camera, live['map']['width'])
                if point == previous:
                    campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                    self.trace.append(point)
                    print(f'Observed original TRACE950 {phase}', file=sys.stderr, flush=True)
                    return point
                previous = point
            except (VisionError, ValueError) as fault:
                error, previous = fault, None
            time.sleep(.19)
        raise ProtocolError(f'Original TRACE950 {phase} did not settle: {error}')


def route(driver, vision):
    def work(phase, parts):
        return vision.observe(driver, phase, lambda image: workshop(driver, image, vision, phase), modal=1, parts=parts)

    def click(current, control, xy):
        city.click(driver, current, control, xy)
        preset.pointer.move(driver, [1000, 15])

    def key(current, control, name):
        original.base.raw_key(driver, name)
        current['input'] = {'control': control, 'key': name}

    def map_point(phase, turn=TURN, nearby=False, born=False):
        return vision.observe(driver, phase, lambda image: map_view(image, vision, turn + 2100, nearby, born),
                              turn=turn, project=nearby)

    def city_point(phase, turn=TURN, turns=None, support=False, born=False):
        return vision.observe(driver, phase, lambda image: city_view(image, vision, turns, support, born), turn=turn)

    def entry(previous):
        if previous.get('oak_viewport_point') != [528, 312] or previous['oak']['tile'] != [4, 38]:
            raise ProtocolError('Original TRACE950 Oak click lacks its verified map projection')
        driver.click(528, 312)
        previous['input'] = {'control': 'oak-map-site', 'click_viewport_point': [528, 312]}
        preset.pointer.move(driver, [1000, 15])

    current = map_point('load-settled')
    key(current, 'design-workshop', 'u')
    current = work('workshop', START)
    click(current, 'roster-3', (275, 730))
    current = work('existing-former', OLD_FORMER)
    click(current, 'ability-1', (727, 308))
    current = vision.observe(driver, 'former-abilities', lambda image: abilities(image, vision, 0), modal=2, parts=OLD_FORMER)
    click(current, 'ability-1', (331, 354))
    current = vision.observe(driver, 'super-focused', lambda image: abilities(image, vision, 1), modal=2, parts=OLD_FORMER)
    click(current, 'ok', (359, 463))
    current = work('super-speeder', SUPER_SPEEDER)
    click(current, 'chassis', (296, 212))
    current = vision.observe(driver, 'chassis-picker', lambda image: chassis(image, vision), modal=2, parts=SUPER_SPEEDER)
    click(current, 'cell-0-0', (295, 215))
    current = work('super-fusion', SUPER_FUSION)
    click(current, 'reactor', (727, 213))
    current = vision.observe(driver, 'reactor-picker', lambda image: (
        [{**item, 'selected': item['column'] == 1} if item['role'] == 'option' else item
         for item in special.reactor(image, vision.vision, {'reactor_id': 2})], {}), modal=2, parts=SUPER_FUSION)
    click(current, 'reactor-0', (295, 215))
    current = work('super-fission', SUPER_FISSION)
    click(current, 'apply', (295, 500))
    current = work('super-applied', SUPER_FISSION)
    click(current, 'done', (295, 525))
    current = map_point('workshop-done')
    key(current, 'base-locator', 'ctrl+b')
    current = vision.observe(driver, 'base-locator', lambda image: (earlier.locator_view(image, vision, 'children'), {}), modal=1)
    click(current, 'oak', (260, 320))
    current = vision.observe(driver, 'locator-oak-selected', lambda image: (earlier.locator_view(image, vision, 'oak'), {}), modal=1)
    click(current, 'zoom', (567, 354))
    current = city_point('oak-city')
    click(current, 'change', (187, 724))
    current = vision.observe(driver, 'oak-production-picker', lambda image: hover.baseline.catalogue(
        image, vision, native_options(driver), 5, 23), modal=1)
    click(current, 'option-6', (377, 119))
    current = vision.observe(driver, 'super-production-focused', lambda image: hover.baseline.catalogue(
        image, vision, native_options(driver), 5, 6), modal=1)
    click(current, 'ok', (561, 515))
    current = city_point('super-queued', turns=12)
    click(current, 'hurry', (188, 746))
    current = vision.observe(driver, 'initial-hurry-shortfall', lambda image: hurry(image, vision, False), modal=1)
    click(current, 'ok', (511, 449))
    current = city_point('initial-hurry-declined', turns=12)
    click(current, 'close-city', (649, 523))
    current = map_point('map-super-queued', nearby=True)

    waves = (('society-nessus',), ('uhq-power',), ('uhq-power', 'society-power'))
    for turn, wave in enumerate(waves, TURN):
        click(current, 'turn-complete', (890, 583))
        for identity in wave:
            current = vision.observe(driver, f'{turn}-{identity}', lambda image: notice(image, vision, identity), modal=1, turn=turn)
            click(current, 'ok', (511, 432))
        current = map_point(f'my{turn + 2101}', turn + 1, nearby=True)

    entry(current)
    current = city_point('funded-oak-city', TURN + 3, 9)
    click(current, 'hurry', (188, 746))
    offer = vision.observe(driver, 'full-hurry-quoted', lambda image: hurry(image, vision, True), modal=1, turn=TURN + 3)
    click(offer, 'spend', (387, 408))
    current = vision.observe(driver, 'full-hurry-focused', lambda image: hurry(image, vision, True, True), modal=1, turn=TURN + 3)
    if (current['all_faction_energy']['player:1'], current['oak']['project'], current['oak']['minerals']) != (
            RESERVE, NEW, 7) or current['world'] != offer['world']:
        raise ProtocolError('Original TRACE950 full payment guard differs before confirmation')
    click(current, 'ok', (511, 460))
    current = city_point('full-hurry-paid', TURN + 3, 0)
    click(current, 'support', (513, 310))
    current = city_point('prebirth-support', TURN + 3, 0, support=True)
    click(current, 'close-city', (649, 523))
    current = map_point('map-super-paid', TURN + 3, nearby=True)
    click(current, 'turn-complete', (890, 583))
    current = vision.observe(driver, '954-energy-grid', lambda image: notice(image, vision, 'energy-grid'), modal=1, turn=TURN + 3)
    click(current, 'ok', (511, 498))
    current = vision.observe(driver, '954-society-power', lambda image: notice(image, vision, 'society-power'), modal=1, turn=TURN + 3)
    click(current, 'ok', (511, 432))
    current = map_point('super-birth', TURN + 4, nearby=True, born=True)
    entry(current)
    current = city_point('postbirth-oak-city', TURN + 4, 22, support=True, born=True)
    click(current, 'support', (513, 310))
    city_point('postbirth-support', TURN + 4, 22, support=True, born=True)
    return vision.trace


def verify(trace):
    points = {row['id']: row for row in trace}
    origin = trace[0]
    world0 = origin['world']
    starting = origin['native_design_registry']
    if NEW in {row['slot'] for row in starting}:
        raise ProtocolError('Original TRACE950 new design slot is already occupied')
    roster = sorted([*starting, DESIGN_ROW], key=lambda row: row['slot'])
    registry = {'count': len(roster), 'sha256': world_fingerprint(roster)}
    applied = False
    for point in trace[1:trace.index(points['oak-production-picker']) + 1]:
        applied = applied or point['id'] == 'super-applied'
        want = {**world0, 'diplomacy': {**world0['diplomacy'], 'modal': point['modal']}}
        if applied:
            want['prototypes'] = registry
        if point['world'] != want or point['native_design_registry'] != (roster if applied else starting):
            raise ProtocolError(f"Original TRACE950 changed more than Workshop draft, focus or Apply at {point['id']}")
    initial = origin['oak']
    if initial != {'base_slot': OAK, 'owner': 1, 'tile': [4, 38], 'project': -69, 'waiting': [], 'minerals': 1}:
        raise ProtocolError('Original TRACE950 initial Oak state differs')
    catalogue = points['super-production-focused']['production_picker']
    if (catalogue['options'][6], points['oak-production-picker']['production_picker']) != (
            {'native_id': NEW, 'label': 'Super Formers', 'details': ['12 turns', '0-1-1']}, {**catalogue, 'selected': 23}):
        raise ProtocolError('Original TRACE950 production choice differs from the measured original option')
    authored_idx = trace.index(points['super-applied'])
    if any(point['native_design_registry'] != roster for point in trace[authored_idx:]):
        raise ProtocolError('Original TRACE950 original design registry differs after Apply')
    names = ('super-queued', 'initial-hurry-declined', 'my3052', 'my3053', 'my3054', 'full-hurry-quoted',
             'full-hurry-focused', 'full-hurry-paid', 'prebirth-support', 'super-birth', 'postbirth-support')
    stocks = [1, 1, 3, 5, 7, 7, 7, 24, 24, 2, 2]
    reserves = [119, 119, 113, 107, 101, 101, 101, 5, 5, 0, 0]
    if ([(points[name]['oak'], points[name]['all_faction_energy']['player:1']) for name in names] !=
            [({**initial, 'project': NEW, 'minerals': amount}, reserve) for amount, reserve in zip(stocks, reserves, strict=True)] or
            any(point['capital'] != origin['capital'] for point in trace)):
        raise ProtocolError('Original TRACE950 project, mineral stock or Gaian reserve differs')
    actor = {'runtime_id': 395, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': NEW, 'prototype_name': 'Super Formers',
             'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': OAK}
    index = trace.index(points['super-birth'])
    for number, point in enumerate(trace):
        actors = [row for row in point['world']['native']['units'] if row['prototype_id'] == NEW and row['owner'] == 1]
        if actors != ([actor] if number >= index else []):
            raise ProtocolError(f"Original TRACE950 new actor appears at an unexpected checkpoint {point['id']}")
    before, after = points['prebirth-support'], points['postbirth-support']
    before_fields = {'mineral_intake': 2, 'mineral_intake_2': 3, 'mineral_surplus': 2, 'minerals_stored': 24}
    after_fields = {**before_fields, 'mineral_surplus': 1, 'minerals_stored': 2}
    if (before['oak_native_minerals'], before['painted_minerals'], before['oak_homed_actor_slots'],
        after['oak_native_minerals'], after['painted_minerals'], after['oak_homed_actor_slots']) != (
            before_fields, {'intake': 3, 'consumption': 1, 'surplus': 2}, [31, 44, 171],
            after_fields, {'intake': 3, 'consumption': 2, 'surplus': 1}, [31, 44, 170, 395]):
        raise ProtocolError('Original TRACE950 Oak painted and native support scope differs')
    if (points['super-birth']['world']['selection'] != {'mode': 1, 'selected_native_slot': 395} or
            any(point['world'] != points['super-birth']['world'] for point in trace[index + 1:])):
        raise ProtocolError('Original TRACE950 postbirth city view changes the selected unit or world')
    return {'clean_reactor_available_in_former_picker': False, 'applied_design': DESIGN_ROW, 'first_actor': actor,
            'before_birth_minerals': before_fields, 'after_birth_minerals': after_fields,
            'full_payment': PRICE, 'ordinary_turns_before_payment': 3}


def capture(args, spec, directory):
    save, session, primary = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE950 replay')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), FormerVision(directory)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 pinned runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE950 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE950 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE950 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, TURN + 2100)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision)
        observed = read_json(directory / 'load-settled.private.json')['state']
        comparison = hover.free.source.cityless.loaded_comparison(
            *[{key: value for key, value in state.items() if key != 'world_tiles'} for state in (observed, primary)])
        tiles_exact = observed['world_tiles'] == primary['world_tiles']
        if not all(comparison['matched_scopes'].values()) or not tiles_exact or comparison['idle_peer_slot'] != {'sealed': 2, 'reloaded': 0}:
            raise ProtocolError('Original TRACE950 copied load exceeds its measured source differences')
        outcome = verify(trace)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'primary_comparison': {**comparison, 'tiles_exact': tiles_exact}, 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original TRACE950 Super Formers case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE950 adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE950 failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
