#!/usr/bin/env python3
"""Trace original Classic compact warning pages and base-label display changes."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_map_camera_original as camera
from ui import classic_map_preferences_original as wide
from ui import classic_preferences_compact_gamma_original as compact


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-map-preferences.json'
CLASSIC = compact.CLASSIC
OWNED_LABEL = (137, 166, 166)
CITY_LABELS = (
    ('Bunker 118', (493, 181, 564, 194), (475, 196, 584, 210)),
    ('Ironholm', (148, 207, 246, 222), (127, 222, 248, 238)),
    ('Sparta Command', (90, 324, 205, 345), None),
)


def fingerprint():
    digest = sha256(compact.fingerprint().encode() + camera.fingerprint().encode())
    for source in (Path(__file__), CASES, wide.CASES, Path(wide.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def panel(image, ocr, view, names):
    expected_tab, count, page_control = wide.PAGES[view]
    buttons = compact.controls(image, ocr, (73, 0, 303, 386), 89)
    if set(buttons) != set(wide.preferences.contract.TABS + wide.preferences.contract.ACTIONS):
        raise wide.VisionError('Original compact Classic Preferences controls have not settled')
    if [name for name in wide.preferences.contract.TABS if buttons[name]['highlighted']] != [expected_tab]:
        raise wide.VisionError('Original compact Classic Preferences tab has not settled')
    switches = compact.controls(image, ocr, (304, 353, 532, 386), 313)
    if set(switches) != ({page_control} if page_control else set()):
        raise wide.VisionError('Original compact Classic warning page control has not settled')
    rows = []
    pixels = image.load()
    for top, bottom in wide.preferences.bands(range(9, 335),
                                            lambda y: any(pixels[x, y] == wide.preferences.TEXT for x in range(328, 760))):
        region = (328, top, 760, bottom)
        y = (top + bottom - 1) // 2
        ink = wide.paint.text(image, region, wide.preferences.TEXT, ocr)
        bright = sum(min(pixel) > 105 for pixel in image.crop((308, y - 7, 323, y + 8)).getdata())
        if bright and not 30 <= bright <= 50:
            raise wide.VisionError('Original compact Classic warning or map checkbox paint is ambiguous')
        rows.append({'label': ink, 'label_bounds': wide.paint.bounds(image, region, {wide.preferences.TEXT}),
                     'checkbox_bounds': wide.paint.bounds(image, (306, y - 12, 325, y + 12),
                                                         wide.preferences.CHECKBOX_PAINT),
                     'checked': bool(bright)})
    if len(rows) != count:
        raise wide.VisionError('Original compact Classic Preferences page has a different row count')
    if names is not None and [row['checked'] for row in rows if row['label'] == wide.MAP_NAME] != [names]:
        raise wide.VisionError('Original compact Classic Show Base Names has not settled')
    return {'tabs': buttons, 'page_switch': switches, 'rows': rows, 'selected_tab': expected_tab,
            'frame_bounds': wide.paint.bounds(image, (58, 0, 795, 391), {(73, 108, 61)})}


def map_caption(image, ocr, search, text, shown):
    ink = sum(pixel == OWNED_LABEL for pixel in image.crop(search).getdata())
    if not shown:
        if ink > 24:
            raise wide.VisionError('Original Classic owned city still has caption pigment')
        return None
    if wide.paint.text(image, search, OWNED_LABEL, ocr) != text:
        raise wide.VisionError('Original Classic city caption has not settled')
    return {'label': text, 'bounds': wide.paint.bounds(image, search, {OWNED_LABEL})}


def map_paint(image, ocr, world, names):
    labels = []
    for name, title_scope, project_scope in CITY_LABELS:
        base, = [city for city in world['bases'] if city['name'] == name]
        title = map_caption(image, ocr, title_scope, name.upper(), names)
        project = map_caption(image, ocr, project_scope, '(GOV: SCOUT PATROL)', names) if project_scope else None
        labels.append({'label': name, 'tile_xy': [base['x'], base['y']], 'title': title, 'project': project})
    reader = CLASSIC.controls.Painter(image, ocr)
    hud = CLASSIC.controls.hud
    reader.glyph('unit', 'UNITY ROVER', (39, 471, 104, 484), hud.GREEN_TEXT, None, verify=True)
    reader.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573), hud.TEAL_TEXT, None, verify=True)
    reader.glyph('energy', '91', (604, 575, 625, 586), hud.TEAL_TEXT, None, verify=True)
    return {'cities': labels, 'elements': reader.elements}


def perform(driver, step, previous):
    if key := step.get('key'):
        CLASSIC.saved.press(driver, [key], CLASSIC.FILE)
        return None
    if control := step.get('control'):
        paint = previous['paint']
        buttons = paint['tabs'] | paint['page_switch']
        if control in buttons:
            box = buttons[control]['painted_bounds']
        else:
            row, = [row for row in paint['rows'] if row['label'] == control]
            box = row['checkbox_bounds']
        x, y = step['point']
        left, top, right, bottom = box
        if not (left <= x < right and top <= y < bottom):
            raise ProtocolError('Original compact Preferences input misses its measured control')
        driver.click(x, y)
        return [x, y]
    return None


def observe(driver, memory, image, ocr, step, world, opening_camera, click):
    actual = CLASSIC.saved.scenario.state(driver)
    if actual != world or camera.read_camera(memory) != opening_camera:
        raise ProtocolError('Original compact Preferences changed the guarded world or camera')
    view = step['view']
    if view == 'world':
        paint = map_paint(image, ocr, actual, step['names'])
    else:
        paint = panel(image, ocr, view, step.get('names'))
    point = {'id': step['id'], 'view': view, 'world': actual, 'camera': opening_camera, 'paint': paint}
    if click:
        point['input_viewport_point'] = click
    return point


def capture(args, folder, spec):
    source, destination = folder / 'source', folder / '800'
    source.mkdir()
    destination.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        saved, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        digest = sha256(saved.read_bytes()).digest()
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original map Preferences input save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(saved, copied)
        compact.context.load_map(driver, ocr, destination)
        world = prefix[-1]['world']
        memory = camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        opening_camera = camera.read_camera(memory)
        trace = []
        for step in spec['steps']:
            click = perform(driver, step, trace[-1] if trace else None)
            path = destination / f'{step["id"]}.png'
            trace.append(CLASSIC.settling.settle(driver, ocr, path, lambda image: observe(
                driver, memory, image, ocr, step, world, opening_camera, click)))
        if any(sha256(path.read_bytes()).digest() != digest for path in (saved, copied)):
            raise ProtocolError('Original map Preferences changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        provenance = {'case': spec['source_case'], 'executable_sha256': source_metadata['executable_sha256'],
                      'launch_checkpoints': count, 'save_checkpoints': len(prefix), 'bytes_preserved': True}
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': provenance, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared Classic compact Map Preferences case')
    case, = request['cases']
    if case['input']['viewport'] != list(CLASSIC.viewport.SIZE):
        raise ProtocolError('Original Classic Map Preferences require the 800×600 display')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-map-preferences-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
