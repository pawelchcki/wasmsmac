#!/usr/bin/env python3
"""Measure an original compact Classic Alien Artifact Secret Project contribution."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_artifact_reuse_viewport_original as reuse
from ui import classic_scenario_rules_original as rules
from ui import production_picker_locations_original as picker
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-artifact-project-viewport.json'
PREFIX = reuse.PREFIX
first, CLASSIC = reuse.first, reuse.CLASSIC
Paint, paint, hud, editor_view, native, startup = reuse.Paint, reuse.paint, reuse.hud, reuse.editor_view, reuse.native, reuse.startup
SCENARIO_MARKS = (0, 3, 4, 5, 6, 11, 12, 13)
PROJECT = 'The Human Genome Project'
PROJECT_ID = -39
CARDS = ('IMPACT ROVER', 'IMPACT SQUAD', 'PLASMA SENTINELS', 'SCOUT ROVER', 'SCOUT PATROL', 'COLONY POD',
         '(RELOCATE) HEADQUARTERS', 'RECYCLING TANKS', 'COMMAND CENTER', 'STOCKPILE ENERGY',
         PROJECT.upper(), 'THE MERCHANT EXCHANGE')


def fingerprint():
    digest = sha256(reuse.fingerprint().encode() + picker.fingerprint().encode())
    for path in (Path(__file__), CASES, Path(rules.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def scenario_rules(image, ocr, allow_projects):
    p = Paint(image, ocr)
    frame = 'rules'
    p.frame(frame, 'Original Scenario Rules dialog', (172, 0, 629, 365), colors={first.editor.OUTLINE})
    expected = [n for n in SCENARIO_MARKS if n != 5 or not allow_projects]
    marks = []
    for index, name in enumerate(rules.RULES):
        y = 22 * index
        region = (183, y, 202, y + 20)
        checked = rules.victory.INPUT_INK in set(image.crop(region).getdata())
        if checked:
            marks.append(index)
        key = f'rule-{index}'
        p.add(key, 'checkbox', name, region, rules.victory.CHECKED if checked else rules.victory.UNCHECKED,
              'painted-control', frame, checked=checked)
        p.add(key + '-row', 'row', name, (203, y, 618, y + 20),
              first.editor.SELECTED if checked else first.editor.NORMAL, 'painted-selection', frame)
        p.text(key + '-label', name, (204, y + 1, 565, y + 18), first.editor.BLACK, key, verify=index == 5)
    if marks != expected:
        raise VisionError(f'Original Scenario Rules checked indices differ: {marks}')
    p.button('ok', 'OK', (182, 336, 398, 364), frame)
    p.button('cancel', 'CANCEL', (400, 336, 619, 364), frame)
    return {**p.location(), 'title_clipped_at_top': True, 'checked_indices': marks}


def city(image, ocr, base):
    project = base['project'] == PROJECT_ID
    result = first.facilities.CYCLE.city_view(image, ocr, {**base, 'project_name': None} if project else base, 'RESOURCE')
    p = Paint(image, ocr)
    p.button('change-production', 'CHANGE', (136, 545, 239, 567), 'production')
    p.text('linked-node', 'NETWORK NODE (LINKED)', (599, 57, 719, 77), (59, 111, 128), 'facilities')
    if project:
        p.text('project-name-first-line', 'THE HUMAN', (10, 469, 130, 485), (235, 235, 235), 'production')
        p.text('project-name-second-line', 'GENOME PROJECT', (10, 486, 130, 501), (235, 235, 235), 'production')
        turns = {0: 180, 50: 130}[base['minerals']]
        p.text('turns', f'TURNS: {turns}', (21, 558, 118, 581), (68, 100, 160), 'production')
        area = (20, 505, 120, 556)
        filled = (231, 235, 231)
        fill_pixels = sum(rgb == filled for rgb in image.crop(area).getdata())
        if (fill_pixels > 100) != bool(base['minerals']):
            raise VisionError('Original Human Genome Project production grid disagrees with native stock')
        p.add('production-grid', 'indicator', 'Human Genome Project production grid', area, {(144, 184, 228)},
              'painted-production', 'production')
        if base['minerals']:
            p.add('filled-stock', 'indicator', 'Accumulated project mineral paint', area, {filled},
                  'painted-production', 'production-grid')
        result.update(forecast_turns=turns, filled_stock_pixels=fill_pixels)
    for index, y in enumerate(range(435, 531, 12)):
        p.add(f'queue-{index}', 'row', 'Empty production queue row', (144, y, 237, y + 11),
              {(36, 91, 110)}, 'painted-queue', 'production')
    return {**result, 'elements': result['elements'] + p.elements}


def production_picker(image, ocr, focused):
    p = Paint(image, ocr)
    for index in range(15):
        x, y = 62 + 135 * (index % 5), 5 + 108 * (index // 5)
        key = f'card-{index}'
        label = CARDS[index] if index < len(CARDS) else 'Empty production card'
        card = (x, y, x + 134, y + 107)
        p.add(key, 'option' if index < len(CARDS) else 'cell', label, card, picker.CARD_EDGE,
              'painted-frame', selected=index == focused)
        title = (x + 2, y + 3, x + 133, y + (32 if index in (6, 10, 11) else 18))
        colors = (picker.TITLE_COLORS | {(218, 134, 119)}).intersection(image.crop(title).getdata())
        if bool(colors) != (index < len(CARDS)):
            raise VisionError('Original Bunker production picker occupied rows differ')
        if colors:
            p.add(key + '-label', 'text', label, title, colors, 'glyph-pixels', key)
            art = picker.spatial.measure_bounds(image, (x + 8, y + 32, x + 126, y + 81),
                                                lambda pixel: pixel not in picker.CARD_BACKGROUND)
            p.put(key + '-icon', 'image', f'{label} card illustration', art, 'painted-art', key)
            p.add(key + '-details', 'text', f'{label} card details', (x + 2, y + 80, x + 132, y + 105),
                  {picker.DETAIL_COLOR}, 'glyph-pixels', key)
        if (image.getpixel((x + 5, y)) == picker.FOCUS_COLOR) != (index == focused):
            raise VisionError(f'Original Bunker production picker focus differs at {label}')
        if index == focused:
            p.add('card-focus', 'selection', 'Original production card focus', card, {picker.FOCUS_COLOR},
                  'painted-selection', key)
    p.text('project-card-name', 'THE HUMAN GENOME', (65, 224, 193, 239), (173, 196, 192), 'card-10')
    p.text('project-card-name-cont', 'PROJECT', (65, 239, 193, 254), (173, 196, 192), 'card-10')
    for key, label, left, right in (
        ('help', 'HELP', 139, 244), ('workshop', 'WORKSHOP', 244, 349), ('ok', 'OK', 349, 454),
        ('reset', 'RESET', 454, 558), ('cancel', 'CANCEL', 558, 658),
    ):
        p.button(key, label, (left, 329, right, 355), alternates=('RESETI',) if key == 'reset' else ())
    return {**p.location(), 'selected_project': CARDS[focused]}


def contribution_offer(image, ocr, contributing):
    p = Paint(image, ocr)
    frame = 'offer'
    p.frame(frame, 'Original Artifact arrival and contribution options', (130, 86, 670, 349), colors={first.editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (286, 92, 516, 115), parent=frame)
    p.frame('body', 'Artifact arrival message pane', (333, 118, 664, 237), frame, {first.editor.OUTLINE})
    p.lines('Artifact arrival', (337, 118, 661, 235), 2, 'body', {
        0: 'AN ALIEN ARTIFACT HAS ARRIVED AT BUNKER 118', 1: 'UNLEASH ITS POWERS',
    })
    art = picker.spatial.measure_bounds(image, (134, 119, 335, 240), lambda rgb: max(rgb) >= 32)
    p.put('portrait', 'image', 'Operations Director message illustration', art, 'painted-art', frame)
    p.option('ordinary', 'TAKE NO SPECIAL ACTION.', (136, 247, 665, 270), not contributing, frame, label_right=401)
    p.option('link', 'LINK IT TO OUR NETWORK NODE AT ONCE.', (136, 269, 665, 292), False, frame, label_right=487)
    band = (136, 291, 665, 316)
    actual = image.getpixel((651, 303)) in first.editor.SELECTED
    if actual != contributing:
        raise VisionError('Original Artifact contribution row focus differs')
    label = 'USE IT TO ADVANCE OUR SECRET PROJECT, THE HUMAN GENOME PROJECT. (0 OF 180 MINERALS)'
    p.add('contribute', 'option', label, band, first.editor.SELECTED if actual else first.editor.NORMAL,
          'painted-selection', frame, selected=actual)
    p.text('contribute-label', label, (141, 297, 646, 314), first.editor.BLACK, 'contribute',
           alternates=(label.replace('IT TO', 'IT FO'),))
    p.button('ok', 'OK', (135, 320, 665, 345), frame)
    first.explore.campaign(p, 91)
    return {**p.location(), 'selected': 'contribute' if contributing else 'ordinary',
            'project': PROJECT, 'announced_minerals': {'amount': 0, 'cost': 180}}


def world(driver, initial):
    with closing(native.ClassicMemory(driver)) as memory:
        fields = (native.MAP_WIDTH, native.MAP_HEIGHT, native.BASE_COUNT, native.UNIT_COUNT, native.MAP_POINTER)
        header = tuple(memory.word(field) for field in fields)
        width, height, base_count, unit_count, pointer = header
        if (width, height, base_count) != (48, 48, 6) or unit_count not in (9, 10) or not pointer:
            raise ProtocolError('Original Artifact project map dimensions or actor count differ')

        def position(raw):
            x, y = struct.unpack_from('<hh', raw)
            return {'x': x, 'y': y, 'tile_offset_bytes': native.tile_offset(x, y, width, height)}

        def design_name(design):
            if not 0 <= design < 512:
                raise ProtocolError('Original Artifact project design is outside the verified Classic table')
            label = memory.image(native.PROTOTYPE_TABLE + native.PROTOTYPE_STRIDE * design, 32)
            return native.name(label) if label[0] else None

        units, bases = [], []
        for slot in range(unit_count):
            raw = memory.image(native.UNIT_TABLE + native.UNIT_STRIDE * slot, native.UNIT_STRIDE)
            design = struct.unpack_from('<h', raw, 10)[0]
            units.append({'slot': slot, **position(raw), 'owner': raw[14], 'prototype_name': design_name(design),
                          'design': design, 'home_slot': struct.unpack_from('<h', raw, 46)[0],
                          'damage': raw[16], 'order': raw[17], 'moves_spent': raw[40]})
        for slot in range(base_count):
            raw = memory.image(native.BASE_TABLE + native.BASE_STRIDE * slot, native.BASE_STRIDE)
            minerals, waiting, project = (struct.unpack_from('<i', raw, offset)[0] for offset in (64, 76, 80))
            name = PROJECT if (slot, project) == (first.BUNKER_SLOT, PROJECT_ID) else design_name(project)
            bases.append({'slot': slot, **position(raw), 'name': native.name(raw[19:43]), 'owner': raw[4],
                          'population': raw[6], 'project': project, 'project_name': name, 'minerals': minerals,
                          'waiting_count': waiting,
                          'supported_unit_slots': [unit['slot'] for unit in units if unit['home_slot'] == slot]})
        focus_tiles = []
        for point in initial['focus_tiles']:
            flags = struct.unpack('<I', memory.read(pointer + point['tile_offset_bytes'] + 8, 4))[0]
            focus_tiles.append({**point, 'has_base': bool(flags & native.BASE_PRESENT),
                                'has_unit': bool(flags & native.UNIT_PRESENT)})
        if header != tuple(memory.word(field) for field in fields):
            raise ProtocolError('Original Artifact project world moved during native readback')
    players = [{'slot': slot, 'base_slots': [b['slot'] for b in bases if b['owner'] == slot],
                'unit_slots': [u['slot'] for u in units if u['owner'] == slot]} for slot in range(1, 8)]
    waypoints, tiles = first.explore.travel.native_observe(driver, {'units': units, 'bases': bases}, first.TRACK)
    return {'map_dimensions': [width, height], 'bases': bases, 'units': units, 'players': players,
            'native_unit_slots': [u['slot'] for u in units if u['owner'] == 0],
            'focus_tiles': focus_tiles}, waypoints, tiles


def route(driver, ocr, folder, frozen, spec, menu_button):
    trace = []
    initial = frozen['world']
    planned, funded = deepcopy(initial), deepcopy(initial)
    planned['bases'][first.BUNKER_SLOT].update(project=PROJECT_ID, project_name=PROJECT)
    funded['bases'][first.BUNKER_SLOT].update(project=PROJECT_ID, project_name=PROJECT, minerals=50)
    placed = first.with_artifact(planned)
    masks = first.read_facilities(driver, initial)

    def observe(phase, reader, *args, expected=initial, publish=True):
        location = startup.settled(driver, ocr, folder, phase, reader, *args)
        current, waypoints, tiles = world(driver, initial)
        current_masks = first.read_facilities(driver, current)
        (folder / f'{phase}-private-world.json').write_text(canonical(current) + '\n')
        (folder / f'{phase}-private-facilities.json').write_text(canonical(current_masks) + '\n')
        if current != expected or current_masks != masks:
            raise ProtocolError(f'Original Artifact project world or facilities differ at {phase}')
        if publish:
            trace.append({'id': phase, 'locations': location, 'world': current, 'waypoints': waypoints, 'tiles': tiles,
                          'node_bit_by_city': [bool(row[1] & 1) for row in current_masks]})
        return location

    def click(layout, identity):
        entry, = (row for row in layout['elements'] if row['id'] == identity)
        startup.click(driver, entry['bounds'])

    def scenario(phase, expected):
        root = observe(phase + '-root', editor_view.root_menu, expected=expected, publish=False)
        entry, = (row for row in root['headers'] if row['label'] == 'SCENARIO')
        startup.click(driver, entry['bounds'])
        return observe(phase, editor_view.scenario_menu, ocr, editor_view.reference_menu(), True,
                       expected=expected, publish=False)

    if [bool(row[1] & 1) for row in masks] != frozen['node_bit_by_city'] or not masks[first.BUNKER_SLOT][1] & 1:
        raise ProtocolError('Original contribution requires the frozen Bunker 118 Network Node')
    editor_view.key(driver, 'ctrl+k')
    observe('editor-reactivated', editor_view.editor_map, ocr, 'rover', False, True)
    startup.click(driver, menu_button)
    menu = scenario('project-rules-scenario', initial)
    click(menu, 'row-26')
    rule = observe('project-restriction-active', scenario_rules, ocr, False)
    click(rule, 'rule-5')
    rule = observe('allow-projects-draft', scenario_rules, ocr, True)
    click(rule, 'ok')
    startup.click(driver, menu_button)
    editor_view.key(driver, 'v', 'KP_Prior', 'KP_Prior', 'Return')
    before = observe('bunker-before-project', city, ocr, initial['bases'][first.BUNKER_SLOT])
    click(before, 'change-production')
    options = observe('projects-available', production_picker, ocr, 4)
    click(options, 'card-10')
    chosen = observe('human-genome-focused', production_picker, ocr, 10)
    click(chosen, 'ok')
    active = observe('human-genome-active', city, ocr, planned['bases'][first.BUNKER_SLOT], expected=planned)
    click(active, 'close-city')
    editor_view.key(driver, 'KP_End')
    observe('artifact-approach-selected', first.tile_view, ocr, False, expected=planned)
    startup.click(driver, menu_button)
    menu = scenario('artifact-placement-menu', planned)
    click(menu, 'row-3')
    chooser = observe('artifact-design-focused', first.create_picker, ocr, True, expected=planned)
    click(chooser, 'player')
    owner = observe('artifact-owner-focused', first.owner_picker, ocr, expected=planned)
    click(owner, 'ok')
    chooser = observe('artifact-design-confirmed', first.create_picker, ocr, True, expected=planned, publish=False)
    click(chooser, 'ok')
    menu = scenario('artifact-editor-menu', placed)
    click(menu, 'row-0')
    observe('editor-deactivated', first.deactivated, ocr, expected=placed)
    startup.click(driver, menu_button)
    observe('artifact-ready', first.tile_view, ocr, True, expected=placed)
    driver.click(*spec['artifact_card_point'])
    observe('artifact-reselected', first.tile_view, ocr, True, expected=placed, publish=False)
    editor_view.key(driver, 'KP_Prior')
    offer = observe('contribution-offered', contribution_offer, ocr, False, expected=placed)
    click(offer, 'contribute')
    focus = observe('contribution-focused', contribution_offer, ocr, True, expected=placed)
    click(focus, 'ok')
    observe('artifact-contributed', reuse.rover_map, ocr, expected=funded)
    editor_view.key(driver, 'v', 'KP_Prior', 'KP_Prior', 'Return')
    observe('funded-project-in-city', city, ocr, funded['bases'][first.BUNKER_SLOT], expected=funded)
    return trace


def capture(args, directory, spec):
    source, compact, extension = (directory / name for name in ('source', 'first-link', 'project'))
    for folder in (source, compact, extension):
        folder.mkdir()
    maps, = validate_observations(read_json(first.PREFIX), read_json(first.explore.CASES)).values()
    frozen, = validate_observations(read_json(PREFIX), read_json(first.CASES)).values()
    first_case, = read_json(first.CASES)['cases']
    if first_case['id'] != spec['first_link_case']:
        raise ProtocolError('Expected the frozen first original Artifact link')
    base_map = maps['trace'][0]
    menu_button, = (row['bounds'] for row in base_map['locations']['elements'] if row['id'] == 'menu')
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, launch, metadata = CLASSIC.source_save.source_capture(args, ocr, source, first_case['input'])
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original Artifact project fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        prior, rng = first.route(driver, ocr, compact, stages[-1]['world'], first_case['input'], base_map)
        if (prior, rng, launch, len(stages), metadata['executable_sha256']) != (
            frozen['trace'], frozen['rng_fixture'], frozen['source']['launch_checkpoints'],
            frozen['source']['save_checkpoints'], frozen['source']['executable_sha256'],
        ):
            raise ProtocolError('Original Artifact project did not match the frozen first link')
        trace = route(driver, ocr, extension, prior[-1], spec, menu_button)
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Artifact project route changed the private source save')
        ref = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return ref, {'space': picker.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                 'source': {'case': first_case['id'], 'checkpoints': len(prior), 'rng_fixture': rng,
                            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(), 'bytes_preserved': True},
                 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Classic Artifact contribution case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-artifact-project-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Artifact project recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
