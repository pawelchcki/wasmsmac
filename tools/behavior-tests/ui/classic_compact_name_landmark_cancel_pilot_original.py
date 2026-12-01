#!/usr/bin/env python3
"""Pilot the original Classic compact Map cascade's Name Landmark and Cancel."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_map_camera_original as camera
from ui import classic_menu_modes_original as wide
from ui import classic_natural_landmark_original as natural
from ui import crossfire_compact_landmark_original as compact


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-name-landmark-cancel-pilot.json'
WIDE = UI / 'observations/smac-gog-classic-menu-modes.json'
CAMERA = UI / 'observations/smac-gog-2.0-classic-map-camera.json'
COMPACT = UI / 'observations/smacx-gog-2.0-crossfire-compact-landmark.json'
CLASSIC = camera.CLASSIC
CROSS = camera.CROSS
MENU = compact.menus
VisionError = compact.SETUP.VisionError


def read_trace(path, suite_path, identity=None):
    record = read_json(path)
    suite = read_json(suite_path)
    if identity is None:
        case, = suite['cases']
        identity = case['id']
    return record['reference'], validate_observations(record, suite)[identity]


def boundary(spec):
    reference, camera_record = read_trace(CAMERA, camera.CASES)
    _, wide_record = read_trace(WIDE, wide.CASES, 'classic-detailed-all-nine-gameplay-cascades')
    _, compact_record = read_trace(COMPACT, compact.CASES)
    wide_rows = next(point['locations']['child']['rows'] for point in wide_record['trace']
                     if point['action']['id'] == 'detailed-map')
    compact_rows = next(point['paint']['commands'] for point in compact_record['trace']
                        if point['id'] == 'map-commands')
    target, = [row for row in wide_rows if row.get('label') == spec['command']]
    points = {point['id']: point for point in camera_record['trace']}
    source = camera_record['source']
    if (camera_record['size'] != spec['viewport'] or source['case'] != spec['source_case']
            or source['save_checkpoints'] != spec['source_checkpoints']
            or points['east-cursor']['camera']['target_tile_xy'] != spec['tile_xy']
            or compact_rows[spec['command']]['label'] != target['label']):
        raise ProtocolError('Classic compact Name Landmark pilot boundary differs from the frozen witnesses')
    return reference, source, points, target['index']


def click(driver, bounds):
    left, top, right, bottom = bounds
    if not (0 <= left < right <= 800 and 0 <= top < bottom <= 600):
        raise ProtocolError('Classic Name Landmark input lacks a measured 800×600 control')
    point = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*point)
    return point


def command_row(image, ocr, body, index, label):
    left, top, right, bottom = body
    y = top + index * 14
    if not top <= y < y + 14 <= bottom:
        raise VisionError('Original Map cascade lacks the declared witness row')
    region = (left + 10, y + 1, min(left + 163, right - 2), y + 14)
    for tone in ('light', 'dark'):
        try:
            glyph = compact.SETUP.text(image, ocr, region, MENU.INK[tone], label)
            return {'label': glyph['label'], 'bounds': [left, y, right, y + 14],
                    'glyph_bounds': glyph['bounds'], 'tone': tone, 'available': tone == 'light'}
        except VisionError:
            continue
    raise VisionError(f'Original Map cascade did not verify {label} at the witnessed row')


def read_commands(image, ocr, index, command):
    headers = MENU.root_headers(image, 'map')
    body = MENU.child_surface(image)
    if body is None:
        raise VisionError('Original Classic Map cascade has no complete painted row surface')
    mode = command_row(image, ocr, body, 0, 'MOVE UNITS')
    target = command_row(image, ocr, body, index, command)
    return {'headers': headers, 'cascade_bounds': body, 'mode_row': mode, 'command': target}


def read_dialog(image, ocr):
    # The compact Crossfire witness supplies search rectangles and palette.
    # Require the actual Classic title and both live footer captions before
    # authorizing Cancel. Field contents remain unspecified.
    text = compact.SETUP.text
    caption = text(image, ocr, (245, 89, 556, 112), compact.SETUP.BLUE, 'ENTER NAME FOR LANDMARK')
    field_label = text(image, ocr, (176, 127, 221, 141), {compact.DRAFT}, 'NAME:')
    frame = compact.bounds(image, (170, 116, 627, 153), compact.FRAME)
    controls = {}
    for label, face, glyph_area in (
        ('OK', (150, 156, 398, 183), (256, 160, 323, 177)),
        ('CANCEL', (401, 156, 650, 183), (460, 160, 570, 177)),
    ):
        glyph = text(image, ocr, glyph_area, compact.SETUP.DARK, label)
        bounds = compact.bounds(image, face, compact.FACE)
        if not (bounds[0] <= glyph['bounds'][0] < glyph['bounds'][2] <= bounds[2]
                and bounds[1] <= glyph['bounds'][1] < glyph['bounds'][3] <= bounds[3]):
            raise VisionError('Original landmark dialog glyph lies outside the measured face')
        controls[label] = {'bounds': bounds, 'glyph': glyph}
    return {'caption': caption, 'field_label': field_label, 'field_frame_bounds': frame,
            'field_value_status': 'unmeasured', 'controls': controls}


def census_record(terrain, tile):
    rows = [[*xy, *values] for xy, values in sorted(terrain.items())]
    return {'tile_count': len(rows), 'fields_sha256': sha256(canonical(rows).encode()).hexdigest(),
            'selected_tile': {'tile_xy': tile, 'observed_fields': list(terrain[tuple(tile)])}}


def capture(args, folder, spec):
    reference, source, points, index = boundary(spec)
    case, = read_json(camera.CASES)['cases']
    steps = {step['id']: step for step in case['input']['steps']}
    context_case, = read_json(camera.context.CASES)['cases']
    transcript = context_case['input']['transcripts']['far']
    origin, target = folder / 'source', folder / '800'
    origin.mkdir()
    target.mkdir()
    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Classic landmark pilot differs from the frozen OCR model or version')
        save, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, origin, spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, target)
        cleanup.callback(driver.close)
        for metadata in (source_metadata, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Classic landmark pilot differs from the frozen runtime or assets')
        if (count, len(prefix)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Classic landmark pilot differs from the frozen save prefix')
        digest = sha256(save.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original landmark pilot save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        camera.context.load_map(driver, ocr, target)
        memory = camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        terrain = natural.terrain(driver)
        world = prefix[-1]['world']
        if canonical(world) != canonical(points['map']['world']):
            raise ProtocolError('Original landmark pilot world differs from the accepted Conquer fixture')
        census = census_record(terrain, spec['tile_xy'])
        if any([entry['x'], entry['y']] == spec['tile_xy'] for entry in world['bases'] + world['units']):
            raise ProtocolError('Original landmark pilot tile has an actor or a city')
        trace = []

        def observe(name, reader, expected_camera, point=None, lit=False):
            def read(image):
                actual = CLASSIC.saved.scenario.state(driver)
                if canonical(actual) != canonical(world) or natural.terrain(driver) != terrain:
                    raise ProtocolError('Original landmark pilot changed guarded actor or terrain fields')
                current = camera.read_camera(memory)
                if current != expected_camera:
                    raise VisionError('Original landmark pilot camera differs from the frozen anchor')
                return {'world': actual, 'camera': current, 'terrain': census, 'paint': reader(image)}

            settle = CROSS.zoom.settle_lit_cursor if lit else CLASSIC.settling.settle
            measured = settle(driver, ocr, target / f'{name}.png', read)
            trace.append({'id': name, **measured})
            if point is not None:
                trace[-1]['input_viewport_point'] = point
            return measured['paint']

        def frozen(name):
            step = steps[name]
            point = CROSS.perform(driver, step, trace[-1] if trace else None)

            def read(image):
                measured = camera.observe(driver, memory, image, ocr, step, world, transcript, point)
                if measured['paint'] != points[name]['paint']:
                    raise VisionError('Original landmark pilot prefix differs from frozen camera paint')
                return measured['paint']

            return observe(name, read, points[name]['camera'], point, lit=name == 'east-cursor')

        frozen('map')
        frozen('east-menu')
        frozen('east-cursor')
        cursor = points['east-cursor']['camera']

        def view_menu_button(image):
            reader = CLASSIC.controls.Painter(image, ocr)
            hud = CLASSIC.controls.hud
            reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
            return {'bounds': hud.button_face(image, (0, 348, 132, 390), (20, 370), hud.HUD_BUTTON),
                    'glyph': reader.elements[0]}

        button = observe('view-menu-button', view_menu_button, cursor)
        root = observe('menu', lambda image: {'headers': MENU.root_headers(image, None)}, cursor,
                       click(driver, button['bounds']))
        heading, = [entry for entry in root['headers'] if entry['label'] == 'MAP']
        menu = observe('map-commands', lambda image: read_commands(image, ocr, index, spec['command']), cursor,
                       click(driver, heading['bounds']))
        stop = 'command_unavailable'
        if menu['command']['available']:
            dialog = observe('name-dialog', lambda image: read_dialog(image, ocr), cursor,
                             click(driver, menu['command']['glyph_bounds']))

            def cancelled(image):
                try:
                    compact.SETUP.text(image, ocr, (245, 89, 556, 112), compact.SETUP.BLUE,
                                       'ENTER NAME FOR LANDMARK')
                except VisionError:
                    pass
                else:
                    raise VisionError('Original landmark dialog remains visible after Cancel')
                paint = camera.view_paint(image, ocr, world, spec['tile_xy'])
                try:
                    paint['remaining_root_headers'] = MENU.root_headers(image, None)
                except VisionError:
                    paint['remaining_root_headers'] = None
                return paint

            observe('cancelled-view', cancelled, cursor, click(driver, dialog['controls']['CANCEL']['bounds']), lit=True)
            stop = 'cancelled'
        if any(sha256(path.read_bytes()).digest() != digest for path in (save, copied)):
            raise ProtocolError('Original landmark pilot changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source, 'stop_reason': stop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic landmark pilot case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-name-landmark-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    digest = sha256((camera.fingerprint() + natural.fingerprint() + compact.fingerprint()).encode())
    for path in (Path(__file__), CASES, WIDE, CAMERA, COMPACT, wide.CASES, Path(wide.__file__)):
        digest.update(path.read_bytes())
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=digest.hexdigest()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
