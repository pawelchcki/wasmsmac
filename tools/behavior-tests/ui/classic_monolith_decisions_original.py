#!/usr/bin/env python3
"""Observe the original damaged Rover's Monolith offer and two decisions."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_explore_rover_return_original as rover
from ui import classic_scenario_vehicle_viewport_original as edit
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-monolith-decisions.json'
ROUTE = UI / 'observations/smac-gog-classic-explore-rover-return.json'
ROUTE_ID = 'classic-monolith-rover-next-year-movement-800'
Paint, campaign = rover.Paint, rover.year_reset.campaign
CLASSIC, startup, native = rover.CLASSIC, rover.startup, rover.native


def fingerprint():
    digest = sha256((rover.fingerprint() + edit.fingerprint()).encode())
    for path in (Path(__file__), CASES, ROUTE, rover.CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def match_opening(driver, memory, ocr, folder, expected):
    old = iter(expected['trace'][:-1])

    def match(phase, reader, *parameters, point=None, control=None):
        row = rover.checkpoint(driver, memory, ocr, folder, phase, reader, *parameters, point=point, control=control)
        if canonical(row) != canonical(next(old)):
            raise ProtocolError(f'Original Monolith decision prefix differs at {phase}')
        return row['locations']

    def click(part, identity):
        return rover.click(driver, part, identity)

    before = match('rover-before-year', rover.year_reset.map_view, 2169, 91, True)
    warning = match('end-turn-warning', rover.year_reset.warning, False, 91, point=click(before, 'turn-complete'))
    focused = match('end-turn-focused', rover.year_reset.warning, True, 91, point=click(warning, 'yes'))
    seed = folder / 'turn-seed'
    seed.mkdir()
    rover.explore.travel.seed_before_turn(driver, seed, 1)
    call = match('incoming-gaian-channel', rover.incoming, False, 91, point=click(focused, 'ok'))
    closed = match('close-channel-focused', rover.incoming, True, 91, point=click(call, 'close'))
    hostile = match('gaian-hostility', rover.hostility, 91, point=click(closed, 'ok'))
    guide = match('first-contact-guide', rover.guide, False, 92, point=click(hostile, 'ok'))
    match('first-contact-dismissed', rover.current_rover, rover.explore.TARGET, 92, True, point=click(guide, 'close'))
    driver.click(432, 206)
    match('unspent-rover-selected', rover.current_rover, rover.explore.TARGET, 92, True, point=[432, 206])
    edit.key(driver, 'KP_Left')
    blocked = match('western-move-blocked', rover.guide, True, 92, control='KP_Left')
    match('zone-guide-dismissed', rover.current_rover, rover.explore.TARGET, 92, True, point=click(blocked, 'close'))
    edit.key(driver, 'KP_Down')
    match('rover-moves-south', rover.current_rover, rover.SOUTH, 92, True, 3, control='KP_Down')


def edit_unit(image, ocr):
    p = Paint(image, ocr)
    p.frame('editor', 'Editing Unit', (149, 86, 648, 313))
    p.text('title', 'EDITING UNIT (CLOAKING DEVICE)', (201, 88, 600, 114), parent='editor')
    p.frame('flags', 'Unit flags', (155, 119, 640, 281), 'editor')
    for index, name in enumerate(edit.wide.FLAGS):
        y = 125 + 22 * index
        key = f'flag-{index}'
        selected = image.getpixel((611, y + 8)) in edit.editor.SELECTED
        if selected:
            raise VisionError(f'Original Rover unexpectedly has the {name} flag')
        p.add(key, 'option', name, (183, y, 638, y + 20), edit.editor.NORMAL, 'painted-option', 'flags', checked=False)
        p.add(key + '-check', 'checkbox', name, (160, y, 183, y + 20),
              edit.wide.DARK_CHECK, 'painted-checkbox', key, checked=False)
        p.text(key + '-text', name, (185, y + 2, 636, y + 18), edit.DIM_INK, key, verify=False)
    for index, label in enumerate(('MORALE', 'DATA', 'PLAYER', 'HOME', 'OK', 'CANCEL')):
        left = 160 + index * 80
        p.button(label.lower(), label, (left, 289, left + 79, 312), 'editor')
    return p.location()


def moves_draft(image, ocr):
    p = Paint(image, ocr)
    p.frame('dialog', 'Edit Vehicle Data', (189, 86, 611, 222))
    p.text('title', 'EDIT VEHICLE DATA', (316, 91, 489, 113), parent='dialog')
    p.frame('fields', 'Vehicle Data fields', (195, 121, 603, 192), 'dialog')
    for index, (label, value) in enumerate(zip(edit.wide.DATA_LABELS, ('05', '0', '0'), strict=True)):
        y = 125 + 20 * index
        key = f'field-{index}'
        p.text(key + '-label', label, (201, y + 2, 391, y + 17), edit.wide.LIGHT, 'fields', verify=False)
        ink = edit.DIM_INK if index == 2 else edit.wide.LIGHT
        p.text(key, value, (394, y + 4, 394 + len(value) * 7, y + 15), ink, 'fields',
               alternates=('O',) if value == '0' else ())
    p.button('ok', 'OK', (198, 198, 397, 222), 'dialog')
    p.button('cancel', 'CANCEL', (400, 198, 600, 222), 'dialog')
    return {**p.location(), 'draft_damage': 5, 'draft_moves_spent': 0}


def play_mode(image, ocr, editing):
    p = Paint(image, ocr)
    state = 'ACTIVATED' if editing else 'DEACTIVATED'
    p.text('editor-notice', f'SCENARIO EDITOR {state}.', (285, 352, 509, 380), edit.STATUS_INK)
    campaign(p, 2170, 92)
    return p.location()


def editor_tools(image, ocr):
    p = Paint(image, ocr)
    edit.terrain_tools(p)
    campaign(p, 2170, 92)
    return p.location()


def damage_guide(image, ocr):
    p = Paint(image, ocr)
    p.frame('guide', 'Original damage tutorial', (7, 250, 445, 594))
    p.frame('guide-article', 'Damage tutorial text pane', (17, 272, 432, 553), 'guide')
    p.lines('Damage tutorial', (22, 275, 428, 549), 13, 'guide-article',
            {0: 'THIS UNIT HAS BECOME DAMAGED', 4: 'TO REPAIR A DAMAGED UNIT'})
    p.button('close', 'CLOSE', (23, 557, 425, 578), 'guide')
    p.add('tutorial-pointer', 'line', 'Tutorial pointer', (192, 190, 440, 254),
          {(116, 192, 160)}, 'painted-connector', 'guide')
    campaign(p, 2170, 92)
    return p.location()


def damaged_ready(image, ocr):
    p = Paint(image, ocr)
    p.frame('unit-pane', 'Selected unit pane', (4, 400, 138, 596), colors={rover.hud.GREEN_OUTLINE})
    p.text('unit', 'UNITY ROVER', (34, 469, 109, 486), rover.hud.GREEN_TEXT, 'unit-pane')
    p.text('movement', 'MOVES: 1', (11, 517, 89, 528), rover.hud.GREEN_TEXT, 'unit-pane')
    p.text('damage-label', 'DAMAGED:', (11, 527, 63, 539), rover.hud.GREEN_TEXT, 'unit-pane',
           alternates=('CAMAGED:',))
    p.text('damage', '50%', (64, 527, 95, 540), edit.YELLOW, 'unit-pane', verify=False)
    p.add('damaged-map-bar', 'indicator', 'Damaged Rover map status bar', (385, 145, 445, 187),
          {edit.YELLOW}, 'painted-status')
    p.add('damaged-stack-bar', 'indicator', 'Damaged Rover tile stack status bar', (143, 538, 171, 575),
          {edit.YELLOW}, 'painted-status')
    campaign(p, 2170, 92)
    return p.location()


def notice(image, ocr, result=False):
    p = Paint(image, ocr)
    colors = {edit.editor.OUTLINE}
    p.frame('notice', 'Monolith result' if result else 'Monolith investigation', (144, 86, 655, 347), colors=colors)
    p.text('title', 'OPERATIONS DIRECTOR', (289, 91, 514, 116), parent='notice')
    p.frame('body', 'Monolith message pane', (348, 118, 650, 237), 'notice', colors)
    art = rover.explore.vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('illustration', 'image', 'Monolith illustration', art, 'painted-art', 'notice')
    campaign(p, 2170, 92)
    return p


def choices(image, ocr, selection):
    p = notice(image, ocr)
    p.lines('Monolith investigation', (350, 118, 647, 235), 1, 'body', {0: 'WE HAVE FOUND A MYSTERIOUS MONOLITH'})
    rows = (('leave', 'LEAVE IT ALONE.', 247, 295), ('investigate', 'INVESTIGATE.', 269, 285),
            ('always', 'ALWAYS INVESTIGATE MONOLITHS.', 291, 437))
    for key, label, y, right in rows:
        p.option(key, label, (151, y, 647, y + 23), key == selection, 'notice', label_right=right)
    p.button('ok', 'OK', (149, 320, 650, 345), 'notice')
    return {**p.location(), 'selected': selection}


def investigation_result(image, ocr):
    p = notice(image, ocr, True)
    p.lines('Monolith enhancement', (350, 118, 647, 235), 2, 'body',
            {0: 'THE ARCANE TECHNOLOGY OF THE MONOLITH ENHANCED', 1: 'OUR UNIT TO VETERAN'})
    p.button('ok', 'OK', (149, 248, 650, 275), 'notice')
    return {**p.location(), 'announced_morale': 'Veteran (+)'}


def returned_map(image, ocr):
    try:
        caption = edit.paint.text(image, (289, 91, 514, 116), edit.editor.BLUE, ocr, compact=True)
    except VisionError:
        caption = ''
    if caption == 'OPERATIONSDIRECTOR':
        raise VisionError('Original Monolith dialog is still open')
    p = Paint(image, ocr)
    for key, label, face, sample, glyph in (
        ('menu', 'MENU', (0, 348, 132, 390), (20, 370), (22, 359, 108, 379)),
        ('commlink', 'COMMLINK', (667, 348, 800, 391), (695, 373), (684, 360, 791, 381)),
    ):
        bounds = rover.hud.button_face(image, face, sample, rover.hud.HUD_BUTTON)
        p.put(key, 'button', label, bounds, 'painted-control')
        p.text(key + '-label', label, glyph, rover.hud.ORANGE_TEXT, key)
    campaign(p, 2170, 92)
    return p.location()


def observe(driver, memory, ocr, folder, spec, opening):
    trace = []

    def record(phase, reader, *parameters, point=None, control=None):
        row = rover.checkpoint(driver, memory, ocr, folder, phase, reader, *parameters, point=point, control=control)
        trace.append(row)
        return row['locations']

    def click(part, identity):
        return rover.click(driver, part, identity)

    def actor(pose, damage, spent):
        unit, = [unit for unit in trace[-1]['world']['units'] if unit['slot'] == rover.ROVER_SLOT]
        if (unit['owner'], unit['home_slot'], unit['design'], unit['x'], unit['y'], unit['damage'], unit['moves_spent']) != (
                5, 2, 11, *pose, damage, spent):
            raise ProtocolError(f'Original damaged Rover differs at {trace[-1]["id"]}')

    game_menu = spec['menu_point']
    driver.click(*game_menu)
    main_menu = record('main-menu', lambda image, _ocr: edit.root_menu(image), point=game_menu)
    header, = (element for element in main_menu['headers'] if element['label'] == 'SCENARIO')
    header_point = list(rover.explore.vehicle.stock.center(header['bounds']))
    driver.click(*header_point)
    menu_labels = edit.reference_menu()
    inactive = record('scenario-disabled', edit.scenario_menu, menu_labels, False, point=header_point)
    warning = record('editor-warning', edit.warning, False, point=click(inactive, 'row-0'))
    confirmed = record('editor-warning-focused', edit.warning, True, point=click(warning, 'yes'))
    record('editor-activated', play_mode, True, point=click(confirmed, 'ok'))
    driver.click(*header_point)
    active = record('scenario-enabled', edit.scenario_menu, menu_labels, True, point=header_point)
    edit_menu = record('edit-unit-panel', edit_unit, point=click(active, 'row-4'))
    original = record('vehicle-data-before', edit.data_panel, '0', False, point=click(edit_menu, 'data'))
    point = click(original, 'field-0')
    edit.key(driver, '5')
    damage = record('draft-damage', edit.data_panel, '05', True, point=point, control='5')
    point = click(damage, 'field-1')
    edit.key(driver, 'BackSpace', '0')
    draft = record('draft-moves', moves_draft, point=point, control='BackSpace, 0')
    if any(row['world'] != opening['world'] for row in trace):
        raise ProtocolError('Original editor drafts changed the committed world')
    record('damage-fixture-applied', editor_tools, point=click(draft, 'ok'))
    actor(rover.SOUTH, 5, 0)
    edit.key(driver, 'ctrl+k')
    record('restored-play-mode', play_mode, False, control='Ctrl+K')
    actor(rover.SOUTH, 5, 0)

    point = spec['rover_point']
    driver.click(*point)
    guide = record('damage-guide', damage_guide, point=point)
    record('damaged-rover-ready', damaged_ready, point=click(guide, 'close'))
    actor(rover.SOUTH, 5, 0)
    edit.key(driver, 'KP_Up')
    default = record('monolith-choice-default', choices, 'leave', control='KP_Up')
    actor(rover.explore.TARGET, 5, 3)

    investigate = spec['choice'] == 'investigate'
    chosen = default
    if investigate:
        chosen = record('monolith-investigate-focused', choices, 'investigate', point=click(default, 'investigate'))
        actor(rover.explore.TARGET, 5, 3)
    seed = folder / 'investigation-seed'
    seed.mkdir()
    receipt = rover.explore.travel.seed_before_turn(driver, seed, spec['rng_seed_before_choice'])
    point = click(chosen, 'ok')
    if investigate:
        result = record('monolith-investigation-result', investigation_result, point=point)
        actor(rover.explore.TARGET, 0, 6)
        point = click(result, 'ok')
    phase = 'monolith-investigation-dismissed' if investigate else 'monolith-left-alone'
    record(phase, returned_map, point=point)
    actor(rover.explore.TARGET, 0 if investigate else 5, 6 if investigate else 3)
    return trace, receipt


def capture(args, folder, spec, expected):
    if spec['viewport'] != list(startup.SIZE):
        raise ProtocolError('Expected the original physical 800×600 viewport')
    source, compact = folder / 'source', folder / 'compact'
    source.mkdir()
    compact.mkdir()
    supplies, = read_json(rover.explore.CASES)['cases']
    with ExitStack() as cleanup:
        ocr = cleanup.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, _, _ = CLASSIC.source_save.source_capture(args, ocr, source, supplies['input'])
        driver = cleanup.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        loaded = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if loaded.exists():
            raise ProtocolError('Original Monolith decision save destination already exists')
        loaded.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, loaded)
        startup.load_conquer(driver, ocr, compact)
        prefix, _ = rover.opening(driver, ocr, compact, stages[-1]['world'], True)
        memory = cleanup.enter_context(closing(native.ClassicMemory(driver)))
        match_opening(driver, memory, ocr, compact, expected)
        trace, receipt = observe(driver, memory, ocr, compact, spec, expected['trace'][-2])
        if loaded.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Monolith decision changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': rover.explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
        'source': {**prefix, 'matched_movement_case': ROUTE_ID, 'matched_movement_checkpoints': 12},
        'choice': spec['choice'], 'rng_fixture': {'seed': spec['rng_seed_before_choice'], 'readback': receipt},
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{argument}', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected the declared original Monolith decision cases')
    archive = validate_observations(read_json(ROUTE), read_json(rover.CASES))
    args.artifacts.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    rows = []
    for case in suite['cases']:
        folder = Path(tempfile.mkdtemp(prefix='classic-monolith-decisions-800-', dir=args.artifacts))
        metadata, result = capture(args, folder, case['input'], archive[ROUTE_ID])
        (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
        rows.append({'id': case['id'], 'status': 'ok', 'output': result})
    if fingerprint() != before:
        raise ProtocolError('Original Monolith decision recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before), rows)


if __name__ == '__main__':
    main()
