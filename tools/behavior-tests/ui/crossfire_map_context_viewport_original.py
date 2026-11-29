#!/usr/bin/env python3
"""Measure original compact right-click menus and real map context actions."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_city_viewport_original as city
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_ingame_menu_viewport_original as menu
from ui import crossfire_map_zoom_original as zoom
from ui import crossfire_workshop_upgrade_original as native


CASES = Path(__file__).with_name('cases') / 'crossfire-map-context-viewport.json'
SETUP, SMALL = prefs.setup, prefs.small


def surface(image, left, expected_rows):
    pixels = image.load()
    fills = []
    for y in range(image.height):
        right = left
        while right < image.width and pixels[right, y] in menu.ROW_FILL:
            right += 1
        if right - left >= 160:
            fills.append((y, right))
    if not fills:
        raise SETUP.VisionError('Original compact context fill is absent')
    right = Counter(edge for _, edge in fills).most_common(1)[0][0]
    top = min(y for y, edge in fills if edge == right)
    bottom = top
    while bottom < image.height and pixels[left, bottom] in menu.ROW_FILL:
        bottom += 1
    if (bottom - top) != 14 * expected_rows:
        raise SETUP.VisionError('Original compact context does not have the expected complete row bands')
    return [left, top, right, bottom]


def context_menu(image, left, role, transcript, focused):
    body = surface(image, left, len(transcript))
    return menu.child_panel(image, role, body, transcript, focused)


def moved_cursor_paint(image, vision, base, unit, name, camera):
    compact = zoom.compact
    paint = compact.paint_anchors(image, vision, base, unit, name, True, sample_scout=False)
    if compact.optional_bounds(image, compact.ANCHOR_SCOPE, {zoom.large_zoom.anchor.SCOUT_HIGHLIGHT_COLOR}):
        raise SETUP.VisionError('Original compact Scout highlight has not cleared')
    paint['scout_highlight'].update(sampled=True, visible=False)
    left, top, right, _ = paint['base_label']['bounds']
    tile_dx = camera['target_tile_xy'][0] - base['x']
    middle = (left + right) // 2 + tile_dx * camera['pixels_per_half_tile_xy'][0]
    stroke = zoom.bounds(image, (middle - 53, top - 45, middle + 53, top + 5), zoom.CURSOR_STROKE)
    if not (80 < stroke[2] - stroke[0] <= 96 and 30 < stroke[3] - stroke[1] <= 48):
        raise SETUP.VisionError('Original compact moved cursor outline has not settled')
    coordinates = SETUP.text(image, vision, (186, 509, 238, 528), {(116, 156, 56)})
    if not re.fullmatch(r"[({]\s*21\s*,\s*67\s*\)", coordinates['label']):
        raise SETUP.VisionError('Original compact moved cursor HUD label has not settled')
    paint['view_cursor'] = {'label': 'View-mode cursor lit stroke', 'bounds': stroke}
    paint['hud'] = SETUP.read_map(image, vision)
    paint['hud']['cursor_coordinates'] = {**coordinates, 'label': '(21, 67)'}
    return paint


def observe(driver, image, vision, step, spec, baseline, world, identities, input_point):
    current = native.read_native(driver)
    if native.map_state(current) != baseline or prefs.original.native(driver) != world:
        raise ProtocolError(f"Original compact context route changed a guarded world field at {step['id']}")
    view = step['view']
    target = step.get('target', [19, 67])
    expected = {'mode': int(target == [19, 67]), 'unit_runtime_id': 0}
    if (current['modal_state'], current['map_selection']) != (int(view == 'context'), expected):
        raise SETUP.VisionError('Original compact context modal or map selection has not settled')
    base, unit, name, camera = zoom.large_zoom.anchor.native_scene(driver, world, identities.state(world, 'core'))
    if camera['target_tile_xy'] != target:
        raise SETUP.VisionError('Original compact context camera has not settled')
    if view == 'context':
        role = step['menu']
        paint = context_menu(image, step['left'], role, spec['transcripts'][role], step.get('focus'))
    elif view in ('city', 'tutorial'):
        paint = city.observe(driver, image, vision, dict(step, tab='resource'), world)
    elif target == [19, 67]:
        paint = prefs.read_map(image, vision, True)
    else:
        paint = moved_cursor_paint(image, vision, base, unit, name, camera)
    point = {'id': step['id'], 'view': view, 'native_context_modal': current['modal_state'],
             'native_selection': current['map_selection'], 'camera': camera, 'paint': paint}
    if input_point:
        point['input_viewport_point'] = input_point
    return point


def perform(driver, step, previous):
    if button := step.get('right_click'):
        x, y = map(str, button)
        unroll = ['xdotool', 'mousemove', '--sync', x, y, 'sleep', '.18', 'mousedown', '3',
                  'sleep', '.18', 'mouseup', '3']
        subprocess.run(unroll, env=driver.env, check=True, timeout=10)
        return button
    if key := step.get('key'):
        prefs.original.base.raw_key(driver, key)
        return None
    if named := step.get('menu_row'):
        row, = (info for info in previous['paint']['rows'] if info.get('label') == named)
        left, top, right, bottom = row['bounds']
        x, y = step['point']
        if not (left <= x < right and top <= y < bottom):
            raise ProtocolError('Original context input misses the measured row')
        if step.get('hover'):
            zoom.compact.move_pointer(driver, [x, y])
        else:
            driver.click(x, y)
        return [x, y]
    if step.get('control'):
        city.perform(driver, step, previous['paint'])
    return None


def capture(args, case, folder):
    spec = case['input']
    if spec['viewport'] != list(SETUP.SIZE):
        raise ProtocolError('Expected the original compact context viewport')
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
        world = prefs.original.native(driver)
        if world != SETUP.baselines()[0]:
            raise ProtocolError('Original context route differs from its pinned opening')
        baseline = native.map_state(native.read_native(driver))
        identities = prefs.original.Identity(world)
        trace = []
        for step in spec['steps']:
            input_point = perform(driver, step, trace[-1] if trace else None)
            frame = folder / f'{step["id"]}.png'
            settle = zoom.settle_lit_cursor if 'target' in step else SETUP.settle
            trace.append(settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, spec, baseline, world, identities, input_point)))
        if SMALL.device(driver) != desktop:
            raise ProtocolError('Original context route changed the display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': prefs.spatial.VIEWPORT_SPACE, 'size': list(SETUP.SIZE),
                          'desktop': desktop, 'world': world, 'energy': baseline['energy'], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected the original compact context menu route')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-context-menu-', dir=args.artifacts))
    metadata, output = capture(args, case, folder)
    files = (Path(__file__), CASES)
    adapter = sha256(b''.join(path.read_bytes() for path in files) + (
        prefs.fingerprint() + city.fingerprint() + menu.fingerprint() + zoom.fingerprint()
        + native.fingerprint()).encode()).hexdigest()
    write_response(dict(metadata, adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
