#!/usr/bin/env python3
"""Observe the original Classic Cross brush placing and removing roads at 800×600."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from PIL import ImageChops

from compare import read_json
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_datalinks_viewport_original as startup
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_scenario_vehicle_viewport_original as vehicle
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-terrain-brush-viewport.json'
EDITOR = UI / 'observations/smac-gog-classic-scenario-editor.json'
classic, Paint = startup.classic, vehicle.Paint
editor, paint, hud = vehicle.editor, vehicle.paint, vehicle.hud
DIMENSIONS = (48, 48)
TARGET = (27, 19)
EAST = (29, 19)
CROSS = ((26, 18), (28, 18), TARGET, (26, 20), (28, 20))
NEIGHBORS = (*CROSS, (27, 17), (25, 19), EAST, (27, 21))
ROAD = 4
ITEMS_OFFSET = 8
SECONDARY_WORDS = 16
MAP_PAINT = (139, 0, 800, 348)
CURSOR_HIGHLIGHT = (335, 120, 432, 169)
TILE_THUMBNAIL = (142, 406, 237, 454)
FEATURE_ROWS = (
    ('FARM/KELP FARM', 'AIRBASE'), ('SOIL ENRICHER', 'SENSOR ARRAY'),
    ('MINE/MINING PLATFORM', 'FUNGUS/SEA FUNGUS'), ('SOLAR COLLECTOR/TIDAL HARNESS', 'CONDENSER'),
    ('FOREST/...', 'ECHELON MIRROR'), ('ROAD', 'THERMAL BOREHOLE'), ('MAG TUBE', 'MONOLITH'), ('BUNKER', None),
)


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + vehicle.fingerprint().encode())
    for path in (Path(__file__), CASES, EDITOR, Path(native.__file__), Path(editor.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def snapshots(driver):
    with closing(native.ClassicMemory(driver)) as memory:
        width, height, pointer = (memory.word(field) for field in
                                  (native.MAP_WIDTH, native.MAP_HEIGHT, native.MAP_POINTER))
        if (width, height) != DIMENSIONS or not pointer:
            raise ProtocolError('Original compact Conquer terrain has unexpected dimensions')
        count = width * height // 2
        tiles = b''.join(memory.read(pointer + start * native.TILE_BYTES,
                                     min(11, count - start) * native.TILE_BYTES)
                         for start in range(0, count, 11))
        if memory.word(native.MAP_POINTER) != pointer:
            raise ProtocolError('Original compact terrain allocation moved during readback')
    return tiles


def tile_offset(xy):
    return native.tile_offset(*xy, *DIMENSIONS)


def expected_edit(before, add):
    expected = bytearray(before)
    for xy in CROSS:
        offset = tile_offset(xy)
        items, = struct.unpack_from('<I', before, offset + ITEMS_OFFSET)
        if items & ROAD or before[offset] >> 5 < 3:
            raise ProtocolError(f'Original Cross brush target {xy} is not road-free land')
        updated = items | ROAD if add else items
        struct.pack_into('<I', expected, offset + ITEMS_OFFSET, updated)
        struct.pack_into('<7I', expected, offset + SECONDARY_WORDS, *([updated] * 7))
    return expected


def tile_samples(raw):
    samples = []
    for x, y in NEIGHBORS:
        offset = tile_offset((x, y))
        items, = struct.unpack_from('<I', raw, offset + ITEMS_OFFSET)
        samples.append(dict(x=x, y=y, address_offset_bytes=offset, items=items, road=bool(items & ROAD),
                            secondary_item_words=list(struct.unpack_from('<7I', raw, offset + SECONDARY_WORDS))))
    return samples


def edit_map(image, ocr, names):
    p = Paint(image, ocr)
    menu = vehicle.classic.reports.menu
    headers = []
    for index, label in enumerate(vehicle.classic.HEADERS):
        y = 181 + 18 * index
        selected = label == 'EDIT MAP'
        ink = menu.HEADER_INK['active' if selected else 'normal']
        headers.append({'label': label, 'selected': selected,
                        'bounds': paint.bounds(image, (4, y, 134, y + 18), menu.HEADER_BACKGROUND),
                        'glyph_bounds': paint.bounds(image, (7, y + 3, 92, y + 16), {ink})})
    p.frame('edit-map', 'Edit Map cascade', (138, 0, 408, 505), colors=editor.NORMAL)
    shortcuts = {0: 'CTRL+F5', 1: 'CTRL+SHIFT+F5', **{i: str(i - 2) for i in range(3, 9)},
                 15: 'CTRL+LEFT (+SHIFT PAINTS)', 16: 'CTRL+RIGHT (+SHIFT PAINTS)', 17: 'SCROLL LOCK',
                 18: '7', 21: '8', 22: '9', 23: '0', 35: 'CTRL+SHIFT+F10'}
    for index, label in enumerate(names):
        y = 14 * index
        key = f'edit-map-row-{index}'
        section = (139, y, 407, y + 14)
        if label is None:
            p.add(key, 'separator', None, section, editor.NORMAL, 'painted-menu-row', 'edit-map')
            continue
        p.add(key, 'menuitem', label, section, editor.NORMAL, 'painted-menu-row', 'edit-map')
        right = {15: 271, 16: 265}.get(index, 315 if index in shortcuts else 401)
        verify = index in (8, 15, 16, 18)
        p.text(key + '-label', label, (149, y + 1, right, y + 14), vehicle.MENU_INK, key, verify=verify)
        if index in shortcuts:
            p.text(key + '-shortcut', shortcuts[index], (right, y + 1, 405, y + 14), vehicle.MENU_INK,
                   key, verify=False)
    return {**p.location(), 'headers': headers}


def feature_popup(image, ocr, selected):
    p = Paint(image, ocr)
    p.frame('features', 'Select Terrain Feature to Place/Remove', (160, 165, 639, 438))
    p.text('title', 'SELECT TERRAIN FEATURE TO PLACE/REMOVE', (229, 180, 574, 201), parent='features')
    for index, row in enumerate(FEATURE_ROWS):
        for label, left in zip(row, (179, 399), strict=True):
            if label is None:
                continue
            y = 212 + 22 * index
            key = f'feature-{index}-{left}'
            area = (left, y, left + 218, y + 21)
            if (image.getpixel((left + 207, y + 10)) in editor.SELECTED) != (label == selected):
                raise VisionError(f'Original feature row {label} has unexpected focus')
            p.add(key, 'option', label, area, editor.SELECTED if label == selected else editor.NORMAL,
                  'painted-selection', 'features', selected=label == selected)
            p.text(key + '-label', label, (left + 2, y + 1, left + 214, y + 19), editor.BLACK, key,
                   verify=label in {'ROAD', 'FARM/KELP FARM'})
    p.button('ok', 'OK', (179, 397, 619, 422), 'features')
    return {**p.location(), 'selected_feature': selected}


def brush_popup(image, ocr, selected):
    p = Paint(image, ocr)
    p.frame('brush', 'Select Brush Style', (160, 143, 639, 455))
    p.text('title', 'SELECT BRUSH STYLE', (309, 157, 491, 177), parent='brush')
    for index, label in enumerate(editor.BRUSHES):
        y = 190 + 22 * index
        p.option(f'brush-{index}', label, (179, y, 619, y + 21), index == selected, 'brush', label_right=293)
    p.button('ok', 'OK', (180, 418, 398, 443), 'brush')
    p.button('cancel', 'CANCEL', (400, 418, 619, 443), 'brush')
    return {**p.location(), 'selected_brush': editor.BRUSHES[selected]}


def tile_hud(p, xy, road):
    x, y = xy
    p.frame('tile-pane', 'Selected tile pane', (138, 400, 242, 533), colors={hud.GREEN_OUTLINE})
    p.put('tile-thumbnail', 'image', 'Selected tile thumbnail', vehicle.stock.spatial.measure_bounds(
        p.image, TILE_THUMBNAIL, lambda color: color not in {(0, 0, 0), (13, 23, 36)}
    ), 'painted-thumbnail', 'tile-pane')
    read = paint.text(p.image, (197, 511, 229, 529), hud.GREEN_TEXT, p.ocr, compact=True)
    if read != f'{x},{y}':
        raise VisionError(f'Original Classic cursor reads {read!r}, expected {x},{y}')
    p.text('coordinates', f'({x},{y})', (183, 510, 239, 530), hud.GREEN_TEXT, 'tile-pane', verify=False)
    for name, box in (('elevation', (144, 453, 233, 466)), ('land', (144, 466, 233, 478))):
        caption = paint.text(p.image, box, hud.GREEN_TEXT, p.ocr)
        p.text(name, caption, box, hud.GREEN_TEXT, 'tile-pane', verify=False)
    road_region = (143, 478, 180, 489)
    colors = p.image.crop(road_region).getcolors(500)
    road_label = any(color == hud.GREEN_TEXT for _, color in colors)
    if road_label != road:
        raise VisionError('Original selected tile Road caption differs')
    if road:
        p.text('tile-road', 'ROAD', road_region, hud.GREEN_TEXT, 'tile-pane')


def editor_map(image, ocr, tool, xy=None, road=False, root=False, active=True):
    p = Paint(image, ocr)
    vehicle.campaign(p)
    if active:
        vehicle.terrain_tools(p)
        column, row = (0, 0) if tool == 'Elevations' else (2, 1)
        left, top = 267 + column * 44, 414 + row * 19
        p.add('selected-tool', 'button', tool, (left, top, left + 44, top + 19), editor.SELECTED,
              'painted-highlight', f'tool-{row}-{column}', selected=True)
    else:
        p.text('editor-notice', 'SCENARIO EDITOR DEACTIVATED.', (298, 355, 494, 376), vehicle.STATUS_INK)
    if xy:
        tile_hud(p, xy, road)
    return {**p.location(), **(vehicle.root_menu(image) if root else {}), 'editor_active': active,
            'tile_xy': list(xy) if xy else None}


def difference_bounds(before, after, region, excluded=None):
    delta = ImageChops.difference(before, after)
    if excluded:
        delta.paste((0, 0, 0), excluded)
    box = delta.crop(region).getbbox()
    return [value + region[i % 2] for i, value in enumerate(box)] if box else None


def route(driver, ocr, folder, source):
    original = snapshots(driver)
    placed, removed = (expected_edit(original, add) for add in (True, False))
    terrain = {'before': original, 'placed': placed, 'removed': removed}
    editor_record = read_json(EDITOR)['observations'][0]['output']['trace']
    wide_edit_map = next(step['locations']['menu']['child'] for step in editor_record
                         if step['action']['id'] == 'edit-map-active')
    names = [row.get('label') for row in wide_edit_map['rows']]
    trace = []

    def observe(stage, reader, *args, phase='before'):
        locations = startup.settled(driver, ocr, folder, stage, reader, *args)
        world = classic.saved.scenario.state(driver)
        if world != source:
            raise ProtocolError(f'Original Classic Conquer actors changed at {stage}')
        raw = snapshots(driver)
        if raw != terrain[phase]:
            diff = sum(a != b for a, b in zip(raw, terrain[phase], strict=True))
            raise ProtocolError(f'Original compact terrain differs at {stage} in {diff} bytes')
        trace.append({'id': stage, 'locations': locations, 'world': world,
                      'tiles': tile_samples(raw), 'terrain_phase': phase})
        return locations

    def click(geometry, key):
        entry, = (row for row in geometry['elements'] if row['id'] == key)
        startup.click(driver, entry['bounds'])

    def header(geometry, label):
        entry, = (row for row in geometry['headers'] if row['label'] == label)
        startup.click(driver, entry['bounds'])

    def menu_at(stage, phase):
        click(baseline, 'menu')
        top = observe(stage + '-root', vehicle.root_menu, phase=phase)
        header(top, 'EDIT MAP')
        return observe(stage + '-menu', edit_map, ocr, names, phase=phase)

    baseline = observe('map-loaded', classic.original_map.read_hud, ocr, False, False)
    click(baseline, 'menu')
    top = observe('main-menu', vehicle.root_menu)
    header(top, 'SCENARIO')
    scenario = observe('scenario-disabled', vehicle.scenario_menu, ocr, vehicle.reference_menu(), False)
    click(scenario, 'row-0')
    warning = observe('enable-warning', vehicle.warning, ocr, False)
    click(warning, 'yes')
    yes = observe('enable-yes', vehicle.warning, ocr, True)
    click(yes, 'ok')
    enabled = observe('editor-activated', editor_map, ocr, 'Elevations', None, False, True)

    header(enabled, 'EDIT MAP')
    menu = observe('edit-map-tool-menu', edit_map, ocr, names)
    click(menu, 'edit-map-row-8')
    tools = observe('features-open', feature_popup, ocr, 'FARM/KELP FARM')
    click(tools, 'feature-5-179')
    road = observe('road-focused', feature_popup, ocr, 'ROAD')
    click(road, 'ok')
    observe('road-tool', editor_map, ocr, 'Road', None, False, True)

    vehicle.key(driver, '7')
    brush = observe('brush-open', brush_popup, ocr, 0)
    click(brush, 'brush-1')
    cross = observe('cross-focused', brush_popup, ocr, 1)
    click(cross, 'ok')
    classic.saved.first.press(driver, ['v', 'KP_Home', 'KP_Up'])
    observe('target-before', editor_map, ocr, 'Road', TARGET)
    place = menu_at('place', 'before')
    click(place, 'edit-map-row-15')
    observe('roads-painted-hud-stale', editor_map, ocr, 'Road', TARGET, False, True, phase='placed')
    vehicle.key(driver, 'KP_Right')
    observe('placed-east-outside-brush', editor_map, ocr, 'Road', EAST, phase='placed')
    vehicle.key(driver, 'KP_Left')
    observe('roads-painted-hud-refreshed', editor_map, ocr, 'Road', TARGET, True, phase='placed')

    erase = menu_at('remove', 'placed')
    click(erase, 'edit-map-row-16')
    observe('roads-removed-hud-stale', editor_map, ocr, 'Road', TARGET, True, True, phase='removed')
    vehicle.key(driver, 'KP_Right')
    observe('removed-east-outside-brush', editor_map, ocr, 'Road', EAST, phase='removed')
    vehicle.key(driver, 'KP_Left')
    observe('roads-removed-hud-refreshed', editor_map, ocr, 'Road', TARGET, phase='removed')

    vehicle.key(driver, '7')
    cross = observe('cross-reopened', brush_popup, ocr, 1, phase='removed')
    click(cross, 'brush-0')
    reset = observe('single-square-focused', brush_popup, ocr, 0, phase='removed')
    click(reset, 'ok')
    observe('brush-reset', editor_map, ocr, 'Road', TARGET, phase='removed')
    vehicle.key(driver, '7')
    reset = observe('single-square-reopened', brush_popup, ocr, 0, phase='removed')
    click(reset, 'cancel')
    observe('brush-reset-canceled', editor_map, ocr, 'Road', TARGET, phase='removed')
    click(baseline, 'menu')
    top = observe('disable-root', vehicle.root_menu, phase='removed')
    header(top, 'SCENARIO')
    scenario = observe('scenario-enabled', vehicle.scenario_menu, ocr, vehicle.reference_menu(), True, phase='removed')
    click(scenario, 'row-0')
    observe('editor-deactivated', editor_map, ocr, 'Road', TARGET, False, True, False, phase='removed')

    with ocr.Image.open(folder / 'target-before.png') as frame:
        underlay = frame.convert('RGB')
    delta_phases = {'roads-painted-hud-stale', 'roads-painted-hud-refreshed',
                    'roads-removed-hud-stale', 'roads-removed-hud-refreshed'}
    for stage in trace:
        if stage['id'] not in delta_phases:
            continue
        with ocr.Image.open(folder / f"{stage['id']}.png") as frame:
            updated = frame.convert('RGB')
        surface = difference_bounds(underlay, updated, MAP_PAINT, CURSOR_HIGHLIGHT)
        thumbnail = difference_bounds(underlay, updated, TILE_THUMBNAIL)
        road = stage['terrain_phase'] == 'placed'
        road_in_hud = 'tile-road' in {row['id'] for row in stage['locations']['elements']}
        if bool(surface) != road or bool(thumbnail) != road_in_hud:
            raise VisionError(f"Original Classic Road mark invalid at {stage['id']}")
        elements = stage['locations']['elements']
        if surface:
            elements.append(paint.element('painted-road', 'indicator', 'Original Road map marks', surface,
                                          'painted-difference'))
        if thumbnail:
            elements.append(paint.element('thumbnail-road', 'indicator', 'Original Road thumbnail mark', thumbnail,
                                          'painted-difference', 'tile-thumbnail'))
    return trace


def capture(args, folder, config):
    if (tuple(config['target']), config['tool'], config['brush']) != (TARGET, 'Road', 'Cross'):
        raise ProtocolError('Unexpected compact Classic road brush fixture')
    source_folder, target = folder / 'source', folder / 'compact'
    source_folder.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(classic.controls.vision.MenuVision()))
        source, source_trace, source_count, source_meta = classic.source_save.source_capture(
            args, ocr, source_folder, config
        )
        driver = classic.viewport.classic_800(args.assets, args.wine, target)
        close.callback(driver.close)
        copied = driver.executable.parent / 'saves' / classic.original_map.FILE
        if copied.exists():
            raise ProtocolError('Original Classic terrain brush private save already exists')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, copied)
        startup.load_conquer(driver, ocr, target)
        trace = route(driver, ocr, target, source_trace[-1]['world'])
        if copied.read_bytes() != source.read_bytes():
            raise ProtocolError('Original Classic terrain brush changed the private save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': vehicle.stock.spatial.VIEWPORT_SPACE, 'size': list(startup.SIZE),
        'source': {'case': config['source_case'], 'launch_checkpoints': source_count,
                   'save_checkpoints': len(source_trace), 'bytes_preserved': True,
                   'executable_sha256': source_meta['executable_sha256']},
        'wide_editor_sha256': sha256(EDITOR.read_bytes()).hexdigest(),
        'terrain_census': {'size': list(DIMENSIONS), 'tile_count': DIMENSIONS[0] * DIMENSIONS[1] // 2,
                           'bytes_per_tile': native.TILE_BYTES, 'primary_road_mask': ROAD},
        'paint_comparison': {'viewport_bounds': list(MAP_PAINT),
                             'cursor_excluded_bounds': list(CURSOR_HIGHLIGHT)},
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared Classic Road brush case')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-terrain-brush-800-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Classic terrain brush recorder changed during capture')
    (folder / 'normalized-observations.json').write_text(canonical(output) + '\n')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
