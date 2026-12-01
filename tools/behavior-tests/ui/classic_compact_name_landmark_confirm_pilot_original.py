#!/usr/bin/env python3
"""Confirm and reopen an original Classic compact landmark name."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_name_landmark_cancel_pilot_original as common


CASES = Path(__file__).with_name('cases') / 'classic-compact-name-landmark-confirm-pilot.json'
CLASSIC, camera, compact = common.CLASSIC, common.camera, common.compact
CROSS, MENU, VisionError = common.CROSS, common.MENU, common.VisionError
MARKER_SEARCH = (300, 180, 567, 316)
WHITE = (255, 255, 255)


def accepted_prefix(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ProtocolError('Classic Confirm requires the exact accepted Cancel archive')
    suite = read_json(common.CASES)
    case, = suite['cases']
    record = read_json(path)
    output = validate_observations(record, suite)[case['id']]
    if output['stop_reason'] != 'cancelled':
        raise ProtocolError('Accepted Classic landmark prefix must reach Cancel')
    return record['reference'], case['input'], output


def verify_prefix(live, expected):
    for field in ('paint', 'world', 'camera', 'terrain'):
        if canonical(live[field]) != canonical(expected[field]):
            raise VisionError(f'Classic landmark Confirm differs from accepted Cancel {field}')


def field_value(image, ocr, expected):
    x1, y1, x2, y2 = compact.FIELD_SCOPE
    pixels = image.load()
    selected = any(pixels[x, y] == compact.SELECTION for y in range(y1, y2) for x in range(x1, x2))
    if selected:
        search = compact.bounds(image, compact.FIELD_SCOPE, {compact.SELECTION})
        ink = {(0, 0, 0)}
    else:
        caret = next((x for x in range(x1, x2)
                      if sum(pixels[x, y] == compact.DRAFT for y in range(y1, y2)) >= 14), x2)
        search = (x1, 129, caret, 140)
        ink = {compact.DRAFT}
    if expected is None:
        if selected or (search[0] < search[2] and any(pixel in ink for pixel in image.crop(search).getdata())):
            raise VisionError('Original landmark field contains paint before typing')
        return {'state': 'blank'}
    if search[0] >= search[2]:
        raise VisionError('Original landmark field has no readable text area')
    text = compact.SETUP.text(image, ocr, search, ink, expected)
    return {'state': 'selected' if selected else 'draft', 'text': text}


def marker_paint(image, baseline, ocr, expected):
    from PIL import Image

    x1, y1, x2, y2 = MARKER_SEARCH
    current, before = image.load(), baseline.load()
    changed = Image.new('RGB', image.size)
    pixels = changed.load()
    rows = []
    for y in range(y1, y2):
        ink_count = 0
        for x in range(x1, x2):
            if current[x, y] == WHITE and before[x, y] != WHITE:
                pixels[x, y] = WHITE
                ink_count += 1
        if ink_count >= 4:
            if not rows or y - rows[-1][-1] > 2:
                rows.append([])
            rows[-1].append(y)
    matches = []
    for band in rows:
        if not 5 <= len(band) <= 16:
            continue
        try:
            matches.append(compact.SETUP.text(changed, ocr, (x1, band[0], x2, band[-1] + 1), {WHITE}, expected))
        except VisionError:
            continue
    if len(matches) != 1:
        raise VisionError('Original map has no unique new BLUE REEF glyph band near the unchanged cursor')
    return matches[0]


def capture(args, folder, spec):
    reference, prefix_spec, accepted = accepted_prefix(args.prefix_record, spec['prefix_sha256'])
    _, source, camera_points, index = common.boundary(prefix_spec)
    required = {point['id']: point for point in accepted['trace']}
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
            raise ProtocolError('Classic Confirm differs from the accepted OCR model or version')
        save, prefix, count, source_metadata = CLASSIC.source_save.source_capture(args, ocr, origin, prefix_spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, target)
        cleanup.callback(driver.close)
        for metadata in (source_metadata, driver.metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Classic Confirm differs from the accepted runtime or assets')
        if (count, len(prefix)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Classic Confirm differs from the accepted save prefix')
        initial_digest = sha256(save.read_bytes()).digest()
        copied = driver.executable.parent / 'saves' / CLASSIC.FILE
        if copied.exists():
            raise ProtocolError('Unexpected existing original landmark Confirm save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        camera.context.load_map(driver, ocr, target)
        memory = camera.native.ClassicMemory(driver)
        cleanup.callback(memory.close)
        terrain = common.natural.terrain(driver)
        tile = prefix_spec['tile_xy']
        census = common.census_record(terrain, tile)
        world = prefix[-1]['world']
        cursor = required['east-cursor']['camera']
        trace = []

        def observe(name, reader, point=None, lit=False, bind=False):
            def read(image):
                actual = CLASSIC.saved.scenario.state(driver)
                if canonical(actual) != canonical(world) or common.natural.terrain(driver) != terrain:
                    raise ProtocolError('Classic Confirm changed guarded actor or terrain fields')
                current = camera.read_camera(memory)
                if current != (required[name]['camera'] if bind else cursor):
                    raise VisionError('Classic Confirm camera differs from the accepted tile')
                observation = {'world': actual, 'camera': current, 'terrain': census, 'paint': reader(image)}
                if bind:
                    verify_prefix(observation, required[name])
                return observation

            if bind and point != required[name].get('input_viewport_point'):
                raise ProtocolError(f'Classic Confirm input differs from accepted {name} checkpoint')
            settle = CROSS.zoom.settle_lit_cursor if lit else CLASSIC.settling.settle
            measured = settle(driver, ocr, target / f'{name}.png', read)
            entry = {'id': name, **measured}
            if point is not None:
                entry['input_viewport_point'] = point
            trace.append(entry)
            (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
            return measured['paint']

        for name in ('map', 'east-menu', 'east-cursor'):
            step = steps[name]
            point = CROSS.perform(driver, step, trace[-1] if trace else None)
            observe(name, lambda image: camera.observe(
                driver, memory, image, ocr, step, world, transcript, point)['paint'],
                point, lit=name == 'east-cursor', bind=True)
        with ocr.Image.open(target / 'east-cursor.png') as frame:
            before_map = frame.convert('RGB')

        def menu_button(image):
            reader = CLASSIC.controls.Painter(image, ocr)
            hud = CLASSIC.controls.hud
            reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
            return {'bounds': hud.button_face(image, (0, 348, 132, 390), (20, 370), hud.HUD_BUTTON),
                    'glyph': reader.elements[0]}

        def read_root(image):
            return {'headers': MENU.root_headers(image, None)}

        def commands(image):
            return common.read_commands(image, ocr, index, prefix_spec['command'])

        def command_input(menu):
            if not menu['command']['available']:
                raise ProtocolError('Original Name Landmark command is unavailable')
            return common.click(driver, menu['command']['glyph_bounds'])

        def map_with_name(image):
            try:
                compact.SETUP.text(image, ocr, (245, 89, 556, 112), compact.SETUP.BLUE,
                                   'ENTER NAME FOR LANDMARK')
            except VisionError:
                pass
            else:
                raise VisionError('Original landmark dialog remains visible')
            # The known viewport stays at the same native target throughout.
            content = camera.view_paint(image, ocr, world, tile)
            if MENU.child_surface(image) is not None:
                raise VisionError('Original map command cascade has not closed')
            try:
                root = read_root(image)
            except VisionError:
                root = None
            return {'map': content, 'marker': marker_paint(image, before_map, ocr, spec['label']),
                    'target_tile_xy': tile, 'root': root, 'menu_button': menu_button(image)}

        def dialog_value(image, expected):
            return {'dialog': common.read_dialog(image, ocr), 'field': field_value(image, ocr, expected)}

        button = observe('view-menu-button', menu_button, bind=True)
        root = observe('menu', read_root, common.click(driver, button['bounds']), bind=True)
        heading, = [entry for entry in root['headers'] if entry['label'] == 'MAP']
        menu = observe('map-commands', commands, common.click(driver, heading['bounds']), bind=True)
        observe('name-dialog', lambda image: common.read_dialog(image, ocr), command_input(menu), bind=True)
        observe('blank-field', lambda image: dialog_value(image, None))
        subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '75', '--', spec['label']],
                       env=driver.env, check=True, timeout=10)
        draft = observe('typed-draft', lambda image: dialog_value(image, spec['label']))
        committed = observe('confirmed-map', map_with_name,
                            common.click(driver, draft['dialog']['controls']['OK']['bounds']), lit=True)
        root = committed['root']
        if root is None:
            root = observe('reopened-menu', read_root, common.click(driver, committed['menu_button']['bounds']))
        heading, = [entry for entry in root['headers'] if entry['label'] == 'MAP']
        menu = observe('reopened-commands', commands, common.click(driver, heading['bounds']))
        retained = observe('retained-name', lambda image: dialog_value(image, spec['label']), command_input(menu))
        observe('reopen-cancelled', map_with_name,
                common.click(driver, retained['dialog']['controls']['CANCEL']['bounds']), lit=True)
        if any(sha256(path.read_bytes()).digest() != initial_digest for path in (save, copied)):
            raise ProtocolError('Classic Confirm changed the input save bytes')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': accepted['space'], 'size': accepted['size'], 'source': accepted['source'],
                          'accepted_prefix_sha256': spec['prefix_sha256'], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic landmark Confirm case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-landmark-confirm-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    digest = sha256((camera.fingerprint() + compact.fingerprint() + common.natural.fingerprint()).encode())
    for path in (Path(__file__), Path(common.__file__), CASES, common.CASES, common.WIDE, common.CAMERA, common.COMPACT):
        digest.update(path.read_bytes())
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=digest.hexdigest()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
