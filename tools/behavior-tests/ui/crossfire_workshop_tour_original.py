#!/usr/bin/env python3
"""Measure the original compact Workshop guided pages and exit paths."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_social_locations_original as paint
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_workshop_viewport_original as workshop
from ui import crossfire_workshop_upgrade_original as native


CASES = Path(__file__).with_name('cases') / 'crossfire-workshop-tour.json'
SETUP, SMALL, PAINT = prefs.setup, prefs.small, workshop.PAINT
LABELS = {'offer': ('TOUR', 'CONTINUE'), 'lesson': ('CONTINUE', 'END TOUR')}


def button_faces(image, side):
    runs = []
    plate = PAINT.BUTTON
    for y in range(65, 590):
        if image.getpixel((side + 32, y)) not in plate or image.getpixel((side + 231, y)) not in plate:
            continue
        if runs and y == runs[-1][1]:
            runs[-1][1] = y + 1
        else:
            runs.append([y, y + 1])
    return [(top, bottom) for top, bottom in runs if 16 <= bottom - top <= 22]


def read_controls(image, vision, side, expected):
    for top, bottom in button_faces(image, side):
        controls = []
        try:
            for left, right, center, label in zip((22, 224), (224, 426), (123, 325), expected, strict=True):
                ink = (side + center - 66, top + 2, side + center + 66, bottom - 1)
                glyphs = SETUP.text(image, vision, ink, {paint.DARK}, label)
                plate = paint.bounds(image, (side + left, top - 1, side + right, bottom + 1), PAINT.BUTTON)
                controls.append({'label': label, 'plate_bounds': plate, 'glyph_bounds': glyphs['bounds']})
        except SETUP.VisionError:
            continue
        return top, bottom, controls
    raise SETUP.VisionError(f'Original Workshop tour controls have not settled on {expected!r}')


def text_fingerprint(image, bounds):
    mask = bytes(int(pixel in PAINT.TOUR_INK) for pixel in image.crop(tuple(bounds)).getdata())
    return sha256(mask).hexdigest()


def read_tour(image, vision, side, view):
    top, bottom, controls = read_controls(image, vision, side, LABELS[view])
    frame = paint.bounds(image, (side + 6, max(0, top - 166), side + 442, bottom + 11), PAINT.FRAME)
    region = (side + 22, max(0, top - 142), side + 427, top - 3)
    lines = [line for line in paint.bands(image, region, PAINT.TOUR_INK) if line[3] - line[1] >= 8]
    if not lines:
        raise SETUP.VisionError('Original Workshop tour has no measured lines')
    labeled_lines = [{'bounds': line, 'paint_sha256': text_fingerprint(image, line)} for line in lines]
    return {'frame': frame, 'clipped': frame[1] == 0, 'controls': controls, 'text_lines': labeled_lines}


def read_checkpoint(driver, image, vision, step, baseline):
    current = native.read_native(driver)
    view = step['view']
    is_open = view != 'map'
    if (current['workshop_open'], current['modal_state']) != (is_open, int(is_open)):
        raise SETUP.VisionError('Original Workshop guided view has not settled')
    if native.map_state(current) != baseline:
        raise ProtocolError(f"Original Workshop tour changed a guarded world field at {step['id']}")
    if is_open:
        tree = workshop.registry.read_tree(driver)
        if not tree[0]['subtree_visible']:
            raise SETUP.VisionError('Original Workshop guide is waiting for the root Workshop')
        for widget in tree:
            widget['native_client_bounds'] = widget.pop('viewport_bounds')
        if current['draft']['slot'] != 64 or current['draft']['weapon_id'] != 0:
            raise ProtocolError('Original Workshop tour changed the stock Scout draft')
    else:
        tree = []
    if view in LABELS:
        rendered = read_tour(image, vision, step['side'], view)
        expected = step.get('ink')
        if expected is not None and [line['paint_sha256'] for line in rendered['text_lines']] != expected:
            raise SETUP.VisionError(f"Original Workshop tour has different visible lesson text at {step['id']}")
    else:
        if is_open:
            for side in (0, 350):
                for label_view in LABELS:
                    if tour_is_visible(image, vision, side, label_view):
                        raise SETUP.VisionError('Original Workshop tour still covers the editor')
            window, controls = workshop.geometry.native_bounds(driver)
        else:
            window, controls = None, {}
        rendered = workshop.read_paint(image, vision, view, step['id'], window, controls)
    return {'id': step['id'], 'world': current['world'], 'energy': current['energy'],
            'draft': current['draft'], 'registered': tree, 'paint': rendered}


def tour_is_visible(image, vision, side, view):
    try:
        read_controls(image, vision, side, LABELS[view])
    except SETUP.VisionError:
        return False
    return True


def perform(driver, action, previous):
    if action == 'workshop':
        PAINT.action(driver, 'u')
    elif action == 'done':
        button, = (row['bounds'] for row in previous['paint']['elements'] if row['id'] == 'done')
        SETUP.click(driver, button)
    else:
        button, = (row['plate_bounds'] for row in previous['paint']['controls'] if row['label'] == action)
        SETUP.click(driver, button)


def capture(args, case, folder):
    spec = case['input']
    if spec['viewport'] != list(SETUP.SIZE):
        raise ProtocolError('Expected original compact Workshop tour viewport')
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(prefs.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = prefs.sink.SINK
        vision = prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prefs.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        initial = native.read_native(driver)
        if prefs.original.native(driver) != SETUP.baselines()[0]:
            raise ProtocolError('Original Workshop tour differs from the pinned opening')
        baseline = native.map_state(initial)
        trace = []
        for step in spec['steps']:
            if action := step.get('action'):
                perform(driver, action, trace[-1])
            trace.append(SETUP.settle(driver, vision, folder / f'{step["id"]}.png',
                                      lambda image: read_checkpoint(driver, image, vision, step, baseline)))
        if SMALL.device(driver) != desktop:
            raise ProtocolError('Original Workshop tour changed the physical display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': prefs.spatial.VIEWPORT_SPACE, 'size': list(SETUP.SIZE),
                          'desktop': desktop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the declared original Workshop tours')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-workshop-tour-', dir=args.artifacts))
    reference = None
    results = []
    for case in request['cases']:
        path = folder / case['id']
        path.mkdir()
        current, output = capture(args, case, path)
        if reference is not None and reference != current:
            raise ProtocolError('Original Workshop tour runtime changed between cases')
        reference = current
        results.append({'id': case['id'], 'status': 'ok', 'output': output})
    files = (Path(__file__), CASES, Path(workshop.__file__), Path(paint.__file__))
    fingerprint = sha256(b''.join(path.read_bytes() for path in files)
                         + (prefs.fingerprint() + native.fingerprint()).encode()).hexdigest()
    write_response(dict(reference, adapter_sha256=fingerprint), results)


if __name__ == '__main__':
    main()
