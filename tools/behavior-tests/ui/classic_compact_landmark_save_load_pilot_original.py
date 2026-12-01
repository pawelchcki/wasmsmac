#!/usr/bin/env python3
"""Pilot a real private Save Game and fresh Load Game for a Classic landmark."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_name_landmark_confirm_pilot_original as confirm
from ui import crossfire_compact_save_restart_original as files


CASES = Path(__file__).with_name('cases') / 'classic-compact-landmark-save-load-pilot.json'
common = confirm.common
CLASSIC, camera, compact = common.CLASSIC, common.camera, common.compact
CROSS, MENU, VisionError = common.CROSS, common.MENU, common.VisionError


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def confirmation_record(path, spec):
    if digest(path) != spec['confirm_sha256']:
        raise ProtocolError('Landmark reload requires the exact two-run Confirm archive')
    # The accepted suite changed the input label from the earlier pilot.
    suite = read_json(confirm.CASES)
    case, = suite['cases']
    case['input']['label'] = spec['name']
    record = read_json(path)
    output = validate_observations(record, suite)[case['id']]
    return record['reference'], case['input'], {point['id']: point for point in output['trace']}


def mapped_destination(driver, spec):
    drive, filename = spec['drive'], spec['filename']
    if drive != 'L' or not re.fullmatch(r'[A-Z0-9]{1,8}\.SAV', filename):
        raise ProtocolError('Unexpected dedicated landmark drive or save basename')
    game = driver.executable.parent.resolve()
    owned = driver.work.resolve()
    prefix = Path(driver.env['WINEPREFIX']).resolve()
    directory = (game / 'saves').resolve()
    if game != owned / 'game' or directory != game / 'saves' or prefix != owned / 'prefix':
        raise ProtocolError('Landmark save path escapes its owned game or Wine prefix')
    mapping = prefix / 'dosdevices' / 'l:'
    if mapping.exists() or mapping.is_symlink() or (directory / filename).exists():
        raise ProtocolError('Dedicated landmark destination is already occupied')
    mapping.symlink_to(directory, target_is_directory=True)
    return mapping, directory / filename, f'{drive}:\\{filename}'


def guard_destination(mapping, host_file, entered, observed):
    if not mapping.is_symlink() or mapping.resolve() != host_file.parent or host_file.is_symlink():
        raise ProtocolError('Landmark save mount differs from its owned destination')
    if host_file.exists():
        raise ProtocolError('Landmark persistence save already exists before original OK')
    if observed != entered:
        raise VisionError('Original Save field did not show the exact private absolute path')


def saves_folder(image, ocr):
    palette = CLASSIC.saved.stock.files
    left, top, right, bottom = 268, 220, 454, 291
    pixels = image.load()
    bands = []
    for y in range(top, bottom):
        if sum(pixels[x, y] == files.files.BLUE for x in range(left, right)) < 3:
            continue
        if not bands or y - bands[-1][-1] > 2:
            bands.append([])
        bands[-1].append(y)
    matches = []
    for band in bands:
        if not 5 <= len(band) <= 15:
            continue
        try:
            label = compact.SETUP.text(image, ocr, (left, band[0], right, band[-1] + 1),
                                       {files.files.BLUE}, 'SAVES')
            icon = files.files.bounds(image, (249, band[0] - 4, 270, band[-1] + 5), palette.ICONS)
            matches.append({'label': label, 'icon_bounds': icon})
        except VisionError:
            continue
    if len(matches) != 1:
        raise VisionError('Original compact Save root lacks one painted SAVES folder')
    return matches[0]


def empty_filename(image, bounds, palette):
    a, b, c, d = bounds
    # Stay inside the measured border and inspect the whole text strip,
    # including any suffix beyond the usual OCR crop.
    region = (a + 3, b + 4, c - 3, d - 2)
    left, top, right, bottom = region
    if right - left < 200 or bottom - top < 8:
        raise VisionError('Original compact Save filename field has no complete text strip')
    pixels = image.load()
    for background, ink in ((palette.NAVY, palette.BLUE), (palette.BLUE, palette.NAVY)):
        occupied = [(x, y) for y in range(top, bottom) for x in range(left, right)
                    if pixels[x, y] != background]
        if not occupied:
            return {'state': 'empty', 'sample_bounds': list(region)}
        columns = {x for x, _ in occupied}
        if (len(columns) == 1 and next(iter(columns)) <= left + 2
                and len(occupied) >= bottom - top - 2
                and all(pixels[x, y] == ink for x, y in occupied)):
            return {'state': 'empty', 'sample_bounds': list(region)}
    raise VisionError('Original compact Save filename field still paints text or unfamiliar ink')


PRIVATE_FILENAME = r'L:\REEF.SAV'
PATH_FIELD = [250, 294, 550, 314]
# Each tuple gives the exact painted pixel count and inclusive first/last rows.
PATH_PREFIX_STROKES = {
    255: (9, 300, 308),
    **{x: (1, 308, 308) for x in range(256, 261)},
    262: (2, 302, 308),
    264: (2, 300, 301),
    265: (5, 302, 306),
    266: (2, 307, 308),
}


def private_path_paint(image, ocr, bounds, expected):
    if expected != PRIVATE_FILENAME or bounds != PATH_FIELD:
        raise VisionError('Original Save filename is outside the private path paint calibration')
    palette = files.files
    pixels = image.load()
    columns = {}
    for x in range(253, 547):
        rows = []
        for y in range(298, 312):
            pixel = pixels[x, y]
            if pixel == palette.BLUE:
                rows.append(y)
            elif pixel != palette.NAVY:
                raise VisionError('Original Save filename strip contains unfamiliar paint')
        if rows:
            columns[x] = rows
    prefix = {x: (len(rows), rows[0], rows[-1]) for x, rows in columns.items() if x <= 267}
    if prefix != PATH_PREFIX_STROKES:
        raise VisionError('Original Save drive, colon or backslash stroke differs')
    if columns.get(326, []) not in ([], list(range(298, 312))):
        raise VisionError('Original Save filename caret differs from the measured column')
    if any(x >= 324 and x != 326 for x in columns):
        raise VisionError('Original Save filename has extra paint beyond the basename')
    if 323 not in columns or any(
        rows[0] < 300 or rows[-1] > 308 for x, rows in columns.items() if 268 <= x <= 323
    ):
        raise VisionError('Original Save basename paint lies outside the measured text span')
    basename = compact.SETUP.text(image, ocr, (266, 298, 326, 312), {palette.BLUE}, 'REEF.SAV')
    if basename['label'] != 'REEF.SAV':
        raise VisionError('Original Save basename differs from REEF.SAV')
    return {'label': expected, 'bounds': [255, 300, 324, 309],
            'basename': basename, 'verification': 'original-prefix-strokes-and-basename-ocr'}


def save_layout(image, ocr, expected):
    palette = files.files
    field = {'bounds': palette.bounds(image, (248, 292, 552, 316), {palette.BLUE})}
    if expected is None:
        field.update(empty_filename(image, field['bounds'], palette))
    elif expected != CLASSIC.FILE:
        field['text'] = private_path_paint(image, ocr, field['bounds'], expected)
    else:
        region = (254, 298, 321, 312)
        for ink in (palette.NAVY, palette.BLUE):
            try:
                field['text'] = compact.SETUP.text(image, ocr, region, {ink}, expected)
                break
            except VisionError:
                continue
        else:
            raise VisionError('Original compact Save filename field does not show the requested value')
        a, b, c, d = field['bounds']
        x1, y1, x2, y2 = field['text']['bounds']
        if not (a <= x1 < x2 <= c and b <= y1 < y2 <= d):
            raise VisionError('Original Save filename glyphs are outside the measured field')
    controls = {
        'ok': compact.SETUP.button(image, ocr, (249, 316, 401, 344)),
        'cancel': compact.SETUP.button(image, ocr, (401, 316, 552, 344)),
    }
    if [control['label'] for control in controls.values()] != ['OK', 'CANCEL']:
        raise VisionError('Original compact Save footer does not verify OK and Cancel')
    return {'title_status': 'clipped', 'field': field, 'controls': controls,
            'file_list_bounds': palette.bounds(image, (245, 2, 554, 292), {palette.NAVY}),
            'saves_folder': saves_folder(image, ocr)}


def load_landmark_view(image, ocr, filename):
    palette = files.files
    read = compact.SETUP.text
    if filename != 'REEF.SAV':
        raise ProtocolError('Original landmark Load filename is outside the OCR calibration')
    title = read(image, ocr, (350, 202, 450, 227), {palette.TEAL}, 'LOAD')
    selected = palette.bounds(image, (254, 278, 564, 300), palette.SELECTED_FILL)
    label = read(image, ocr, (275, 276, 345, 296), {palette.NAVY}, filename)
    if label['label'] != filename:
        raise VisionError('Original selected Load filename differs from REEF.SAV')
    glyph = palette.bounds(image, (279, 279, 394, 294), {palette.NAVY})
    a, b, c, d = selected
    x1, y1, x2, y2 = glyph
    if not (a <= x1 < x2 <= c and b <= y1 < y2 <= d):
        raise VisionError('Original selected Load filename glyph lies outside the selected row')
    auto = read(image, ocr, (278, 255, 445, 277), {palette.BLUE}, 'AUTO')
    controls = {
        'ok': compact.SETUP.button(image, ocr, (257, 546, 409, 572)),
        'cancel': compact.SETUP.button(image, ocr, (408, 546, 561, 572)),
    }
    if [control['label'] for control in controls.values()] != ['OK', 'CANCEL']:
        raise VisionError('Original compact Load footer does not verify OK and Cancel')
    return {
        'frame': palette.bounds(image, (241, 195, 577, 590), {palette.INNER_FRAME}),
        'title': title, 'auto': auto,
        'file_list': {'bounds': palette.bounds(image, (255, 227, 561, 519), {palette.NAVY})},
        'selected_file': {'label': label['label'], 'bounds': selected, 'glyph_bounds': glyph, 'selected': True},
        'field': {'bounds': palette.bounds(image, (258, 522, 560, 546), {palette.BLUE})},
        'controls': controls,
    }


def write_input(driver, text):
    subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '75', '--', text],
                   env=driver.env, check=True, timeout=10)


def key(driver, *names):
    subprocess.run(['xdotool', 'key', '--clearmodifiers', '--delay', '75', *names],
                   env=driver.env, check=True, timeout=10)


def clear_filename(driver):
    key(driver, 'End', *(['BackSpace'] * len(CLASSIC.FILE)))


def require_blank_marker(image, baseline, bounds):
    # A missing OCR match is not itself absence. Require the exact accepted
    # marker's region to return to its pre-creation white-pixel mask.
    actual = [pixel == confirm.WHITE for pixel in image.crop(bounds).getdata()]
    previous = [pixel == confirm.WHITE for pixel in baseline.crop(bounds).getdata()]
    if actual != previous:
        raise VisionError('Reloaded marker paint is unresolved')
    return {'state': 'absent_in_sample', 'sample_bounds': bounds}


def transient_tile_hud(image, ocr):
    result = {}
    for key, box in (('terrain', (144, 454, 239, 467)), ('coordinates', (187, 509, 239, 530))):
        try:
            result[key] = compact.SETUP.text(image, ocr, box, camera.GREEN)
        except VisionError:
            result[key] = None
    terrain = (result['terrain'] or {}).get('label')
    coordinates = (result['coordinates'] or {}).get('label', '')
    unknown_tile = terrain == 'UNEXPLORED' and re.fullmatch(r'[({]?\s*0\s*,\s*0\s*\)?', coordinates)
    return {**result, 'qualification': 'unselected_readout' if unknown_tile else 'unqualified'}


def target_repaint(image, ocr, before_map, label):
    reader = CLASSIC.controls.Painter(image, ocr)
    hud = CLASSIC.controls.hud
    reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
    reader.glyph('commlink-label', 'COMMLINK', (684, 360, 791, 381), hud.ORANGE_TEXT, None, verify=True)
    reader.glyph('turn-label', 'TURN COMPLETE', (606, 403, 783, 424), hud.ORANGE_TEXT, None, verify=True)
    reader.glyph('year', 'MISSION YEAR 2169', (565, 558, 680, 573), hud.TEAL_TEXT, None, verify=True)
    reader.glyph('bunker-caption', 'BUNKER 118', (300, 228, 385, 244), next(iter(camera.OWNED)), None, verify=True)
    return {'elements': reader.elements,
            'menu_button': {'bounds': hud.button_face(image, (0, 348, 132, 390), (20, 370), hud.HUD_BUTTON)},
            'marker': {'state': 'present', 'paint': confirm.marker_paint(image, before_map, ocr, label)},
            'transient_tile_hud': transient_tile_hud(image, ocr)}


def direct_landmark_commands(image, ocr, index, label):
    headers = MENU.root_headers(image, 'map')
    body = MENU.child_surface(image)
    if body is None:
        raise VisionError('Original fresh Map cascade is unavailable')
    for mode in ('MOVE UNITS', 'VIEW MAP'):
        try:
            mode_row = common.command_row(image, ocr, body, 0, mode)
            break
        except VisionError:
            continue
    else:
        raise VisionError('Original fresh Map mode row is unresolved')
    return {'headers': headers, 'cascade_bounds': body, 'mode_row': mode_row,
            'command': common.command_row(image, ocr, body, index, label)}


def capture(args, folder, spec):
    reference, confirm_spec, accepted = confirmation_record(args.confirm_record, spec)
    _, source_spec, cancel = confirm.accepted_prefix(args.cancel_record, confirm_spec['prefix_sha256'])
    _, source, camera_points, index = common.boundary(source_spec)
    tile, label = source_spec['tile_xy'], spec['name']
    case, = read_json(camera.CASES)['cases']
    steps = {step['id']: step for step in case['input']['steps']}
    context_case, = read_json(camera.context.CASES)['cases']
    transcript = context_case['input']['transcripts']['far']
    world = accepted['reopen-cancelled']['world']
    cursor = accepted['reopen-cancelled']['camera']
    opening = camera_points['map']['camera']
    locations = {key: folder / key for key in ('source', 'save-session', 'fresh-session')}
    for location in locations.values():
        location.mkdir()
    trace = []

    with ExitStack() as cleanup:
        ocr = CLASSIC.controls.vision.MenuVision()
        cleanup.callback(ocr.close)
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Landmark reload differs from the accepted OCR environment')
        saved, stages, count, source_meta = CLASSIC.source_save.source_capture(args, ocr, locations['source'], source_spec)
        if (count, len(stages)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Landmark reload differs from the accepted source-save prefix')
        if canonical(stages[-1]['world']) != canonical(world):
            raise ProtocolError('Landmark reload source world differs from the accepted fixture')

        def guard_runtime(metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Landmark reload runtime differs from the accepted fixture')

        guard_runtime(source_meta)
        initial_digest = digest(saved)

        def session(location):
            driver = CLASSIC.viewport.classic_800(args.assets, args.wine, location)
            cleanup.callback(driver.close)
            guard_runtime(driver.metadata)
            private_saves = driver.executable.parent / 'saves'
            if private_saves.is_symlink():
                raise ProtocolError('Unexpected linked original private Save directory')
            private_saves.mkdir(exist_ok=True)
            return driver, private_saves

        first, first_saves = session(locations['save-session'])
        original_copy = first_saves / CLASSIC.FILE
        if original_copy.exists():
            raise ProtocolError('Unexpected existing Conquer source save')
        shutil.copyfile(saved, original_copy)
        mount, host_file, entered = mapped_destination(first, spec)
        camera.context.load_map(first, ocr, locations['save-session'])

        def bind(driver, location, terrain):
            memory = camera.native.ClassicMemory(driver)
            cleanup.callback(memory.close)

            def observe(name, reader, point=None, expected_camera=None, lit=False, prefix=None):
                def read(image):
                    current = camera.read_camera(memory)
                    if expected_camera is not None and current != expected_camera:
                        raise VisionError('Original landmark camera is outside its witnessed boundary')
                    paint = reader(image, current)
                    actual = CLASSIC.saved.scenario.state(driver)
                    if canonical(actual) != canonical(world) or common.natural.terrain(driver) != terrain:
                        raise ProtocolError('Landmark reload changed guarded original actor or terrain fields')
                    live = {'world': actual, 'camera': current, 'terrain': common.census_record(terrain, tile),
                            'paint': paint}
                    if prefix is not None:
                        confirm.verify_prefix(live, prefix)
                    return live

                if prefix is not None and prefix.get('input_viewport_point') != point:
                    raise ProtocolError(f'Landmark replay input differs at {name}')
                settle = CROSS.zoom.settle_lit_cursor if lit else CLASSIC.settling.settle
                measured = settle(driver, ocr, location / f'{name}.png', read)
                trace.append({'id': name, **measured, **({'input_viewport_point': point} if point else {})})
                (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
                return measured['paint']

            return memory, observe

        terrain = common.natural.terrain(first)
        memory, observe = bind(first, locations['save-session'], terrain)

        def camera_step(driver, active_memory, reader, name, identity, prefix=None):
            step = steps[name]
            point = CROSS.perform(driver, step, trace[-1] if trace else None)
            return reader(identity, lambda image, _: camera.observe(
                driver, active_memory, image, ocr, step, world, transcript, point)['paint'],
                point, camera_points[name]['camera'], lit=name == 'east-cursor', prefix=prefix)

        for name in ('map', 'east-menu', 'east-cursor'):
            camera_step(first, memory, observe, name, name, accepted[name])
        with ocr.Image.open(locations['save-session'] / 'east-cursor.png') as frame:
            before_map = frame.convert('RGB')

        def menu_button(image):
            reader = CLASSIC.controls.Painter(image, ocr)
            hud = CLASSIC.controls.hud
            reader.glyph('menu-label', 'MENU', (22, 359, 108, 379), hud.ORANGE_TEXT, None, verify=True)
            return {'bounds': hud.button_face(image, (0, 348, 132, 390), (20, 370), hud.HUD_BUTTON),
                    'glyph': reader.elements[0]}

        def root(image, _):
            return {'headers': MENU.root_headers(image, None)}

        def commands(image, _):
            return common.read_commands(image, ocr, index, source_spec['command'])

        def open_name(driver, reader, parent, stage, prior=None, command_reader=commands):
            heading, = [entry for entry in parent['headers'] if entry['label'] == 'MAP']
            child = reader(stage + '-commands', command_reader, common.click(driver, heading['bounds']),
                           cursor, prefix=prior)
            if not child['command']['available']:
                raise ProtocolError('Original Name Landmark command is unavailable')
            return common.click(driver, child['command']['glyph_bounds'])

        def dialog(image, expected):
            return {'dialog': common.read_dialog(image, ocr), 'field': confirm.field_value(image, ocr, expected)}

        def map_with_name(image, _):
            try:
                compact.SETUP.text(image, ocr, (245, 89, 556, 112), compact.SETUP.BLUE,
                                   'ENTER NAME FOR LANDMARK')
            except VisionError:
                pass
            else:
                raise VisionError('Original landmark dialog remains open')
            content = camera.view_paint(image, ocr, world, tile)
            if MENU.child_surface(image) is not None:
                raise VisionError('Original Map cascade remains open')
            try:
                parent = root(image, None)
            except VisionError:
                parent = None
            return {'map': content, 'marker': confirm.marker_paint(image, before_map, ocr, label),
                    'target_tile_xy': tile, 'root': parent, 'menu_button': menu_button(image)}

        button = observe('view-menu-button', lambda image, _: menu_button(image), prefix=accepted['view-menu-button'])
        parent = observe('menu', root, common.click(first, button['bounds']), prefix=accepted['menu'])
        point = open_name(first, observe, parent, 'map', accepted['map-commands'])
        observe('name-dialog', lambda image, _: common.read_dialog(image, ocr), point, prefix=accepted['name-dialog'])
        observe('blank-field', lambda image, _: dialog(image, None), prefix=accepted['blank-field'])
        write_input(first, label)
        draft = observe('typed-draft', lambda image, _: dialog(image, label), prefix=accepted['typed-draft'])
        committed = observe('confirmed-map', map_with_name, common.click(first, draft['dialog']['controls']['OK']['bounds']),
                            lit=True, prefix=accepted['confirmed-map'])

        # The accepted Confirm already verifies same-session reopen. Replay
        # only its shared prefix through first commit before testing persistence.
        if committed['root'] is not None:
            common.click(first, committed['menu_button']['bounds'])
            def closed_root(image, current):
                paint = map_with_name(image, current)
                if paint['root'] is not None:
                    raise VisionError('Original root menu remains visible before Save')
                return paint
            observe('save-map-ready', closed_root, expected_camera=cursor, lit=True)
        key(first, 'ctrl+s')
        selector = observe('save-selector', lambda image, _: save_layout(image, ocr, CLASSIC.FILE),
                           expected_camera=cursor)
        field_point = common.click(first, selector['field']['bounds'])
        clear_filename(first)
        observe('save-field-empty', lambda image, _: save_layout(image, ocr, None), field_point, cursor)
        write_input(first, entered)
        typed = observe('save-path', lambda image, _: save_layout(image, ocr, entered), expected_camera=cursor)
        guard_destination(mount, host_file, entered, typed['field']['text']['label'])
        save_point = common.click(first, typed['controls']['ok']['bounds'])

        def saved_map(image, current):
            if not host_file.is_file() or host_file.is_symlink() or not host_file.stat().st_size:
                raise VisionError('Original did not write the dedicated private save')
            return map_with_name(image, current)

        observe('saved-map', saved_map, save_point, cursor, lit=True)
        file_digest = digest(host_file)

        fresh, fresh_saves = session(locations['fresh-session'])
        fresh_file = fresh_saves / spec['filename']
        if any(path.is_file() for path in fresh_saves.iterdir()):
            raise ProtocolError('Fresh landmark Load directory contains an unexpected save')
        shutil.copyfile(host_file, fresh_file)
        if digest(fresh_file) != file_digest:
            raise ProtocolError('Fresh landmark Load copy changed')
        CLASSIC.viewport.start(fresh)
        centers = CLASSIC.viewport.classic.MAIN_CENTERS
        place = locations['fresh-session']
        CLASSIC.viewport.settled(fresh, ocr, place / 'title.png', centers, 'START GAME', 0)
        for _ in range(3):
            fresh.key('ArrowDown')
        CLASSIC.viewport.settled(fresh, ocr, place / 'title-load-focused.png', centers, 'START GAME', 3)
        fresh.key('Enter')
        selector = CLASSIC.settling.settle(fresh, ocr, place / 'fresh-load-selector.png',
                                          lambda image: load_landmark_view(image, ocr, spec['filename']))
        if (fresh_file.is_symlink() or not fresh_file.is_file() or digest(fresh_file) != file_digest
                or any(path != fresh_file and path.is_file() for path in fresh_saves.iterdir())):
            raise ProtocolError('Fresh private Load file no longer matches the unique saved copy')
        load_point = common.click(fresh, selector['controls']['ok']['bounds'])
        trace.append({'id': 'fresh-load-selector', 'paint': selector, 'input_viewport_point': load_point})
        fresh_memory, fresh_observe = bind(fresh, place, terrain)

        def fresh_loaded(image, current):
            if current == opening:
                return {'route': 'opening-camera', 'map': CLASSIC.read_hud(image, ocr, False, False)}
            if current == cursor:
                return {'route': 'target-camera', 'map': target_repaint(image, ocr, before_map, label)}
            raise VisionError('Original fresh Load camera does not match a supported native anchor')

        loaded = fresh_observe('fresh-loaded', fresh_loaded)
        if loaded['route'] == 'opening-camera':
            for name in ('east-menu', 'east-cursor'):
                camera_step(fresh, fresh_memory, fresh_observe, name, 'fresh-' + name)

        marker_box = committed['marker']['bounds']

        def reloaded_tile(image, _):
            view = camera.view_paint(image, ocr, world, tile)
            try:
                marker = {'state': 'present', 'paint': confirm.marker_paint(image, before_map, ocr, label)}
            except VisionError:
                marker = require_blank_marker(image, before_map, marker_box)
            return {'map': view, 'marker': marker, 'menu_button': menu_button(image)}

        if loaded['route'] == 'target-camera':
            reloaded = loaded['map']
            fresh_commands = lambda image, _: direct_landmark_commands(image, ocr, index, source_spec['command'])
        else:
            reloaded = fresh_observe('fresh-target-tile', reloaded_tile, expected_camera=cursor, lit=True)
            fresh_commands = commands
        parent = fresh_observe('fresh-menu', root, common.click(fresh, reloaded['menu_button']['bounds']), cursor)
        point = open_name(fresh, fresh_observe, parent, 'fresh-map', command_reader=fresh_commands)
        present = reloaded['marker']['state'] == 'present'
        fresh_observe('fresh-reopened-name', lambda image, _: dialog(image, label if present else None), point, cursor)
        if any(digest(path) != initial_digest for path in (saved, original_copy)):
            raise ProtocolError('Original landmark route changed the source save bytes')
        if any(digest(path) != file_digest for path in (host_file, fresh_file)):
            raise ProtocolError('Original landmark route changed the persistence save after its confirmation')
        metadata = dict(fresh.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': cancel['space'], 'size': cancel['size'], 'source': source, 'trace': trace,
                          'result': 'retained' if present else 'absent_in_verified_fixture',
                          'load_process': 'fresh', 'filename': spec['filename']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--confirm-record', required=True, type=Path)
    parser.add_argument('--cancel-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic landmark persistence case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-landmark-save-load-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    sources = (Path(__file__), CASES, Path(confirm.__file__), confirm.CASES, Path(common.__file__),
               common.CASES, Path(files.__file__))
    adapter = sha256(camera.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
