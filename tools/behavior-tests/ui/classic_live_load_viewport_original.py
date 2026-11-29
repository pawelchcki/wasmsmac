#!/usr/bin/env python3
"""Observe the original Classic in-game Load branches at physical 800×600."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_datalinks_viewport_original as startup
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui import crossfire_to_classic_load_original as incompatible
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-live-load-viewport.json'
PRIOR = UI / 'observations/smac-gog-classic-menu-modes.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
WIDE_ERROR = UI / 'observations/smac-gog-classic-crossfire-to-classic-load.json'
classic, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
VALID = classic.original_map.FILE
EXPANSION = 'XTRACE.SAV'
FILES = ('..', 'AUTO', VALID, EXPANSION)
GAME = 'GAME'
LOAD_COMMAND = 'LOAD GAME...'
SHORTCUTS = {0: 'F11', 2: 'CTRL+P', 3: 'CTRL+W', 4: 'CTRL+O', 5: 'CTRL+A', 6: 'CTRL+I', 7: 'CTRL+M',
             9: 'CTRL+S', 10: 'CTRL+L', 12: 'SHIFT+Q', 13: 'CTRL+SHIFT+Q', 14: 'CTRL+Q'}


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + vehicle.fingerprint().encode() + incompatible.fingerprint().encode())
    for path in (Path(__file__), CASES, MAP, PRIOR, WIDE_ERROR, Path(native.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def game_menu(image, ocr, names):
    p = Paint(image, ocr)
    menu = classic.reports.menu
    headers = []
    for index, label in enumerate(classic.HEADERS):
        y = 181 + 18 * index
        selected = label == GAME
        ink = menu.HEADER_INK['active' if selected else 'normal']
        headers.append({'label': label, 'selected': selected,
                        'bounds': paint.bounds(image, (4, y, 134, y + 18), menu.HEADER_BACKGROUND),
                        'glyph_bounds': paint.bounds(image, (7, y + 3, 92, y + 16), {ink})})
    p.frame('game-cascade', 'Original Game cascade', (138, 192, 365, 407), colors=editor.NORMAL)
    for index, label in enumerate(names):
        y = 195 + 14 * index
        key = f'game-row-{index}'
        box = (139, y, 363, y + 14)
        if label is None:
            p.add(key, 'separator', None, box, editor.NORMAL, 'painted-menu-row', 'game-cascade')
            continue
        p.add(key, 'menuitem', label, box, editor.NORMAL, 'painted-menu-row', 'game-cascade')
        edge = 287 if index == 13 else 316
        p.text(key + '-label', label, (149, y, edge, y + 14), vehicle.MENU_INK,
               key, verify=label == LOAD_COMMAND)
        p.text(key + '-shortcut', SHORTCUTS[index], (edge, y, 363, y + 14), vehicle.MENU_INK,
               key, verify=label == LOAD_COMMAND)
    return {**p.location(), 'headers': headers}


def file_picker(image, ocr, selected, root_open=False):
    p = Paint(image, ocr)
    root = 'load'
    frame = p.frame(root, 'Original in-game Load selector', (234, 0, 564, 374), colors={paint.FRAME})
    if frame['bounds'][1] != 0:
        raise VisionError('Original in-game Load selector does not reach the compact viewport top')
    frame['clipped'] = True
    p.frame('list', 'Original save file list', (244, 0, 558, 292), root, {classic.original_map.saved.stock.files.LIST_DARK})
    palette = classic.original_map.saved
    for index, label in enumerate(FILES):
        y = 4 + index * 22
        key = f'row-{index}'
        active = label == selected
        is_active = image.getpixel((540, y + 9)) in editor.SELECTED
        if active != is_active:
            raise VisionError(f'Original Load selector focus differs for {label}')
        color = palette.NAVY if active else editor.BLUE
        if active:
            p.add(key + '-selection', 'option', label, (246, y, 553, y + 19), editor.SELECTED,
                  'painted-selection', 'list', selected=True)
        icon = p.add(key + '-icon', 'image', label, (250, y, 270, y + 19), palette.stock.files.ICONS,
                     'painted-icon', 'list')
        glyph = p.text(key + '-label', label, (270, y, 390, y + 19), color, 'list', verify=index != 0)
        p.put(key, 'row', label, paint.union([icon['bounds'], glyph['bounds']]), 'painted-content', 'list',
              selected=active, row_type='directory' if index < 2 else 'save')
    p.add('filename', 'field', 'Load filename', (249, 292, 553, 317), {editor.BLUE}, 'painted-control', root)
    # Keep the persistent text highlight separate from the blinking caret.
    field_end = 330 if selected == EXPANSION else 322
    highlight = p.add('filename-highlight', 'selection', 'Selected filename text', (251, 296, field_end, 311),
                      {editor.BLUE}, 'painted-selection', 'filename', selected=True)
    left, top, right, bottom = highlight['bounds']
    p.text('filename-text', selected, (left + 1, top, right - 1, bottom), palette.NAVY, 'filename')
    p.button('ok', 'OK', (250, 317, 399, 344), root)
    p.button('cancel', 'CANCEL', (401, 317, 550, 344), root)
    return {**p.location(), **(vehicle.root_menu(image) if root_open else {}), 'selected_filename': selected}


def map_view(image, ocr, moved, root_open=False):
    layout = classic.original_map.read_hud(image, ocr, False, moved)
    x, y = (25, 23) if moved else (28, 22)
    p = Paint(image, ocr)
    p.text('selected-tile', f'({x},{y})', (183, 510, 238, 529), hud.GREEN_TEXT, 'tile-pane')
    return {**layout, **(vehicle.root_menu(image) if root_open else {}),
            'elements': layout['elements'] + p.elements, 'tile_xy': [x, y]}


def load_error(image, ocr):
    p = Paint(image, ocr)
    p.frame('error', 'Load Error', (165, 86, 635, 242))
    p.text('title', 'LOAD ERROR', (341, 93, 460, 114), parent='error')
    p.frame('message', 'Load Error message', (170, 118, 629, 214), 'error')
    p.text('error-reading', 'ERROR READING FILE', (316, 137, 486, 160), parent='message')
    # The original private Wine folder changes between runs. The suffix is
    # read at its measured position, and its vertical band is retained.
    area = (180, 170, 622, 194)
    _, top, right, bottom = paint.bounds(image, area, {editor.BLUE})
    suffix = paint.text(image, (right - 89, top, right, bottom), editor.BLUE, ocr, compact=True)
    if not suffix.rstrip('"”’').endswith(EXPANSION):
        raise VisionError('Original Load Error did not read the declared expansion basename')
    p.button('ok', 'OK', (177, 215, 621, 242), 'error')
    return {**p.location(), 'path_line': {'basename': EXPANSION, 'top': top, 'bottom': bottom},
            'selected_filename': EXPANSION}


def inactive_map_dimensions(driver):
    with closing(native.ClassicMemory(driver)) as memory:
        dimensions = [memory.word(addr) for addr in (native.MAP_WIDTH, native.MAP_HEIGHT)]
    if dimensions != [0, 0]:
        raise ProtocolError('Original incompatible Load Error still has nonzero native map dimensions')
    return {'map_dimensions': dimensions, 'observed_live_world_available': False}


def route(driver, ocr, folder, original):
    trace = []
    map_record, = validate_observations(read_json(MAP), read_json(classic.original_map.CASES)).values()
    world_checkpoint = {step['id']: step['world'] for step in map_record['trace'] if 'world' in step}
    flipped = deepcopy(original)
    rover = next(actor for actor in flipped['units'] if actor['slot'] == 2)
    if (rover['prototype_name'], rover['x'], rover['y'], rover['moves_spent']) != ('Unity Rover', 28, 22, 3):
        raise ProtocolError('Original compact Conquer live Load Rover differs from its source save')
    rover.update(x=26, moves_spent=9, tile_offset_bytes=native.tile_offset(26, 22, 48, 48))
    if (original, flipped) != (world_checkpoint['map-loaded'], world_checkpoint['rover-moved']):
        raise ProtocolError('Compact original live Load differs from the prior moved Rover')

    prior = read_json(PRIOR)['observations'][0]['output']['trace']
    menu = [stage['locations'].get('menu', stage['locations']) for stage in prior]
    game = next(m['child']['rows'] for m in menu if (m.get('child') or {}).get('parent_index') == 0)
    names = [row.get('label') for row in game]

    def observe(phase, reader, *args, moved=False, inactive=False):
        layout = startup.settled(driver, ocr, folder, phase, reader, ocr, *args)
        stage = {'id': phase, 'locations': layout}
        if inactive:
            stage['native_header'] = inactive_map_dimensions(driver)
        else:
            world = classic.saved.scenario.state(driver)
            if world != (flipped if moved else original):
                raise ProtocolError(f'Original Classic live Load has unexpected world at {phase}')
            stage['world'] = world
        trace.append(stage)
        return layout

    def click(layout, key):
        entry, = (row for row in layout['elements'] if row['id'] == key)
        startup.click(driver, entry['bounds'])

    observe('map-loaded', map_view, False)
    vehicle.key(driver, 'KP_Left')
    moved = observe('rover-moved', map_view, True, moved=True)
    click(moved, 'menu')
    cascade = startup.settled(driver, ocr, folder, 'game-root', vehicle.root_menu)
    world = classic.saved.scenario.state(driver)
    if world != flipped:
        raise ProtocolError('Original Classic Game menu changes live actor state')
    trace.append({'id': 'game-root', 'locations': cascade, 'world': world})
    game, = (head for head in cascade['headers'] if head['label'] == GAME)
    startup.click(driver, game['bounds'])
    child = observe('game-load-command', game_menu, names, moved=True)
    click(child, 'game-row-10')
    opened = observe('in-game-load-open', file_picker, VALID, True, moved=True)
    click(opened, 'row-3')
    drafted = observe('expansion-selected-for-cancel', file_picker, EXPANSION, True, moved=True)
    click(drafted, 'cancel')
    observe('load-canceled', map_view, True, True, moved=True)
    vehicle.key(driver, 'ctrl+l')
    reopen = observe('classic-load-reopened', file_picker, VALID, moved=True)
    click(reopen, 'ok')
    observe('classic-reloaded', map_view, False)
    if driver.process.poll() is not None:
        raise ProtocolError('Original Classic reload did not keep the original process running')
    trace[-1]['original_process_running'] = True

    vehicle.key(driver, 'KP_Left')
    observe('rover-moved-again', map_view, True, moved=True)
    vehicle.key(driver, 'ctrl+l')
    reopened = observe('in-game-load-before-refusal', file_picker, VALID, moved=True)
    if reopened != reopen:
        raise ProtocolError('Original in-game Load did not restore its Classic filename focus')
    click(reopened, 'row-3')
    drafted = observe('expansion-selected-for-load', file_picker, EXPANSION, moved=True)
    click(drafted, 'ok')
    observe('incompatible-load-error', load_error, inactive=True)
    return trace


def capture(args, folder, spec):
    original, expansion, compact = folder / 'classic', folder / 'expansion', folder / 'compact'
    for directory in (original, expansion, compact):
        directory.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(classic.controls.vision.MenuVision()))
        src, stages, launch, source_meta = classic.source_save.source_capture(args, ocr, original, spec['classic_source'])
        bad_source, bad_receipt = incompatible.create_original_save(args, expansion, spec['expansion_source'])
        driver = close.enter_context(closing(classic.viewport.classic_800(args.assets, args.wine, compact)))
        dst = driver.executable.parent / 'saves' / VALID
        wrong = dst.with_name(EXPANSION)
        if dst.exists() or wrong.exists():
            raise ProtocolError('Original compact live Load already contains a private test save')
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(src, dst)
        startup.load_conquer(driver, ocr, compact)
        # Introduce the unchanged expansion file after the independently
        # verified title selector opened the Classic source.
        shutil.copyfile(bad_source, wrong)
        trace = route(driver, ocr, compact, stages[-1]['world'])
        if dst.read_bytes() != src.read_bytes() or wrong.read_bytes() != bad_source.read_bytes():
            raise ProtocolError('Original Classic Load changed a private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'classic_source': {'case': spec['classic_source']['source_case'], 'launch_checkpoints': launch,
                           'save_checkpoints': len(stages), 'executable_sha256': source_meta['executable_sha256'],
                           'private_filename': VALID, 'bytes_preserved': True},
        'expansion_source': {key: bad_receipt[key] for key in ('case', 'checkpoints', 'executable_sha256',
                                                               'observation_sha256')}
                            | {'private_filename': EXPANSION, 'bytes_preserved': True},
        'wide_rejection_sha256': sha256(WIDE_ERROR.read_bytes()).hexdigest(),
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the compact original Classic in-game Load case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-live-load-800-', dir=args.artifacts))
    meta, output = capture(args, folder, case['input'])
    if before != fingerprint():
        raise ProtocolError('Original compact live Load recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(meta, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
