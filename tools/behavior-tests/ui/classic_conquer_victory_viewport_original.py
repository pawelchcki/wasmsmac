#!/usr/bin/env python3
"""Observe the original Classic Conquer victory at a physical 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_conquer_ending_viewport_original as ending
from ui import classic_conquer_eradication_original as wide
from ui import classic_conquer_save_resume_original as saved
from ui import classic_datalinks_viewport_original as startup
from ui import classic_preferences_compact_gamma_original as preferences
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-conquer-victory-viewport.json'
WIDE = UI / 'observations/smac-gog-classic-conquer-eradication.json'
SAVE = UI / 'observations/smac-gog-classic-conquer-save-resume.json'
END_BOUNDARY = 'final-objectives-acknowledged'
CLASSIC, Paint = startup.classic, vehicle.Paint
EDITOR, HUD = vehicle.editor, vehicle.hud
FILENAME = CLASSIC.original_map.FILE


def fingerprint():
    digest = sha256(ending.fingerprint().encode() + wide.fingerprint().encode() + preferences.fingerprint().encode())
    for path in (Path(__file__), CASES, WIDE, SAVE, saved.CASES, Path(saved.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def verify_first_capture(actual, frozen, supported_edges):
    # A wide Support animation moves only the city map's left painted edge.
    # The source fixture is guarded independently of every compact rectangle.
    projection = deepcopy(actual)
    old, = (step for step in frozen['trace'] if step['id'] == 'captured-support')
    new, = (step for step in projection['trace'] if step['id'] == 'captured-support')
    bounds = new['locations']['panes']['city_map']
    if bounds[0] not in supported_edges:
        raise ProtocolError(f'Original wide Support map left edge differs: {bounds[0]}')
    bounds[0] = old['locations']['panes']['city_map'][0]
    if projection != frozen:
        raise ProtocolError('Original Classic Conquer first capture differs from the frozen prefix')


def save_source(args, ocr, folder, spec):
    captures = read_json(wide.first.CASES)
    capture, = captures['cases']
    configs = read_json(wide.CASES)
    config, = (row['input'] for row in configs['cases'] if row['id'] == spec['source_case'])
    first = validate_observations(read_json(wide.PREFIX), captures)[config['prefix']]
    original = validate_observations(read_json(WIDE), configs)[spec['source_case']]
    original_stages = {point['id']: point for point in original['trace']}
    with closing(wide.stock.classic.ClassicDriver(args.assets, args.wine, folder)) as driver:
        scenario = driver.executable.parent / 'scenarios' / Path(capture['input']['asset']).parent / 'scenario.txt'
        if sha256(scenario.read_bytes()).hexdigest() != config['scenario_text_sha256']:
            raise ProtocolError('Original Classic Conquer scenario script differs')
        verify_first_capture(wide.first.capture(driver, ocr, folder, capture['input']), first,
                             spec['source_support_map_left_edges'])
        replay = 0
        for step in config['steps']:
            if step.get('seed_before') and wide.first.seed(driver, folder, config['seed']) != original['seed_readback']:
                raise ProtocolError('Original Classic Conquer second capture seed receipt differs')
            wide.first.press(driver, step['actions'])
            locations = wide.settled_step(driver, ocr, folder, step)
            world = wide.state(driver)
            phase = step['id']
            actual = {'id': phase, 'view': step['view'], 'locations': locations, 'world': world}
            if actual != original_stages[phase]:
                raise ProtocolError(f'Original Classic Conquer second capture differs at {phase}')
            replay += 1
            if step['view'] == 'combat':
                time.sleep(1.35)
            if phase == END_BOUNDARY:
                break
        if phase != END_BOUNDARY or replay != spec['source_followup_checkpoints']:
            raise ProtocolError('Original Classic Conquer did not reach the verified pre-victory save boundary')

        file = driver.executable.parent / 'saves' / FILENAME
        if file.exists():
            raise ProtocolError('Original Classic Conquer pre-victory save already exists')
        suite = read_json(saved.CASES)
        original_save, = validate_observations(read_json(SAVE), suite).values()
        references = {stage['id']: stage['locations'] for stage in original_save['trace']}
        save_steps = suite['cases'][0]['input']['steps'][1:5]
        for step in save_steps:
            saved.press(driver, step['actions'], FILENAME)
            if step['view'] == 'save':
                read = lambda image: saved.observe(image, ocr, step, FILENAME)
            else:
                read = lambda image: wide.map_view(image, ocr, 'last-map')
            located = wide.stock.landing.settled(driver, ocr, folder / f"{step['id']}.png", read)
            if step['view'] == 'save' and located != references[step['id']]:
                raise ProtocolError(f"Original Classic Conquer save differs at {step['id']}")
            if wide.state(driver) != world:
                raise ProtocolError('Original Classic Conquer pre-victory save changed the live world')
        if not file.is_file() or not file.stat().st_size:
            raise ProtocolError('Original Classic Conquer pre-victory save was never written')
        copy = folder / FILENAME
        shutil.copyfile(file, copy)
        if file.read_bytes() != copy.read_bytes():
            raise ProtocolError('Original Classic private pre-victory save bytes did not copy')
        receipt = {'case': spec['source_case'], 'first_capture_checkpoints': len(first['trace']),
                   'last_capture_checkpoints': replay, 'save_steps': len(save_steps), 'end_boundary': END_BOUNDARY,
                   'wide_support_map_left_edges': spec['source_support_map_left_edges'],
                   'executable_sha256': driver.metadata['executable_sha256'], 'record_sha256': sha256(WIDE.read_bytes()).hexdigest()}
    return copy, world, original_stages['scenario-victory']['world'], receipt


def campaign(p, year):
    p.text('year', f'MISSION YEAR {year}', (560, 558, 675, 573), HUD.TEAL_TEXT)
    p.text('energy', 'ENERGY: 178', (560, 573, 675, 589), HUD.TEAL_TEXT, alternates=('ENEROY: 178',))


def map_guide(image, ocr, year, guide):
    p = Paint(image, ocr)
    campaign(p, year)
    for key, label, area in (
        ('virgin-soil', 'VIRGIN SOIL', (396, 229, 485, 248)),
        ('high-garden', "GAIA'S HIGH GARDEN", (604, 201, 744, 217)),
    ):
        p.text(key, label, area, (137, 166, 166),
               alternates=("GAIA'S HIAH GARDEN",) if key == 'high-garden' else ())
    p.text('turn-complete', 'TURN COMPLETE', (590, 402, 798, 430), HUD.ORANGE_TEXT)
    p.add('turn', 'button', 'Turn Complete', (555, 396, 799, 431), {HUD.ORANGE_TEXT}, 'painted-outline')
    p.frame('unit-pane', 'Selected unit pane', (4, 399, 137, 469), colors={HUD.GREEN_OUTLINE})
    if guide:
        p.frame('guide', 'Virgin Soil Hold guide', (6, 473, 445, 594))
        p.frame('guide-text', 'Hold guide text pane', (16, 492, 431, 555), 'guide')
        p.lines('Hold guide', (22, 496, 425, 548), 3, 'guide-text',
                {0: 'THIS UNITY ROVER UNIT'})
        p.button('hide-guide', "DON'T SHOW AGAIN", (23, 554, 223, 580), 'guide')
        p.button('close-guide', 'CLOSE', (225, 554, 425, 580), 'guide')
        p.add('pointer', 'line', 'Hold guide pointer to Virgin Soil', (221, 205, 444, 474), {(116, 192, 160)},
              'painted-connector', 'guide')
    else:
        p.text('selected-unit', 'UNITY ROVER', (34, 469, 107, 485), HUD.GREEN_TEXT)
        p.text('tile-xy', '(23,13)', (183, 510, 238, 528), HUD.GREEN_TEXT)
        p.text('home', 'INDEPENDENT', (10, 505, 105, 519), HUD.GREEN_TEXT)
    return {**p.location(), 'tile_xy': [23, 13], 'guide_visible': guide}


def read_preferences(image, ocr, page):
    layout = preferences.preferences(image, ocr, page)
    if page == 'audio-visual':
        choices = {row['label']: row['checked'] for row in layout['rows']}
        for flag in ('SECRET PROJECT MOVIES.', 'INTERLUDES.'):
            if choices.get(flag) is not False:
                raise VisionError(f'Original compact victory preference {flag} did not survive the save/load')
    return layout


def panel(image, ocr, phase, year, affirmative=False):
    p = Paint(image, ocr)
    campaign(p, year)
    if phase == 'objectives':
        p.frame('dialog', 'Scenario Objectives', (166, 85, 632, 308))
        p.frame('message', 'Scenario objective counts', (171, 118, 628, 283), 'dialog')
        p.text('title', 'SCENARIO', (344, 94, 453, 114), parent='dialog')
        for ident, text, area in (
            ('heading', 'SCENARIO OBJECTIVES', (304, 138, 482, 158)),
            ('target', 'OBJECTIVES NEEDED FOR VICTORY: 3', (295, 172, 508, 194)),
            ('sudden-death', 'OBJECTIVES NEEDED FOR SUDDEN DEATH VICTORY: 3', (257, 206, 541, 228)),
            ('achieved', 'OBJECTIVES ACHIEVED SO FAR: 3', (304, 240, 495, 262)),
        ):
            p.text(ident, text, area, parent='message')
        p.button('ok', 'OK', (177, 282, 621, 309), 'dialog')
        return {**p.location(), 'objectives': {'achieved': 3, 'victory': 3, 'sudden_death': 3}}
    if phase == 'turn-warning':
        p.frame('dialog', 'Operations Director turn warning', (228, 86, 568, 236))
        p.text('title', 'OPERATIONS DIRECTOR', (300, 93, 500, 114), parent='dialog')
        p.lines('Unmoved unit warning', (236, 120, 559, 158), 2, 'dialog',
                {0: 'SOME OF OUR UNITS HAVE NOT YET MOVED', 1: 'REALLY WANT'})
        p.option('cancel-turn', 'CANCEL.', (239, 164, 557, 183), not affirmative, 'dialog', label_right=300)
        p.option('yes', 'YES, END THE TURN.', (239, 186, 557, 205), affirmative, 'dialog', label_right=376)
        p.button('ok', 'OK', (239, 212, 558, 237), 'dialog')
        return p.location()
    if phase == 'victory':
        p.frame('dialog', 'Victory', (166, 85, 632, 274))
        p.frame('message', 'Original scenario victory announcement', (171, 118, 628, 246), 'dialog')
        p.text('title', 'VICTORY', (358, 94, 443, 114), parent='dialog')
        p.text('congratulations', 'CONGRATULATIONS!', (327, 138, 472, 158), parent='message')
        p.text('leader', 'COLONEL SANTIAGO OF THE SPARTANS', (290, 172, 510, 192), parent='message')
        p.text('outcome', 'YOU HAVE WON THE SCENARIO!', (281, 204, 517, 224), parent='message')
        p.button('ok', 'OK', (177, 248, 621, 275), 'dialog')
        return {**p.location(), 'outcome': 'scenario-victory'}
    raise ProtocolError(f'Unexpected compact victory panel {phase}')


def score(image, ocr):
    p = Paint(image, ocr)
    p.frame('report', 'Spartan Alpha Centauri Score', (73, 13, 728, 338), colors=ending.REPORT_FRAME)
    p.text('title', ending.SCORE, (264, 20, 538, 40), ending.wide.GRAY_BLUE, 'report')
    for key, caption, value, y, color in (
        ('objectives', '3 OBJECTIVES ACHIEVED', '+300', 44, ending.wide.SCORE_GREEN),
        ('victory', 'VICTORY', '+100', 58, ending.wide.SCORE_GREEN),
        ('total', 'ALPHA CENTAURI SCORE', '400', 86, ending.wide.TOTAL_GREEN),
    ):
        p.text(key, caption, (81, y, 228, y + 18), color, 'report')
        p.text(key + '-points', value, (677, y, 717, y + 18), color, 'report')
    p.text('ending', 'VICTORY!', (81, 112, 144, 133), ending.wide.SCORE_GREEN, 'report')
    p.text('editor-marker', 'CHEATED!', (320, 289, 480, 330), (255, 0, 0), 'report')
    p.button('datalinks', 'DATALINKS', (150, 338, 400, 365), 'report')
    p.button('close', 'CLOSE', (401, 338, 649, 365), 'report')
    for key, label, area in (
        ('report-left', 'Left report pane', (4, 396, 244, 597)),
        ('report-center', 'Central report pane', (255, 399, 544, 521)),
        ('report-right', 'Right report pane', (551, 395, 798, 597)),
        ('report-tabs', 'Report tab strip', (240, 532, 550, 597)),
    ):
        p.frame(key, label, area)
    p.text('hud-report', ending.SCORE, (276, 413, 525, 438), ending.wide.GRAY_BLUE, 'report-center')
    p.add('report-badge', 'image', 'Score report badge', (270, 469, 310, 509),
          {(104, 140, 196), (120, 164, 212)}, 'painted-icon', 'report-center')
    for icon, name in zip(CLASSIC.icons(image, 6), ending.reports.REPORTS, strict=True):
        p.put(f"report-tab-{icon['index']}", 'tab', name, icon['bounds'], 'painted-icon', 'report-tabs',
              selected=icon['selected'])
    return {**p.location(), 'score': {'objectives': 3, 'objective_points': 300, 'victory_bonus': 100,
                                      'total': 400, 'ending': 'Victory'}}


def replay(image, ocr):
    p = Paint(image, ocr)
    p.frame('replay', 'Original Replay viewport', (0, 0, 800, 600), colors={vehicle.paint.FRAME})
    p.text('title', 'REPLAY: 2169', (347, 5, 453, 23), parent='replay')
    p.button('close', 'CLOSE', (1, 576, 799, 598), 'replay')
    area = (1, 24, 799, 574)
    counts = {color: count for count, color in image.crop(area).getcolors(32)}
    if ending.wide.REPLAY_LAYERS[1] in counts:
        raise VisionError('Original victory Replay unexpectedly shows the earlier bright green map layer')
    layers = []
    for index in (0, 2):
        color = ending.wide.REPLAY_LAYERS[index]
        item = p.add(f'map-layer-{index}', 'image', f'Replay map layer {index + 1}', area, {color},
                     'painted-color-layer', 'replay')
        layers.append({'rgb': list(color), 'name': item['label'], 'pixels': counts[color]})
    return {**p.location(), 'terminal_year': 2169, 'layers': layers}


def game_over(image, ocr, choice):
    p = Paint(image, ocr)
    campaign(p, 2170)
    p.frame('dialog', 'Game Over, Man!', (143, 86, 655, 321))
    p.text('title', 'GAME OVER, MAN!', (324, 93, 474, 114), parent='dialog')
    p.frame('message', 'Game-over message', (349, 117, 649, 163), 'dialog')
    p.lines('Game-over message', (354, 119, 648, 159), 2, 'message',
            {0: 'NO FURTHER SCORE WILL', 1: 'BE ENTERED'})
    art = vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('art', 'image', 'Game-over artwork', art, 'painted-art', 'dialog')
    p.option('done', "GOOD! I'M DONE! NOW GO AWAY!", (153, 250, 644, 269), choice == 'done', 'dialog', 352)
    selected = image.getpixel((635, 279)) in EDITOR.SELECTED
    if selected != (choice == 'continue'):
        raise VisionError('Original victory Game Over Continue focus differs')
    caption = 'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...'
    p.add('continue', 'option', caption, (153, 272, 644, 291), EDITOR.SELECTED if selected else EDITOR.NORMAL,
          'painted-selection', 'dialog', selected=selected)
    p.text('continue-label', caption, (157, 273, 466, 290), EDITOR.BLACK, 'continue',
           alternates=('WAIT, LEMME JUST PLAY A COUPLE MORE FURNS...',))
    p.button('ok', 'OK', (152, 298, 645, 323), 'dialog')
    return {**p.location(), 'choice': choice}


def route(driver, ocr, folder, start, victory):
    trace = []

    def observe(phase, reader, *args, expected=start):
        locations = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        stage = {'id': phase, 'locations': locations}
        if expected is None:
            state = ending.wide.replay_boundary(driver)
            if state != {'map_dimensions': [48, 48], 'base_count': 13, 'unit_count': 8}:
                raise ProtocolError('Original compact victory Replay header differs')
            stage['replay_runtime'] = state
        else:
            actual = wide.state(driver)
            if actual != expected:
                raise ProtocolError(f'Original compact victory live world differs at {phase}')
            stage['world'] = actual
        trace.append(stage)
        return locations

    def click(layout, key):
        target, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, target['bounds'])

    def preference(layout, key):
        startup.click(driver, layout['controls'][key]['painted_bounds'])

    observe('loaded-hold-guide', map_guide, 2169, True)
    vehicle.key(driver, 'ctrl+p')
    basic = observe('preferences-open', read_preferences, 'basic')
    preference(basic, 'AUDIO/VISUAL PREFERENCES')
    audiovisual = observe('loaded-presentation-flags', read_preferences, 'audio-visual')
    preference(audiovisual, 'CANCEL')
    observe('preferences-closed', map_guide, 2169, False)
    vehicle.key(driver, 'equal')
    before = observe('objectives-before-turn', panel, 'objectives', 2169)
    click(before, 'ok')
    ready = observe('ready-for-victory-turn', map_guide, 2169, False)
    click(ready, 'turn')
    warning = observe('turn-warning', panel, 'turn-warning', 2169, False)
    click(warning, 'yes')
    yes = observe('turn-yes', panel, 'turn-warning', 2169, True)
    click(yes, 'ok')
    won = observe('victory', panel, 'victory', 2170, expected=victory)
    click(won, 'ok')
    report = observe('spartan-victory-score', score, expected=victory)
    click(report, 'close')
    terminal = observe('terminal-replay', replay, expected=None)
    click(terminal, 'close')
    done = observe('game-over', game_over, 'done', expected=victory)
    click(done, 'continue')
    continuing = observe('continue-focused', game_over, 'continue', expected=victory)
    click(continuing, 'ok')
    guide = observe('continued-hold-guide', map_guide, 2170, True, expected=victory)
    click(guide, 'close-guide')
    observe('continued-map', map_guide, 2170, False, expected=victory)
    vehicle.key(driver, 'equal')
    objectives = observe('continued-objectives', panel, 'objectives', 2170, expected=victory)
    click(objectives, 'ok')
    observe('returned-to-scenario', map_guide, 2170, False, expected=victory)
    return trace


def capture(args, folder, spec):
    origin, target = folder / 'source', folder / 'compact'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, start, victory, receipt = save_source(args, ocr, origin, spec)
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, target)))
        path = driver.executable.parent / 'saves' / FILENAME
        if path.exists():
            raise ProtocolError('Original compact victory private save already exists')
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, path)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, start, victory)
        if source.read_bytes() != path.read_bytes():
            raise ProtocolError('Original compact victory changed the private copied save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
                      'source': {**receipt, 'bytes_preserved': True}, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original Classic compact Conquer victory case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-victory-800-', dir=args.artifacts))
    metadata, result = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic compact victory recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    main()
