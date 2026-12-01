#!/usr/bin/env python3
"""Record the original Fusion Production Chief replies across two cities."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_fusion_acquisition_original as earlier
from state_trace.workshop_fusion_acquisition_original import (
    BLACK, BLUE, SHARED, SIZE, bounds, city, element, fusion, glyph, projection, queue_ui, repair, research, spatial, world,
)
from state_trace import workshop_marine_detachment_original as controls
from ui import workshop_two_base_upgrade_original as two
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/design-workshop-fusion-all.json'
DOCUMENT = HERE / 'design-workshop-fusion-all.md'
HOME, GARDEN = (19, 67), (23, 67)
SYNTHMETAL, GATLING, SENTINELS, SQUAD = 64, 65, 66, 67
GATLING_ACTOR, FOUNDER_ACTOR = 7, 8
START_TECHS, FUSION_TECHS = [1, 6, 7, 30], [1, 6, 7, 10, 30]
CITY_NAMES = {'0': "GAIA'S LANDING", '7': 'GARDEN OF PARADISE'}
CROSSED = {'0': {'current': GATLING, 'waiting': [GATLING, SYNTHMETAL]},
           '7': {'current': SYNTHMETAL, 'waiting': [SYNTHMETAL, GATLING]}}
QUOTES = {
    SYNTHMETAL: ('SHALL I UPGRADE ALL FUTURE SYNTHMETAL GARRISON (1-2-1) PRODUCTION TO THE SYNTHMETAL SENTINELS',
                '(1-2-1*2) MODEL AT NO COST?'),
    GATLING: ('SHALL I UPGRADE ALL FUTURE GATLING INFANTRY (5-2-1) PRODUCTION TO THE GATLING SQUAD (5-2-1*2) MODEL',
             'AT NO COST?'),
}


def fingerprint():
    digest = hashlib.sha256(earlier.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(controls.__file__), Path(two.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare_source(driver, fixture):
    sources = research.install_fixture(driver, fixture)
    gaia, = (p for p in (driver.work / 'game').iterdir() if p.name.casefold() == 'gaians.txt')
    prior = gaia.read_bytes()
    marker = b'TECH, Ecology, SOCIAL,'
    if prior.count(marker) != 1:
        raise ProtocolError('Original two-city Fusion source lacks a unique Gaian Ecology marker')
    final = prior.replace(marker, b'TECH, Ecology, TECH, Algor, TECH, Super, TECH, Indust, SOCIAL,')
    gaia.write_bytes(final)
    sources['gaian_source']['controlled_sha256'] = hashlib.sha256(final).hexdigest()
    return sources


def native(driver, picker_city=None):
    state = world.ORIGINAL.clean.native(driver)
    memory = fusion.STARTUP.NativeMemory(driver)
    stock = fusion.STOCK
    anchors = two.anchors
    try:
        state['designs'] = stock.read_prototypes(memory, 1)
        state['camera'] = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
        state['selection'] = {'mode': memory.image_word(two.PRODUCTION.MAP_MODE, signed=True),
                              'unit_runtime_id': memory.image_word(two.PRODUCTION.MAP_SELECTION, signed=True)}
        state['cities'], state['queues'] = {}, {}
        for base in state['world']['bases']:
            identity = str(base['runtime_id'])
            address = memory.address(anchors.BASES_ADDRESS + base['runtime_id'] * anchors.BASE_RECORD_BYTES)
            count, project, *waiting = struct.unpack('<11i', memory.read(address + research.production.QUEUE_SIZE_OFFSET, 44))
            if not 0 <= count <= len(waiting) or project != base['project_id']:
                raise VisionError(f'Original city queue and project disagree at base {identity}')
            state['queues'][identity] = {'current': project, 'waiting': waiting[:count]}
            state['cities'][identity] = {'name': memory.text(address + anchors.BASE_NAME_OFFSET),
                                         'x': base['x'], 'y': base['y'], 'owner': base['owner'], 'stock': base['raw_minerals']}
            if identity == picker_city:
                state['picker'] = research.obsolete.native_picker(memory, address)
    finally:
        memory.close()
    return state


def goals(image, vision):
    left, top, width, height = 38, 24, 237, 345
    names = ('DOCTRINE: MOBILITY', 'PROGENITOR PSYCH', 'BIOGENETICS', 'INFORMATION NETWORKS',
             'FUSION POWER', 'SOCIAL PSYCH', 'INDUSTRIAL ECONOMICS', 'APPLIED PHYSICS')
    boxes = research.NESTED.FRAME
    result = [element('research-header', 'panel', 'Select Research Goal',
                      bounds(image, (left, top, 988, top + 28), boxes), 'painted-frame'),
              glyph(image, vision, 'research-title', (389, top + 3, 644, top + 27), research.CARD_BLUE,
                    'SELECT RESEARCH GOAL', 'research-header')]
    for index, name in enumerate(names):
        row, col = divmod(index, 4)
        x, y = left + 1 + width * col, top + 30 + height * row
        identity = f'goal-{index}'
        result.extend((element(identity, 'option', name, bounds(image, (x, y, x + width - 3, y + height - 2), boxes),
                               'painted-frame', selected=image.getpixel((x + 5, y + 6)) in {(14, 34, 67), (27, 33, 31)}),
                       glyph(image, vision, identity + '-label', (x + 3, y + 4, x + width - 4, y + 28), research.TEAL,
                             name, identity)))
    return result


def production_offer(image, vision, slot, selection):
    items = [element('dialog', 'dialog', 'Production Chief', bounds(image, (150, 251, 872, 548), {(73, 108, 61)}),
                     'painted-frame'),
             glyph(image, vision, 'title', (350, 260, 674, 281), BLUE, 'PRODUCTION CHIEF', 'dialog')]
    for index, (region, expected) in enumerate(zip(((178, 289, 843, 310), (178, 310, 839, 329)), QUOTES[slot], strict=True)):
        row = research.glyph(image, vision.vision, f'message-{index}', region, BLUE, 'dialog')
        row['label'] = row['label'].replace('SHALL |', 'SHALL I').replace('}', ')')
        if row['label'] != expected:
            raise VisionError(f'Original Production Chief message differs: {row["label"]}')
        items.append(row)
    for identity, caption, top in (('yes', 'YES.', 340), ('no', 'NO.', 362), ('all', 'YES TO ALL.', 384), ('ok', 'OK', 414)):
        if identity != 'ok':
            focused = image.getpixel((700, top + 8)) in research.audio.SELECTED_FACE
            if focused != (identity == selection):
                raise VisionError('Original Production Chief focus has not settled')
            marker = {'selected': focused}
            scope = (183, top + 2, 296, top + 19)
        else:
            marker = {}
            scope = (489, top + 2, 533, top + 19)
        items.append(element(identity, 'option' if marker else 'button', caption,
                             bounds(image, (180, top, 842, top + 22), spatial.CONTROL_FILL),
                             'painted-control', 'dialog', **marker))
        label = research.glyph(image, vision.vision, identity + '-label', scope, BLACK, identity)
        if label['label'] != caption and (caption, label['label']) != ('YES.', 'YOS.'):
            raise VisionError(f'Original Production Chief caption differs: {label["label"]}')
        items.append(dict(label, label=caption))
    return items


def map_paint(image, vision, state):
    items = world.MEASURED.surface(image, state, vision)
    if next(row['label'] for row in items if row['id'] == 'mission-year') != f'MISSION YEAR {2100 + state["world"]["turn"]}':
        raise VisionError('Original two-city mission-year paint has not settled')
    caption, reserve = earlier.hq.map_reserves(image, vision.vision)
    if reserve['amount'] != state['energy']['1']:
        raise VisionError('Original two-city map treasury and native reserve disagree')
    items.append(element('treasury-caption', 'text', caption['label'], caption['bounds'], 'glyph-pixels'))
    items.append(element('treasury', 'text', f'ENERGY: {reserve["amount"]}', reserve['bounds'], 'glyph-pixels'))
    for identity, expected in CITY_NAMES.items():
        if identity not in state['cities']:
            continue
        base = state['cities'][identity]
        x, y = projection.pixel_for((base['x'], base['y']), state['camera'])
        items.append(glyph(image, vision, f'map-city-{identity}', (x - 86, y + 13, x + 86, y + 31), (16, 228, 0), expected))
    return items


def city_paint(image, vision, state, city_id):
    items = [glyph(image, vision, 'city-name', (303, 585, 732, 620), (16, 228, 0), CITY_NAMES[city_id])]
    queue = state['queues'][city_id]
    names = {row['slot']: row['name'] for row in state['designs']}
    active, active_bounds = queue_ui.earlier_queue.NAVAL.coastal.stacked_label(
        image, vision.vision, (9, 637, 135, 669), (53, 61, 115))
    if active != names[queue['current']].upper():
        raise VisionError(f'Original two-city active project paint differs: {active}')
    items.append(element('active-project', 'text', active, active_bounds, 'glyph-pixels', native_id=queue['current']))
    items.append(research.glyph(image, vision.vision, 'turns', (28, 725, 113, 744), (68, 100, 160)))
    for name, search in (('previous-city', (266, 584, 292, 620)), ('next-city', (731, 584, 757, 620))):
        items.append(element(name, 'button', None, bounds(image, search, spatial.CONTROL_FILL | {BLUE}), 'painted-control'))
    for name, search, caption in (('change', (139, 713, 239, 735), (152, 719, 226, 732)),
                                  ('hurry', (139, 735, 239, 757), (152, 739, 226, 754)),
                                  ('queue', (140, 571, 240, 596), (151, 578, 226, 593))):
        items.extend((element(name, 'button', name.upper(), bounds(image, search, spatial.CONTROL_FILL), 'painted-control'),
                      glyph(image, vision, name + '-label', caption, BLACK, name.upper(), name)))
    items.append(element('waiting-queue', 'panel', 'Waiting queue', bounds(image, (139, 570, 242, 713), {city.OUTLINE, city.INSET}),
                         'painted-frame'))
    for index, top in enumerate(range(598, 710, 14)):
        native_id = queue['waiting'][index] if index < len(queue['waiting']) else None
        selected = image.getpixel((150, top)) in two.CITY.SELECTED_TAB
        ink = BLACK if selected else (queue_ui.QUEUE.EMPTY_INK if native_id is None else queue_ui.QUEUE.FILLED_INK)
        name = f'{index + 1}. {names[native_id] if native_id is not None else "Empty Slot"}'
        items.append(element(f'waiting-{index + 1}', 'text', name, bounds(image, (149, top + 2, 235, top + 14), {ink}),
                             'native-item-and-glyphs', 'waiting-queue', native_id=native_id, selected=selected))
    return items


def picker_paint(image, vision, state, screen, city_id):
    items = city_paint(image, vision, state, city_id)
    palette, nav = queue_ui.earlier_queue.PICKER, queue_ui.earlier_queue.NAVAL
    picker = state['picker']
    options = picker['options']
    title_palette = palette.TITLE_COLORS | {(218, 134, 119), (173, 196, 192)}
    for index in range(20):
        identity = f'option-{index}'
        left, top, right, bottom = region = nav.native_cell_region(index)
        option = options[index] if index < len(options) else None
        selected = image.getpixel((left + 5, top + 2)) == palette.FOCUS_COLOR
        if selected != (index == picker['selected_index']):
            raise VisionError('Original two-city production picker native and painted focus disagree')
        items.append(element(identity, 'option', option['label'] if option else None, bounds(image, region, palette.CARD_EDGE),
                             'painted-frame', selected=selected, occupied=option is not None,
                             native_id=option['native_id'] if option else None))
        if option is None:
            continue
        first_line = (left + 3, top + 5, right - 2, top + 22)
        title_ink = title_palette.intersection(color for _, color in image.crop(first_line).getcolors())
        if len(title_ink) != 1:
            raise VisionError(f'Original production cell {index} has no distinct caption ink')
        wrapped = any(word in option['label'].casefold() for word in ('synthmetal garrison', 'headquarters',
                                                                    'merchant exchange', 'hunter-seeker'))
        heading = (left + 3, top + 5, right - 2, top + (30 if wrapped else 22))
        items.append(element(identity + '-title', 'text', option['label'], bounds(image, heading, title_ink),
                             'native-text-and-glyphs', identity))
        details = (left + 2, top + 84, right - 2, bottom - 1)
        items.append(element(identity + '-details', 'text', ' / '.join(option['details']),
                             bounds(image, details, {palette.DETAIL_COLOR}), 'native-text-and-glyphs', identity))
    footer = queue_ui.QUEUE.FOOTER if screen == 'queue' else (
        ('help', (251, 503, 355, 527)), ('workshop', (355, 503, 458, 527)), ('ok', (458, 503, 562, 527)),
        ('reset', (562, 503, 665, 527)), ('cancel', (665, 503, 769, 527)),
    )
    for name, search in footer:
        rect = bounds(image, search, spatial.CONTROL_FILL)
        left, top, right, bottom = rect
        identity = f'picker-{name}'
        items.extend((element(identity, 'button', name.upper(), rect, 'painted-control'),
                      glyph(image, vision, identity + '-label', (left + 4, top + 2, right - 4, bottom - 2), BLACK,
                            name.upper(), identity)))
    return items


def name_dialog(image, vision):
    title = glyph(image, vision, 'founding-title', (365, 260, 657, 281), BLUE,
                  'ENTER A NAME FOR YOUR NEW BASE.', 'founding')
    field_ink = (120, 164, 212)
    name = research.glyph(image, vision.vision, 'city-name', (322, 295, 452, 314), BLACK, 'name-field')
    if name['label'] != 'GARDEN OF PARADISE':
        raise VisionError(f'Original suggested founding name differs: {name["label"]}')
    items = [element('founding', 'dialog', 'Name your new base',
                     bounds(image, (241, 252, 785, 550), {(73, 108, 61)}), 'painted-frame'), title,
             element('name-field', 'textbox', 'Name', bounds(image, (266, 289, 754, 323), {(49, 78, 44)}),
                     'painted-frame', 'founding'),
             glyph(image, vision, 'name-label', (272, 295, 319, 316), field_ink, 'NAME:', 'name-field'),
             element('name-selection', 'selection-highlight', 'Garden of Paradise',
                     bounds(image, (320, 292, 458, 317), {(100, 81, 63)}), 'painted-highlight', 'name-field', selected=True), name]
    for identity, caption, scope, label_scope in (
        ('founding-ok', 'OK', (270, 334, 509, 355), (364, 335, 409, 353)),
        ('founding-cancel', 'CANCEL', (512, 334, 752, 355), (591, 335, 674, 353)),
    ):
        items.extend((element(identity, 'button', caption, bounds(image, scope, spatial.CONTROL_FILL),
                              'painted-control', 'founding'), glyph(image, vision, identity + '-label', label_scope, BLACK,
                                                                  caption, identity)))
    return items


def founding_monument(image, vision, label):
    area = research.monuments_control(image, label)['bounds']
    return [element('monument-control', 'button', label, area, 'painted-control'),
            glyph(image, vision, 'monument-control-label', (885, 750, 965, 767), BLACK, label, 'monument-control')]


def founding_notice(image, vision):
    return [element('founding-notice', 'dialog', 'Chief Librarian',
                    bounds(image, (150, 251, 872, 548), {(73, 108, 61)}), 'painted-frame'),
            glyph(image, vision, 'founding-notice-title', (350, 260, 674, 281), BLUE,
                  'CHIEF LIBRARIAN', 'founding-notice'),
            glyph(image, vision, 'founding-notice-message', (386, 289, 842, 311), BLUE,
                  'GARDEN OF PARADISE FOUNDED IN 2101.', 'founding-notice'),
            element('founding-notice-ok', 'button', 'OK', bounds(image, (180, 420, 842, 443), spatial.CONTROL_FILL),
                    'painted-control', 'founding-notice'),
            glyph(image, vision, 'founding-notice-ok-label', (488, 423, 536, 441), BLACK,
                  'OK', 'founding-notice-ok')]


def prototype(state, slot):
    design, = (row for row in state['designs'] if row['slot'] == slot)
    return design


def check_transition(before, after, stock_slot, replacement, added=False, restored=False):
    world_state, queues, designs = (deepcopy(before[key]) for key in ('world', 'queues', 'designs'))
    if restored:
        old, = (row for row in designs if row['slot'] == stock_slot)
        old['obsolete_for_player'] = False
    else:
        for base in world_state['bases']:
            if base['owner'] != 1:
                continue
            queue = queues[str(base['runtime_id'])]
            if queue['current'] == stock_slot:
                base['project_id'] = queue['current'] = replacement
            queue['waiting'] = [replacement if slot == stock_slot else slot for slot in queue['waiting']]
    if added:
        old, = (row for row in designs if row['slot'] == GATLING)
        new = dict(old, slot=SQUAD, name='Gatling Squad', reactor_id=2, stored_cost=3)
        old['obsolete_for_player'] = True
        designs.append(new)
        designs.sort(key=lambda row: row['slot'])
    if (after['world'] != world_state or after['designs'] != designs or after['queues'] != queues or
            any(after[key] != before[key] for key in ('cities', 'native_minerals', 'energy', 'camera', 'selection', 'editor'))):
        raise ProtocolError('Original Fusion production reply altered more than the verified projects and roster')


def capture(args, case, directory):
    fixture = case['input']
    if (fixture['starting_technologies'] != ['Algor', 'Super', 'Indust'] or fixture['faction_research_bonus_per_base'] != 12
            or tuple(fixture['home_tile']) != HOME or tuple(fixture['garden_tile']) != GARDEN or fixture['seed'] != 1):
        raise ProtocolError('Original two-city Fusion trace requires the declared scenario')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError('Original two-city Fusion trace needs 4 GiB of disposable scratch')
    all_choice = fixture['production_reply'] == 'yes-to-all'
    with ExitStack() as close:
        observer = fusion.STARTUP.base.FactionVision()
        close.callback(observer.vision.close)
        vision = SHARED.pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = fusion.STARTUP.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = prepare_source(driver, fixture)
        research.setup(driver, observer, vision, directory, fixture['seed'])
        opening = native(driver)
        stock_recipes = (
            {'slot': SYNTHMETAL, 'name': 'Synthmetal Garrison', 'chassis_id': 0, 'weapon_id': 0, 'armor_id': 1,
             'reactor_id': 1, 'ability_flags': 0, 'stored_cost': 2, 'obsolete_for_player': False, 'prototyped': True},
            {'slot': GATLING, 'name': 'Gatling Infantry', 'chassis_id': 0, 'weapon_id': 3, 'armor_id': 1,
             'reactor_id': 1, 'ability_flags': 0, 'stored_cost': 4, 'obsolete_for_player': False, 'prototyped': True},
        )
        if [row for row in opening['designs'] if 64 <= row['slot'] < 128] != list(stock_recipes):
            raise ProtocolError('Original two-city Fusion opening designs differ')
        trace = []
        fielded = False

        def point(phase, screen, painter, modal=0, year=1, city_id=None):
            frame = directory / f'{phase}.png'
            deadline = time.monotonic() + 30
            prior, failure = None, None
            while time.monotonic() < deadline:
                try:
                    driver.snapshot(frame)
                    state = native(driver, city_id if screen in ('queue', 'change') else None)
                    players = state['world']['players']
                    if (state['modal'] != modal or state['world']['turn'] != year or
                            [player['id'] for player in players] != list(range(1, 8)) or
                            players[0]['owned_tech_ids'] != (FUSION_TECHS if year == 5 else START_TECHS)):
                        raise VisionError('Original two-city Fusion year, modal or technology ownership has not settled')
                    if fielded:
                        actor = state['world']['units'][GATLING_ACTOR]
                        if tuple(actor[key] for key in ('runtime_id', 'owner', 'x', 'y', 'home_base_id', 'prototype_id', 'damage')) != (
                                GATLING_ACTOR, 1, *HOME, 0, GATLING, 0):
                            raise ProtocolError('Original fielded Fission actor moved, upgraded or took damage')
                    with vision.Image.open(frame) as source:
                        image = source.convert('RGB')
                        if list(image.size) != SIZE:
                            raise ProtocolError('Original two-city Fusion viewport differs')
                        positions = {'home_viewport_point': projection.pixel_for(HOME, state['camera'])}
                        if '7' in state['cities']:
                            positions['garden_viewport_point'] = projection.pixel_for(GARDEN, state['camera'])
                        row = {'phase': phase, 'screen': screen, **state, 'viewport_size': SIZE,
                               'pixel_origin_xy': state['camera'][5:7], **positions,
                               'locations': SHARED.trance.layout(image, painter(image, state))}
                        if city_id is not None:
                            row['displayed_city'] = city_id
                    if row == prior:
                        trace.append(row)
                        (directory / 'fusion-all-progress.json').write_text(json.dumps(trace, indent=2) + '\n')
                        return row
                    prior = row
                except (ProtocolError, VisionError, ValueError) as error:
                    prior, failure = None, error
                time.sleep(.25)
            raise ProtocolError(f'Original two-city Fusion {phase} did not settle: {failure}')

        def send(control):
            controls.send(driver, control)

        def city_screen(phase, screen, identity):
            paint = (lambda image, state: city_paint(image, vision, state, identity)) if screen == 'city' else (
                lambda image, state: picker_paint(image, vision, state, screen, identity))
            return point(phase, screen, paint, modal=int(screen != 'city'), city_id=identity)

        def observe_map(phase, year=1):
            return point(phase, 'map', lambda image, state: map_paint(image, vision, state), year=year)

        send('ctrl+p')
        send((428, 292))
        send((428, 172))
        prefs = point('configured-preferences', 'preferences', lambda im, _st: research.preferences_layout(im, vision.vision), modal=1)
        settings = {row['label']: row['selected'] for row in prefs['locations']['elements'] if row['role'] == 'checkbox'}
        if not (settings[research.AUTO_DESIGN] and settings[research.AUTO_PRUNE] and settings['PAUSE AT END OF TURN.']
                and not settings['TUTORIAL MESSAGES.']):
            raise ProtocolError('Original two-city Fusion preferences differ')
        send((300, 496))
        send('shift+r')
        point('research-goals', 'research', lambda im, _st: goals(im, vision), modal=1)
        send((154, 510))
        start = observe_map('set-fusion-goal')
        if start['world']['players'][0]['research_target'] != 10:
            raise ProtocolError('Original two-city route failed to set Fusion Power as its research target')
        send('ctrl+k')
        point('editor-warning', 'editor', lambda im, _st: SHARED.editor_warning(im, vision, 0)['elements'], modal=1)
        send((229, 373))
        point('editor-focus-yes', 'editor', lambda im, _st: SHARED.editor_warning(im, vision, 1)['elements'], modal=1)
        send((510, 402))
        SHARED.original.stable(driver, vision, directory / 'editor-on.png', 20, 1)
        if native(driver)['editor'] != {'active': True, 'used': True}:
            raise ProtocolError('Original two-city Fusion editor is inactive')
        gatling, _ = repair.place_unit(driver, vision, directory, 'gatling', start['world'], GATLING,
                                       'GATLING INFANTRY', GATLING_ACTOR)
        fielded = True
        send((24, 538))
        send('ctrl+k')
        send('v')
        send((719, 311))
        send('ctrl+k')
        found_native = native(driver)
        if found_native['camera'][1:3] != list(GARDEN) or not found_native['editor']['active']:
            raise ProtocolError('Original city founding location and editor state differ')
        founder_menu = world.ORIGINAL.clean.open_create(driver, vision, directory, 'founder')
        send((839, 299))
        send((839, 299))
        point('founder-picker', 'editor', lambda im, _st: repair.unit_chooser(im, vision)['elements'], modal=1)
        send((241, 277))
        point('focus-colony-pod', 'editor', lambda im, _st: repair.unit_chooser(im, vision, 'COLONY POD')['elements'], modal=1)
        send((654, 520))
        placed = observe_map('place-colony-pod')
        if placed['selection'] != {'mode': 0, 'unit_runtime_id': FOUNDER_ACTOR}:
            raise ProtocolError('Original placed Colony Pod was not the selected map actor')
        send('v')
        active = observe_map('activate-colony-pod')
        if active['selection'] != {'mode': 1, 'unit_runtime_id': FOUNDER_ACTOR}:
            raise ProtocolError('Original Colony Pod did not become the active actor')
        send('b')
        found = point('name-garden', 'founding', lambda im, _st: name_dialog(im, vision), modal=1)
        founder = found['world']['units'][FOUNDER_ACTOR]
        if tuple(founder[key] for key in ('runtime_id', 'owner', 'x', 'y', 'prototype_id')) != (FOUNDER_ACTOR, 1, *GARDEN, 0):
            raise ProtocolError('Original founding dialog does not have the selected native Colony Pod')
        send('Return')
        point('garden-milestone', 'monument', lambda im, _st: founding_monument(im, vision, 'BACK'), modal=1)
        driver.click(926, 758)
        point('garden-gallery', 'monument', lambda im, _st: founding_monument(im, vision, 'CLOSE'), modal=1)
        driver.click(926, 758)
        point('garden-founding-notice', 'notice', lambda im, _st: founding_notice(im, vision), modal=1)
        send((510, 432))
        garden = city_screen('open-garden', 'city', '7')
        if garden['cities']['7'] != {'name': 'Garden of Paradise', 'x': GARDEN[0], 'y': GARDEN[1], 'owner': 1, 'stock': 10}:
            raise ProtocolError('Original Garden of Paradise was not founded as expected')
        if len(garden['world']['units']) != len(found['world']['units']) - 1:
            raise ProtocolError('Original Construct Base did not consume its verified Colony Pod')
        send((188, 584))
        city_screen('open-garden-queue', 'queue', '7')
        for phase, option in (('synthmetal', (378, 107)), ('gatling', (240, 108))):
            send(option)
            city_screen(f'garden-focus-{phase}', 'queue', '7')
            send((562, 515))
            city_screen(f'garden-insert-{phase}', 'queue', '7')
        send((357, 515))
        city_screen('store-garden-queue', 'city', '7')
        send((278, 599))
        city_screen('open-gaia', 'city', '0')
        send((189, 723))
        city_screen('open-gaia-change', 'change', '0')
        send((240, 108))
        city_screen('gaia-focus-gatling-project', 'change', '0')
        send((512, 515))
        city_screen('gaia-commit-gatling-project', 'city', '0')
        send((188, 584))
        city_screen('open-gaia-queue', 'queue', '0')
        for phase, option in (('gatling', (240, 108)), ('synthmetal', (378, 107))):
            send(option)
            city_screen(f'gaia-focus-{phase}', 'queue', '0')
            send((562, 515))
            city_screen(f'gaia-insert-{phase}', 'queue', '0')
        send((357, 515))
        queued = city_screen('store-gaia-queue', 'city', '0')
        if {identity: queued['queues'][identity] for identity in CROSSED} != CROSSED:
            raise ProtocolError('Original two-city fixture did not store its crossed projects and queues')
        send('Escape')
        observe_map('leave-city-to-map')
        send('ctrl+k')
        ready = observe_map('disable-editor')
        if ready['editor']['active']:
            raise ProtocolError('Original Scenario Editor remains active before normal turns')
        send('h')
        observe_map('hold-first-field-unit')
        send('h')
        held = observe_map('hold-fielded-units')
        if held['editor']['active'] or [actor['order_code'] for actor in held['world']['units'] if actor['owner'] == 1] != [2, 2]:
            raise ProtocolError('Original two-city research must proceed with editor off and both units on Hold')
        for year in (2, 3, 4):
            send((890, 584))
            phase = observe_map(f'research-210{year}', year)
            if (phase['world']['players'][0]['research_target'] != 10 or
                    {identity: phase['queues'][identity] for identity in CROSSED} != CROSSED):
                raise ProtocolError('Original two-city pre-discovery target or queue changed unexpectedly')

        def offer(phase, slot, selection):
            return point(phase, 'offer', lambda im, _st: production_offer(im, vision, slot, selection), modal=1, year=5)

        send((890, 584))
        before = offer('synthmetal-offer', SYNTHMETAL, 'yes')
        starter = prototype(before, SYNTHMETAL)
        sentinel = prototype(before, SENTINELS)
        if ({identity: before['queues'][identity] for identity in CROSSED} != CROSSED or
                starter != dict(stock_recipes[0], obsolete_for_player=True) or
                sentinel != dict(stock_recipes[0], slot=SENTINELS, name='Synthmetal Sentinels', reactor_id=2, stored_cost=3) or
                prototype(before, GATLING) != stock_recipes[1] or any(row['slot'] == SQUAD for row in before['designs'])):
            raise ProtocolError('Original first offer has a different native allocation or queue state')
        if all_choice:
            send('Down')
            offer('focus-no-first-offer', SYNTHMETAL, 'no')
            send('Down')
            focused = offer('focus-yes-to-all', SYNTHMETAL, 'all')
            if any(focused[key] != before[key] for key in ('world', 'designs', 'queues', 'energy', 'cities')):
                raise ProtocolError('Original Yes to ALL focus changed state without confirmation')
        send('Return')
        second = offer('gatling-offer', GATLING, 'yes')
        check_transition(before, second, SYNTHMETAL, SENTINELS, added=True)
        send('Down')
        offer('focus-no-second-offer', GATLING, 'no')
        send('Return')
        after = point('chief-engineer', 'notice', lambda im, _st: earlier.dialog(im, vision, 'chief'), modal=1, year=5)
        check_transition(second, after, GATLING, SQUAD, restored=True)
        send('Return')
        report = point('fusion-breakthrough', 'breakthrough', lambda im, _st: earlier.breakthrough(im, vision), modal=1, year=5)
        if any(report[key] != after[key] for key in ('world', 'designs', 'queues', 'cities', 'native_minerals', 'energy')):
            raise ProtocolError('Original Fusion notice acknowledgment changed state before the breakthrough report')
        output = {'opening': opening, 'gatling_placement': gatling, 'founder_menu': founder_menu, 'trace': trace}
        metadata = dict(driver.metadata, **sources, contract=case['algorithm'], adapter_sha256=fingerprint(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        (directory / 'completed-case.json').write_text(json.dumps({'case': case, 'reference': metadata,
                                                                  'output': output}, indent=2) + '\n')
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original two-city Fusion request')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    reference, results = None, []
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=f'{case["id"]}-', dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError('Original two-city Fusion runtime differs between cases')
        reference = metadata
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    if fingerprint() != initial:
        raise ProtocolError('Original two-city Fusion recorder inputs changed during capture')
    write_response(reference, results)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original two-city Fusion test failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
