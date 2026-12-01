#!/usr/bin/env python3
"""Replay original BR641 founding and first production action in Thorny Vineyard."""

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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import chiron_preserve_founding_original as founding
from state_trace import workshop_cityless_original as cityless
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/thorny-vineyard-production.json'
DOCUMENT = HERE / 'thorny-vineyard-production-contract.md'
original, prior, replay, campaign, paint = cityless.original, cityless.prior, cityless.replay, cityless.campaign, cityless.paint
accepted = cityless.accepted
rover, city, glyph = accepted.rover, accepted.city, accepted.glyph
picker = city.picker
NAME = 'Thorny Vineyard'
SITE = [39, 37]
SAVE = 'BR641.SAV'
NATIVE_TURN = 642
POD = 144
CITY = 45
DESIGN = 67
VIEWPORT = [1024, 768]
PRIMARY_FOUNDING = 'campaign-my2742-thorny-vineyard-founded'
PHASES = ('loaded', 'naming', 'founded-notice', 'city-open', 'picker-open', 'picker-focused', 'queued',
          'shortfall-quote', 'shortfall-dismissed', 'pre-turn-map', 'post-turn-map', 'locator', 'city-reopened',
          'funded-quote', 'funded-dismissed', 'final-map')
WORLD_PHASES = {'loaded', 'founded-notice', 'queued', 'shortfall-quote', 'shortfall-dismissed',
                'post-turn-map', 'funded-quote', 'final-map'}
MAP_PHASES = {'loaded', 'pre-turn-map', 'post-turn-map', 'final-map'}


def fingerprint():
    digest = sha256((cityless.fingerprint() + founding.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()



def source_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Thorny Vineyard needs owner-only input files')
    private = replay.private_source
    seals = fixture['source_receipts']
    sources = {name: read_json(private(folder / name, digest)) for name, digest in seals.items()}
    want = fixture['save']
    path = private(folder / want['filename'], want['sha256'])
    session = sources['session.private.json']
    receipt = sources['resettlement-641-save.private.json']
    manifest = sources['save-manifest.private.json']
    initial = sources['resettlement-641-save-confirmed.private.json']
    city = sources[PRIMARY_FOUNDING + '.native-city.private.json']
    founded = sources[PRIMARY_FOUNDING + '.private.json']
    if (path.stat().st_size != want['byte_count'] or Path(receipt['path']).name != SAVE or
            any(receipt[key] != want[key] for key in ('sha256', 'byte_count')) or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns']) != (NATIVE_TURN, 2742, 641) or
            any(manifest[name] != digest for name, digest in (
                (SAVE, want['sha256']), ('resettlement-641-save.private.json', seals['resettlement-641-save.private.json']),
                ('resettlement-641-save-confirmed.private.json', seals['resettlement-641-save-confirmed.private.json']))) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            city['checkpoint_sha256'] != seals[PRIMARY_FOUNDING + '.private.json'] or city['original_city_name'] != NAME):
        raise ProtocolError('Original Thorny Vineyard provenance differs from the sealed BR641 save')
    if (fixture['starting_native_turn'], fixture['pod_slot'], fixture['city_slot'], fixture['city_tile'],
            fixture['production_design']) != (NATIVE_TURN, POD, CITY, SITE, DESIGN):
        raise ProtocolError('Original Thorny Vineyard route differs from the declared native identities')
    return path, session, initial, founded, city


def selected_file(image, backdrop, vision):
    color = paint.NAVY
    # Compare separate original glyph regions clear of the edit caret.
    row_ink = paint.bounds(image, (384, 233, 448, 244), {color})
    edit_ink = paint.bounds(image, (366, 481, 430, 492), {color})
    row, edit = image.crop(row_ink), image.crop(edit_ink)
    if row.size != edit.size or any((a == color) != (b == color) for a, b in
                                    zip(row.getdata(), edit.getdata(), strict=True)):
        raise VisionError('Original BR641 selected row and edit field have different glyphs')
    if (image.getpixel((650, 236)) not in paint.SELECTED_FILL or
            paint.text(image, (382, 234, 448, 243), color, vision.vision) != 'BR641.5AV'):
        raise VisionError('Original BR641 physical file row is not selected')
    frame = paint.shell(image, backdrop, (327, 131, 703, 565))
    return [
        paint.element('selector', 'dialog', 'Load', frame, 'painted-composite-difference'),
        paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, frame),
                      'contiguous-visible-frame', 'selector'),
        glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD', 'selector'),
        paint.element('file-row', 'option', SAVE, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                      'painted-highlight', 'selector', selected=True),
        paint.element('file-label', 'text', SAVE, row_ink, 'glyph-pixels', 'file-row'),
        paint.element('filename-field', 'textbox', 'Filename', paint.bounds(image, (359, 473, 666, 498), {paint.BLUE}),
                      'painted-frame', 'selector'),
        paint.element('filename-label', 'text', SAVE, edit_ink, 'glyph-pixels', 'filename-field'),
        *paint.buttons(image, vision.vision, False),
    ]


def load(driver, vision, directory):
    fresh = directory / 'fresh-original-map.png'
    original.stable(driver, vision, fresh, 45, 1)
    backdrop = replay.screenshot(fresh, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = directory / 'load-open.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    selected = vision.wait(driver, lambda image: selected_file(image.convert('RGB'), backdrop, vision),
                           directory / 'load-selected.png', 25)
    replay.click(driver, selected, 'ok')
    summary_path = directory / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(replay.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    if (original.native(driver)['turn'] != NATIVE_TURN or
            next(row['label'] for row in summary if row['id'] == 'mission-year') != 'MISSION YEAR 2742'):
        raise ProtocolError('Original BR641 summary differs from its verified calendar')
    replay.click(driver, summary, 'ok')
    raw = original.stable(driver, vision, directory / 'reloaded-map.png', 45, NATIVE_TURN)
    return raw, {'initial_native_turn': 1, 'summary_native_turn': NATIVE_TURN, 'original_file': SAVE,
                 'selector': prior.location_set(selected), 'summary': prior.location_set(summary)}


def naming_view(driver, image, vision, reader):
    if not reader.present(image):
        raise VisionError('Original Thorny Vineyard naming dialog has not opened')
    values = reader.read(driver, image)
    if values != {'caption': 'ENTER A NAME FOR YOUR NEW BASE.', 'label': 'NAME:', 'value': NAME.upper(),
                  'buttons': ['OK', 'CANCEL']}:
        raise VisionError('Original fresh default city name or choices differ')
    selected_color = (100, 81, 63)
    items = [
        glyph(image, vision, 'title', (264, 259, 755, 283), paint.BLUE, values['caption']),
        glyph(image, vision, 'name-label', (270, 292, 322, 318), (120, 164, 212), values['label']),
        paint.element('edit', 'text-field', 'Name', paint.bounds(image, (266, 293, 754, 317), {selected_color}),
                      'painted-highlight', selected=True),
        glyph(image, vision, 'name-value', (324, 295, 466, 313), paint.BLACK, values['value'], parent='edit'),
        *city.control(image, vision, 'ok', 'OK', (269, 333, 512, 358), (365, 336, 415, 353)),
        *city.control(image, vision, 'cancel', 'CANCEL', (512, 333, 755, 358), (594, 336, 674, 353)),
    ]
    return items, {'suggested_name': values['value']}


def founded_notice(image, vision):
    items = [
        glyph(image, vision, 'title', (418, 259, 609, 283), paint.BLUE, 'CHIEF LIBRARIAN'),
        glyph(image, vision, 'notice', (380, 287, 841, 311), paint.BLUE, 'THORNY VINEYARD FOUNDED IN 2742.'),
        *city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (478, 423, 548, 440)),
    ]
    return items, {}


def city_view(image, vision, project, returned_from_quote=False):
    items = [
        glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), NAME.upper()),
        glyph(image, vision, 'project-label', (10, 637, 136, 655), (53, 61, 115), project),
        glyph(image, vision, 'mineral-intake', (450, 350, 525, 367), (144, 184, 228), '002 - 000'),
        glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367), (176, 212, 235), '+002'),
    ]
    buttons = (('hurry', 736),) if returned_from_quote else (('change', 714), ('hurry', 736))
    for name, y in buttons:
        items.extend(city.control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    return items, {}


def production_catalogue(driver):
    with closing(original.NativeMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = city.widgets
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or not memory.word(root + widgets.WIN_VISIBLE) & 1
                or memory.word(root + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original Thorny Vineyard production picker is still opening')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, total, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(rover.production.BASE_TABLE + CITY * rover.production.BASE_STRIDE)
        if ((owner, active, cols, rows, width, height, first, visible) != (1, address, 5, 4, 135, 108, 0, 20) or
                not 0 <= selected < total <= 128 or total < visible):
            raise ProtocolError('Original Thorny Vineyard first production catalogue identity differs')
        node, _, count = struct.unpack('<IIi', memory.read(root + picker.PICKER_FIRST_LIST + 8, 12))
        if count != total:
            raise ProtocolError('Original Thorny Vineyard production option count differs')
        options, seen = [], set()
        for _ in range(total):
            if not node or node in seen:
                raise ProtocolError('Original Thorny Vineyard production option list ended early')
            seen.add(node)
            index, data, node = struct.unpack('<iII', memory.read(node + 4, 12))
            options.append({'native_id': index, 'label': memory.text(memory.word(data + 4))})
    return options, selected, visible


def picker_view(driver, image, vision, expected_focus):
    options, selected, visible = production_catalogue(driver)
    if selected != expected_focus or options[5] != {'native_id': DESIGN, 'label': 'Rover Formers'}:
        raise VisionError('Original Thorny Vineyard production focus has not settled')
    items = []
    for index, row in enumerate(options[:visible]):
        frame = city.naval.native_cell_region(index)
        x, y, right, _ = frame
        identity = f'option-{index}'
        ink = (x + 3, y + 5, right - 2, y + 23)
        items.append(paint.element(identity, 'option', row['label'], paint.bounds(image, frame, picker.CARD_EDGE),
                                   'painted-frame', native_id=row['native_id'], selected=index == selected))
        if index == 5:
            items.extend((
                glyph(image, vision, 'former-option-label', ink, (232, 212, 140), 'ROVER FORMERS', identity),
                glyph(image, vision, 'former-option-turns', (x + 2, y + 81, right - 2, y + 94),
                      picker.DETAIL_COLOR, '20 TURNS', identity),
                glyph(image, vision, 'former-option-stats', (x + 2, y + 94, right - 2, y + 107),
                      picker.DETAIL_COLOR, '0-1-2', identity),
            ))
        else:
            title_colors = picker.TITLE_COLORS | {(218, 134, 119)}
            items.append(paint.element(f'{identity}-label', 'text', None, paint.bounds(image, ink, title_colors),
                                       'glyph-pixels', identity))
    focus_frame = city.naval.native_cell_region(selected)
    focus_bounds = paint.bounds(image, focus_frame, {picker.FOCUS_COLOR})
    items.append(paint.element('focus-outline', 'selection-highlight', options[selected]['label'], focus_bounds,
                               'painted-highlight', f'option-{selected}'))
    for key, face in picker.FOOTER:
        x, y, right, bottom = face
        items.extend(city.control(image, vision, key, key.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return items, {'production_options': options, 'focus_index': selected, 'visible_count': visible}


def quote_view(image, vision, funded):
    caption, body, reserve, top, footer = (302, 328, 348, 376, 450) if funded else (313, 339, 359, 387, 439)
    items = [glyph(image, vision, 'title', (393, caption - 4, 630, caption + 15), paint.BLUE, 'OPERATIONS DIRECTOR')]
    cost_area = (210, body - 3, 817, body + 16)
    reserve_area = (208, reserve - 3, 460, reserve + 16)
    cost_line = paint.text(image, cost_area, paint.BLUE, vision.vision)
    held_line = paint.text(image, reserve_area, paint.BLUE, vision.vision)
    cost = re.fullmatch(r'THORNY VINEYARD CAN COMPLETE ROVER FORMERS RAPIDLY AT AN ENERGY COST OF (\d+)\. WE HAV', cost_line)
    held = re.fullmatch(r'(\d+) ENERGY CREDITS IN RESERVE\.', held_line)
    if not cost or not held:
        raise VisionError('Original Thorny Vineyard complete Hurry quote has not settled')
    price, credits = int(cost[1]), int(held[1])
    if (price, credits) != ((296, 315) if funded else (320, 314)):
        raise ProtocolError('Original Thorny Vineyard quote differs from the observed amount')
    items.extend((
        paint.element('cost', 'text', f'Thorny Vineyard can complete Rover Formers rapidly at an energy cost of {price}.',
                      paint.bounds(image, cost_area, {paint.BLUE}), 'glyph-pixels'),
        paint.element('reserves', 'text', held_line, paint.bounds(image, reserve_area, {paint.BLUE}), 'glyph-pixels'),
    ))
    labels = [('never-mind', 'NEVER MIND.', 'YEVER MIND.')]
    if funded:
        labels.append(('spend', 'SPEND 296 ENERGY CREDITS.', 'PEND 296 ENERGY CREDITS.'))
    labels.append(('partial', 'MAKE PARTIAL PAYMENT.', 'LAKE PARTIAL PAYMENT.'))
    for index, (identity, label, alternate) in enumerate(labels):
        y = top + index * 22
        face = (210, y - 1, 812, y + 20)
        region = (225, y + 3, 408, y + 18)
        if identity == 'never-mind':
            region = (225, y + 3, 381, y + 18)
            alternate = 'EVER MIND.'
        current = image.getpixel((800, y + 17)) in city.locator.SELECTED
        if current != (index == 0):
            raise VisionError('Original Hurry quote default focus has not settled')
        items.extend((
            paint.element(identity, 'option', label, paint.bounds(image, face, paint.spatial.CONTROL_FILL),
                          'painted-control', selected=current),
            glyph(image, vision, f'{identity}-label', region, paint.BLACK, label, identity, alternate=alternate),
        ))
    items.extend(city.control(image, vision, 'ok', 'OK', (208, footer - 1, 812, footer + 22),
                              (475, footer + 2, 548, footer + 19)))
    return items, {'quote': {'cost': price, 'reserve': credits, 'full_payment_visible': funded,
                             'applicable_actions': [identity for identity, _, _ in labels]}}


def map_view(image, vision, phase, year):
    items, _ = accepted.map_paint(image, vision, year)
    hud = accepted.hud
    menu = hud.button_face(image, (8, 528, 120, 548), (20, 536), hud.HUD_BUTTON)
    items.extend((paint.element('menu', 'button', 'Menu', menu, 'painted-control'),
                  glyph(image, vision, 'menu-label', (28, 532, 88, 545), hud.ORANGE_TEXT, 'MENU', 'menu')))
    if phase in ('pre-turn-map', 'final-map'):
        bounds = founding.map_paint.name_glyph_bounds(image, vision.vision, NAME.upper())
        items.append(paint.element('map-city-label', 'text', NAME, bounds, 'glyph-pixels'))
    return items, {}


def locator_view(image, vision):
    items = [glyph(image, vision, 'title', city.locator.TITLE_BOX, paint.BLUE, 'SELECT BASE TO FIND')]
    selected = image.getpixel((500, 301)) in city.locator.SELECTED
    if not selected:
        raise VisionError('Original one-city locator has not focused Thorny Vineyard')
    items.extend((
        paint.element('thorny', 'option', NAME, paint.bounds(image, (146, 291, 877, 313), paint.spatial.CONTROL_FILL),
                      'painted-control', selected=True),
        glyph(image, vision, 'thorny-label', (155, 294, 360, 312), paint.BLACK, NAME.upper(), 'thorny'),
        glyph(image, vision, 'distance', (758, 294, 869, 312), paint.BLACK, 'DISTANCE: 21', 'thorny'),
    ))
    for key, x, label in city.locator.BUTTONS:
        items.extend(city.control(image, vision, key, label, (x, 322, x + 120, 346), (x + 6, 327, x + 115, 342)))
    return items, {}


def gaian_stack(native):
    return [actor for actor in native['units'] if actor['owner'] == 1]


def verify_stack(native, before):
    stack = gaian_stack(native)
    slots = list(range(136, 145 if before else 144)) if native['turn'] == NATIVE_TURN else list(range(135, 143))
    designs = [0, 1, 0, 65, 65, 65, 65, 65] + ([0] if before else [])
    if ([unit['runtime_id'] for unit in stack] != slots or
            [unit['prototype_id'] for unit in stack] != designs or
            not all(([unit['x'], unit['y']], unit['home_base_id']) == (SITE, -1) for unit in stack)):
        raise ProtocolError('Original Thorny Vineyard surviving Gaian stack differs from its guarded site')
    return stack


class ThornyVision(campaign.CampaignVision):
    def __init__(self, path, driver, saves, primary_city):
        super().__init__()
        self.path = path
        self.driver = driver
        self.controller = campaign.Campaign(driver, self, path, saves)
        self.primary_city = primary_city
        self.naming = founding.naming.NamingVision(self.vision)
        self.trace = []

    def native_city(self, world):
        native = world['native']
        cities = [row for row in native['bases'] if row['owner'] == 1]
        queues = [row for row in world['queues'] if row['owner'] == 1]
        if not cities and not queues:
            return None
        if len(cities) != 1 or len(queues) != 1:
            raise ProtocolError('Original Thorny Vineyard has unexpected Gaian city membership')
        base, = cities
        queue, = queues
        if (base['runtime_id'], queue['base_slot'], queue['tile']) != (CITY, CITY, SITE):
            raise ProtocolError('Original production site no longer has the founded city identity')
        with closing(original.NativeMemory(self.driver)) as memory:
            address = rover.production.BASE_TABLE + CITY * rover.production.BASE_STRIDE
            name = memory.text(memory.address(address + city.naval.map_anchors.BASE_NAME_OFFSET))
        if (name, base['project_id'], base['raw_minerals']) != (NAME, queue['project'], queue['minerals']):
            raise ProtocolError('Original Thorny Vineyard city and queue readbacks do not agree')
        return {'name': name, 'queue': queue, 'native': base}

    def observe(self, phase, painter, modal):
        frame = self.path / f'{phase}.png'
        deadline, error = time.monotonic() + 22, None
        time.sleep(.65)
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            try:
                return self.read_checkpoint(phase, painter, modal, frame)
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original Thorny Vineyard {phase} did not settle: {error}')

    def read_checkpoint(self, phase, painter, modal, frame):
        raw = original.native(self.driver)
        world = accepted.source.support.original_world(self.driver, self.controller, raw)
        if world['all_faction_diplomacy']['modal'] != modal:
            raise VisionError('Original Thorny Vineyard screen mode has not settled')
        index = PHASES.index(phase)
        before_founding = index < PHASES.index('founded-notice')
        post_turn = index >= PHASES.index('post-turn-map')
        if raw['turn'] != NATIVE_TURN + int(post_turn):
            raise ProtocolError(f'Original Thorny Vineyard has unexpected native calendar at {phase}')
        stack = verify_stack(raw, before_founding)
        site = self.native_city(world)
        project = 65 if index < PHASES.index('queued') else DESIGN
        if before_founding:
            if site is not None or world['active_selection'] != {'mode': 1, 'selected_native_slot': POD}:
                raise ProtocolError('Original BR641 no longer has the active cityless founding Pod')
        elif site is None or site['queue'] != {'base_slot': CITY, 'owner': 1, 'tile': SITE,
                                               'project': project, 'waiting': [], 'minerals': 2 if post_turn else 0}:
            raise VisionError('Original Thorny Vineyard expected queue and stock have not settled')
        energy = city.energy.balances(self.driver)
        if (sorted(energy) != [f'player:{i}' for i in range(1, 8)] or
                energy['player:1'] != (315 if post_turn else 314)):
            raise ProtocolError('Original Thorny Vineyard treasury differs from its no-debit path')
        registered = next((row for row in world['prototype_registry'] if row['slot'] == DESIGN), None)
        if registered is None or not registered['prototyped'] or registered['name'] != 'Rover Formers':
            raise ProtocolError('Original Thorny Vineyard lost formerly registered production design 67')
        image = replay.screenshot(frame, self)
        if list(image.size) != VIEWPORT:
            raise ProtocolError('Original Thorny Vineyard must use the physical 1024 by 768 viewport')
        items, details = painter(image)
        point = {'id': phase, 'native_turn': raw['turn'], 'modal': modal, 'city': site, 'existing_design': registered,
                 'all_faction_energy': energy, 'gaian_units': stack, 'selection': world['active_selection'],
                 'locations': prior.location_set(items), 'viewport_size': VIEWPORT, **details}
        if phase in WORLD_PHASES:
            point['world'] = prior.traced_world(world)
        if phase in MAP_PHASES:
            point['camera'] = rover.map_camera.camera(self.driver)
        if phase == 'founded-notice' and (site['native'] != self.primary_city['city'] or
                                         stack != self.primary_city['same_owner_locations_and_homes']):
            raise ProtocolError('Original Thorny Vineyard founding differs from the direct primary native witness')
        campaign.write_json(self.path / f'{phase}.private.json', {'state': world, 'observation': point})
        self.trace.append(point)
        return point


def route(driver, vision):
    observe = vision.observe

    def map_point(phase, year):
        return observe(phase, lambda image: map_view(image, vision, phase, year), 0)

    def city_point(phase, project='ROVER FORMERS', returned=False):
        return observe(phase, lambda image: city_view(image, vision, project, returned), 0)

    def key(point, name):
        point['input_key'] = name
        original.base.raw_key(driver, name)

    point = map_point('loaded', 2742)
    key(point, 'b')
    point = observe('naming', lambda image: naming_view(driver, image, vision, vision.naming), 1)
    city.click(driver, point, 'ok', (390, 344))
    point = observe('founded-notice', lambda image: founded_notice(image, vision), 1)
    city.click(driver, point, 'ok', (511, 432))
    point = city_point('city-open', 'RECON ROVER')
    city.click(driver, point, 'change', (187, 724))
    point = observe('picker-open', lambda image: picker_view(driver, image, vision, 2), 1)
    city.click(driver, point, 'option-5', (242, 232))
    point = observe('picker-focused', lambda image: picker_view(driver, image, vision, 5), 1)
    city.click(driver, point, 'ok', (561, 515))
    point = city_point('queued')
    city.click(driver, point, 'hurry', (187, 746))
    point = observe('shortfall-quote', lambda image: quote_view(image, vision, False), 1)
    key(point, 'Escape')
    point = city_point('shortfall-dismissed', returned=True)
    key(point, 'Escape')
    point = map_point('pre-turn-map', 2742)
    point['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    _, acknowledged = replay.advance(driver, vision, vision.path, vision.controller, 2743)
    if acknowledged:
        raise ProtocolError('Original Thorny Vineyard ordinary year has unexpected modal acknowledgment')
    point = map_point('post-turn-map', 2743)
    key(point, 'ctrl+b')
    point = observe('locator', lambda image: locator_view(image, vision), 1)
    city.click(driver, point, 'zoom', (567, 334))
    point = city_point('city-reopened')
    city.click(driver, point, 'hurry', (187, 746))
    point = observe('funded-quote', lambda image: quote_view(image, vision, True), 1)
    key(point, 'Escape')
    point = city_point('funded-dismissed', returned=True)
    key(point, 'Escape')
    map_point('final-map', 2743)
    if tuple(point['id'] for point in vision.trace) != PHASES:
        raise ProtocolError('Original Thorny Vineyard changed the checkpoint sequence')
    return vision.trace


def result(trace):
    points = {point['id']: point for point in trace}
    found, queued, stock, final = (points[key] for key in ('founded-notice', 'queued', 'post-turn-map', 'final-map'))
    initial, opened = found['world'], queued['world']
    expected_bases = [{**base, 'project_id': DESIGN} if base['runtime_id'] == CITY else base
                      for base in initial['native']['bases']]
    expected_queues = [queued['city']['queue'] if row['base_slot'] == CITY else row for row in initial['queues']]
    if (opened['native'] != {**initial['native'], 'bases': expected_bases} or
            opened['queues'] != expected_queues or
            any(opened[key] != initial[key] for key in ('prototypes', 'entity_locations', 'tiles', 'selection'))):
        raise ProtocolError('Original Thorny Vineyard queue selection altered unrelated native state')
    for key in ('shortfall-quote', 'shortfall-dismissed'):
        point = points[key]
        for field in ('native', 'queues', 'selection', 'prototypes', 'entity_locations', 'tiles'):
            if point['world'][field] != queued['world'][field]:
                raise ProtocolError('Original first Hurry quote and Escape changed native game state')
        if point['all_faction_energy'] != queued['all_faction_energy']:
            raise ProtocolError('Original first quote was followed by an unexpected debit')
    for key in ('funded-quote', 'final-map'):
        point = points[key]
        for field in ('native', 'queues', 'selection', 'prototypes', 'entity_locations', 'tiles'):
            if point['world'][field] != stock['world'][field]:
                raise ProtocolError('Original second Hurry quote and Escape changed native game state')
        if point['all_faction_energy'] != stock['all_faction_energy']:
            raise ProtocolError('Original funded quote was followed by an unexpected debit')
    return {'source_pod': POD, 'new_city': found['city'], 'queued_city': queued['city'],
            'settled_city': final['city'], 'shortfall_quote': points['shortfall-quote']['quote'],
            'funded_quote': points['funded-quote']['quote'], 'existing_design': final['existing_design'],
            'end_of_case': 'ordinary mineral accumulation', 'observed_actor_birth': False}


def capture(args, fixture, directory):
    save, session, primary, primary_found, primary_city = source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Thorny Vineyard replay')
    with ExitStack() as cleanup:
        menu = original.base.FactionVision()
        cleanup.callback(menu.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Thorny Vineyard runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Thorny Vineyard replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Thorny Vineyard replay has an unrelated slot in its selector')
        copied = saves / SAVE
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save']['sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Thorny Vineyard initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        vision = ThornyVision(directory, driver, saves, primary_city)
        cleanup.callback(vision.vision.close)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = load(driver, vision, directory)
        initial = accepted.source.support.original_world(driver, vision.controller, raw)
        comparisons = {'reloaded': cityless.loaded_comparison(initial, primary)}
        trace = route(driver, vision)
        found = read_json(directory / 'founded-notice.private.json')['state']
        comparisons['founded'] = cityless.loaded_comparison(found, primary_found)
        for path in (save, copied):
            replay.private_source(path, fixture['save']['sha256'])
        output = {'load': loaded, 'source_comparison': comparisons, 'trace': trace, 'outcome': result(trace)}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Thorny Vineyard request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Thorny Vineyard replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Thorny Vineyard adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Thorny Vineyard replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
