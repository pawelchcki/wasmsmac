#!/usr/bin/env python3
"""Observe the original Classic scenario score, Replay and Done at 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_conquer_time_limit_original as wide
from ui import classic_datalinks_viewport_original as startup
from ui import classic_report_icons_original as reports
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-conquer-ending-viewport.json'
PRIOR = UI / 'observations/smac-gog-classic-conquer-time-limit.json'
classic, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
DATALINKS = startup.paint
FIELD_VALUE = wide.parameters_ui.INPUT_INK
FIELD_SELECTION = wide.parameters_ui.SELECTION
ADVANCED = 'ADVANCED CONCEPTS'
SCORING = 'SCORING'
SCENARIO_VICTORY = 'VICTORY (SCENARIO)'
SCORE = 'SPARTAN ALPHA CENTAURI SCORE'
REPORT_FRAME = {(59, 90, 51)}


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + vehicle.fingerprint().encode() + wide.fingerprint().encode())
    for path in (Path(__file__), CASES, PRIOR, Path(reports.__file__), Path(classic.viewport.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def campaign(p, year):
    p.text('mission-year', f'MISSION YEAR {year}', (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text('credits', 'ENERGY: 91', (560, 573, 675, 589), hud.TEAL_TEXT, alternates=('ENEROY: 91',))


def parameters(image, ocr, final, draft=False):
    p = Paint(image, ocr)
    p.frame('dialog', 'Scenario Parameters', (178, 86, 620, 307))
    p.text('title', 'SCENARIO PARAMETERS', (291, 92, 505, 115), parent='dialog')
    p.frame('fields', 'Scenario parameter fields', (184, 120, 616, 271), 'dialog')
    fields = []
    for index, (label, value) in enumerate(zip(wide.parameters_ui.PARAMETERS, (3, 3, 100, 100, 2100, final, -2),
                                               strict=True)):
        y = 125 + 20 * index
        area = (418, y, 459, y + 18)
        selected = any(color == FIELD_SELECTION for _, color in image.crop(area).getcolors(800))
        if selected == (index == 5 and draft):
            raise VisionError(f'Original Scenario Parameters field {label} focus differs')
        field = f'field-{index}'
        p.text(field + '-label', label, (188, y, 409, y + 18), FIELD_VALUE, 'fields', verify=False)
        if selected:
            region = tuple(p.add(field + '-selection', 'selection', label, area, {FIELD_SELECTION},
                                 'painted-selection', 'fields', selected=True)['bounds'])
        else:
            region = area
        digits = p.text(field, str(value), region, editor.BLACK if selected else FIELD_VALUE, 'fields',
                        alternates=('—2',) if value == -2 else ())
        fields.append({'label': label, 'rendered_value': value, 'selected_text': selected,
                       'glyph_bounds': digits['bounds']})
    p.button('ok', 'OK', (188, 276, 398, 304), 'dialog')
    p.button('cancel', 'CANCEL', (400, 276, 610, 304), 'dialog')
    campaign(p, 2169)
    return {**p.location(), 'fields': fields, **vehicle.root_menu(image)}


def editor_activated(image, ocr):
    p = Paint(image, ocr)
    vehicle.terrain_tools(p)
    p.text('editor-notice', 'SCENARIO EDITOR ACTIVATED.', (306, 355, 483, 376), vehicle.STATUS_INK)
    campaign(p, 2169)
    return {**p.location(), **vehicle.root_menu(image)}


def editor_deactivated(image, ocr):
    p = Paint(image, ocr)
    vehicle.rover_hud(p, 0)
    p.text('editor-notice', 'SCENARIO EDITOR DEACTIVATED.', (298, 355, 494, 376), vehicle.STATUS_INK)
    campaign(p, 2169)
    return p.location()


def objectives(image, ocr):
    p = Paint(image, ocr)
    p.frame('dialog', 'Original scenario objectives', (166, 85, 632, 308))
    p.text('title', 'SCENARIO', (344, 94, 453, 114), parent='dialog')
    p.frame('objective-pane', 'Scenario objectives pane', (171, 118, 628, 283), 'dialog')
    values = (
        ('heading', 'SCENARIO OBJECTIVES', (304, 138, 482, 158)),
        ('victory', 'OBJECTIVES NEEDED FOR VICTORY: 3', (295, 172, 508, 194)),
        ('sudden-death', 'OBJECTIVES NEEDED FOR SUDDEN DEATH VICTORY: 3', (257, 206, 541, 228)),
        ('achieved', 'OBJECTIVES ACHIEVED SO FAR: 1', (304, 240, 495, 262)),
    )
    for key, text, region in values:
        p.text(key, text, region, parent='objective-pane')
    p.button('ok', 'OK', (177, 282, 621, 309), 'dialog')
    campaign(p, 2169)
    return {**p.location(), 'objectives': {'achieved': 1, 'victory': 3, 'sudden_death': 3}}


def turn_warning(image, ocr, yes):
    p = Paint(image, ocr)
    p.frame('dialog', 'Operations Director turn warning', (228, 86, 568, 236))
    p.text('title', 'OPERATIONS DIRECTOR', (300, 93, 500, 114), parent='dialog')
    p.lines('Unmoved unit warning', (236, 120, 559, 158), 2, 'dialog',
            {0: 'SOME OF OUR UNITS HAVE NOT YET MOVED', 1: 'REALLY WANT'})
    p.option('cancel-turn', 'CANCEL.', (239, 164, 557, 183), not yes, 'dialog', label_right=300)
    p.option('yes', 'YES, END THE TURN.', (239, 186, 557, 205), yes, 'dialog', label_right=376)
    p.button('ok', 'OK', (239, 212, 558, 237), 'dialog')
    campaign(p, 2169)
    return p.location()


def deadline(image, ocr):
    p = Paint(image, ocr)
    p.frame('dialog', 'End of Scenario', (165, 86, 635, 242))
    p.text('title', 'END OF SCENARIO', (326, 93, 474, 114), parent='dialog')
    p.frame('announcement', 'End of Scenario message', (170, 118, 629, 214), 'dialog')
    p.text('end-year', 'M.Y. 2170', (368, 138, 432, 160), parent='announcement')
    p.text('end-message', 'END OF SCENARIO', (328, 169, 473, 193), parent='announcement')
    p.button('ok', 'OK', (177, 215, 621, 242), 'dialog')
    campaign(p, 2170)
    return p.location()


def score(image, ocr):
    p = Paint(image, ocr)
    p.frame('report', 'Spartan Alpha Centauri Score', (73, 13, 728, 338), colors=REPORT_FRAME)
    p.text('title', SCORE, (264, 20, 538, 40), wide.GRAY_BLUE, 'report')
    p.text('objectives', '1 OBJECTIVES ACHIEVED', (81, 44, 228, 63), wide.SCORE_GREEN, 'report')
    p.text('objectives-points', '+100', (677, 44, 717, 64), wide.SCORE_GREEN, 'report')
    p.text('total', 'ALPHA CENTAURI SCORE', (81, 71, 228, 94), wide.TOTAL_GREEN, 'report')
    p.text('total-points', '100', (688, 70, 717, 92), wide.TOTAL_GREEN, 'report')
    p.text('ending', 'DEFEAT!', (81, 98, 144, 117), wide.SCORE_GREEN, 'report')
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
    p.text('hud-report', SCORE, (276, 413, 525, 438), wide.GRAY_BLUE, 'report-center')
    p.add('report-badge', 'image', 'Score report badge', (270, 469, 310, 509),
          {(104, 140, 196), (120, 164, 212)}, 'painted-icon', 'report-center')
    for icon, name in zip(classic.icons(image, 6), reports.REPORTS, strict=True):
        p.put(f"report-tab-{icon['index']}", 'tab', name, icon['bounds'], 'painted-icon', 'report-tabs',
              selected=icon['selected'])
    return {**p.location(), 'score': {'objectives': 1, 'objective_points': 100, 'total': 100, 'ending': 'Defeat'}}


def datalinks(image, ocr, article, list_index):
    categories = startup.compact.categories(image, ocr)
    selected, = (row['label'] for row in categories if row['selected'])
    if selected != ADVANCED:
        raise VisionError('Original score Datalinks opened an unexpected category')
    area = (31, 32, 229, 322)
    regular = DATALINKS.color_bands(image, area, DATALINKS.BLUE_TITLE, gap=1)
    highlighted = DATALINKS.color_bands(image, area, DATALINKS.BUTTON, minimum_width=100)
    spans = sorted([(box, False) for box in regular] + [(box, True) for box in highlighted],
                   key=lambda span: span[0][1])
    rows = []
    for index, (box, active) in enumerate(spans):
        left, top, right, bottom = box
        glyph_box = (left + 1, top + 1, right - 1, bottom - 1) if active else tuple(box)
        text = startup.ocr_text(image, ocr, glyph_box, startup.compact.DARK if active else DATALINKS.BLUE_TITLE)
        rows.append({'index': index, 'label': text['label'], 'bounds': box, 'glyph_bounds': text['bounds'],
                     'selected': active})
    if len(rows) != 14 or [(r['index'], r['label']) for r in rows if r['selected']] != [(list_index, article)]:
        raise VisionError('Original Advanced Concepts list or selected article differs')
    region = (242, 33, 770, 323)
    lines = startup.bands(image, region, startup.compact.CONTENT_TEXT, article)
    spans = startup.bands(image, region, startup.INLINE_INK, 'Highlighted reference')
    if (len(lines), len(spans)) != ((11, 7) if article == SCORING else (3, 0)):
        raise VisionError('Original Advanced Concepts article line or reference count differs')
    return {
        'category_controls': categories,
        'library': {'bounds': DATALINKS.paint(image, (19, 0, 234, 329), DATALINKS.OUTLINE),
                    'title': startup.compact.text(image, ocr, (28, 7, 228, 29), DATALINKS.BLUE_TITLE, ADVANCED),
                    'rows': rows},
        'article': {'bounds': DATALINKS.paint(image, (233, 0, 781, 329), DATALINKS.OUTLINE),
                    'title': startup.compact.text(image, ocr, (240, 7, 768, 31), DATALINKS.BLUE_TITLE, article),
                    'text_lines': lines, 'highlighted_reference_lines': spans},
        'footer': {key: startup.compact.button(image, ocr, box) for key, box in
                   (('back', (150, 331, 400, 359)), ('exit', (401, 331, 652, 359)))},
        'lower-pane': {'label': 'Datalinks center pane', 'bounds': DATALINKS.paint(
            image, (258, 403, 544, 581), {paint.FRAME})},
    }


def replay(image, ocr):
    p = Paint(image, ocr)
    p.frame('replay', 'Original Replay viewport', (0, 0, 800, 600), colors={paint.FRAME})
    p.text('title', 'REPLAY: 2169', (347, 5, 453, 23), parent='replay')
    p.button('close', 'CLOSE', (1, 576, 799, 598), 'replay')
    area = (1, 24, 799, 574)
    counts = {color: count for count, color in image.crop(area).getcolors(32)}
    layers = []
    for index, color in enumerate(wide.REPLAY_LAYERS):
        measure = p.add(f'map-layer-{index}', 'image', f'Replay map layer {index + 1}', area, {color},
                        'painted-color-layer', 'replay')
        layers.append({'rgb': list(color), 'name': measure['label'], 'pixels': counts[color]})
    return {**p.location(), 'terminal_year': 2169, 'layers': layers}


def game_over(image, ocr, choice):
    p = Paint(image, ocr)
    p.frame('dialog', 'Game Over, Man!', (143, 86, 655, 321))
    p.text('title', 'GAME OVER, MAN!', (324, 93, 474, 114), parent='dialog')
    p.frame('message', 'Game-over message', (349, 117, 649, 163), 'dialog')
    p.lines('Game-over message', (354, 119, 648, 159), 2, 'message',
            {0: 'NO FURTHER SCORE WILL', 1: 'BE ENTERED'})
    art = vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put('art', 'image', 'Game-over artwork', art, 'painted-art', 'dialog')
    p.option('done', "GOOD! I'M DONE! NOW GO AWAY!", (153, 250, 644, 269), choice == 'done', 'dialog', 352)
    selected = image.getpixel((635, 279)) in editor.SELECTED
    if selected != (choice == 'continue'):
        raise VisionError('Original Game Over Continue focus changed')
    caption = 'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...'
    p.add('continue', 'option', caption, (153, 272, 644, 291), editor.SELECTED if selected else editor.NORMAL,
          'painted-selection', 'dialog', selected=selected)
    p.text('continue-label', caption, (157, 273, 466, 290), editor.BLACK, 'continue',
           alternates=('WAIT, LEMME JUST PLAY A COUPLE MORE FURNS...',))
    p.button('ok', 'OK', (152, 298, 645, 323), 'dialog')
    campaign(p, 2170)
    return {**p.location(), 'choice': choice}


def route(driver, ocr, folder, start, spec):
    trace = []
    scenario_rows = vehicle.reference_menu()
    wide_result = validate_observations(read_json(PRIOR), read_json(wide.CASES))[spec['wide_case']]
    wide_stages = {point['id']: point for point in wide_result['trace']}
    ended = deepcopy(start)
    authority, = (base for base in ended['bases'] if base['name'] == 'U.N. Health Authority')
    wide_authority, = (base for base in wide_stages['end-of-scenario']['world']['bases']
                       if base['name'] == 'U.N. Health Authority')
    authority.update(project=wide_authority['project'], project_name=wide_authority['project_name'])
    def observe(stage, reader, *args, world='start'):
        locations = startup.settled(driver, ocr, folder, stage, reader, *args)
        step = {'id': stage, 'locations': locations}
        if world == 'replay':
            runtime = wide.replay_boundary(driver)
            if runtime != wide_stages['deadline-replay']['replay_runtime']:
                raise ProtocolError('Original compact Replay runtime differs from the wide observation')
            step['replay_runtime'] = runtime
        else:
            state = classic.saved.scenario.state(driver)
            if state != (start if world == 'start' else ended):
                raise ProtocolError(f'Original compact deadline world differs at {stage}')
            step['world'] = state
        trace.append(step)
        return locations

    def click(geometry, key):
        item, = (row for row in geometry['elements'] if row['id'] == key)
        startup.click(driver, item['bounds'])

    def scenario(layout, active, stage):
        item, = (row for row in layout['headers'] if row['label'] == 'SCENARIO')
        startup.click(driver, item['bounds'])
        return observe(stage, vehicle.scenario_menu, ocr, scenario_rows, active)

    baseline = observe('map-loaded', classic.original_map.read_hud, ocr, False, False)
    click(baseline, 'menu')
    menu = observe('main-menu', vehicle.root_menu)
    disabled = scenario(menu, False, 'scenario-disabled')
    click(disabled, 'row-0')
    warning = observe('editor-warning', vehicle.warning, ocr, False)
    click(warning, 'yes')
    yes = observe('editor-warning-yes', vehicle.warning, ocr, True)
    click(yes, 'ok')
    active = observe('editor-active', editor_activated, ocr)
    options = scenario(active, True, 'scenario-enabled')
    click(options, 'row-27')
    stock = observe('stock-parameters', parameters, ocr, 2500)
    click(stock, 'field-5')
    vehicle.key(driver, 'Home', *(['Delete'] * 4), *str(spec['final_year']))
    draft = observe('deadline-draft', parameters, ocr, spec['final_year'], True)
    click(draft, 'ok')
    menu = observe('menu-after-commit', vehicle.root_menu)
    options = scenario(menu, True, 'scenario-parameters-reopen')
    click(options, 'row-27')
    reread = observe('deadline-reread', parameters, ocr, spec['final_year'])
    click(reread, 'cancel')
    vehicle.key(driver, 'ctrl+k')
    observe('editor-off', editor_deactivated, ocr)

    vehicle.key(driver, 'equal')
    objective = observe('objectives-before-turn', objectives, ocr)
    click(objective, 'ok')
    ready = observe('deadline-ready', classic.original_map.read_hud, ocr, False, False)
    click(ready, 'turn')
    modal = observe('turn-warning', turn_warning, ocr, False)
    click(modal, 'yes')
    yes = observe('turn-confirm-yes', turn_warning, ocr, True)
    click(yes, 'ok')
    notice = observe('end-of-scenario', deadline, ocr, world='ended')
    click(notice, 'ok')
    result = observe('defeat-score', score, ocr, world='ended')
    click(result, 'datalinks')
    scoring = observe('scoring-datalinks', datalinks, ocr, SCORING, 7, world='ended')
    victory, = (row for row in scoring['library']['rows'] if row['label'] == SCENARIO_VICTORY)
    startup.click(driver, victory['bounds'])
    article = observe('victory-scenario-datalinks', datalinks, ocr, SCENARIO_VICTORY, 12, world='ended')
    startup.click(driver, article['footer']['back']['bounds'])
    back = observe('scoring-back', datalinks, ocr, SCORING, 7, world='ended')
    if back != scoring:
        raise ProtocolError('Original Datalinks Back did not restore the exact Scoring view')
    startup.click(driver, back['footer']['exit']['bounds'])
    returned = observe('defeat-score-returned', score, ocr, world='ended')
    if returned != result:
        raise ProtocolError('Original Datalinks Exit did not restore the exact Spartan score')
    click(returned, 'close')
    terminal = observe('terminal-replay', replay, ocr, world='replay')
    click(terminal, 'close')
    done = observe('game-over', game_over, ocr, 'done', world='ended')
    click(done, 'continue')
    continuing = observe('continue-focused', game_over, ocr, 'continue', world='ended')
    click(continuing, 'done')
    done = observe('done-focused', game_over, ocr, 'done', world='ended')
    click(done, 'ok')
    viewport = classic.viewport
    title = viewport.settled(driver, ocr, folder / 'title-returned.png', viewport.classic.MAIN_CENTERS, 'START GAME', 3)
    if driver.process.poll() is not None:
        raise ProtocolError('Original Classic process exited instead of returning to its title')
    trace.append({'id': 'title-returned', 'locations': title, 'original_process_running': True})
    return trace


def capture(args, folder, spec):
    origin, target = folder / 'source', folder / 'compact'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(classic.controls.vision.MenuVision()))
        source, steps, launches, metadata = classic.source_save.source_capture(args, ocr, origin, spec)
        driver = classic.viewport.classic_800(args.assets, args.wine, target)
        close.callback(driver.close)
        copied = driver.executable.parent / 'saves' / classic.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic ending fixture already has its private save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, steps[-1]['world'], spec)
        if copied.read_bytes() != source.read_bytes():
            raise ProtocolError('Original compact ending changed the private save')
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': spec['source_case'], 'launch_checkpoints': launches, 'save_checkpoints': len(steps),
                   'executable_sha256': metadata['executable_sha256'], 'bytes_preserved': True},
        'wide_reference_sha256': sha256(PRIOR.read_bytes()).hexdigest(),
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    if load_request() != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original Classic compact scenario-ending case')
    case, = read_json(CASES)['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-ending-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic compact ending recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
