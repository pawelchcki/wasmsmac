#!/usr/bin/env python3
"""Measure the original compact Classic completion of The Human Genome Project."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_artifact_project_viewport_original as project
from ui import classic_datalinks_viewport_original as links
from ui import classic_preferences_compact_gamma_original as prefs
from ui import classic_project_orbital_reports_original as reports
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-secret-project-completion-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-artifact-project-viewport.json'
first, CLASSIC = project.first, project.CLASSIC
Paint, paint, hud, editor_view, native = project.Paint, project.paint, project.hud, project.editor_view, project.native
startup, travel = project.startup, first.explore.travel
MOVIES = 'SECRET PROJECT MOVIES.'
PROJECT_NAMES = (
    'ASCENT TO TRANSCENDENCE', 'ASCETIC VIRTUES', 'BULK MATTER TRANSMITTER', "CITIZENS' DEFENSE FORCE",
    'CLINICAL IMMORTALITY', 'CLONING VATS', 'COMMAND NEXUS', 'CYBORG FACTORY', 'DREAM TWISTER', 'EMPATH GUILD',
    'HUMAN GENOME PROJECT', 'HUNTER-SEEKER ALGORITHM', 'LIVING REFINERY', 'LONGEVITY VACCINE',
    'MARITIME CONTROL CENTER', 'MERCHANT EXCHANGE', 'NANO FACTORY', 'NETWORK BACKBONE', 'NEURAL AMPLIFIER',
    'PHOLUS MUTAGEN',
)


def fingerprint():
    digest = sha256(project.fingerprint().encode() + links.fingerprint().encode() + prefs.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX, Path(reports.__file__), travel.SEED_HELPER):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def movie_preferences(image, ocr, enabled):
    view = prefs.preferences(image, ocr, 'audio-visual')
    flags = {row['label']: row['checked'] for row in view['rows']}
    if (flags[MOVIES], flags['INTERLUDES.']) != (enabled, True):
        raise VisionError('Original project movie or interlude preference differs')
    return view


def activation(image, ocr):
    p = Paint(image, ocr)
    p.text('editor-activated', 'SCENARIO EDITOR ACTIVATED.', (305, 355, 485, 376), editor_view.STATUS_INK)
    first.explore.campaign(p, 91)
    return p.location()


def minerals(image, ocr, value, draft):
    p = Paint(image, ocr)
    frame = 'mineral-field-frame'
    p.frame('title-frame', 'Set Minerals Accumulated title frame', (164, 248, 635, 282), colors={first.editor.OUTLINE})
    p.frame(frame, 'Set Minerals Accumulated field', (175, 281, 622, 319), colors={first.editor.OUTLINE})
    p.text('title', 'SET MINERALS ACCUMULATED', (277, 255, 524, 277), parent='title-frame')
    p.text('mineral-label', 'MINERALS:', (182, 288, 245, 308), (120, 164, 212), frame)
    highlight = (100, 81, 63)
    area = (244, 290, 274, 308)
    if (highlight in set(image.crop(area).getdata())) == draft:
        raise VisionError('Original mineral field initial selection differs')
    if draft:
        p.text('value', str(value), (243, 291, 265, 306), (120, 164, 212), frame, alternates=('173',))
    else:
        p.add('value-selection', 'selection', 'Selected initial mineral stock', area, {highlight},
              'painted-selection', frame, selected=True)
        p.text('value', str(value), area, highlight, frame)
    p.button('ok', 'OK', (176, 320, 398, 346), frame)
    p.button('cancel', 'CANCEL', (399, 320, 621, 346), frame)
    return {**p.location(), 'field_value': value, 'initial_value_selected': not draft}


def threshold_city(image, ocr, base, editing):
    location = first.facilities.CYCLE.city_view(image, ocr, {**base, 'project_name': None}, 'RESOURCE')
    p = Paint(image, ocr)
    p.text('project-name-first-line', 'THE HUMAN', (10, 469, 130, 485), (235, 235, 235), 'production')
    p.text('project-name-second-line', 'GENOME PROJECT', (10, 486, 130, 501), (235, 235, 235), 'production')
    p.text('turns', 'TURNS: 1', (21, 558, 118, 581), (68, 100, 160), 'production')
    p.text('mineral-surplus', '+001', (608, 288, 656, 302), (176, 212, 235), 'resources', alternates=(':+001',))
    if editing:
        p.button('edit-base', 'EDIT BASE', (605, 228, 732, 254))
    p.text('linked-node', 'NETWORK NODE (LINKED)', (599, 57, 719, 71), (59, 111, 128), 'facilities')
    return {**location, 'elements': location['elements'] + p.elements, 'forecast_turns': 1}


def funded_editor_city(image, ocr, base):
    location = project.city(image, ocr, base)
    p = Paint(image, ocr)
    p.button('edit-base', 'EDIT BASE', (605, 228, 732, 254))
    return {**location, 'elements': location['elements'] + p.elements}


def ready(image, ocr):
    location = project.reuse.bunker_tile(image, ocr, False)
    p = Paint(image, ocr)
    travel.end_button(p)
    return {**location, 'elements': location['elements'] + p.elements}


def completion_card(image, ocr):
    colors, compact = links.paint, links.compact
    categories = compact.categories(image, ocr)
    if [row['label'] for row in categories if row['selected']] != ['SECRET PROJECTS']:
        raise VisionError('Original completed project automatically opened a different Datalinks category')
    area = (31, 32, 207, 322)
    occurrences = [(box, False) for box in colors.color_bands(image, area, colors.BLUE_TITLE, gap=1)]
    occurrences += [(box, True) for box in colors.color_bands(image, area, colors.BUTTON, minimum_width=100)]
    entries = []
    ordered = sorted(occurrences, key=lambda row: row[0][1])
    for index, (name, (bounds, selected)) in enumerate(zip(PROJECT_NAMES, ordered, strict=True)):
        if selected != (index == 10):
            raise VisionError(f'Original completed project list unexpectedly focuses {name}')
        entry = {'label': name, 'bounds': bounds, 'selected': selected}
        if selected:
            left, top, right, bottom = bounds
            glyph = compact.text(image, ocr, (left + 1, top + 1, right - 1, bottom - 1), compact.DARK, name)
            entry['glyph_bounds'] = glyph['bounds']
        entries.append(entry)
    p = Paint(image, ocr)
    p.text('cost', 'COST: 180', (375, 51, 463, 71), hud.GREEN_TEXT)
    p.text('prerequisite-label', 'PREQ:', (375, 84, 446, 109), hud.GREEN_TEXT)
    p.text('prerequisite', 'BIOGENETICS', (414, 90, 520, 108), (184, 192, 96))
    p.text('effect', 'ONE EXTRA TALENT AT EVERY BASE.', (241, 183, 734, 202), hud.GREEN_TEXT,
           alternates=('ONE EXTRA AT EVERY BASE.',))
    p.text('effect-talent', 'TALENT', (306, 183, 362, 200), (184, 192, 96))
    art = colors.paint(image, (270, 37, 344, 177), {(202, 220, 211), (212, 228, 218)})
    p.put('project-icon', 'image', 'Human Genome Project illustration', art, 'painted-art')
    footer = {key: compact.button(image, ocr, bounds) for key, bounds in (
        ('back', (150, 331, 400, 359)), ('exit', (401, 331, 652, 359)),
    )}
    if [control['label'] for control in footer.values()] != ['BACK', 'EXIT']:
        raise VisionError('Original completed project Datalinks footer differs')
    return {**p.location(), 'category_controls': categories,
            'library': {'bounds': colors.paint(image, (19, 0, 234, 329), colors.OUTLINE), 'rows': entries,
                        'scrollbar': links.scrollbar(image, (207, 33, 228, 320), True)},
            'article': {'bounds': colors.paint(image, (233, 0, 781, 329), colors.OUTLINE),
                        'title': compact.text(image, ocr, (240, 7, 768, 31), colors.BLUE_TITLE, project.PROJECT.upper())},
            'quotation': {'bounds': colors.paint(image, (258, 403, 544, 581), {links.stock.paint.FRAME}),
                          'glyph_lines': links.bands(image, (262, 411, 539, 578), compact.CONTENT_TEXT,
                                                     'Human Genome Project quotation')},
            'footer': footer}


def new_year(p):
    p.text('year', 'MISSION YEAR 2170', (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text('energy', 'ENERGY: 91', (560, 573, 675, 589), hud.TEAL_TEXT, alternates=('ENEROY: 91',))


def finished_map(image, ocr, with_message):
    p = Paint(image, ocr)
    new_year(p)
    p.text('unit', 'UNITY ROVER', (37, 469, 111, 487), hud.GREEN_TEXT)
    p.text('home', 'IRONHOLM', (11, 505, 91, 517), hud.GREEN_TEXT, alternates=('LRONHELM',))
    p.text('tile', '(26,20)', (193, 511, 236, 529), hud.GREEN_TEXT)
    if with_message:
        p.frame('status-pane', 'Original status message pane', (266, 414, 535, 512), colors={hud.GREEN_OUTLINE})
        p.text('completion-first-line', 'GOVERNOR OF BUNKER 118 BUILDS THE', (287, 416, 491, 432),
               (60, 148, 124), 'status-pane')
        p.text('completion-second-line', 'HUMAN GENOME PROJECT.', (287, 431, 473, 448),
               (60, 148, 124), 'status-pane')
    return {**p.location(), 'tile_xy': [26, 20]}


def headquarters(image, ocr):
    layout = links.classic.read_menu(image, True)
    target = layout['child']['rows'][10]
    read = paint.text(image, (149, 352, 322, 364), (176, 212, 235), ocr, compact=True)
    if read.replace(' ', '') not in ('SECRETPROIECTDATA...', 'SECRETPROJECTDATA...'):
        raise VisionError(f'Original HQ Secret Project Data row reads {read!r}')
    target.update(label='SECRET PROJECT DATA', glyph_bounds=paint.bounds(image, (149, 352, 322, 364), {(176, 212, 235)}))
    return layout


def project_report(image, ocr, selected):
    p = Paint(image, ocr)
    title = 'SPARTAN SECRET PROJECT REPORTS'
    blue = (104, 140, 196)
    for key, label, band in (
        ('report-title', 'Secret Project Reports heading pane', (76, 17, 724, 43)),
        ('main', 'Secret Project Reports list pane', (76, 43, 724, 336)),
        ('description', 'Project description pane', (3, 395, 244, 594)),
        ('summary', 'Spartan project report summary pane', (255, 416, 544, 511)),
        ('locator', 'Base Locator pane', (552, 397, 797, 554)),
    ):
        p.frame(key, label, band, colors=reports.hq.FRAME)
    p.text('heading', title, (263, 21, 537, 39), blue, 'report-title')
    card = (81, 43, 404, 100)
    green = reports.layout.SELECTED_GREEN
    if (green in set(image.crop(card).getdata())) != selected:
        raise VisionError('Original completed project report focus differs')
    p.add('project-row', 'option', project.PROJECT.upper(), card,
          {green} if selected else {reports.layout.ROW_EDGE}, 'painted-selection', 'main', selected=selected)
    p.add('project-row-icon', 'image', 'Completed Human Genome Project illustration', (82, 43, 136, 97),
          {(173, 196, 192)}, 'painted-art', 'project-row')
    glyph = (137, 166, 166)
    p.text('project-name', project.PROJECT.upper(), (137, 47, 349, 62), glyph, 'project-row')
    p.text('recipient-city', 'BUNKER 118', (139, 62, 254, 77), glyph, 'project-row')
    p.text('owner', 'SPARTANS', (139, 77, 239, 94), glyph, 'project-row')
    p.text('description-label', 'PROJECT DESCRIPTION', (29, 402, 214, 424), blue, 'description')
    if selected:
        p.text('project-effect', 'ONE EXTRA TALENT AT EVERY BASE.', (13, 428, 216, 446), blue, 'description')
    else:
        p.text('project-help-first-line', 'SELECT A SECRET PROJECT FOR MORE', (12, 428, 228, 445), blue, 'description')
        p.text('project-help-second-line', 'INFORMATION.', (12, 444, 107, 459), blue, 'description')
    p.text('locator-label', 'BASE LOCATOR', (620, 404, 733, 424), blue, 'locator')
    p.frame('locator-map', 'Base Locator map', (551, 427, 798, 554), 'locator', reports.hq.FRAME)
    p.add('locator-viewport', 'indicator', 'Base Locator viewport outline', (555, 429, 795, 554),
          {(255, 255, 255)}, 'painted-outline', 'locator-map')
    p.button('datalinks', 'DATALINKS', (150, 336, 400, 364))
    p.button('close', 'CLOSE', (401, 336, 651, 364))
    new_year(p)
    return {**p.location(), 'report_icons': links.classic.icons(image, 3), 'selected': selected,
            'project_owner': {'faction': 'Spartans', 'city': 'Bunker 118', 'tile_xy': list(first.BUNKER)}}


def sample_recipient_marker(driver, ocr, frame):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        with ocr.Image.open(frame) as source:
            image = source.convert('RGB')
        p = Paint(image, ocr)
        if reports.layout.SELECTED_GREEN in set(image.crop((81, 43, 404, 100)).getdata()):
            try:
                return p.add('recipient-map-mark', 'indicator', 'Selected project city locator marker',
                             (555, 429, 795, 554), {(228, 104, 24)}, 'painted-marker-sample', 'locator-map')
            except VisionError:
                pass
        time.sleep(.025)
    raise ProtocolError('Original completed project recipient locator marker did not paint after selection')


def completed_city(image, ocr, base):
    location = first.facilities.CYCLE.city_view(image, ocr, {**base, 'project_name': None}, 'RESOURCE')
    p = Paint(image, ocr)
    p.text('installed-project', 'THE HUMAN GENOME', (599, 70, 720, 83), (59, 111, 128), 'facilities')
    p.text('linked-node', 'NETWORK NODE (LINKED)', (599, 57, 719, 71), (59, 111, 128), 'facilities')
    p.text('production-first-line', 'PLASMA', (13, 469, 130, 486), (53, 61, 115), 'production')
    p.text('production-second-line', 'SENTINELS', (13, 486, 130, 500), (53, 61, 115), 'production')
    p.text('turns', 'TURNS: 18', (21, 558, 118, 581), (68, 100, 160), 'production')
    for index, y in enumerate(range(435, 531, 12)):
        p.add(f'queue-{index}', 'row', 'Empty production queue row', (144, y, 237, y + 11),
              {(36, 91, 110)}, 'painted-queue', 'production')
    return {**location, 'elements': location['elements'] + p.elements,
            'installed_project': project.PROJECT, 'forecast_turns': 18}


def result_worlds(initial, amount):
    staged = deepcopy(initial)
    staged['bases'][3]['minerals'] = amount
    card = deepcopy(staged)
    for base, stock in zip(card['bases'], (25, 2, 7, 0, 2, 0), strict=True):
        base['minerals'] = stock
    for slot in (4, 5):
        card['bases'][slot].update(project=0, project_name='Colony Pod')
    card['units'][2]['moves_spent'] = 0
    for slot in (3, 4):
        card['units'][slot].update(moves_spent=3, order=2)
    card['units'][5].update(x=27, y=17, moves_spent=9, tile_offset_bytes=native.tile_offset(27, 17, 48, 48))
    card['focus_tiles'][2]['has_unit'] = False
    completed = deepcopy(card)
    completed['bases'][3].update(project=320, project_name='Plasma Sentinels')
    return staged, card, completed


def seed_turn(driver, folder, frozen, seed):
    receipt = folder / 'rng-fixture-input.json'
    windows_python = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']).resolve() / 'pythonw.exe'
    rng = travel.seeded.rng
    before = project.world(driver, frozen)
    subprocess.run([str(driver.wine), str(windows_python), rng.win_path(travel.SEED_HELPER),
                    rng.win_path(receipt), str(seed)], env=driver.env, stdout=driver.log, stderr=driver.log,
                   check=True, timeout=20)
    result = read_json(receipt)
    if result['seed'] != seed or result['readback'] != {'crt': seed, 'game': seed} or project.world(driver, frozen) != before:
        raise ProtocolError('Original project completion seed or native world readback differs')
    return {'seed': seed, 'checkpoint': 'end-turn-confirmed', 'readback': result['readback']}


def route(driver, ocr, folder, source, spec, menu_button):
    trace = []
    initial = source['world']
    staged, card, completed = result_worlds(initial, spec['fixture_minerals'])
    masks = first.read_facilities(driver, initial)

    def observe(phase, reader, *args, expected=initial, publish=True):
        location = startup.settled(driver, ocr, folder, phase, reader, *args)
        current, waypoints, tiles = project.world(driver, initial)
        actual_masks = first.read_facilities(driver, current)
        (folder / f'{phase}-private-world.json').write_text(canonical(current) + '\n')
        (folder / f'{phase}-private-facilities.json').write_text(canonical(actual_masks) + '\n')
        if current != expected or actual_masks != masks:
            raise ProtocolError(f'Original project completion world or verified facility fields differ at {phase}')
        if publish:
            trace.append({'id': phase, 'locations': location, 'world': current, 'waypoints': waypoints, 'tiles': tiles,
                          'node_bit_by_city': [bool(row[1] & 1) for row in actual_masks]})
        return location

    def click(layout, identity):
        entry, = (row for row in layout['elements'] if row['id'] == identity)
        startup.click(driver, entry['bounds'])

    def pref_control(layout, identity):
        startup.click(driver, layout['controls'][identity]['painted_bounds'])

    def open_audiovisual(phase, expected):
        editor_view.key(driver, 'ctrl+p')
        basic = observe(phase, prefs.preferences, ocr, 'basic', expected=expected, publish=False)
        pref_control(basic, 'AUDIO/VISUAL PREFERENCES')

    def edit_menu(image):
        return {'elements': first.facilities.editor.edit_base_menu(image, ocr)}

    click(source['locations'], 'close-city')
    open_audiovisual('initial-preferences-root', initial)
    initial_prefs = observe('project-movies-enabled', movie_preferences, ocr, True)
    movie, = (row for row in initial_prefs['rows'] if row['label'] == MOVIES)
    startup.click(driver, movie['checkbox_bounds'])
    pending = observe('project-movies-disabled-draft', movie_preferences, ocr, False)
    if {r['label']: r['checked'] for r in initial_prefs['rows'] if r['label'] != MOVIES} != {
        r['label']: r['checked'] for r in pending['rows'] if r['label'] != MOVIES
    }:
        raise ProtocolError('Original project fixture changed another Audio/Visual preference')
    pref_control(pending, 'OK')
    editor_view.key(driver, 'ctrl+k')
    observe('scenario-editor-activated', activation, ocr)
    editor_view.key(driver, 'Return')
    city = observe('bunker-editor-city', funded_editor_city, ocr, initial['bases'][3])
    click(city, 'edit-base')
    choices = observe('edit-base-actions', edit_menu)
    click(choices, 'edit-minerals')
    observe('original-mineral-field', minerals, ocr, 50, False)
    editor_view.key(driver, *str(spec['fixture_minerals']))
    draft = observe('threshold-mineral-draft', minerals, ocr, spec['fixture_minerals'], True)
    click(draft, 'ok')
    near = observe('one-turn-threshold-applied', threshold_city, ocr, staged['bases'][3], True, expected=staged)
    click(near, 'close-city')
    editor_view.key(driver, 'ctrl+k')
    observe('scenario-editor-deactivated', first.deactivated, ocr, expected=staged)
    open_audiovisual('reopened-preferences-root', staged)
    disabled = observe('project-movies-disabled-committed', movie_preferences, ocr, False, expected=staged)
    if disabled != pending:
        raise ProtocolError('Original compact project movie setting did not persist across reopening')
    pref_control(disabled, 'CANCEL')
    map_ready = observe('ready-for-end-turn', ready, ocr, expected=staged)
    click(map_ready, 'turn-complete')
    warning = observe('end-turn-warning', travel.warning, ocr, False, expected=staged)
    click(warning, 'yes')
    yes = observe('end-turn-confirmed', travel.warning, ocr, True, expected=staged)
    receipt = seed_turn(driver, folder, initial, spec['rng_seed_before_end_turn'])
    click(yes, 'ok')
    article = observe('completed-project-card', completion_card, ocr, expected=card)
    startup.click(driver, article['footer']['exit']['bounds'])
    observe('completion-map-message', finished_map, ocr, True, expected=completed)
    startup.click(driver, menu_button)
    root = observe('completion-hq-root', links.classic.read_menu, False, expected=completed, publish=False)
    hq, = (row for row in root['headers'] if row['label'] == 'HQ')
    startup.click(driver, hq['bounds'])
    command = observe('secret-project-report-command', headquarters, ocr, expected=completed)
    choice, = (row for row in command['child']['rows'] if row.get('label') == 'SECRET PROJECT DATA')
    startup.click(driver, choice['bounds'])
    report = observe('secret-project-ownership-report', project_report, ocr, False, expected=completed)
    click(report, 'project-row')
    marker = sample_recipient_marker(driver, ocr, folder / 'recipient-marker-first-lit-sample.png')
    selection = observe('completed-project-selected', project_report, ocr, True, expected=completed)
    selection['elements'].append(marker)
    click(selection, 'close')
    observe('returned-from-project-report', finished_map, ocr, True, expected=completed)
    editor_view.key(driver, 'v', 'KP_Right', 'KP_Right', 'Return')
    observe('completed-project-in-city', completed_city, ocr, completed['bases'][3], expected=completed)
    return trace, receipt


def capture(args, directory, spec):
    source, compact, funded, follow = (directory / name for name in ('source', 'first-link', 'contribution', 'completion'))
    for folder in (source, compact, funded, follow):
        folder.mkdir()
    maps, = validate_observations(read_json(first.PREFIX), read_json(first.explore.CASES)).values()
    first_link, = validate_observations(read_json(project.PREFIX), read_json(first.CASES)).values()
    contribution, = validate_observations(read_json(PREFIX), read_json(project.CASES)).values()
    first_case, = read_json(first.CASES)['cases']
    project_case, = read_json(project.CASES)['cases']
    if project_case['id'] != spec['contribution_case']:
        raise ProtocolError('Expected the frozen original Artifact contribution case')
    base_map = maps['trace'][0]
    menu_button, = (row['bounds'] for row in base_map['locations']['elements'] if row['id'] == 'menu')
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, launch, metadata = CLASSIC.source_save.source_capture(args, ocr, source, first_case['input'])
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original project completion fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        prior, rng = first.route(driver, ocr, compact, stages[-1]['world'], first_case['input'], base_map)
        if (prior, rng, launch, len(stages), metadata['executable_sha256']) != (
            first_link['trace'], first_link['rng_fixture'], first_link['source']['launch_checkpoints'],
            first_link['source']['save_checkpoints'], first_link['source']['executable_sha256'],
        ):
            raise ProtocolError('Original project completion did not match the frozen first link')
        funding = project.route(driver, ocr, funded, prior[-1], project_case['input'], menu_button)
        if funding != contribution['trace']:
            raise ProtocolError('Original project completion did not match the frozen Artifact contribution')
        trace, turn_rng = route(driver, ocr, follow, funding[-1], spec, menu_button)
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original project completion route changed the private source save')
        ref = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return ref, {'space': project.picker.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                 'source': {'case': project_case['id'], 'checkpoints': len(funding), 'first_link_checkpoints': len(prior),
                            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(), 'bytes_preserved': True},
                 'rng_fixture': turn_rng, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact Classic project completion case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-secret-project-completion-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original project completion recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
