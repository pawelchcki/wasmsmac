#!/usr/bin/env python3
"""Measure the original compact Classic first Sky Hydroponics Lab launch."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_secret_project_completion_viewport_original as completion
from ui import classic_scenario_technology_original as technology
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-sky-hydroponics-launch-viewport.json'
project, first, CLASSIC = completion.project, completion.first, completion.CLASSIC
Paint, paint, hud, editor_view, native = completion.Paint, completion.paint, completion.hud, completion.editor_view, completion.native
startup, travel, links = completion.startup, completion.travel, completion.links
LAB = 'Sky Hydroponics Lab'
LAB_ID = -34
BUNKER = first.BUNKER_SLOT
AERO = 'AEROSPACE COMPLEX'
TECH = 'ORBITAL SPACEFLIGHT'
FACTIONS = ('GAIANS', 'HIVE', 'UNIVERSITY', 'MORGANITES', 'SPARTANS', 'BELIEVERS', 'PEACEKEEPERS')
FACTION_INKS = ((16, 228, 0), (0, 97, 235), (216, 224, 235), (255, 255, 0), (137, 166, 166),
                 (224, 156, 28), (164, 176, 232))
TECH_TARGET_PAGE = ('NANOMETALLURGY', 'NANOMINIATURIZATION', 'NEURAL GRAFTING', 'NONLINEAR MATHEMATICS',
                    'OPTICAL COMPUTERS', TECH, 'ORGANIC SUPERLUBRICANT', 'PHOTON/WAVE MECHANICS',
                    'PLANETARY ECONOMICS', 'PLANETARY NETWORKS', 'POLYMORPHIC SOFTWARE', 'PRE-SENTIENT ALGORITHMS')
TECH_DISCOVERED_PAGE = ('INTELLECTUAL INTEGRITY', 'MATTER COMPRESSION', 'MATTER EDITATION', 'MATTER TRANSMISSION',
                        'MIND/MACHINE INTERFACE', 'MONOPOLE MAGNETS', *TECH_TARGET_PAGE[:6])
FACILITIES_PAGE = ('PUNISHMENT SPHERE', 'HAB COMPLEX', 'HABITATION DOME', 'PRESSURE DOME', 'COMMAND CENTER',
                   'NAVAL YARD', AERO, 'BIOENHANCEMENT CENTER', 'CENTAURI PRESERVE', 'TEMPLE OF PLANET', 'PSI GATE')
INSTALLED_PAGE = ('NANOHOSPITAL', 'ROBOTIC ASSEMBLY PLANT', 'NANOREPLICATOR', 'QUANTUM CONVERTER',
                  'GENEJACK FACTORY', *FACILITIES_PAGE[:7])
PICKER = ('IMPACT ROVER', 'CONVENTIONAL MISSILE', 'IMPACT SQUAD', 'SYNTHMETAL GARRISON', 'SCOUT ROVER',
          'SCOUT PATROL', 'FISSION PLANET BUSTER', 'COLONY POD', '(RELOCATE) HEADQUARTERS', 'RECYCLING TANKS',
          'NETWORK NODE', 'COMMAND CENTER', LAB.upper(), 'STOCKPILE ENERGY')


def fingerprint():
    digest = sha256(completion.fingerprint().encode() + technology.fingerprint().encode())
    for path in (Path(__file__), CASES, first.PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def list_panel(image, ocr, kind, page, target=None, status=None, focus=None):
    p = Paint(image, ocr)
    title = 'EDIT TECHNOLOGIES (SPARTANS)' if kind == 'tech' else 'EDIT FACILITIES (BUNKER 118)'
    p.frame('inventory', 'Original editor inventory', (133, 149, 667, 448), colors={first.editor.OUTLINE})
    p.text('title', title, (247, 155, 553, 181), parent='inventory')
    for index, name in enumerate(page):
        y = 188 + index * 19
        active = image.getpixel((517, y + 7)) in first.editor.SELECTED
        if focus is not None and active != (index == focus):
            raise VisionError(f'Original {kind} inventory focus differs in row {index}')
        key = f'row-{index}'
        p.add(key, 'option', name, (138, y, 639, y + 16), first.editor.SELECTED if active else first.editor.NORMAL,
              'painted-selection', 'inventory', selected=active)
        if name == target:
            p.text(key + '-label', name, (142, y + 2, 447, y + 16), first.editor.BLACK, key,
                   alternates=('IRBITAL SPACEFLIGHT',))
            p.text(key + '-status', status, (548, y + 2, 637, y + 15), first.editor.BLACK, key)
        else:
            p.text(key + '-label', name, (143, y + 2, 448, y + 16), first.editor.BLACK, key, verify=False)
    bands = links.paint.color_bands(image, (637, 185, 660, 419), technology.SCROLL)
    if len(bands) != 3:
        raise VisionError('Original editor inventory scrollbar paint differs')
    for identity, area in zip(('scroll-up', 'scroll-thumb', 'scroll-down'), bands, strict=True):
        p.put(identity, 'indicator' if identity == 'scroll-thumb' else 'button', identity, area,
              'painted-control', 'inventory')
    buttons = (('player', 'PLAYER', 139, 313), ('toggle', 'TOGGLE', 313, 487), ('done', 'DONE', 487, 661))
    if kind == 'facilities':
        buttons = (('toggle', 'TOGGLE', 137, 398), ('done', 'DONE', 400, 661))
    for key, label, left, right in buttons:
        p.button(key, label, (left, 420, right, 448), 'inventory')
    return {**p.location(), 'target': target, 'status': status}


def breakthrough(image, ocr):
    p = Paint(image, ocr)
    p.frame('research', 'Original research breakthrough', (129, 10, 670, 593), colors={first.editor.OUTLINE})
    p.text('title', 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', (195, 15, 606, 38), (104, 140, 196), 'research')
    p.text('technology', TECH, (247, 44, 550, 96), (173, 196, 192), 'research')
    p.text('unlocked-lab', LAB.upper(), (138, 282, 286, 308), (104, 140, 196), 'research')
    p.button('ok', 'OK', (136, 561, 663, 588), 'research')
    return p.location()


def city(image, ocr, base, mode):
    view = first.facilities.CYCLE.city_view(image, ocr, {**base, 'project_name': None}, 'RESOURCE')
    p = Paint(image, ocr)
    p.text('aerospace', AERO, (599, 58, 717, 77), (59, 111, 128), 'facilities')
    after = mode == 'launched'
    p.text('nutrients-intake', '004 - 002' if after else '003 - 002', (339, 263, 399, 282),
           (116, 156, 56), 'resources')
    p.text('nutrients-surplus', '+002' if after else '+001', (608, 264, 655, 281), (184, 192, 96),
           'resources', alternates=('>+002', '>+001'))
    p.button('change-production', 'CHANGE', (136, 545, 239, 567), 'production')
    if not after:
        p.button('edit-base', 'EDIT BASE', (605, 228, 732, 254))
    if mode == 'stock':
        p.text('production-name', 'SCOUT PATROL', (15, 467, 129, 491), (53, 61, 115), 'production')
    elif after:
        p.text('production-first-line', 'SYNTHMETAL', (13, 469, 130, 486), (53, 61, 115), 'production')
        p.text('production-second-line', 'GARRISON', (13, 486, 130, 500), (53, 61, 115), 'production')
    else:
        for index, (word, top, bottom) in enumerate((('SKY', 469, 485), ('HYDROPONICS', 486, 500), ('LAB', 501, 515))):
            p.text(f'production-line-{index}', word, (14, top, 129, bottom), (235, 235, 235), 'production')
    turns = {'stock': 9, 'production': 108, 'threshold': 1, 'launched': 18}[mode]
    p.text('turns', f'TURNS: {turns}', (21, 558, 118, 581), (68, 100, 160), 'production')
    for index, y in enumerate(range(435, 531, 12)):
        p.add(f'queue-{index}', 'row', 'Empty production queue row', (144, y, 237, y + 11),
              {(36, 91, 110)}, 'painted-queue', 'production')
    return {**view, 'elements': view['elements'] + p.elements, 'forecast_turns': turns,
            'nutrients': {'intake': 4 if after else 3, 'consumed': 2, 'surplus': 2 if after else 1}}


def choose_project(image, ocr, selected):
    p = Paint(image, ocr)
    picker = project.picker
    title_ink = picker.TITLE_COLORS | {(218, 134, 119)}
    for index in range(15):
        x, y = 62 + 135 * (index % 5), 5 + 108 * (index // 5)
        key = f'card-{index}'
        label = PICKER[index] if index < len(PICKER) else 'Empty production card'
        cell = (x, y, x + 134, y + 107)
        p.add(key, 'option' if index < len(PICKER) else 'cell', label, cell,
              picker.CARD_EDGE, 'painted-frame', selected=index == selected)
        if (image.getpixel((x + 5, y)) == picker.FOCUS_COLOR) != (index == selected):
            raise VisionError(f'Original orbital production focus differs at {label}')
        if index < len(PICKER):
            p.add(key + '-text', 'text', label, (x + 2, y + 3, x + 133, y + 32), title_ink, 'glyph-pixels', key)
            p.add(key + '-details', 'text', label + ' details', (x + 2, y + 80, x + 132, y + 105),
                  {picker.DETAIL_COLOR}, 'glyph-pixels', key)
        if index == selected:
            p.add('focus', 'selection', 'Selected production card outline', cell, {picker.FOCUS_COLOR},
                  'painted-selection', key)
    p.text('lab-title', LAB.upper(), (333, 224, 463, 242), (232, 212, 140), 'card-12')
    for key, label, left, right in (
        ('help', 'HELP', 139, 244), ('workshop', 'WORKSHOP', 244, 349), ('ok', 'OK', 349, 454),
        ('reset', 'RESET', 454, 558), ('cancel', 'CANCEL', 558, 658),
    ):
        p.button(key, label, (left, 329, right, 355), alternates=('RESETI',) if key == 'reset' else ())
    return {**p.location(), 'selected_project': PICKER[selected]}


def date_energy(p, year, energy):
    p.text('year', f'MISSION YEAR {year}', (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text('energy', f'ENERGY: {energy}', (560, 573, 675, 589), hud.TEAL_TEXT,
           alternates=(f'ENEROY: {energy}',))


def overview(image, ocr, launched):
    p = Paint(image, ocr)
    date_energy(p, 2170 if launched else 2169, 90 if launched else 91)
    p.frame('overview', 'World overview pane', (554, 431, 798, 554), colors={(73, 108, 61)})
    area = (556, 450, 794, 553)
    pixels = tuple(image.crop(area).getdata())
    counts = {}
    for key, name, color in (('land', 'Overview land paint', (80, 65, 51)), ('water', 'Overview water paint', (14, 37, 75))):
        counts[key] = pixels.count(color)
        p.add(key, 'image', name, area, {color}, 'painted-map-pixels', 'overview')
    if counts != ({'land': 859, 'water': 14542} if launched else {'land': 634, 'water': 368}):
        raise VisionError(f'Original compact overview terrain paint differs: {counts}')
    if launched:
        p.text('build-1', 'GOVERNOR OF BUNKER 118 BUILDS SKY', (290, 415, 507, 433), (60, 148, 124))
        p.text('build-2', 'HYDROPONICS LAB.', (291, 431, 392, 447), (60, 148, 124))
    else:
        travel.end_button(p)
    return {**p.location(), 'overview_color_pixels': counts}


def notice(image, ocr, build, proceed=False):
    p = Paint(image, ocr)
    frame = 'notice'
    p.frame(frame, 'Original first satellite notice' if not build else 'Original city build notice', (140, 86, 657, 324),
            colors={first.editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (294, 91, 516, 116), parent=frame)
    p.frame('body', 'Operations Director text pane', (348, 118, 650, 237), frame, {first.editor.OUTLINE})
    fragments = {0: 'GOVERNOR OF BUNKER 118 BUILDS SKY HYDROPONICS', 1: 'LAB'} if build else {
        0: 'LAUNCH OF OUR FIRST SATELLITE ALLOWS US TO MAP', 1: 'REMAINING UNEXPLORED PORTIONS OF PLANET',
    }
    p.lines('Orbital message', (350, 118, 649, 235), 2, 'body', fragments)
    art = project.picker.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('portrait', 'image', 'Operations Director illustration', art, 'painted-art', frame)
    if build:
        p.option('zoom', 'ZOOM TO BASE CONTROL', (150, 247, 647, 270), not proceed, frame, label_right=408)
        p.option('proceed', 'PROCEED', (150, 269, 647, 292), proceed, frame, label_right=354)
        p.button('suppress-popup', "DON'T SHOW AS POPUP", (149, 295, 399, 323), frame)
        p.button('ok', 'OK', (400, 295, 649, 323), frame)
    else:
        p.button('ok', 'OK', (149, 248, 649, 275), frame)
        date_energy(p, 2170, 91)
    return {**p.location(), 'selected': ('proceed' if proceed else 'zoom') if build else None}


def satellite_report(image, ocr, launched):
    p = Paint(image, ocr)
    blue, grey = (104, 140, 196), (128, 128, 128)
    frame = completion.reports.hq.FRAME
    p.frame('header', 'Satellite Survey title pane', (76, 17, 724, 42), colors=frame)
    p.frame('satellite-table', 'Satellite Summary table', (76, 62, 724, 335), colors=frame)
    p.text('title', 'SPARTAN SATELLITE SURVEY', (289, 18, 526, 39), blue, 'header')
    for key, label, left, right, selected in (
        ('summary-tab', 'SATELLITE SUMMARY', 80, 399, True),
        ('attack-tab', 'ORBITAL ATTACK VIEW', 401, 722, False),
    ):
        fill = first.editor.SELECTED if selected else first.editor.NORMAL
        if image.getpixel((left + 15, 50)) not in fill:
            raise VisionError('Original Satellite Summary tab selection differs')
        p.add(key, 'tab', label, (left, 39, right, 62), fill, 'painted-selection', selected=selected)
        p.text(key + '-label', label, (left + 55, 44, right - 55, 57), first.editor.BLACK, key)
    for key, name, center in (
        ('hydroponics', 'SKY HYDROPONICS', 346), ('nessus', 'NESSUS MINING', 452),
        ('energy-transmitter', 'ORBITAL POWER', 558), ('defense', 'ORBITAL DEFENSE', 664),
    ):
        p.text(key, name, (center - 58, 68, center + 56, 83), (255, 255, 255), 'satellite-table')
    rows = []
    for index, (name, ink) in enumerate(zip(FACTIONS, FACTION_INKS, strict=True)):
        y = 100 + index * 26
        key = f'faction-{index + 1}'
        p.text(key, name, (72, y + 1, 231, y + 16), ink, 'satellite-table')
        row = {'slot': index + 1, 'faction': name, 'satellites': {}}
        for column, center in zip(('hydroponics', 'nessus', 'transmitter', 'defense'), (346, 452, 558, 664), strict=True):
            value = '0/0' if column == 'defense' else '1' if (launched and index == 4 and column == 'hydroponics') else '0'
            region = (center - 16, y + 1, center + 16, y + 18)
            color = (116, 156, 56) if value == '1' else grey
            pixels = sum(rgb == color for rgb in image.crop(region).getdata())
            if pixels != {'0': 22, '1': 15, '0/0': 53}[value]:
                raise VisionError(f'Original Satellite Summary {name} {column} glyph paint differs')
            p.text(f'{key}-{column}', value, region, color, key, verify=column != 'defense')
            row['satellites'][column] = value
        rows.append(row)
    for key, label, band in (
        ('description', 'Orbital production description pane', (3, 395, 244, 594)),
        ('summary', 'Spartan Satellite Survey summary pane', (255, 416, 544, 518)),
        ('defense-help', 'Orbital defense description pane', (552, 397, 797, 554)),
    ):
        p.frame(key, label, band, colors=frame)
    for key, x1, x2 in (('description', 12, 240), ('defense-help', 563, 791)):
        for index, band in enumerate(links.bands(image, (x1, 405, x2, 544), {blue}, key), 1):
            p.put(f'{key}-line-{index}', 'text', band['label'], band['bounds'], 'glyph-pixels', key)
    p.button('datalinks', 'DATALINKS', (150, 336, 400, 364))
    p.button('close', 'CLOSE', (401, 336, 651, 364))
    return {**p.location(), 'report_icons': links.classic.icons(image, 4), 'satellite_rows': rows,
            'selected_tab': 'SATELLITE SUMMARY'}


def read_world(driver, initial):
    with closing(native.ClassicMemory(driver)) as memory:
        fields = (native.MAP_WIDTH, native.MAP_HEIGHT, native.BASE_COUNT, native.UNIT_COUNT, native.MAP_POINTER)
        header = tuple(memory.word(field) for field in fields)
        width, height, base_count, unit_count, pointer = header
        if (width, height, base_count, unit_count) != (48, 48, 6, 9) or not pointer:
            raise ProtocolError('Original orbital fixture dimensions or actor count differs')

        def place(raw):
            x, y = struct.unpack_from('<hh', raw)
            return {'x': x, 'y': y, 'tile_offset_bytes': native.tile_offset(x, y, width, height)}

        def design_name(design):
            if not 0 <= design < 512:
                raise ProtocolError('Original orbital unit design is outside the verified Classic table')
            label = memory.image(native.PROTOTYPE_TABLE + native.PROTOTYPE_STRIDE * design, 32)
            return native.name(label) if label[0] else None

        units, bases, facilities = [], [], []
        for slot in range(unit_count):
            raw = memory.image(native.UNIT_TABLE + native.UNIT_STRIDE * slot, native.UNIT_STRIDE)
            design = struct.unpack_from('<h', raw, 10)[0]
            units.append({'slot': slot, **place(raw), 'owner': raw[14], 'prototype_name': design_name(design),
                          'design': design, 'home_slot': struct.unpack_from('<h', raw, 46)[0],
                          'damage': raw[16], 'order': raw[17], 'moves_spent': raw[40]})
        for slot in range(base_count):
            raw = memory.image(native.BASE_TABLE + native.BASE_STRIDE * slot, native.BASE_STRIDE)
            minerals, waiting, project_id = (struct.unpack_from('<i', raw, offset)[0] for offset in (64, 76, 80))
            name = LAB if (slot, project_id) == (BUNKER, LAB_ID) else design_name(project_id)
            bases.append({'slot': slot, **place(raw), 'name': native.name(raw[19:43]), 'owner': raw[4],
                          'population': raw[6], 'project': project_id, 'project_name': name, 'minerals': minerals,
                          'waiting_count': waiting,
                          'supported_unit_slots': [u['slot'] for u in units if u['home_slot'] == slot]})
            facilities.append(list(raw[140:148]))
        focus_tiles = []
        for point in initial['focus_tiles']:
            flags = struct.unpack('<I', memory.read(pointer + point['tile_offset_bytes'] + 8, 4))[0]
            focus_tiles.append({**point, 'has_base': bool(flags & native.BASE_PRESENT),
                                'has_unit': bool(flags & native.UNIT_PRESENT)})
        if header != tuple(memory.word(field) for field in fields):
            raise ProtocolError('Original orbital world moved during native readback')
    players = [{'slot': slot, 'base_slots': [b['slot'] for b in bases if b['owner'] == slot],
                'unit_slots': [u['slot'] for u in units if u['owner'] == slot]} for slot in range(1, 8)]
    world = {'map_dimensions': [width, height], 'bases': bases, 'units': units, 'players': players,
             'native_unit_slots': [u['slot'] for u in units if u['owner'] == 0], 'focus_tiles': focus_tiles}
    waypoints, tiles = travel.native_observe(driver, world, first.TRACK)
    return world, waypoints, tiles, facilities


def seed_turn(driver, folder, frozen, seed):
    receipt = folder / 'rng-fixture-input.json'
    pythonw = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']).resolve() / 'pythonw.exe'
    rng = travel.seeded.rng
    before = read_world(driver, frozen)
    subprocess.run([str(driver.wine), str(pythonw), rng.win_path(travel.SEED_HELPER), rng.win_path(receipt), str(seed)],
                   env=driver.env, stdout=driver.log, stderr=driver.log, check=True, timeout=20)
    result = read_json(receipt)
    if result['seed'] != seed or result['readback'] != {'crt': seed, 'game': seed} or read_world(driver, frozen) != before:
        raise ProtocolError('Original orbital RNG inputs or unchanged world did not read back')
    return {'seed': seed, 'checkpoint': 'end-turn-confirmed', 'readback': result['readback']}


def turned(staged):
    launched = deepcopy(staged)
    for base, stock in zip(launched['bases'], (25, 2, 7, 0, 2, 0), strict=True):
        base['minerals'] = stock
    for slot in (4, 5):
        launched['bases'][slot].update(project=0, project_name='Colony Pod')
    launched['units'][2]['moves_spent'] = 0
    for slot in (3, 4):
        launched['units'][slot].update(moves_spent=3, order=2)
    launched['units'][5].update(x=27, y=17, moves_spent=9, tile_offset_bytes=native.tile_offset(27, 17, 48, 48))
    launched['focus_tiles'][2]['has_unit'] = False
    after = deepcopy(launched)
    after['bases'][BUNKER].update(project=320, project_name='Synthmetal Garrison')
    return launched, after


def route(driver, ocr, folder, initial, frozen, spec):
    trace = []
    _, _, _, masks = read_world(driver, initial)
    installed = deepcopy(masks)
    if masks[BUNKER][3] & 0x20:
        raise ProtocolError('Original orbital fixture already has an Aerospace Complex')
    installed[BUNKER][3] |= 0x20
    researched = deepcopy(initial)

    def observe(phase, reader, *args, expected=initial, aero=False, publish=True, grant=False):
        layout = startup.settled(driver, ocr, folder, phase, reader, *args)
        world, waypoints, tiles, actual = read_world(driver, initial)
        (folder / f'{phase}-private-world.json').write_text(canonical(world) + '\n')
        (folder / f'{phase}-private-facilities.json').write_text(canonical(actual) + '\n')
        if grant:
            researched['bases'][0]['project_name'] = world['bases'][0]['project_name']
            expected = researched
        if world != expected or actual != (installed if aero else masks):
            raise ProtocolError(f'Original orbital world or facility bytes differ at {phase}')
        if publish:
            trace.append({'id': phase, 'locations': layout, 'world': world, 'waypoints': waypoints, 'tiles': tiles,
                          'aerospace_by_city': [bool(row[3] & 0x20) for row in actual]})
        return layout

    def click(layout, identity):
        entry, = (row for row in layout['elements'] if row['id'] == identity)
        startup.click(driver, entry['bounds'])

    def scenario(phase, enabled):
        root = observe(phase + '-root', editor_view.root_menu, publish=False)
        entry, = (row for row in root['headers'] if row['label'] == 'SCENARIO')
        startup.click(driver, entry['bounds'])
        return observe(phase, editor_view.scenario_menu, ocr, editor_view.reference_menu(), enabled, publish=False)

    def scroll_pages(count):
        for _ in range(count):
            driver.click(649, 375)
            time.sleep(.15)

    def base_menu(image):
        return {'elements': first.facilities.editor.edit_base_menu(image, ocr)}

    def hq_report(phase, expected):
        click(start, 'menu')
        root = observe(phase + '-hq-root', links.classic.read_menu, False, expected=expected, aero=True, publish=False)
        hq, = (row for row in root['headers'] if row['label'] == 'HQ')
        startup.click(driver, hq['bounds'])
        menu = observe(phase + '-hq-menu', links.classic.read_menu, True, expected=expected, aero=True, publish=False)
        startup.click(driver, menu['child']['rows'][11]['bounds'])

    start = observe('loaded-map', first.explore.baseline.map_view, ocr, False, publish=False)
    if start != frozen['locations']:
        raise ProtocolError('Original orbital launch requires the frozen Conquer map')
    click(start, 'menu')
    disabled = scenario('scenario-disabled', False)
    click(disabled, 'row-0')
    alert = observe('editor-warning', editor_view.warning, ocr, False)
    click(alert, 'yes')
    yes = observe('editor-accepted', editor_view.warning, ocr, True)
    click(yes, 'ok')
    observe('scenario-editor-activated', editor_view.editor_map, ocr, 'rover', True, True)
    tools = scenario('scenario-technology', True)
    click(tools, 'row-6')
    observe('technology-inventory-start', list_panel, ocr, 'tech', technology.TECHNOLOGIES[:12])
    scroll_pages(4)
    distant = observe('orbital-spaceflight-visible', list_panel, ocr, 'tech', TECH_TARGET_PAGE, TECH, 'DISTANT', -1)
    click(distant, 'row-5')
    focused = observe('orbital-spaceflight-focused', list_panel, ocr, 'tech', TECH_TARGET_PAGE, TECH, 'DISTANT', 5)
    click(focused, 'toggle')
    award = observe('orbital-spaceflight-awarded', breakthrough, ocr, grant=True)
    click(award, 'ok')
    units = observe('new-unit-proposal', first.proposal, ocr, expected=researched)
    click(units, 'ok')
    owned = observe('orbital-spaceflight-discovered', list_panel, ocr, 'tech', TECH_DISCOVERED_PAGE, TECH, 'DISCOVERED', 11,
                    expected=researched)
    click(owned, 'done')
    click(start, 'menu')
    CLASSIC.saved.first.press(driver, [{'double': spec['city_point']}])
    bunker = researched['bases'][BUNKER]
    editor_city = observe('bunker-editor-city', first.city, ocr, bunker, False, expected=researched, publish=False)
    click(editor_city, 'edit-base')
    base_actions = observe('edit-base-actions', base_menu, expected=researched)
    click(base_actions, 'edit-row-10')
    observe('facility-inventory-start', list_panel, ocr, 'facilities', first.facilities.facilities.NAMES, expected=researched)
    scroll_pages(2)
    choices = observe('aerospace-not-available', list_panel, ocr, 'facilities', FACILITIES_PAGE, AERO, 'NOT AVAILABLE', -1,
                      expected=researched)
    click(choices, 'row-6')
    focused = observe('aerospace-focused', list_panel, ocr, 'facilities', FACILITIES_PAGE, AERO, 'NOT AVAILABLE', 6,
                      expected=researched)
    click(focused, 'toggle')
    present = observe('aerospace-installed', list_panel, ocr, 'facilities', INSTALLED_PAGE, AERO, 'PRESENT', 11,
                      expected=researched, aero=True)
    click(present, 'done')
    facility = observe('bunker-aerospace-city', city, ocr, bunker, 'stock', expected=researched, aero=True)
    click(facility, 'change-production')
    catalogue = observe('sky-hydroponics-available', choose_project, ocr, 5, expected=researched, aero=True)
    click(catalogue, 'card-12')
    selected = observe('sky-hydroponics-focused', choose_project, ocr, 12, expected=researched, aero=True)
    click(selected, 'ok')
    project_world = deepcopy(researched)
    project_world['bases'][BUNKER].update(project=LAB_ID, project_name=LAB)
    active = observe('sky-hydroponics-active', city, ocr, project_world['bases'][BUNKER], 'production',
                     expected=project_world, aero=True)
    click(active, 'edit-base')
    base_actions = observe('edit-orbital-stock-menu', base_menu, expected=project_world, aero=True, publish=False)
    click(base_actions, 'edit-minerals')
    observe('mineral-field', completion.minerals, ocr, 0, False, expected=project_world, aero=True)
    editor_view.key(driver, *str(spec['fixture_minerals']))
    draft = observe('mineral-draft', completion.minerals, ocr, spec['fixture_minerals'], True,
                    expected=project_world, aero=True)
    click(draft, 'ok')
    staged = deepcopy(project_world)
    staged['bases'][BUNKER]['minerals'] = spec['fixture_minerals']
    threshold = observe('one-turn-stock-applied', city, ocr, staged['bases'][BUNKER], 'threshold', expected=staged, aero=True)
    click(threshold, 'close-city')
    editor_view.key(driver, 'ctrl+k')
    observe('editor-deactivated', first.deactivated, ocr, expected=staged, aero=True)
    hq_report('before-launch', staged)
    empty = observe('satellite-summary-before-launch', satellite_report, ocr, False, expected=staged, aero=True)
    click(empty, 'close')
    ready = observe('overview-before-launch', overview, ocr, False, expected=staged, aero=True)
    click(ready, 'turn-complete')
    warning = observe('end-turn-warning', travel.warning, ocr, False, expected=staged, aero=True)
    click(warning, 'yes')
    confirmation = observe('end-turn-confirmed', travel.warning, ocr, True, expected=staged, aero=True)
    rng = seed_turn(driver, folder, initial, spec['rng_seed_before_end_turn'])
    click(confirmation, 'ok')
    during, after = turned(staged)
    satellite = observe('first-satellite-notice', notice, ocr, False, expected=during, aero=True)
    click(satellite, 'ok')
    build = observe('sky-hydroponics-built-notice', notice, ocr, True, expected=during, aero=True)
    click(build, 'proceed')
    proceed = observe('proceed-focused', notice, ocr, True, True, expected=during, aero=True)
    click(proceed, 'ok')
    observe('revealed-overview', overview, ocr, True, expected=after, aero=True)
    hq_report('after-launch', after)
    report = observe('satellite-summary-after-launch', satellite_report, ocr, True, expected=after, aero=True)
    click(report, 'close')
    observe('returned-from-satellite-summary', overview, ocr, True, expected=after, aero=True)
    editor_view.key(driver, 'v', 'KP_Prior', 'KP_Prior', 'Return')
    observe('bunker-nutrients-after-launch', city, ocr, after['bases'][BUNKER], 'launched', expected=after, aero=True)
    return trace, rng


def capture(args, directory, spec):
    source, compact = directory / 'source', directory / 'compact'
    source.mkdir()
    compact.mkdir()
    maps, = validate_observations(read_json(first.PREFIX), read_json(first.explore.CASES)).values()
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, launch, metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original orbital fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        if stages[-1]['world'] != maps['trace'][0]['world']:
            raise ProtocolError('Original orbital fixture save differs from frozen Conquer actors')
        trace, rng = route(driver, ocr, compact, stages[-1]['world'], maps['trace'][0], spec)
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original orbital route changed the private source save')
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {'space': project.picker.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                       'source': {'case': spec['source_case'], 'launch_checkpoints': launch, 'save_checkpoints': len(stages),
                                  'executable_sha256': metadata['executable_sha256'], 'bytes_preserved': True,
                                  'loaded_map_source_sha256': sha256(first.PREFIX.read_bytes()).hexdigest()},
                       'rng_fixture': rng, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact orbital launch case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-sky-hydroponics-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original orbital launch recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
