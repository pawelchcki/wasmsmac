#!/usr/bin/env python3
"""Measure a real original compact Classic Alien Artifact link."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_explore_viewport_original as explore
from ui import classic_facility_bulk_sale_original as facilities
from ui import classic_scenario_create_unit_original as create
from ui import classic_scenario_vehicle_viewport_original as editor_view
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-artifact-link-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
CLASSIC, startup, native = explore.CLASSIC, explore.startup, explore.native
Paint, paint, hud, editor = explore.Paint, explore.group.paint, explore.hud, explore.group.editor
BUNKER, APPROACH, BUNKER_SLOT = (30, 20), (29, 21), 3
ARTIFACT_SLOT = 9
TRACK = (APPROACH, BUNKER, (28, 22))
NODE = 'NETWORK NODE'


def fingerprint():
    digest = sha256(explore.fingerprint().encode() + facilities.fingerprint().encode() + editor_view.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX, Path(create.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def city(image, ocr, bunker, installed):
    view = facilities.CYCLE.city_view(image, ocr, bunker, 'RESOURCE')
    view['elements'].extend(facilities.editor.control(image, ocr, 'edit-base', 'EDIT BASE', facilities.EDIT_BOX))
    p = Paint(image, ocr)
    ink = (59, 111, 128)
    region = (605, 57, 717, 77)
    if installed:
        p.text('network-node', NODE, region, ink, 'facilities', verify=False)
    elif ink in set(image.crop(region).getdata()):
        raise VisionError('Original Bunker 118 unexpectedly starts with a facility')
    return {**view, 'elements': view['elements'] + p.elements}


def inventory(image, ocr, bunker, installed):
    layout = facilities.inventory(image, ocr, bunker, 7, False)
    row = layout['rows'][7]
    expected = 'PRESENT' if installed else 'AVAILABLE'
    status = facilities.TEXT(image, ocr, (530, 322, 638, 337), facilities.BLACK)
    if status['label'].strip(' |') != expected:
        raise VisionError(f'Original Network Node inventory status reads {status["label"]!r}')
    row['status'] = {**status, 'label': expected}
    return {'inventory': layout}


def create_picker(image, ocr, artifact):
    p = Paint(image, ocr)
    p.frame('chooser', 'Original Create Unit chooser', (157, 145, 643, 458), colors={editor.OUTLINE})
    p.text('title', 'SELECT TYPE OF UNIT TO CREATE', (244, 154, 550, 177), parent='chooser')
    p.frame('list', 'Original unit design list', (165, 184, 632, 417), 'chooser', {editor.OUTLINE})
    selected = 7 if artifact else 0
    for index, name in enumerate(create.DESIGNS[:12]):
        top = 188 + index * 19
        actual = image.getpixel((598, top + 8)) in editor.SELECTED
        if actual != (index == selected):
            raise VisionError(f'Original compact Create Unit focus differs at {name}')
        key = f'design-{index}'
        p.add(key, 'option', name, (168, top, 611, top + 17), editor.SELECTED if actual else editor.NORMAL,
              'painted-selection', 'list', selected=actual)
        p.text(key + '-label', name, (174, top + 1, 295, top + 15), editor.BLACK, key,
               verify=index in (0, 7))
    for index, name in enumerate(('ALL', 'PLAYER', 'MORALE', 'OK', 'CANCEL')):
        left = 170 + 92 * index
        p.button(name.lower(), name, (left, 420, left + 92, 448), 'chooser')
    p.add('scroll-up', 'button', 'Scroll up', (610, 187, 630, 205), create.SCROLL, 'painted-control', 'list')
    p.add('scroll-track', 'indicator', 'Design scroll bar', (610, 205, 630, 396), create.SCROLL, 'painted-control', 'list')
    p.add('scroll-down', 'button', 'Scroll down', (610, 395, 630, 414), create.SCROLL, 'painted-control', 'list')
    return {**p.location(), 'selection': create.DESIGNS[selected]}


def owner_picker(image, ocr):
    p = Paint(image, ocr)
    p.frame('owner', 'Original Create Unit faction chooser', (185, 175, 613, 432), colors={editor.OUTLINE})
    p.text('title', 'SELECT A FACTION', (312, 179, 482, 201), parent='owner')
    p.frame('list', 'Original faction list', (194, 206, 604, 392), 'owner', {editor.OUTLINE})
    for index, name in enumerate(create.FACTIONS):
        top = 213 + 22 * index
        p.option(f'owner-{index}', name, (197, top - 2, 600, top + 20), name == 'SPARTANS',
                 'list', label_right=343)
    p.button('ok', 'OK', (197, 394, 399, 422), 'owner')
    p.button('cancel', 'CANCEL', (399, 394, 602, 422), 'owner')
    return {**p.location(), 'selection': 'SPARTANS'}


def tile_view(image, ocr, artifact):
    p = Paint(image, ocr)
    explore.campaign(p, 91)
    p.frame('tile-pane', 'Selected tile pane', (138, 400, 242, 533), colors={hud.GREEN_OUTLINE})
    seen = paint.text(image, (197, 512, 229, 528), hud.GREEN_TEXT, ocr, compact=True)
    if seen != '29,21':
        raise VisionError(f'Original Artifact approach tile reads {seen!r}')
    p.text('tile', '(29,21)', (183, 510, 239, 529), hud.GREEN_TEXT, 'tile-pane', verify=False)
    if artifact:
        p.frame('unit-pane', 'Selected Artifact pane', (4, 400, 138, 596), colors={hud.GREEN_OUTLINE})
        p.frame('stack', 'Approach tile occupants', (138, 533, 546, 596), colors={hud.GREEN_OUTLINE})
        p.text('unit', 'ALIEN ARTIFACT', (33, 470, 111, 487), hud.GREEN_TEXT, 'unit-pane')
        p.text('home', 'INDEPENDENT', (11, 495, 106, 506), hud.GREEN_TEXT, 'unit-pane')
        p.text('moves', 'MOVES: 1', (10, 507, 97, 516), hud.GREEN_TEXT, 'unit-pane')
        p.add('artifact-card', 'selection', 'Selected Alien Artifact tile card', (141, 537, 209, 588),
              {(28, 80, 99)}, 'painted-selection', 'stack', selected=True)
    return {**p.location(), 'tile_xy': list(APPROACH)}


def guide(image, ocr):
    p = Paint(image, ocr)
    p.frame('guide', 'Original Alien Artifact guide', (8, 460, 340, 594), colors={editor.OUTLINE})
    p.lines('Artifact guide', (19, 468, 326, 551), 4, 'guide',
            {0: 'MOVE THIS', 2: 'CAN LINK IT'})
    p.button('close', 'CLOSE', (21, 553, 328, 581), 'guide')
    return p.location()


def deactivated(image, ocr):
    p = Paint(image, ocr)
    p.text('editor-deactivated', 'SCENARIO EDITOR DEACTIVATED.', (294, 355, 497, 375), editor_view.STATUS_INK)
    return p.location()


def artifact_dialog(image, ocr, linked, focus=False):
    p = Paint(image, ocr)
    p.frame('message', 'Artifact link result' if linked else 'Artifact arrival and link choice', (144, 86, 655, 325),
            colors={editor.OUTLINE})
    p.text('title', 'SCIENCE OFFICER' if linked else 'OPERATIONS DIRECTOR', (289, 92, 511, 115), parent='message')
    p.frame('body', 'Artifact message pane', (348, 118, 650, 237), 'message', {editor.OUTLINE})
    fragments = {0: 'LINKED THE ARTIFACT', 1: 'MAKE WONDROUS DISCOVERIES'} if linked else {
        0: 'ARTIFACT HAS ARRIVED AT BUNKER 118', 1: 'SHALL WE UNLEASH ITS POWERS'}
    p.lines('Artifact message', (350, 118, 647, 235), 2, 'body', fragments)
    art = explore.vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('portrait', 'image', 'Artifact message illustration', art, 'painted-art', 'message')
    if not linked:
        p.option('ordinary', 'TAKE NO SPECIAL ACTION.', (150, 247, 647, 270), not focus, 'message', label_right=397)
        p.option('link', 'LINK IT TO OUR NETWORK NODE AT ONCE.', (150, 269, 647, 292), focus, 'message', label_right=488)
    p.button('ok', 'OK', (149, 248 if linked else 295, 649, 275 if linked else 323), 'message')
    explore.campaign(p, 91)
    return {**p.location(), 'selected': None if linked else 'link' if focus else 'ordinary'}


def breakthrough(image, ocr):
    p = Paint(image, ocr)
    blue, technology_ink = (104, 140, 196), (218, 134, 119)
    p.frame('research', 'Original technology breakthrough card', (129, 10, 670, 593), colors={editor.OUTLINE})
    p.text('title', 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', (195, 15, 606, 38), blue, 'research')
    p.text('technology', 'HIGH ENERGY CHEMISTRY', (218, 44, 583, 95), technology_ink, 'research')
    p.add('technology-icon', 'image', 'High Energy Chemistry illustration paint', (306, 97, 494, 251),
          {technology_ink}, 'painted-art', 'research')
    for key, name, frame, band in (
        ('facilities', 'BASE FACILITIES', (136, 256, 397, 357), (191, 257, 341, 283)),
        ('technologies', 'TECHNOLOGIES', (400, 256, 666, 357), (460, 257, 604, 284)),
        ('advances', 'UNIT ADVANCES', (136, 359, 397, 456), (189, 360, 351, 383)),
        ('misc', 'MISCELLANEOUS', (400, 359, 666, 456), (453, 361, 603, 383)),
    ):
        p.frame(key, name.title(), frame, 'research', {(35, 59, 34)})
        p.text(key + '-caption', name, band, blue, key)
    for key, label, band, pane in (
        ('advanced-theory', 'ADVANCED SUBATOMIC THEORY', (403, 285, 578, 303), 'technologies'),
        ('synthetic-fuels', 'SYNTHETIC FOSSIL FUELS', (403, 303, 542, 321), 'technologies'),
        ('plasma-armor', 'PLASMA STEEL ARMOR (3)', (141, 387, 293, 405), 'advances'),
        ('nerve-gas', 'NERVE GAS PODS', (141, 405, 247, 421), 'advances'),
    ):
        p.text(key, label, band, blue, pane)
    p.add('quote', 'text', 'High Energy Chemistry quotation', (138, 464, 593, 552), {(116, 156, 56)},
          'glyph-pixels', 'research')
    for key, label, box in (('quote-control', 'Quotation control', (595, 516, 627, 554)),
                            ('quote-page', 'Quotation page control', (626, 516, 661, 555))):
        p.add(key, 'button', label, box, {(53, 61, 115), (116, 116, 200)}, 'painted-control', 'research')
    p.button('ok', 'OK', (136, 561, 663, 588), 'research')
    return {**p.location(), 'awarded_technology': 'High Energy Chemistry'}


def proposal(image, ocr):
    p = Paint(image, ocr)
    p.frame('proposal', 'Original new-unit proposal', (169, 86, 630, 238), colors={editor.OUTLINE})
    p.text('title', 'OPERATIONS DIRECTOR', (288, 92, 513, 115), parent='proposal')
    p.lines('New unit proposal', (175, 120, 623, 159), 2, 'proposal',
            {0: 'ALLOW US TO DESIGN BETTER UNITS', 1: 'OUR ENGINEERS ARE PROPOSING'})
    p.option('no', 'NO.', (177, 162, 621, 184), True, 'proposal', label_right=272)
    p.option('yes', 'YES.', (177, 183, 621, 206), False, 'proposal', label_right=272)
    p.button('ok', 'OK', (176, 210, 623, 237), 'proposal')
    return {**p.location(), 'selected': 'no'}


def read_facilities(driver, world):
    with closing(native.ClassicMemory(driver)) as memory:
        return [list(memory.image(native.BASE_TABLE + slot * native.BASE_STRIDE + facilities.FACILITY_BYTE, 2))
                for slot in range(len(world['bases']))]


def with_artifact(initial):
    added = deepcopy(initial)
    x, y = APPROACH
    added['units'].append({'slot': ARTIFACT_SLOT, 'owner': 5, 'prototype_name': 'Alien Artifact', 'design': 7,
                           'home_slot': -1, 'damage': 0, 'order': 0, 'moves_spent': 0, 'x': x, 'y': y,
                           'tile_offset_bytes': native.tile_offset(x, y, 48, 48)})
    added['players'][4]['unit_slots'].append(ARTIFACT_SLOT)
    return added


def route(driver, ocr, folder, initial, spec, frozen):
    trace = []
    artifact = with_artifact(initial)
    researched = deepcopy(initial)
    researched['bases'][0]['project_name'] = 'Impact Squad'
    bunker = initial['bases'][BUNKER_SLOT]
    base_masks = read_facilities(driver, initial)
    installed = deepcopy(base_masks)
    installed[BUNKER_SLOT][1] |= 1

    def observe(phase, reader, *args, expected=initial, node=False, publish=True):
        location = startup.settled(driver, ocr, folder, phase, reader, *args)
        world = CLASSIC.saved.scenario.state(driver)
        masks = read_facilities(driver, world)
        (folder / f'{phase}-private-world.json').write_text(canonical(world) + '\n')
        (folder / f'{phase}-private-facilities.json').write_text(canonical(masks) + '\n')
        if world != expected or masks != (installed if node else base_masks):
            raise ProtocolError(f'Original Classic Artifact fixture or readback differs at {phase}')
        if publish:
            paths, tiles = explore.travel.native_observe(driver, world, TRACK)
            trace.append({'id': phase, 'locations': location, 'world': world, 'waypoints': paths, 'tiles': tiles,
                          'node_bit_by_city': [bool(row[1] & 1) for row in masks]})
        return location

    def click(layout, identity):
        entry, = (row for row in layout['elements'] if row['id'] == identity)
        startup.click(driver, entry['bounds'])

    def scenario(view, label, enabled, expected=initial, node=False):
        entry, = (row for row in view['headers'] if row['label'] == 'SCENARIO')
        startup.click(driver, entry['bounds'])
        return observe(label, editor_view.scenario_menu, ocr, editor_view.reference_menu(), enabled,
                       expected=expected, node=node, publish=False)

    start = observe('loaded-map', explore.baseline.map_view, ocr, False, publish=False)
    if start != frozen['locations'] or initial != frozen['world'] or base_masks[BUNKER_SLOT][1] & 1:
        raise ProtocolError('Original Artifact setup requires the frozen Conquer map and a base without its Node')
    click(start, 'menu')
    root = observe('original-root', editor_view.root_menu, publish=False)
    menu = scenario(root, 'scenario-disabled', False)
    click(menu, 'row-0')
    prompt = observe('editor-warning', editor_view.warning, ocr, False)
    click(prompt, 'yes')
    agreed = observe('editor-consent', editor_view.warning, ocr, True)
    click(agreed, 'ok')
    observe('editor-enabled', editor_view.editor_map, ocr, 'rover', True, True, publish=False)
    click(start, 'menu')
    observe('editor-map-clean', editor_view.editor_map, ocr, 'rover', False, publish=False)

    CLASSIC.saved.first.press(driver, [{'double': spec['editor_city_point']}])
    edit_city = observe('facility-city-before', city, ocr, bunker, False, publish=False)
    click(edit_city, 'edit-base')
    def edit_facilities(image):
        return {'elements': facilities.editor.edit_base_menu(image, ocr)}
    tools = observe('facility-edit-menu', edit_facilities, publish=False)
    click(tools, 'edit-row-10')
    driver.click(263, 330)
    initial_node = observe('node-available', inventory, ocr, bunker, False)
    startup.click(driver, initial_node['inventory']['buttons']['toggle']['bounds'])
    node = observe('node-present', inventory, ocr, bunker, True, node=True)
    startup.click(driver, node['inventory']['buttons']['done']['bounds'])
    ready_city = observe('bunker-node-visible', city, ocr, bunker, True, node=True)
    click(ready_city, 'close-city')
    editor_view.key(driver, 'v', 'KP_Prior')
    observe('adjacent-editor-tile', tile_view, ocr, False, node=True)
    click(start, 'menu')
    root = observe('placement-root', editor_view.root_menu, node=True, publish=False)
    menu = scenario(root, 'placement-scenario', True, node=True)
    click(menu, 'row-3')
    types = observe('design-baseline', create_picker, ocr, False, node=True, publish=False)
    click(types, 'design-7')
    types = observe('artifact-design-focused', create_picker, ocr, True, node=True)
    click(types, 'player')
    owner = observe('spartan-owner-focused', owner_picker, ocr, node=True)
    click(owner, 'ok')
    types = observe('artifact-design-confirmed', create_picker, ocr, True, node=True, publish=False)
    click(types, 'ok')
    root = observe('artifact-created-editor', editor_view.root_menu, expected=artifact, node=True, publish=False)
    menu = scenario(root, 'artifact-editor-before-disable', True, expected=artifact, node=True)
    click(menu, 'row-0')
    observe('editor-deactivated', deactivated, ocr, expected=artifact, node=True)
    click(start, 'menu')
    observe('artifact-ready', tile_view, ocr, True, expected=artifact, node=True)
    driver.click(*spec['artifact_card_point'])
    help_popup = observe('artifact-guide', guide, ocr, expected=artifact, node=True)
    trace[-1]['input_viewport_point'] = spec['artifact_card_point']
    click(help_popup, 'close')
    editor_view.key(driver, 'KP_Prior')
    offer = observe('link-offered', artifact_dialog, ocr, False, expected=artifact, node=True)
    click(offer, 'link')
    focus = observe('link-focused', artifact_dialog, ocr, False, True, expected=artifact, node=True)
    seed = spec['rng_seed_before_link']
    receipt = explore.travel.seed_before_turn(driver, folder, seed)
    if CLASSIC.saved.scenario.state(driver) != artifact or read_facilities(driver, artifact) != installed:
        raise ProtocolError('Original Artifact setup changed at the RNG fixture boundary')
    click(focus, 'ok')
    outcome = observe('link-consumed-artifact', artifact_dialog, ocr, True, node=True)
    click(outcome, 'ok')
    award = observe('technology-awarded', breakthrough, ocr, expected=researched, node=True)
    click(award, 'ok')
    units = observe('new-unit-proposal', proposal, ocr, expected=researched, node=True)
    click(units, 'ok')
    def final_map(image):
        p = Paint(image, ocr)
        explore.campaign(p, 91)
        p.text('selected-unit', 'UNITY ROVER', (37, 469, 112, 486), hud.GREEN_TEXT)
        p.text('home', 'BUNKER 118', (11, 505, 89, 517), hud.GREEN_TEXT)
        return p.location()
    observe('map-restored', final_map, expected=researched, node=True)
    return trace, {'seed': seed, 'checkpoint': 'link-focused', 'readback': receipt}


def capture(args, directory, spec):
    source, compact = directory / 'source', directory / 'compact'
    source.mkdir()
    compact.mkdir()
    prior, = validate_observations(read_json(PREFIX), read_json(explore.CASES)).values()
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, launch, metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original Artifact fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        trace, rng = route(driver, ocr, compact, stages[-1]['world'], spec, prior['trace'][0])
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Artifact fixture modified its private source save')
        ref = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return ref, {'space': explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                 'source': {'case': spec['source_case'], 'launch_checkpoints': launch, 'save_checkpoints': len(stages),
                            'executable_sha256': metadata['executable_sha256'], 'bytes_preserved': True,
                            'loaded_map_source_sha256': sha256(PREFIX.read_bytes()).hexdigest()},
                 'rng_fixture': rng, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Classic Artifact case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-artifact-link-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Artifact recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
