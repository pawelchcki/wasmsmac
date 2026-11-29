#!/usr/bin/env python3
"""Trace original Classic compact preferences and the Gamma values shown on reopening."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_map_context_viewport_original as context
from ui import classic_preferences_gamma_original as wide


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-preferences-compact-gamma.json'
CLASSIC = context.classic
SAMPLE_PIXELS = tuple((x, 298) for x in (284, 330, 380, 430, 495, 515))
AUDIO_PALETTE_POINTS = {
    'frame': ((73, 2), (73, 108, 61)),
    'checkbox-label': ((399, 22), (120, 164, 212)),
    'volume-arrow': ((440, 248), (17, 50, 79)),
}
BASE_PALETTE = ((17, 50, 79), (28, 80, 99), (53, 61, 115), (68, 100, 160), (73, 108, 61),
                (76, 116, 176), (92, 124, 188), (103, 91, 181), (104, 140, 196), (120, 164, 212))
APPLIED_PALETTES = {
    '1.010000': ((17, 50, 80), (28, 81, 100), (54, 62, 116), (69, 101, 161), (74, 109, 62),
                 (77, 117, 177), (93, 125, 189), (104, 92, 182), (105, 141, 197), (121, 165, 213)),
    '1.020000': ((17, 51, 81), (29, 82, 101), (54, 62, 117), (69, 102, 161), (75, 110, 62),
                 (78, 118, 177), (94, 126, 189), (105, 93, 182), (106, 142, 197), (122, 165, 213)),
}
AUTOMATION_READINGS = {
    'GANCEL MOVEMENT': 'CANCEL MOVEMENT', 'REFURN HOME': 'RETURN HOME',
    'RAISE/OWER': 'RAISE/LOWER', 'FRANSPORT': 'TRANSPORT', 'AIR}.': 'AIR).',
}


def fingerprint():
    digest = sha256(context.fingerprint().encode())
    for source in (Path(__file__), CASES, wide.CASES, Path(wide.__file__), Path(wide.prefs.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def controls(image, ocr, scope, seed):
    buttons = wide.prefs.button_paint(image, image.load(), ocr, scope, seed)
    for label, button in buttons.items():
        left, top, right, bottom = button['painted_bounds']
        button['label'] = label
        button['glyph_bounds'] = wide.paint.bounds(image, (left + 3, top + 2, right - 3, bottom - 2), {wide.BLACK})
    return buttons


def audio_palette(image, applied):
    actual_colors = APPLIED_PALETTES.get(applied, BASE_PALETTE)
    observed_by_color = dict(zip(BASE_PALETTE, actual_colors, strict=True))
    samples = {}
    for name, (point, original) in AUDIO_PALETTE_POINTS.items():
        rgb = image.getpixel(point)
        if rgb != observed_by_color[original]:
            raise wide.VisionError('Original Classic Preferences applied RGB has not settled')
        samples[name] = {'label': name, 'sample_viewport_point': list(point), 'rgb': list(rgb)}
    if applied is None:
        return image, samples
    # The original applies Gamma to the Preferences palette. Measure geometry with
    # its verified paint classes and publish the actual display RGB alongside it.
    base_by_observed = dict(zip(actual_colors, BASE_PALETTE, strict=True))
    normalized = image.copy()
    normalized.putdata([base_by_observed.get(color, color) for color in image.getdata()])
    return normalized, samples


def checkbox_label(image, ocr, box, view):
    if view != 'automation':
        return wide.paint.text(image, box, wide.prefs.TEXT, ocr)
    label = wide.prefs.text(image, box, wide.prefs.TEXT, ocr)
    for reading, actual in AUTOMATION_READINGS.items():
        label = label.replace(reading, actual)
    return label


def preferences(image, ocr, view, applied=None):
    palette = None
    if view == 'audio-visual':
        image, palette = audio_palette(image, applied)
    label, count, wide_end = wide.NAVIGATION[view]
    buttons = controls(image, ocr, (73, 0, 303, 386), 89)
    if set(buttons) != set(wide.prefs.contract.TABS + wide.prefs.contract.ACTIONS):
        raise wide.VisionError('Original compact Classic Preferences controls have not settled')
    if [name for name in wide.prefs.contract.TABS if buttons[name]['highlighted']] != [label]:
        raise wide.VisionError('Original compact Classic Preferences is on a different tab')
    pixels = image.load()
    rows = []
    for top, bottom in wide.prefs.bands(range(9, wide_end - 150),
                                        lambda y: any(pixels[x, y] == wide.prefs.TEXT for x in range(328, 760))):
        text = (328, top, 760, bottom)
        middle = (top + bottom - 1) // 2
        bright = sum(min(pixel) > 105 for pixel in image.crop((308, middle - 7, 323, middle + 8)).getdata())
        if bright and not 30 <= bright <= 50:
            raise wide.VisionError('Original compact Classic checkbox paint is ambiguous')
        rows.append({'label': checkbox_label(image, ocr, text, view),
                     'label_bounds': wide.paint.bounds(image, text, {wide.prefs.TEXT}),
                     'checkbox_bounds': wide.paint.bounds(image, (306, middle - 12, 325, middle + 12),
                                                          wide.prefs.CHECKBOX_PAINT),
                     'checked': bool(bright)})
    if len(rows) != count:
        raise wide.VisionError('Original compact Classic checkbox count has not settled')
    frame = wide.paint.bounds(image, (58, 0, 795, 391), {(73, 108, 61)})
    result = {'controls': buttons, 'rows': rows, 'frame_bounds': frame, 'selected_tab': label}
    if view == 'audio-visual':
        volumes = controls(image, ocr, (304, 235, 434, 331), 315)
        if set(volumes) != {'MAIN ON', 'VOICE ON', 'SFX ON', 'MUSIC ON'}:
            raise wide.VisionError('Original compact Classic volume controls have not settled')
        for button in volumes.values():
            _, top, _, bottom = button['painted_bounds']
            button['left_arrow'] = wide.paint.bounds(image, (432, top, 457, bottom), wide.VOLUME_PALETTE)
            button['thumb'] = wide.paint.bounds(image, (457, top, 741, bottom), wide.VOLUME_PALETTE)
            button['right_arrow'] = wide.paint.bounds(image, (741, top, 762, bottom), wide.VOLUME_PALETTE)
            button['track'] = wide.paint.bounds(image, (453, top, 741, bottom), {wide.BLACK})
        result['volumes'] = volumes
        result['raw_palette'] = palette
    return result


def gamma(image, ocr, expected):
    corners = ((20, 20), (780, 20), (20, 580), (780, 580))
    if any(image.getpixel(point) != wide.GREY for point in corners):
        raise wide.VisionError('Original Classic Gamma has not covered the 800×600 viewport')
    value = wide.turn.label(image, ocr, (367, 255, 433, 276), expected, wide.BLACK)
    buttons = {}
    for label, face, glyph in (
        ('OK', (278, 348, 400, 373), (321, 353, 361, 366)),
        ('CANCEL', (400, 348, 524, 373), (419, 353, 496, 366)),
    ):
        text = wide.turn.label(image, ocr, glyph, label, wide.BLACK)
        buttons[label] = {'bounds': wide.paint.bounds(image, face, {wide.LIGHT}), 'text': text}
    arrows = {}
    for name, area in (('left-arrow', (283, 326, 305, 345)), ('right-arrow', (495, 326, 517, 345))):
        arrows[name] = {'bounds': wide.paint.bounds(image, area, wide.GRAYSCALE_INK)}
    return {
        'value': value, 'buttons': buttons, 'slider': {
            **arrows, 'track': wide.paint.bounds(image, (278, 321, 524, 348), {wide.BLACK}),
            'thumb': wide.paint.bounds(image, (308, 325, 496, 346), {wide.LIGHT}),
        },
        'preview_bounds': wide.paint.bounds(image, (278, 282, 523, 320), wide.GRAYSCALE_INK),
        'samples': [{'sample_viewport_point': list(point), 'gray': image.getpixel(point)[0]}
                    for point in SAMPLE_PIXELS],
    }


def perform(driver, step, previous):
    if key := step.get('key'):
        CLASSIC.saved.press(driver, [key], CLASSIC.FILE)
        return None
    if name := step.get('control'):
        paint = previous['paint']
        if previous['view'] == 'gamma':
            choices = paint['buttons'] | paint['slider']
            box = choices[name]['bounds']
        else:
            box = paint['controls'][name]['painted_bounds']
        x, y = step['point']
        left, top, right, bottom = box
        if not (left <= x < right and top <= y < bottom):
            raise ProtocolError('Original Classic Preferences input misses the measured control')
        driver.click(x, y)
        return [x, y]
    return None


def observe(driver, image, ocr, step, world, input_point):
    actual = CLASSIC.saved.scenario.state(driver)
    if actual != world:
        raise ProtocolError('Original Classic Preferences changed one of the saved native world fields')
    view = step['view']
    if view == 'gamma':
        paint = gamma(image, ocr, step['value'])
    elif view == 'map':
        paint = CLASSIC.read_hud(image, ocr, False, False)
    else:
        paint = preferences(image, ocr, view, step.get('applied_gamma'))
    result = {'id': step['id'], 'view': view, 'paint': paint, 'world': actual}
    if input_point:
        result['input_viewport_point'] = input_point
    return result


def capture(args, folder, spec):
    source, destination = folder / 'source', folder / '800'
    source.mkdir()
    destination.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        file, source_trace, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, source, spec)
        file_sha = sha256(file.read_bytes()).digest()
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, destination)
        cleanup.callback(driver.close)
        staged = driver.executable.parent / 'saves' / CLASSIC.FILE
        if staged.exists():
            raise ProtocolError('Unexpected existing original compact Gamma input save')
        staged.parent.mkdir(exist_ok=True)
        shutil.copyfile(file, staged)
        context.load_map(driver, ocr, destination)
        world = source_trace[-1]['world']
        trace = []
        for step in spec['steps']:
            click = perform(driver, step, trace[-1] if trace else None)
            frame = destination / f'{step["id"]}.png'
            trace.append(CLASSIC.settling.settle(driver, ocr, frame, lambda image: observe(
                driver, image, ocr, step, world, click)))
        if any(sha256(path.read_bytes()).digest() != file_sha for path in (file, staged)):
            raise ProtocolError('Original Classic Preferences changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        provenance = {'case': spec['source_case'], 'executable_sha256': source_metadata['executable_sha256'],
                      'launch_checkpoints': count, 'save_checkpoints': len(source_trace), 'bytes_preserved': True}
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
        raise ProtocolError('Expected the declared Classic compact Gamma route')
    case, = request['cases']
    if case['input']['viewport'] != list(CLASSIC.viewport.SIZE):
        raise ProtocolError('Original Classic compact Preferences require the 800×600 original display')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-gamma-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
