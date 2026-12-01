#!/usr/bin/env python3
"""Measure the original compact Classic map export, single-tile edit and reload."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_map_camera_original as camera
from ui import classic_map_file_original as maps
from ui import classic_terrain_brush_viewport_original as brush
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-map-terrain-interchange.json'
PREFIX = UI / 'observations/smac-gog-classic-terrain-brush-viewport.json'
MAP_FILE = UI / 'observations/smac-gog-classic-map-file.json'
CLASSIC, startup, vehicle = brush.classic, brush.startup, brush.vehicle
Paint, editor, native, paint = vehicle.Paint, brush.editor, brush.native, brush.paint
TILE_START = 15 + 0xAA4
TILE_COUNT = 48 * 48 // 2
OCCUPANCY = native.BASE_PRESENT | native.UNIT_PRESENT
PRIVATE_DRIVE = 'TRCMAPS'
DARK = (13, 23, 36)
BUNKER_COLOR = (137, 166, 166)


def fingerprint():
    digest = sha256((brush.fingerprint() + camera.fingerprint()).encode())
    for path in (Path(__file__), CASES, PREFIX, MAP_FILE, Path(maps.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def make_private_map_path(driver):
    prefix = driver.work / 'prefix'
    shell = prefix / 'drive_c/users'
    for desktop in shell.glob('*/Desktop'):
        if desktop.is_symlink():
            desktop.unlink()
            desktop.mkdir(mode=0o700)
    alias = prefix / 'drive_c' / PRIVATE_DRIVE
    if alias.exists() or alias.is_symlink():
        raise ProtocolError('Expected a fresh original private Windows profile')
    alias.symlink_to(driver.executable.parent / 'maps', target_is_directory=True)
    return alias


def save_prompt(image, ocr, name):
    if not maps.has_windows_save(image):
        raise VisionError('Original Windows Save Map dialog has not appeared')
    p = Paint(image, ocr)
    p.add('save-window', 'dialog', 'Windows Save Map', (3, 29, 423, 268), {maps.SAVE_BG}, 'painted-window')
    for key, label, area in (
        ('directory', 'Save in', (76, 33, 274, 56)),
        ('file-list', 'Visible shell entries', (8, 60, 418, 201)),
        ('filename', 'File name', (97, 207, 323, 231)),
        ('filter', 'Files of type', (97, 236, 323, 261)),
    ):
        p.add(key, 'group', label, area, maps.SAVE_EDGES, 'painted-control', 'save-window')
    for key, label, area in (
        ('directory-label', 'SAVE IN:', (8, 36, 65, 54)),
        ('filename-label', 'FILE NAME:', (9, 211, 79, 227)),
        ('filter-label', 'FILES OF TYPE:', (9, 239, 90, 257)),
        ('file-type', 'MAP FILES', (102, 239, 180, 257)),
    ):
        p.text(key, label, area, editor.BLACK, 'save-window')
    for index, (left, right) in enumerate(((282, 308), (312, 338), (342, 370), (375, 397), (398, 422))):
        bounds = paint.spatial.measure_bounds(image, (left, 33, right, 56), lambda rgb: rgb != maps.SAVE_BG)
        p.put(f'tool-{index}', 'button', 'Windows shell toolbar control', bounds, 'painted-icon', 'save-window')
    for index, label in enumerate(('/', 'MY COMPUTER', 'DOCUMENTS')):
        y = 65 + 17 * index
        icon = paint.spatial.measure_bounds(image, (11, y, 26, y + 16), lambda rgb: rgb != maps.WHITE)
        p.put(f'shell-icon-{index}', 'image', label, icon, 'painted-icon', 'file-list')
        p.text(f'shell-label-{index}', label, (27, y, 108, y + 15), editor.BLACK, 'file-list', verify=index != 0)
    if name:
        carets = [x for x in range(220, 301) if
                  all(image.getpixel((x, y)) == editor.BLACK for y in range(213, 226))]
        if len(carets) > 1:
            raise VisionError('Original Windows filename has more than one caret')
        right = carets[0] if carets else 301
        basename = name.rsplit('\\', 1)[-1]
        p.add('draft-path', 'text', name, (102, 213, right, 226), {editor.BLACK}, 'glyph-pixels', 'filename')
        p.text('draft-filename', basename, (174, 215, right, 225), editor.BLACK, 'draft-path')
    else:
        selected = p.add('default-selection', 'selection', 'Default selected map filename', (103, 211, 209, 227),
                         {maps.SELECT_BG}, 'painted-selection', 'filename', selected=True)
        l, t, r, b = selected['bounds']
        p.text('default-name', 'UNTITLED.MP', (l - 1, t + 1, r, b - 1), maps.WHITE, 'default-selection')
    for button, y in (('save', 207), ('cancel', 236)):
        checked = maps.save_button(image, ocr, button.upper(), y)
        p.put(button, 'button', button.title(), checked['bounds'], 'painted-control', 'save-window')
        p.put(button + '-label', 'text', button.upper(), checked['glyph']['bounds'], 'glyph-pixels', button)
    return {**p.location(), 'draft_path': name}


def load_prompt(image, ocr):
    p = Paint(image, ocr)
    p.frame('load-window', 'Visible part of original Load Map selector', (238, 0, 563, 376),
            colors={(73, 108, 61)})
    p.elements[-1].update(clipped=True, clip_reason='Original selector extends above the viewport')
    names = ('..', *maps.STOCK_FILES[:2], maps.FIRST_NAME, *maps.STOCK_FILES[2:])
    for index, name in enumerate(names):
        y = 3 + index * 22
        key = f'file-{index}'
        chosen = name == maps.FIRST_NAME
        fill = maps.editor.SELECTED if chosen else {DARK}
        if (image.getpixel((536, y + 7)) in maps.editor.SELECTED) != chosen:
            raise VisionError(f'Original compact Load Map focus differs at {name}')
        p.add(key, 'option', name, (247, y, 553, y + 17), fill, 'painted-selection', 'load-window', selected=chosen)
        p.add(key + '-icon', 'image', name, (249, y, 268, y + 17),
              {(183, 204, 198), (116, 144, 144), maps.LOAD_INK}, 'painted-icon', key)
        p.text(key + '-label', name, (270, y + 2, 373, y + 17), DARK if chosen else maps.editor.BLUE, key,
               verify=name not in ('..', 'PLANETX.MP', 'XPLANETX.MP'))
    p.add('filename-field', 'group', 'Selected filename field', (248, 292, 552, 316), {(92, 124, 188)},
          'painted-control', 'load-window')
    # The original blinking caret sometimes adds one column at the end of the selected name.
    p.add('filename-selection', 'selection', 'Selected original map filename', (250, 295, 325, 313),
          {(92, 124, 188)}, 'painted-selection', 'filename-field', selected=True)
    p.text('filename', maps.FIRST_NAME, (254, 299, 324, 311), DARK, 'filename-selection')
    p.button('ok', 'OK', (250, 316, 399, 343), 'load-window')
    p.button('cancel', 'CANCEL', (400, 316, 551, 343), 'load-window')
    return {**p.location(), 'selected_file': maps.FIRST_NAME, 'title_visible': False}


def scene(image, ocr, tool, point=None, road=False, root=False, actors=True):
    view = brush.editor_map(image, ocr, tool, point, road, root)
    p = Paint(image, ocr)
    region = (488, 177, 570, 197)
    visible = BUNKER_COLOR in set(image.crop(region).getdata())
    if actors != visible:
        raise VisionError('Original compact map Bunker 118 caption visibility differs')
    if visible:
        p.text('bunker-caption', 'BUNKER 118', region, BUNKER_COLOR)
    return {**view, 'bunker_caption_visible': visible, 'elements': view['elements'] + p.elements}


def tile_xy(index):
    y, column = divmod(index, 24)
    return [column * 2 + y % 2, y]


def primary_items(raw, offset):
    return struct.unpack_from('<I', raw, offset + brush.ITEMS_OFFSET)[0]


def restored_rows(original):
    out = bytearray(original)
    differences = []
    for index in range(TILE_COUNT):
        offset = index * native.TILE_BYTES
        value = original[offset + 4]
        items = primary_items(original, offset)
        occupancy = items & OCCUPANCY
        if value or occupancy:
            differences.append({'tile_xy': tile_xy(index), 'tile_offset_bytes': offset,
                                'raw_byte_4_before': value, 'removed_occupancy_bits': occupancy})
        out[offset + 4] = 0
        struct.pack_into('<I', out, offset + brush.ITEMS_OFFSET, items & ~OCCUPANCY)
    return bytes(out), differences


def actor_world(driver, before, terrain):
    with closing(native.ClassicMemory(driver)) as memory:
        fields = native.MAP_WIDTH, native.MAP_HEIGHT, native.BASE_COUNT, native.UNIT_COUNT
        width, height, count_bases, count_units = [memory.word(field) for field in fields]
    if (width, height) != brush.DIMENSIONS:
        raise ProtocolError('Original map changed its dimensions')
    if (count_bases, count_units) == (6, 9):
        return CLASSIC.saved.scenario.state(driver)
    if (count_bases, count_units) != (0, 0):
        raise ProtocolError('Original Map Load produced an unexpected partial roster')
    focus = [{**tile, 'has_base': bool(primary_items(terrain, tile['tile_offset_bytes']) & native.BASE_PRESENT),
              'has_unit': bool(primary_items(terrain, tile['tile_offset_bytes']) & native.UNIT_PRESENT)}
             for tile in before['focus_tiles']]
    return {'map_dimensions': [width, height], 'bases': [], 'units': [], 'native_unit_slots': [],
            'focus_tiles': focus,
            'players': [{'slot': slot, 'base_slots': [], 'unit_slots': []} for slot in range(1, 8)]}


def assert_export(path, terrain, directory):
    raw = path.read_bytes()
    profile = maps.map_profile(raw)
    if profile != {'version': 5, 'width': 48, 'height': 48, 'tiles': 1152, 'bytes': 53477}:
        raise ProtocolError('Original map export format or record count differs')
    if raw[TILE_START:TILE_START + len(terrain)] != terrain:
        raise ProtocolError('Original export payload differs from the native tile rows')
    (directory / path.name).write_bytes(raw)
    (directory / (path.name + '-private-sha256.txt')).write_text(sha256(raw).hexdigest() + '\n')
    return raw, profile


def route(driver, ocr, folder, orig_world):
    trace = []
    original = brush.snapshots(driver)
    loaded, deltas = restored_rows(original)
    edited = bytearray(original)
    offset = native.tile_offset(*brush.TARGET, *brush.DIMENSIONS)
    items = primary_items(original, offset)
    if items & (brush.ROAD | OCCUPANCY):
        raise ProtocolError('Original Road target must be clear of roads and occupants')
    struct.pack_into('<I', edited, offset + brush.ITEMS_OFFSET, items | brush.ROAD)
    struct.pack_into('<7I', edited, offset + brush.SECONDARY_WORDS, *([items | brush.ROAD] * 7))
    terrain = {'baseline': original, 'road': bytes(edited), 'loaded': loaded}
    for phase, raw in terrain.items():
        (folder / f'{phase}-expected-tile-bytes.bin').write_bytes(raw)
    editor_trace = read_json(brush.EDITOR)['observations'][0]['output']['trace']
    edit_menu = next(row['locations']['menu']['child'] for row in editor_trace if row['action']['id'] == 'edit-map-active')
    menu_names = [row.get('label') for row in edit_menu['rows']]

    def observe(identity, reader, *args, phase='baseline'):
        view = startup.settled(driver, ocr, folder, identity, reader, *args)
        actual = brush.snapshots(driver)
        observed_world = actor_world(driver, orig_world, actual)
        if actual != terrain[phase]:
            raise ProtocolError(f'Original terrain bytes disagree at {identity}')
        if phase != 'loaded' and observed_world != orig_world:
            raise ProtocolError(f'Original editor interaction changed a guarded actor at {identity}')
        if phase == 'loaded' and (observed_world['bases'] or observed_world['units']):
            raise ProtocolError('Original Map Load retained native cities or actors')
        with closing(native.ClassicMemory(driver)) as memory:
            view_camera = camera.read_camera(memory)
        point = {'id': identity, 'locations': view, 'world': observed_world, 'camera': view_camera,
                 'terrain_phase': phase, 'terrain_sha256': sha256(actual).hexdigest()}
        (folder / f'{identity}-private-state.json').write_text(canonical(point) + '\n')
        trace.append(point)
        return view

    def click(layout, identity):
        entry, = (row for row in layout['elements'] if row['id'] == identity)
        startup.click(driver, entry['bounds'])

    def header(layout):
        item, = (entry for entry in layout['headers'] if entry['label'] == 'EDIT MAP')
        startup.click(driver, item['bounds'])

    def edit_after(layout, identity, phase):
        header(layout)
        return observe(identity, brush.edit_map, ocr, menu_names, phase=phase)

    def save(layout, kind, name, phase, point):
        cascade = edit_after(layout, kind + '-menu', phase)
        click(cascade, 'edit-map-row-0')
        observe(kind + '-default', save_prompt, ocr, None, phase=phase)
        path = f'C:\\{PRIVATE_DRIVE}\\{name}'
        subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '80', path],
                       env=driver.env, check=True, timeout=10)
        draft = observe(kind + '-path', save_prompt, ocr, path, phase=phase)
        click(draft, 'save')
        result = observe(kind + '-complete', scene, ocr, 'Elevations' if point is None else 'Road', point,
                         False, True, phase != 'loaded', phase=phase)
        export = driver.executable.parent / 'maps' / name
        raw, profile = assert_export(export, terrain[phase], folder)
        return result, raw, profile

    start = observe('loaded-conquer', CLASSIC.original_map.read_hud, ocr, False, False)
    click(start, 'menu')
    root = observe('editor-root-menu', vehicle.root_menu)
    scenario, = (entry for entry in root['headers'] if entry['label'] == 'SCENARIO')
    startup.click(driver, scenario['bounds'])
    disabled = observe('editor-scenario-menu', vehicle.scenario_menu, ocr, vehicle.reference_menu(), False)
    click(disabled, 'row-0')
    warning = observe('editor-warning', vehicle.warning, ocr, False)
    click(warning, 'yes')
    yes = observe('editor-warning-yes', vehicle.warning, ocr, True)
    click(yes, 'ok')
    enabled = observe('enabled-editor', scene, ocr, 'Elevations', None, False, True)
    after_save, first_file, first_profile = save(enabled, 'first-save', maps.FIRST_NAME, 'baseline', None)
    tools = edit_after(after_save, 'terrain-tool-menu', 'baseline')
    click(tools, 'edit-map-row-8')
    picker = observe('feature-picker', brush.feature_popup, ocr, 'FARM/KELP FARM')
    click(picker, 'feature-5-179')
    road = observe('road-feature-focused', brush.feature_popup, ocr, 'ROAD')
    click(road, 'ok')
    vehicle.key(driver, 'v', 'KP_Home', 'KP_Up')
    observe('single-tile-before-road', scene, ocr, 'Road', brush.TARGET)
    click(start, 'menu')
    root = observe('road-root-menu', vehicle.root_menu)
    edit = edit_after(root, 'road-place-menu', 'baseline')
    click(edit, 'edit-map-row-15')
    vehicle.key(driver, 'KP_Right', 'KP_Left')
    observe('single-tile-road-painted', scene, ocr, 'Road', brush.TARGET, True, phase='road')

    click(start, 'menu')
    root = observe('load-root-menu', vehicle.root_menu, phase='road')
    edit = edit_after(root, 'load-first-menu', 'road')
    click(edit, 'edit-map-row-1')
    chooser = observe('load-road-pending', load_prompt, ocr, phase='road')
    click(chooser, 'cancel')
    canceled = observe('load-canceled-road-retained', scene, ocr, 'Road', brush.TARGET, True, True, phase='road')
    edit = edit_after(canceled, 'load-second-menu', 'road')
    click(edit, 'edit-map-row-1')
    chooser = observe('load-confirm-pending', load_prompt, ocr, phase='road')
    click(chooser, 'ok')
    after = observe('original-reload-no-road', scene, ocr, 'Road', brush.TARGET, False, True, False, phase='loaded')
    _, second_file, second_profile = save(after, 'restored-resave', maps.SECOND_NAME, 'loaded', brush.TARGET)
    if (driver.executable.parent / 'maps' / maps.FIRST_NAME).read_bytes() != first_file or first_file == second_file:
        raise ProtocolError('Original reload changed the first export or failed to produce the distinct second')
    return {'trace': trace, 'terrain': {
        'dimensions': list(brush.DIMENSIONS), 'tile_count': TILE_COUNT, 'tile_record_bytes': native.TILE_BYTES,
        'file_tile_offset_bytes': TILE_START, 'road_tile_xy': list(brush.TARGET), 'road_tile_offset_bytes': offset,
        'raw_byte_4_clear_count': sum(bool(row['raw_byte_4_before']) for row in deltas),
        'occupancy_clear_count': sum(bool(row['removed_occupancy_bits']) for row in deltas),
        'reload_deltas': deltas,
        'native_tile_bytes_equal_export': {'baseline': True, 'loaded': True},
        'original_exports': {maps.FIRST_NAME: first_profile, maps.SECOND_NAME: second_profile},
        'first_export_bytes_preserved': True, 'full_exports_equal': False,
        'target_and_neighbors': {phase: brush.tile_samples(raw) for phase, raw in terrain.items()},
    }}


def capture(args, directory, request):
    source_dir, compact = directory / 'source', directory / 'compact'
    source_dir.mkdir()
    compact.mkdir()
    brush_record, = validate_observations(read_json(PREFIX), read_json(brush.CASES)).values()
    source_case, = read_json(brush.CASES)['cases']
    source_input = source_case['input']
    if (request['source_case'], request['source_checkpoints'], request['tile'], request['save_name'], request['resave_name']) != (
        source_input['source_case'], source_input['source_checkpoints'], list(brush.TARGET), maps.FIRST_NAME, maps.SECOND_NAME,
    ):
        raise ProtocolError('Original compact Map Load fixture differs')
    with ExitStack() as context:
        ocr = context.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, title, source_meta = CLASSIC.source_save.source_capture(args, ocr, source_dir, source_input)
        driver = context.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        alias = make_private_map_path(driver)
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Expected a fresh private Classic Conquer save destination')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, compact)
        if stages[-1]['world'] != brush_record['trace'][0]['world']:
            raise ProtocolError('Original Conquer world differs from the frozen Road fixture')
        output = route(driver, ocr, compact, stages[-1]['world'])
        if copied.read_bytes() != save.read_bytes() or alias.resolve() != (driver.executable.parent / 'maps').resolve():
            raise ProtocolError('Original route modified its source save or private Windows map path')
        ref = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return ref, {'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': request['viewport'],
                 'source': {'case': request['source_case'], 'launch_checkpoints': title, 'checkpoints': len(stages),
                            'source_bytes_preserved': True, 'executable_sha256': source_meta['executable_sha256'],
                            'terrain_fixture_sha256': sha256(PREFIX.read_bytes()).hexdigest()}, **output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError('Expected the declared original compact map interchange case')
    case, = cases['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='classic-map-interchange-800-', dir=args.artifacts))
    ref, output = capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original map interchange recorder changed during capture')
    (directory / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(ref, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
