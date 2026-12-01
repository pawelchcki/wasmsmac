#!/usr/bin/env python3
"""Measure a successful original Classic Orbital Defense Pod attack at 800×600."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_sky_hydroponics_launch_viewport_original as launch
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-orbital-attack-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-sky-hydroponics-launch-viewport.json'
BLUE = (104, 140, 196)
GREY = (128, 128, 128)
GREEN = (116, 156, 56)
RED = (255, 0, 0)
ATTACK_FILL = {(136, 12, 12), (32, 8, 6)}
COLUMNS = (
    ('hydroponics', 'SKY HYDROPONICS', 'LAB', 346),
    ('nessus', 'NESSUS MINING', 'STATION', 452),
    ('transmitter', 'ORBITAL POWER', 'TRANSMITTER', 558),
    ('defense', 'ORBITAL DEFENSE', 'POD', 664),
)
CLASSIC, startup, first = launch.CLASSIC, launch.startup, launch.first
Paint, editor, links = launch.Paint, first.editor, launch.links
FRAME = launch.completion.reports.hq.FRAME


def fingerprint():
    digest = sha256(launch.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def header(p, summary):
    p.frame('header', 'Satellite Survey title pane', (76, 17, 724, 42), colors=FRAME)
    p.frame('report', 'Spartan Satellite Survey report', (76, 62, 724, 335), colors=FRAME)
    p.text('title', 'SPARTAN SATELLITE SURVEY', (289, 18, 526, 39), BLUE, 'header')
    for key, label, left, right, selected in (
        ('summary-tab', 'SATELLITE SUMMARY', 80, 399, summary),
        ('attack-tab', 'ORBITAL ATTACK VIEW', 401, 722, not summary),
    ):
        fill = editor.SELECTED if selected else editor.NORMAL
        if p.image.getpixel((left + 15, 50)) not in fill:
            raise VisionError(f'Original {label} tab focus differs')
        p.add(key, 'tab', label, (left, 39, right, 64), fill, 'painted-selection', selected=selected)
        p.text(key + '-label', label, (left + 55, 44, right - 55, 57), editor.BLACK, key)


def footer(p, obscured=False):
    if not obscured:
        p.button('datalinks', 'DATALINKS', (150, 336, 400, 364))
        p.button('close', 'CLOSE', (401, 336, 651, 364))
    for key, label, area in (
        ('central-pane', 'Spartan Satellite Survey information pane', (254, 403, 547, 523)),
        ('left-pane', 'Satellite Survey left information pane', (3, 395, 244, 594)),
        ('right-pane', 'Satellite Survey right information pane', (552, 397, 798, 594)),
    ):
        p.frame(key, label, area, colors=FRAME)
    p.text('central-title', 'SPARTAN SATELLITE SURVEY', (295, 415, 507, 435), BLUE, 'central-pane')
    p.add('orbital-icon', 'image', 'Satellite Survey panel emblem', (268, 467, 308, 508),
          {BLUE}, 'painted-icon', 'central-pane')


def result(p):
    p.frame('notice', 'Orbital attack Operations Director notice', (140, 201, 657, 400), colors={editor.OUTLINE})
    p.text('notice-title', 'OPERATIONS DIRECTOR', (298, 206, 502, 234), parent='notice')
    p.frame('body', 'Orbital attack result pane', (348, 235, 654, 281), 'notice', {editor.OUTLINE})
    for key, label, area in (
        ('result-line-1', 'WE HAVE SUCCESSFULLY DESTROYED THE GAIAN SKY', (353, 240, 633, 256)),
        ('result-line-2', 'HYDROPONICS LAB.', (353, 256, 638, 273)),
    ):
        p.text(key, label, area, editor.BLUE, 'body')
    art = launch.project.picker.spatial.measure_bounds(p.image, (147, 235, 348, 358), lambda rgb: max(rgb) >= 32)
    p.put('portrait', 'image', 'Orbital attack Operations Director illustration', art, 'painted-art', 'notice')
    p.button('ok', 'OK', (150, 364, 649, 394), 'notice')


def digits(p, key, value, center, top, parent, defense):
    expected_counts = {'0': 22, '1': 15}
    ink = (GREY if value == '0/0' else RED) if defense else (GREEN if value == '1' else GREY)
    area = (center - 16, top + 1, center + 16, top + 18)
    image = p.image
    if defense:
        slices = ((center - 10, center - 1), (center - 1, center + 2), (center + 2, center + 10))
        actual = [sum(rgb == ink for rgb in image.crop((left, area[1], right, area[3])).getdata())
                  for left, right in slices]
        expected = [expected_counts[value[0]], 9, expected_counts[value[2]]]
        if actual != expected:
            raise VisionError(f'Original {key} {value} glyph components differ: {actual}')
    else:
        if sum(rgb == ink for rgb in image.crop(area).getdata()) != expected_counts[value]:
            raise VisionError(f'Original {key} {value} glyph paint differs')
    p.text(key, value, area, ink, parent, verify=not defense)


def summary(image, ocr, gaian, defense):
    p = Paint(image, ocr)
    header(p, True)
    footer(p)
    for key, top, bottom, center in COLUMNS:
        p.text(key, top, (center - 58, 68, center + 56, 83), (255, 255, 255), 'report')
        p.text(key + '-line-2', bottom, (center - 57, 82, center + 57, 95), (255, 255, 255), 'report')
    rows = []
    for index, (name, ink) in enumerate(zip(launch.FACTIONS, launch.FACTION_INKS, strict=True)):
        y = 100 + index * 26
        key = f'faction-{index + 1}'
        p.text(key, name, (72, y + 1, 231, y + 16), ink, 'report')
        counts = {
            'hydroponics': '1' if index == 4 or (index == 0 and gaian) else '0',
            'nessus': '0',
            'transmitter': '0',
            'defense': defense if index == 4 else '0/0',
        }
        for column, _, _, center in COLUMNS:
            digits(p, f'{key}-{column}', counts[column], center, y, key, column == 'defense')
        rows.append({'slot': index + 1, 'faction': name, 'satellites': counts})
    for key, x1, x2 in (('left-pane', 12, 240), ('right-pane', 563, 791)):
        for index, band in enumerate(links.bands(image, (x1, 405, x2, 544), {BLUE}, key), 1):
            p.put(f'{key}-line-{index}', 'text', band['label'], band['bounds'], 'glyph-pixels', key)
    return {**p.location(), 'report_icons': links.classic.icons(image, 4), 'satellite_rows': rows,
            'selected_tab': 'SATELLITE SUMMARY'}


def attack_view(image, ocr, selection):
    p = Paint(image, ocr)
    header(p, False)
    modal = selection == 'result'
    footer(p, obscured=modal)
    if modal:
        p.add('globe-visible', 'panel', 'Visible top of Orbital Attack View globe viewport', (110, 89, 690, 196),
              {(73, 108, 61)}, 'painted-frame', 'report', clipped=True, clip_reason='Operations Director notice')
        result(p)
    else:
        p.frame('globe', 'Orbital Attack View globe viewport', (110, 89, 690, 303), 'report', {(73, 108, 61)})
    p.text('faction-title', 'SELECT FACTION TARGET', (36, 405, 214, 426), BLUE, 'left-pane')
    p.text('target-title', 'SELECT SATELLITE TARGET', (577, 405, 776, 426), BLUE, 'right-pane')
    has_faction = selection in ('faction', 'satellite', 'result')
    has_target = selection in ('satellite', 'result')
    if selection != 'cleared':
        p.option('gaian-target', 'GAIANS', (12, 430, 238, 453), has_faction, 'left-pane')
        if has_faction:
            p.option('lab-target', 'SKY HYDROPONICS LAB', (562, 430, 789, 454), has_target, 'right-pane')
    for key, present, area in (
        ('faction', selection != 'cleared', (12, 431, 234, 452)),
        ('satellite', has_faction, (563, 431, 787, 452)),
    ):
        if bool(set(image.crop(area).getdata()) & (editor.NORMAL | editor.SELECTED)) != present:
            raise VisionError(f'Original attack {key} row paint differs')
    if selection != 'result':
        area = (152, 308, 649, 331)
        if bool(set(image.crop(area).getdata()) & ATTACK_FILL) != has_target:
            raise VisionError('Original Attack! control presence differs')
        if has_target:
            p.add('attack', 'button', 'Attack!', area, ATTACK_FILL, 'painted-control', 'report')
            p.text('attack-label', 'ATTACK!', (345, 310, 457, 327), editor.BLACK, 'attack')
    return {**p.location(), 'report_icons': links.classic.icons(image, 4), 'selected_tab': 'ORBITAL ATTACK VIEW',
            'selected_faction': 'GAIANS' if has_faction else None,
            'selected_satellite': launch.LAB if has_target else None,
            'attack_success': True if selection == 'result' else None}


def map_view(image, ocr, editor_state):
    p = Paint(image, ocr)
    launch.date_energy(p, 2170, 90)
    p.text('bunker', 'BUNKER 118', (396, 226, 470, 243), (137, 166, 166))
    p.frame('overview', 'World overview pane', (554, 431, 798, 554), colors={(73, 108, 61)})
    p.add('menu', 'button', 'Menu', (6, 355, 121, 383), {(51, 19, 7), (57, 50, 18)}, 'painted-control')
    p.text('menu-label', 'MENU', (28, 359, 103, 380), (228, 104, 24), 'menu')
    p.text('commlink-label', 'COMMLINK', (688, 359, 789, 381), (228, 104, 24))
    p.add('minimap-camera', 'indicator', 'World overview camera', (604, 448, 755, 513),
          {(255, 255, 255)}, 'painted-indicator', 'overview')
    launch.travel.end_button(p)
    if editor_state is not None:
        status = 'ACTIVATED' if editor_state else 'DEACTIVATED'
        box = (303, 358, 497, 376) if editor_state else (303, 344, 497, 361)
        p.text('editor-state', f'SCENARIO EDITOR {status}.', box, launch.editor_view.STATUS_INK,
               alternates=() if editor_state else ('SCENARIO EDITOR DEACFIVATED.',))
    return {**p.location(), 'scenario_editor_status': editor_state}


def route(driver, ocr, folder, frozen, spec):
    trace = []
    final = frozen['trace'][-1]
    expected = (final['world'], final['waypoints'], final['tiles'])
    masks = launch.read_world(driver, final['world'])[3]
    if [bool(row[3] & 0x20) for row in masks] != final['aerospace_by_city']:
        raise ProtocolError('Original orbital attack inherited a different Aerospace facility state')

    def observe(phase, reader, *args, publish=True):
        view = startup.settled(driver, ocr, folder, phase, reader, *args)
        world, waypoints, tiles, actual_masks = launch.read_world(driver, final['world'])
        ground = {'world': world, 'waypoints': waypoints, 'tiles': tiles}
        (folder / f'{phase}-private-world.json').write_text(canonical({**ground, 'facility_bytes': actual_masks}) + '\n')
        if (world, waypoints, tiles) != expected or actual_masks != masks:
            raise ProtocolError(f'Original orbital attack changed observed ground state at {phase}')
        if publish:
            trace.append({'id': phase, 'locations': view, **ground,
                          'aerospace_by_city': final['aerospace_by_city']})
        return view

    def element(view, identity):
        entry, = (row for row in view['elements'] if row['id'] == identity)
        return entry['bounds']

    def click(view, identity):
        startup.click(driver, element(view, identity))

    def right_click(view, identity):
        left, top, right, bottom = element(view, identity)
        subprocess.run(['xdotool', 'mousemove', str((left + right) // 2), str((top + bottom) // 2), 'click', '3'],
                       env=driver.env, check=True, timeout=10)

    def report(map_layout, phase):
        click(map_layout, 'menu')
        root = observe(phase + '-hq-root', links.classic.read_menu, False, publish=False)
        hq, = (row for row in root['headers'] if row['label'] == 'HQ')
        startup.click(driver, hq['bounds'])
        menu = observe(phase + '-hq-menu', links.classic.read_menu, True, publish=False)
        startup.click(driver, menu['child']['rows'][11]['bounds'])

    click(final['locations'], 'close-city')
    launch.editor_view.key(driver, 'ctrl+k')
    editing = observe('editor-activated', map_view, ocr, True)
    report(editing, 'editor')
    counts = observe('editor-baseline-summary', summary, ocr, False, '0/0')
    right_click(counts, 'faction-1-hydroponics')
    gaian = observe('gaian-target-staged', summary, ocr, True, '0/0')
    right_click(gaian, 'faction-5-defense')
    both = observe('spartan-pod-staged', summary, ocr, True, '1/1')
    click(both, 'close')
    launch.editor_view.key(driver, 'ctrl+k')
    ordinary = observe('editor-deactivated', map_view, ocr, False)
    report(ordinary, 'ordinary')
    readback = observe('ordinary-summary-ready', summary, ocr, True, '1/1')
    click(readback, 'attack-tab')
    choices = observe('orbital-attack-view', attack_view, ocr, 'unselected')
    click(choices, 'gaian-target')
    faction = observe('gaian-target-focused', attack_view, ocr, 'faction')
    click(faction, 'lab-target')
    target = observe('satellite-target-focused', attack_view, ocr, 'satellite')
    rng = launch.seed_turn(driver, folder, frozen['trace'][-1]['world'], spec['rng_seed_before_attack'])
    rng['checkpoint'] = 'satellite-target-focused'
    click(target, 'attack')
    notice = observe('orbital-attack-success', attack_view, ocr, 'result')
    click(notice, 'ok')
    cleared = observe('target-rows-cleared', attack_view, ocr, 'cleared')
    click(cleared, 'summary-tab')
    readback = observe('ordinary-summary-after-attack', summary, ocr, False, '0/1')
    click(readback, 'close')
    observe('returned-to-map', map_view, ocr, None)
    return trace, rng


def capture(args, folder, spec):
    source_dir, compact = folder / 'source', folder / 'compact'
    source_dir.mkdir()
    compact.mkdir()
    frozen, = validate_observations(read_json(PREFIX), read_json(launch.CASES)).values()
    old_case, = read_json(launch.CASES)['cases']
    if (spec['source_case'], spec['source_checkpoints']) != (old_case['id'], len(frozen['trace'])):
        raise ProtocolError('Original orbital attack source case differs')
    maps, = validate_observations(read_json(first.PREFIX), read_json(first.explore.CASES)).values()
    base_map = maps['trace'][0]
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, title_length, metadata = CLASSIC.source_save.source_capture(args, ocr, source_dir, old_case['input'])
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copy.exists():
            raise ProtocolError('Original orbital attack fixture save destination already exists')
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copy)
        startup.load_conquer(driver, ocr, compact)
        if stages[-1]['world'] != base_map['world']:
            raise ProtocolError('Original orbital attack fixture save differs from frozen Conquer actors')
        prefix, launch_rng = launch.route(driver, ocr, compact, base_map['world'], base_map, old_case['input'])
        if (prefix, launch_rng) != (frozen['trace'], frozen['rng_fixture']):
            raise ProtocolError('Original orbital attack prerecord differs from frozen Sky Hydroponics launch')
        trace, rng = route(driver, ocr, compact, frozen, spec)
        if copy.read_bytes() != save.read_bytes():
            raise ProtocolError('Original orbital attack changed private source save bytes')
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {'space': launch.project.picker.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                       'source': {'case': spec['source_case'], 'checkpoints': len(prefix), 'title_steps': title_length,
                                  'saved_source_steps': len(stages), 'executable_sha256': metadata['executable_sha256'],
                                  'bytes_preserved': True, 'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest()},
                       'rng_fixtures': {'launch': launch_rng, 'attack': rng}, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact orbital attack case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-orbital-attack-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original orbital attack recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
