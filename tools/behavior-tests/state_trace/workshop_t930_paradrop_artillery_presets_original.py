#!/usr/bin/env python3
"""Observe original TRACE930 Workshop presets and a funded original unit."""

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
from protocol import ProtocolError, fingerprint as fingerprint_world, load_request, probe_request, write_response
from state_trace import workshop_t920_photon_hovertank_original as hover
from ui import spatial, workshop_heavy_artillery_original as artillery
from ui import workshop_police_chassis_eligibility_original as choices
from ui import workshop_tooltips_original as pointer
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t930-paradrop-artillery-presets.json'
DOCUMENT = HERE / 'workshop-t930-paradrop-artillery-presets-contract.md'
SAVE, AWARD, PRIMARY = 'TRACE930.SAV', 'campaign-my3029-industrial-nanorobotics-award', 'campaign-my3031-t930-verified-map'
TURN, CAPITAL, OAK, DESIGN, PRICE, RESERVE = 931, 39, 40, 72, 368, 673
SIZE = [1024, 768]
NAME = 'Shard Battery'
START = (DESIGN, 1, 8, 1, 2, 0)
INFANTRY = (DESIGN, 0, 8, 4, 2, 16384)
ARTILLERY = (DESIGN, 1, 8, 0, 2, 32768)
DESIGN_ROW = {'slot': DESIGN, 'name': NAME, 'chassis': 1, 'weapon': 8, 'armor': 0, 'reactor': 2,
              'capacity': 0, 'cost': 6, 'abilities': 32768, 'obsolete': 0, 'flags': 1, 'prototyped': False}
original, prior, replay, campaign, paint = hover.original, hover.prior, hover.replay, hover.campaign, hover.paint
city, stock, glyph, geometry, former = hover.city, hover.stock, hover.glyph, hover.geometry, hover.former
special, earlier = choices.SPECIAL, former.earlier

ABILITY_ROWS = (
    ('NO SPECIAL ABILITY', None),
    ('DEEP RADAR: SEES 2 SPACES', 'COST: 1 (LAND)'),
    ('AMPHIBIOUS PODS: ATTACKS FROM SHIP', 'COST: 1'),
    ('AIR SUPERIORITY: ATTACKS AIR UNITS', 'COST: 1'),
    ('AAA TRACKING: X2 VS. AIR ATTACKS', 'COST: 1'),
    ('COMM JAMMER: +50% VS. FAST UNITS', 'COST: 2 (ATTACK/DEFENSE)'),
    ('POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT', 'COST: 1'),
    ('HIGH MORALE: GAINS MORALE UPGRADE', 'COST: 1'),
    ('HEAVY ARTILLERY: BOMBARDS', 'COST: 4 (DEFENSE+SPEED-2)'),
    ('NERVE GAS PODS: CAN +50% OFFENSE (ATROCITY)', 'COST: 1'),
    ('NON-LETHAL METHODS: X2 POLICE POWERS', 'COST: 1'),
)
PRESETS = (('GARRISON', 'AIR ASSAULT'), ('INFANTRY', 'AIR DEFENSE'), ('ARTILLERY', 'CHOPPER'),
           ('TANK', 'MISSILE'), ('SCOUT', 'BUSTER'), ('NAVAL', 'PARADROP'), ('TRANSPORT', 'AMPHIBIOUS'))


def fingerprint():
    digest = sha256(hover.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(choices.__file__), Path(artillery.__file__), Path(pointer.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    source = spec['save']
    if folder.stat().st_mode & 0o077 or (source['filename'], spec['native_turn'], spec['mind_machine_interface'],
                                        spec['city_slot'], spec['design_slot'], spec['full_hurry_price']) != (
            SAVE, TURN, 41, OAK, DESIGN, PRICE):
        raise ProtocolError('Original TRACE930 scenario differs from its guarded source')
    save = replay.private_source(folder / SAVE, source['sha256'])
    reads = {name: read_json(replay.private_source(folder / name, digest))
             for name, digest in spec['recorded_sources'].items()}
    session, receipt = reads['session.private.json'], reads['save-930.private.json']
    if (save.stat().st_size != source['byte_count'] or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns'], Path(receipt['path']).name) != (
                TURN, 3031, 930, SAVE) or any(receipt[key] != source[key] for key in ('sha256', 'byte_count')) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE930 save and seal disagree')
    award = reads[AWARD + '.private.json']['native']
    render = reads[AWARD + '.ocr-lines.private.json']
    labels = ('Industrial Nanorobotics', 'UNIT ADVANCES', 'Robotic Assembly Plant', 'The Nano Factory')
    lines = {row['label']: row['bounds'] for row in render['lines']}
    if award['turn'] != 929 or 73 not in award['players'][0]['owned_tech_ids'] or render['size'] != SIZE:
        raise ProtocolError('Original Industrial Nanorobotics award does not match the source')
    unlock = {'native_turn': award['turn'], 'technology': 73, 'owner': 1, 'locations': prior.location_set([
        paint.element(f'award-line-{index}', 'text', label, lines[label], 'glyph-pixels') for index, label in enumerate(labels)
    ])}
    return save, session, reads[PRIMARY + '.private.json'], unlock


def presets(image, vision):
    panel = paint.bounds(image, (779, 567, 1020, 762), {(49, 78, 44)})
    items = [paint.element('presets', 'panel', 'Vehicle Presets', panel, 'painted-frame'),
             glyph(image, vision, 'presets-title', (807, 576, 994, 594), (53, 61, 115), 'VEHICLE PRESETS', 'presets')]
    for index, labels in enumerate(PRESETS):
        top = 598 + index * 23
        for column, label in enumerate(labels):
            left = 785 + column * 115
            identity = label.lower().replace(' ', '-')
            box = (left - 1, top - 1, left + 114, top + 23)
            ink = (left + 3, top + 1, left + 110, top + 19)
            controls = city.control(image, vision, 'preset-' + identity, label, box, ink, parent='presets')
            items.extend(controls)
    return items


def workshop(driver, image, vision, kind):
    if kind == 'workshop':
        items, extra = hover.workshop(driver, image, vision, kind)
        return [*items, *presets(image, vision)], extra
    name, cost = ('TRAINED SHARD SQUAD', 72) if kind == 'infantry' else ('SHARD BATTERY', 48)
    applied = kind == 'applied'
    window, native = geometry.native_bounds(driver)
    x, y = window['client_bounds'][:2]
    pixels = image.load()
    cards = geometry.painted_cards(pixels)
    buttons = geometry.painted_buttons(image, pixels, vision.vision)
    if buttons.keys() != geometry.geometry.BUTTONS:
        raise VisionError('Original preset actions have not settled')
    items = [paint.element('workshop', 'window', 'Design Workshop', window['client_bounds'], 'native-rect')]
    for identity, local in native.items():
        client = geometry.geometry.translate_rect(local, x, y)
        caption = identity.replace('-', ' ').upper()
        if identity in geometry.geometry.CARDS:
            frame = geometry.geometry.card_frame(client)
            if tuple(frame) not in cards:
                raise VisionError(f'Original preset card {identity} has no painted frame')
            items.append(paint.element(identity, 'card', caption, frame, 'native-rect-and-paint', 'workshop'))
        elif identity in buttons:
            if client != buttons[identity]:
                raise VisionError(f'Original preset button {identity} native bounds differ')
            left, top, right, bottom = client
            items.extend((paint.element(identity, 'button', caption, client, 'native-rect-and-paint', 'workshop'),
                          glyph(image, vision, identity + '-label', (left + 3, top + 2, right - 3, bottom - 2),
                                paint.BLACK, caption, identity)))
        else:
            items.append(paint.element(identity, 'button', caption, client, 'native-rect', 'workshop', visible=False))
    color = stock.WORKSHOP_TEXT
    prototype = f'PROTOTYPE COST: {cost}'
    status = 'EXAMINING PREVIOUS DESIGN' if applied else 'DESIGNING NEW UNIT (SLOT #9)'
    for identity, area, label in (('preview-name', (367, 205, 658, 225), name), ('preview-cost', (367, 225, 658, 241), f'COST: {cost}'),
                                  ('draft-status', (350, 650, 678, 674), status)):
        items.append(glyph(image, vision, identity, area, color, label, 'workshop'))
    prototype_area = (367, 241, 658, 257)
    glyph(image, vision, 'prototype-cost', (447, 243, 579, 254) if cost == 72 else prototype_area,
          color, prototype, 'workshop')
    items.append(paint.element('prototype-cost', 'text', prototype, paint.bounds(image, prototype_area, {color}),
                               'glyph-pixels', 'workshop'))
    component_areas = (('chassis', (248, 236, 344, 259)), ('weapon-slot', (248, 320, 344, 355)),
                       ('armor', (248, 413, 344, 449)), ('reactor', (679, 220, 775, 259)),
                       ('ability-1', (680, 318, 775, 355)), ('ability-2', (680, 412, 775, 445)))
    for identity, area in component_areas:
        items.append(paint.element(identity + '-current-label', 'text', None, paint.bounds(image, area, {color}),
                                   'glyph-pixels', identity))
    for row in hover.nested.roster_cells(image, pixels):
        identity = f"roster-{row['column']}"
        items.append(paint.element(identity, 'option', None, row['bounds'], 'painted-frame', 'workshop',
                                   selected=row['highlighted']))
        if row['glyph_bounds'] is not None:
            items.append(paint.element(identity + '-label', 'text', None, row['glyph_bounds'], 'glyph-pixels', identity))
    return [*items, *presets(image, vision)], {'preview': {'name': name, 'cost_minerals': cost, 'prototype_status': prototype},
                                             'workshop_window': {'space': 'viewport-pixels-top-left', 'size': SIZE, **window}}


def infantry_abilities(image, vision):
    outline = special.dialog_outline(image, (192, 229, 832, 540))
    _, top, _, bottom = outline
    items = [paint.element('abilities', 'dialog', 'Select Special Ability', outline, 'painted-outline'),
             glyph(image, vision, 'ability-title', (404, top + 9, 613, top + 28), special.BLUE,
                   'SELECT SPECIAL ABILITY', 'abilities')]
    rows = list(special.NESTED.runs(range(top + 35, bottom - 38), lambda y: image.getpixel((213, y)) in
                                   spatial.CONTROL_FILL, (15, 17)))
    if len(rows) != len(ABILITY_ROWS):
        raise VisionError('Original Infantry ability rows have not settled')
    for index, ((upper, lower), (label, cost)) in enumerate(zip(rows, ABILITY_ROWS, strict=True)):
        identity = f'ability-{index}'
        selected = image.getpixel((610, upper + 4)) in choices.aircraft.abilities.SELECTED_FILL
        if selected != (index == 0):
            raise VisionError('Original Infantry ability chooser focus differs')
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, (208, upper, 813, lower),
                                                                            spatial.CONTROL_FILL),
                                    'painted-control', 'abilities', selected=selected),
                      glyph(image, vision, identity + '-label', (214, upper + 1, 617, lower), paint.BLACK, label, identity)))
        if cost:
            items.append(glyph(image, vision, identity + '-cost', (617, upper + 1, 810, lower), paint.BLACK, cost, identity,
                               alternate=cost.removesuffix(')') if index == 8 else cost.replace(')', '}')))
    items.extend(special.buttons(image, vision.vision, (
        ('ok', (208, bottom - 34, 511, bottom - 6), (332, bottom - 27, 382, bottom - 10)),
        ('cancel', (511, bottom - 34, 815, bottom - 6), (617, bottom - 27, 710, bottom - 10)),
    )))
    return items, {'ability_picker': {'offered': [label for label, _ in ABILITY_ROWS], 'selected': 0}}


def notice(image, vision, kind):
    refusal = kind == 'paradrop'
    title = 'CHIEF ENGINEER' if refusal else 'OPERATIONS DIRECTOR'
    label = {
        'paradrop': 'WE CANNOT DESIGN THAT KIND OF UNIT WITH OUR CURRENT TECHNOLOGY.',
        'nessus': 'U.N. HEADQUARTERS (HIVE) BUILDS NESSUS MINING STATION.',
        'sky': 'SOCIETY GRID (HIVE) BUILDS SKY HYDROPONICS LAB.',
    }[kind]
    y = 31 if refusal else 0
    items = [paint.element('notice', 'dialog', title, special.dialog_outline(image, (160, 276, 864, 495)) if refusal else
                          paint.bounds(image, (168, 250, 856, 548), {(73, 108, 61)}), 'painted-outline'),
             glyph(image, vision, 'notice-title', (397, 260 + y, 627, 282 + y), paint.BLUE, title, 'notice'),
             glyph(image, vision, 'notice-label', (384, 289 + y, 844, 313 + y), paint.BLUE, label, 'notice')]
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 419 + y, 843, 445 + y), (489, 423 + y, 534, 441 + y)))
    return items, {'notice': kind}


def native_options(driver):
    p = hover.picker
    with closing(former.queue_geometry.QueueMemory(driver)) as memory:
        root = memory.address(p.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(p.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1
                or memory.word(root + widgets.WIN_PARENT) != memory.address(p.BASE_WINDOW)):
            raise VisionError('Original TRACE930 City Change is not open')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + p.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + p.PICKER_GRID, 32))
        address = memory.address(p.anchors.BASES_ADDRESS + OAK * p.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, count, visible) != (1, address, 5, 4, 135, 108, 27, 20):
            raise ProtocolError('Original TRACE930 production picker has unexpected city identity or native grid')
        lists = [former.read_catalogue_list(memory, root + p.PICKER_FIRST_LIST + index * p.PICKER_LIST_BYTES, count)
                 for index in range(3)]
        options = [{'native_id': identity, 'label': label, 'details': [quote, effect]}
                   for (identity, label), (_, quote), (_, effect) in zip(*lists, strict=True)]
    return {'city_slot': OAK, 'selected': selected, 'first': first, 'visible_cells': visible, 'options': options}


def city_view(image, vision, state):
    turns = {'ordinary': 36, 'queued': 44, 'paid': 0}[state]
    items = [glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK'),
             glyph(image, vision, 'project-turns', (27, 726, 122, 741), (68, 100, 160), f'TURNS: {turns}',
                   alternate='TURNS: O' if turns == 0 else None)]
    lines = ('PERIMETER', 'DEFENSE') if state == 'ordinary' else ('SHARD BATTERY',)
    color = (235, 235, 235) if state == 'ordinary' else (53, 61, 115)
    for number, name in enumerate(lines):
        top = 639 + number * 15
        items.append(glyph(image, vision, f'project-name-{number}', (10, top, 136, top + 15), color, name))
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items, {'painted_project_turns': turns}


def hurry(image, vision, selected):
    items = [paint.element('hurry', 'dialog', 'Operations Director', special.dialog_outline(image, (195, 287, 829, 489)),
                           'painted-outline'),
             glyph(image, vision, 'hurry-title', (390, 298, 633, 317), paint.BLUE, 'OPERATIONS DIRECTOR'),
             glyph(image, vision, 'hurry-message-1', (207, 325, 824, 345), paint.BLUE,
                   f'RESPLENDENT OAK CAN COMPLETE SHARD BATTERY RAPIDLY AT AN ENERGY COST OF {PRICE}. WE HAVE'),
             glyph(image, vision, 'hurry-message-2', (207, 346, 812, 365), paint.BLUE, f'{RESERVE} ENERGY CREDITS IN RESERVE.')]
    options = (('never-mind', 'NEVER MIND.'), ('spend', f'SPEND {PRICE} ENERGY CREDITS.'), ('partial', 'MAKE PARTIAL PAYMENT.'))
    for index, (identity, label) in enumerate(options):
        top = 376 + index * 22
        active = image.getpixel((800, top + 8)) in city.locator.SELECTED
        if active != (identity == selected):
            raise VisionError('Original Shard Battery full Hurry focus has not settled')
        items.extend(city.control(image, vision, identity, label, (210, top - 2, 812, top + 22),
                                  (216, top + 2, 480, top + 19), selected=active))
    items.extend(city.control(image, vision, 'ok', 'OK', (207, 448, 815, 472), (481, 452, 538, 469)))
    return items, {'quote': {'cost': PRICE, 'reserve': RESERVE, 'selected': selected}}


def map_view(image, vision, kind):
    year = 3032 if kind == 'born' else 3031
    items, extra = earlier.probe.map_paint(image, vision, year)
    items.extend(artillery.menu_button(image, vision.vision))
    if kind in ('pending', 'born'):
        green = (16, 228, 0)
        for identity, scope, label in (('map-capital', (278, 327, 398, 343), 'CHILDREN OF EARTH'),
                                        ('map-oak', (469, 327, 589, 343), 'RESPLENDENT OAK'),
                                        ('map-battery', (475, 343, 582, 357), '(SHARD BATTERY)')):
            items.append(paint.element(identity, 'text', label, paint.bounds(image, scope, {green}), 'native-text-and-glyphs'))
    if kind == 'born':
        items.extend((glyph(image, vision, 'unit-name', (12, 634, 143, 652), earlier.probe.UNIT_INK, 'SHARD BATTERY'),
                      glyph(image, vision, 'build-message', (260, 575, 757, 610), (60, 148, 124),
                            'RESPLENDENT OAK BUILDS SHARD BATTERY.', alternate='RESPLENDER.T OAK BUILDS SHARD BATTERY.'),
                      glyph(image, vision, 'tutorial-line-1', (19, 675, 631, 693), paint.BLUE,
                            'THIS SHARD BATTERY UNIT CAN FIRE AT ENEMIES UP TO TWO SPACES AWAY. SELECT "LONG RANGE'),
                      glyph(image, vision, 'tutorial-line-2', (19, 694, 631, 714), paint.BLUE,
                            'FIRE” FROM THE ACTION MENU WHEN YOU WISH TO SHOOT.')))
        items.extend(city.control(image, vision, 'tutorial-close', 'CLOSE', (19, 721, 630, 750), (298, 726, 351, 742)))
    return items, extra


class PresetVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.trace = []

    def observe(self, driver, phase, painter, modal=0, parts=None, turn=TURN, project=False):
        frame = self.directory / f'{phase}.png'
        deadline, error, previous = time.monotonic() + 30, None, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                live = original.native(driver)
                state = hover.free.source.accepted.source.support.original_world(driver, self.controller, live)
                if (live['turn'], state['all_faction_diplomacy']['modal']) != (turn, modal):
                    raise VisionError('Original TRACE930 year or modal has not settled')
                human = live['players'][0]
                if (human['id'], human['is_human'], 41 in human['owned_tech_ids']) != (1, True, False):
                    raise ProtocolError('Original TRACE930 Gaian technology gate differs')
                with closing(original.NativeMemory(driver)) as memory:
                    opened = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
                    draft = stock.read_draft(memory, 1) if opened else None
                wanted = None if parts is None else dict(zip(('slot', *former.PARTS), parts, strict=True), custom_name='')
                if draft != wanted:
                    raise VisionError(f'Original TRACE930 draft has not settled: {draft}')
                capital, oak = [row for row in state['queues'] if row['owner'] == 1]
                if (capital['base_slot'], capital['tile'], oak['base_slot'], oak['tile']) != (CAPITAL, [0, 38], OAK, [4, 38]):
                    raise ProtocolError('Original TRACE930 native city identities differ')
                image = replay.screenshot(frame, self)
                if list(image.size) != SIZE:
                    raise ProtocolError('Original TRACE930 requires its physical viewport')
                elements, extras = painter(image)
                point = {'id': phase, 'native_turn': turn, 'modal': modal, 'draft': draft, 'capital': capital, 'oak': oak,
                         'all_faction_energy': city.energy.balances(driver), 'world': prior.traced_world(state),
                         'native_design_registry': state['prototype_registry'], 'viewport_size': SIZE,
                         'locations': prior.location_set(elements), **extras}
                if project:
                    camera = point['camera'] = hover.free.source.rover.map_camera.camera(driver)
                    projection = hover.baseline.prior_case.flight.projection
                    point['oak_viewport_point'] = projection(oak['tile'], camera, live['map']['width'])
                if point == previous:
                    campaign.write_json(self.directory / f'{phase}.private.json', {'state': state, 'observation': point})
                    self.trace.append(point)
                    print(f'Observed original TRACE930 {phase}', file=sys.stderr, flush=True)
                    return point
                previous = point
            except (VisionError, ValueError) as fault:
                error, previous = fault, None
            time.sleep(.25)
        raise ProtocolError(f'Original TRACE930 {phase} did not settle: {error}')


def menu_headers(image, reader):
    headers = reader.headers(image)
    if not headers or any(row['active'] for row in headers):
        raise VisionError('Original Action parent menu has not settled')
    menu = artillery.menu
    outline = paint.bounds(image, (4, 345, 134, 512), menu.HEADER_BACKGROUND)
    items = [paint.element('root-menu', 'panel', 'Menu', outline, 'painted-frame')]
    for row in menu.header_locations(image, headers):
        key = f"menu-{row['index']}"
        items.extend((paint.element(key, 'option', row['label'], row['bounds'], 'painted-control', 'root-menu', selected=False),
                      paint.element(key + '-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', key)))
    return items, {}


def route(driver, vision, menu_reader):
    def point(label, painter, **kwargs):
        return vision.observe(driver, label, painter, **kwargs)

    def design(label, kind, parts):
        return point(label, lambda image: workshop(driver, image, vision, kind), modal=1, parts=parts)

    def key(current, control, name):
        original.base.raw_key(driver, name)
        current['input'] = {'control': control, 'key': name}

    def click(current, control, location):
        city.click(driver, current, control, location)
        # Avoid mixing intermittent pointer tooltip overlays with the settled controls.
        pointer.move(driver, [1000, 15])

    def map_point(label, kind='ordinary', **kwargs):
        return point(label, lambda image: map_view(image, vision, kind), **kwargs)

    current = map_point('load-settled')
    key(current, 'design-workshop', 'u')
    current = design('workshop', 'workshop', START)
    click(current, 'preset-infantry', (844, 632))
    current = design('infantry-preset', 'infantry', INFANTRY)
    click(current, 'ability-1', (726, 306))
    current = point('infantry-abilities', lambda image: infantry_abilities(image, vision), modal=2, parts=INFANTRY)
    click(current, 'cancel', (660, 510))
    current = design('infantry-abilities-cancel', 'infantry', INFANTRY)
    click(current, 'preset-paradrop', (957, 724))
    current = point('paradrop-refused', lambda image: notice(image, vision, 'paradrop'), modal=2, parts=INFANTRY)
    click(current, 'ok', (511, 464))
    current = design('paradrop-ack', 'infantry', INFANTRY)
    click(current, 'preset-artillery', (837, 655))
    current = design('artillery-preset', 'artillery', ARTILLERY)
    click(current, 'apply', (295, 500))
    current = design('artillery-applied', 'applied', ARTILLERY)
    click(current, 'done', (294, 524))
    current = map_point('workshop-done')
    key(current, 'base-locator', 'ctrl+b')
    current = point('base-locator', lambda image: (earlier.locator_view(image, vision, 'children'), {}), modal=1)
    click(current, 'oak', (260, 320))
    current = point('locator-oak-selected', lambda image: (earlier.locator_view(image, vision, 'oak'), {}), modal=1)
    click(current, 'zoom', (567, 354))
    current = point('oak-city', lambda image: city_view(image, vision, 'ordinary'))
    click(current, 'change', (187, 724))
    current = point('oak-picker', lambda image: hover.catalogue(image, vision, native_options(driver), 12), modal=1)
    click(current, 'option-0', (243, 120))
    current = point('oak-shard-focused', lambda image: hover.catalogue(image, vision, native_options(driver), 0), modal=1)
    click(current, 'ok', (561, 515))
    current = point('oak-shard-queued', lambda image: city_view(image, vision, 'queued'))
    click(current, 'hurry', (187, 746))
    offer = point('oak-hurry-quoted', lambda image: hurry(image, vision, 'never-mind'), modal=1)
    click(offer, 'spend', (397, 409))
    current = point('oak-hurry-full-focused', lambda image: hurry(image, vision, 'spend'), modal=1)
    if (current['all_faction_energy']['player:1'], current['oak']['project'], current['oak']['minerals']) != (
            RESERVE, DESIGN, 4) or current['world'] != offer['world']:
        raise ProtocolError('Original TRACE930 full payment guard differs before confirmation')
    click(current, 'ok', (511, 460))
    current = point('oak-hurry-paid', lambda image: city_view(image, vision, 'paid'))
    click(current, 'close-city', (649, 523))
    current = map_point('map-paid', 'pending', project=True)
    click(current, 'turn-complete', (888, 584))
    for phase in ('nessus', 'sky'):
        current = point(f'hive-{phase}-notice', lambda image: notice(image, vision, phase), modal=1)
        click(current, 'ok', (511, 432))
    current = map_point('birth', 'born', turn=TURN + 1, project=True)
    click(current, 'map-menu', (51, 538))
    current = point('battery-map-menu', lambda image: menu_headers(image, menu_reader),
                    turn=TURN + 1)
    # The Action header itself owns the menu focus after this click.
    city.click(driver, current, 'menu-4', (39, 431))
    point('battery-action', lambda image: (artillery.menu_paint(image, menu_reader, 'action'), {}),
          modal=1, turn=TURN + 1)
    return vision.trace


def verify(trace):
    points = {row['id']: row for row in trace}
    origin = trace[0]
    # Apply changes the design registry. Modal depth is scoped independently.
    original_world = origin['world']
    initial_designs = origin['native_design_registry']
    retained = sorted([*initial_designs, DESIGN_ROW], key=lambda row: row['slot'])
    applied = False
    for point in trace[1:12]:
        applied = applied or point['id'] == 'artillery-applied'
        roster = retained if applied else initial_designs
        expected = {**original_world, 'diplomacy': {**original_world['diplomacy'], 'modal': point['modal']},
                    'prototypes': {'count': len(roster), 'sha256': fingerprint_world(roster)}}
        if (point['world'], point['native_design_registry'], point['all_faction_energy']) != (
                expected, roster, origin['all_faction_energy']):
            raise ProtocolError('Original TRACE930 Workshop changed world or roster outside the verified Apply')
    picker = points['oak-shard-focused']['production_picker']
    if picker['options'][0] != {'native_id': DESIGN, 'label': NAME, 'details': ['44 turns', '(13)-1-2*2']}:
        raise ProtocolError('Original TRACE930 Shard Battery production option differs')
    if points['oak-picker']['production_picker'] != {**picker, 'selected': 12}:
        raise ProtocolError('Original TRACE930 production picker changed entries during focus')
    before_city = next(row for row in origin['world']['native']['bases'] if row['runtime_id'] == OAK)
    at_city = next(row for row in points['oak-city']['world']['native']['bases'] if row['runtime_id'] == OAK)
    if (before_city['doctor_codes'], at_city) != ([3, 1, 3, 3, 1], {**before_city, 'doctor_codes': [3, 1, 1, 1, 1]}):
        raise ProtocolError('Original TRACE930 Oak native record differs on opening the city')
    queued = {**origin['oak'], 'project': DESIGN}
    bought = {**queued, 'minerals': 48}
    finished = {**bought, 'minerals': 1}
    if [row['oak'] for row in trace] != [origin['oak']] * 15 + [queued] * 3 + [bought] * 4 + [finished] * 3:
        raise ProtocolError('Original TRACE930 Oak project or minerals changed outside the measured production')
    balances = origin['all_faction_energy']
    paid = {**balances, 'player:1': 305}
    expected_balances = [balances] * 18 + [paid] * 2 + [{**paid, 'player:2': value} for value in (477, 440)] + [
        {**paid, 'player:2': 549}] * 3
    if ([row['all_faction_energy'] for row in trace] != expected_balances or
            any(row['capital'] != origin['capital'] for row in trace)):
        raise ProtocolError('Original TRACE930 balances or capital project differ')
    final = {**DESIGN_ROW, 'flags': 5, 'prototyped': True}
    finished_registry = [final if r['slot'] == DESIGN else r for r in retained]
    actor = {'runtime_id': 313, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': DESIGN, 'prototype_name': NAME,
             'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': OAK}
    for index, point in enumerate(trace):
        units = [row for row in point['world']['native']['units'] if row['prototype_id'] == DESIGN]
        expected_roster = initial_designs if index < 8 else retained if index < 22 else finished_registry
        if point['native_design_registry'] != expected_roster or units != ([actor] if index >= 22 else []):
            raise ProtocolError('Original TRACE930 Shard Battery actor or design lifecycle differs')
    born, menu, action = trace[-3:]
    if (born['world']['selection'] != {'mode': 1, 'selected_native_slot': 313} or menu['world'] != born['world'] or
            action['world'] != {**born['world'], 'diplomacy': {**born['world']['diplomacy'], 'modal': 1}}):
        raise ProtocolError('Original TRACE930 Action menu changes the native selected unit or other world state')
    return {'drop_pods_prerequisite_owner': False, 'paradrop_refused': True, 'artillery_design_after_apply': DESIGN_ROW,
            'artillery_design_after_birth': final, 'first_field_actor': actor, 'long_range_fire_enabled': True,
            'ordinary_turns_after_payment': 1}


def capture(args, spec, directory):
    save, session, primary, unlock = sources(args.inputs, spec)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE930 replay')
    with ExitStack() as cleanup:
        menu, vision, menu_reader = original.base.FactionVision(), PresetVision(directory), artillery.IngameMenuVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        cleanup.callback(menu_reader.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE930 pinned runtime differs')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE930 requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE930 has an unrelated slot in its selector')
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
            raise ProtocolError('Original TRACE930 initial map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2100 + TURN)
        loaded['selector']['elements'] = [item for item in loaded['selector']['elements'] if item['id'] != 'filename-selection']
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        trace = route(driver, vision, menu_reader)
        observed = read_json(directory / 'load-settled.private.json')['state']
        compare = hover.loaded_comparison(observed, primary)
        if not all(compare['matched_scopes'].values()) or compare['idle_peer_slot'] != {'sealed': 2, 'reloaded': 0}:
            raise ProtocolError('Original TRACE930 loaded world differs from the original seal')
        outcome = verify(trace)
        for path in (save, copied):
            replay.private_source(path, expected)
        result = {'load': loaded, 'primary_comparison': compare, 'research_award': unlock, 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original TRACE930 Workshop preset case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE930 Workshop preset adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE930 Workshop preset failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
