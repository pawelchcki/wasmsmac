#!/usr/bin/env python3
"""Trace original Go to Base, Group Go to and a Scout's assigned home travel."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import base_locator_locations_original as locator
from ui import crossfire_map_context_commands_original as commands
from ui import crossfire_map_context_viewport_original as context
from ui.save_load_locations_original import shell


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/crossfire-ordered-travel.json'
REFERENCE = UI / 'observations/smacx-gog-2.0-crossfire-map-context-commands.json'
SETUP, COMPACT = context.SETUP, context.zoom.compact
BLACK, TITLE = {locator.BLACK}, {locator.TITLE_COLOR}
GREEN, PREVIEW = {(116, 156, 56)}, {(0, 235, 0)}
MARKER_PATTERN = (669, 474, 701, 504)
PREVIEW_REGION = (609, 450, 764, 546)
MARKER_FRAMES = {(675, 478, 698, 500), (678, 482, 695, 498)}
BUTTONS = (
    ('sort-name', 'SORT: NAME', 162, 255),
    ('sort-size', 'SORT: SIZE', 258, 352),
    ('sort-distance', 'SORT: DIST', 354, 448),
    ('ok', 'OK', 450, 544),
    ('cancel', 'CANCEL', 546, 640),
)


def fingerprint():
    digest = sha256(commands.fingerprint().encode())
    for source in (Path(__file__), CASES, REFERENCE, Path(locator.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def starting_states():
    case, = read_json(commands.CASES)['cases']
    evidence = read_json(REFERENCE)
    output = validate_observations(evidence, read_json(commands.CASES))[case['id']]
    if evidence['repeat'] != 2:
        raise ProtocolError('Original travel requires the repeated compact Scout route')
    trace = {point['id']: point for point in output['trace']}
    states = {}
    for role, name, home in (('independent', 'map', -1), ('assigned', 'map', 0),
                             ('outbound', 'east-moved', 0), ('returned', 'return-moved', 0)):
        native = deepcopy(trace[name]['native'])
        scout, = [actor for actor in native['world']['units'] if actor['runtime_id'] == 0]
        scout['home_base_id'] = home
        states[role] = native
    return states, trace['map']['camera']


def home_paint(image, vision, home):
    if home:
        return SETUP.text(image, vision, (13, 504, 101, 516), GREEN, "GAIA'S LANDING")
    record = SETUP.text(image, vision, (13, 504, 79, 515), GREEN)
    if record['label'].strip(" ,'’\":;|") != 'INDEPENDENT':
        raise SETUP.VisionError('Original compact independent status has not settled')
    return dict(record, label='INDEPENDENT')


def destination(image, vision, underlay, step):
    title = 'SELECT GROUP DESTINATION' if step['view'] == 'group' else 'SELECT DESTINATION'
    preview = COMPACT.optional_bounds(image, PREVIEW_REGION, PREVIEW)
    if bool(preview) != step.get('preview', False):
        raise SETUP.VisionError('Original travel minimap preview has not settled')
    highlight = None
    if preview:
        marker = locator.paint.bounds(image, MARKER_PATTERN, BLACK)
        highlight = {'bounds': preview, 'target_tile_xy': [19, 67], 'marker_bounds': marker,
                     'label': 'Destination preview'}
    faces = {}
    for identity, label, left, right in BUTTONS:
        faces[identity] = {
            'label': label,
            'bounds': locator.paint.bounds(image, (left, 151, right, 174), locator.FACE),
            'glyph_bounds': SETUP.text(image, vision, (left + 8, 155, right - 7, 170), BLACK, label)['bounds'],
        }
    annotation = 'DISTANCE: 0, SIZE: 1' if step.get('sort') == 'size' else 'DISTANCE: 0'
    row = {'label': "GAIA'S LANDING", 'tile_xy': [19, 67], 'selected': True,
           'bounds': locator.paint.bounds(image, (156, 123, 642, 143), locator.SELECTED),
           'caption': SETUP.text(image, vision, (165, 125, 290, 142), BLACK, "GAIA'S LANDING"),
           'annotation': SETUP.text(image, vision, (513, 125, 634, 141), BLACK, annotation)}
    return {'frame_bounds': shell(image, underlay, (113, 73, 686, 404)),
            'title': SETUP.text(image, vision, (254, 94, 540, 111), TITLE, title),
            'title_frame_bounds': locator.paint.bounds(image, (150, 89, 650, 117), {(49, 78, 44)}),
            'list_frame_bounds': locator.paint.bounds(image, (152, 119, 649, 146), {(49, 78, 44)}),
            'rows': [row], 'buttons': faces, 'minimap_preview': highlight}



def capture_marker_frames(driver, vision, folder, point):
    preview = point['paint']['minimap_preview']
    frames = {tuple(preview.pop('marker_bounds'))}
    for index in range(40):
        path = folder / f'{point["id"]}-marker-{index:02}.png'
        driver.snapshot(path)
        with vision.Image.open(path) as shot:
            image = shot.convert('RGB')
            if COMPACT.optional_bounds(image, PREVIEW_REGION, PREVIEW) != preview['bounds']:
                raise ProtocolError('Original destination preview changed while sampling its marker')
            frames.add(tuple(locator.paint.bounds(image, MARKER_PATTERN, BLACK)))
        if frames - MARKER_FRAMES:
            raise ProtocolError('Original destination marker has an additional observed frame shape')
        if frames == MARKER_FRAMES:
            break
        time.sleep(.08)
    if frames != MARKER_FRAMES or context.native.read_native(driver) != point['native']:
        raise ProtocolError('Original destination marker did not show both frames with the same native state')
    preview['marker_frames'] = [
        {'label': 'Destination marker', 'bounds': list(bounds)} for bounds in sorted(frames)
    ]


def perform(driver, step, previous):
    if name := step.get('button'):
        button = previous['paint']['buttons'][name]
        x, y = step['point']
        left, top, right, bottom = button['bounds']
        if not (left <= x < right and top <= y < bottom):
            raise ProtocolError('Original travel input misses the observed destination button')
        driver.click(x, y)
        return [x, y]
    return context.perform(driver, step, previous)


def observe(driver, image, vision, step, states, opening_camera, identities, underlay, transcript, input_point):
    live = context.native.read_native(driver)
    view = step['view']
    wanted = dict(states[step.get('status', 'independent')], modal_state=int(view != 'map'))
    if live != wanted:
        raise SETUP.VisionError('Original travel has not reached the declared observed native boundary')
    world = live['world']
    base, unit, name, camera = context.zoom.large_zoom.anchor.native_scene(
        driver, world, identities.state(world, 'core'))
    if camera != opening_camera:
        raise ProtocolError('Original travel changed the guarded camera')
    if view == 'context':
        role = step['menu']
        paint = context.context_menu(image, step['left'], role, transcript[role], step.get('focus'))
    elif view in ('destination', 'group'):
        paint = destination(image, vision, underlay, step)
    else:
        scout = step.get('tile', [19, 67])
        paint = commands.map_paint(image, vision, {'inspect': scout, 'scout': scout}, live, (base, unit, name))
        paint['home_status'] = home_paint(image, vision, 'status' in step)
    result = {'id': step['id'], 'view': view, 'native': live, 'camera': camera, 'paint': paint}
    if input_point:
        result['input_viewport_point'] = input_point
    return result


def capture(args, case, folder):
    spec = case['input']
    transition, opening_camera = starting_states()
    prior, = read_json(context.CASES)['cases']
    transcripts = prior['input']['transcripts']
    with ExitStack() as close:
        prefs = context.prefs
        audio = close.enter_context(prefs.sink.private_sink(folder))
        driver = context.SMALL.start_small(args, folder)
        close.callback(driver.close)
        driver.env['PULSE_SERVER'] = audio['PULSE_SERVER']
        driver.env['PULSE_SINK'] = prefs.sink.SINK
        vision = prefs.MenuVision()
        close.callback(vision.close)
        desktop = context.SMALL.device(driver)
        if desktop != {'current': spec['viewport'], 'maximum': spec['viewport']}:
            raise ProtocolError('Original travel requires the physical 800×600 viewport')
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prefs.original.base.arid_map()
        (maps / 'PLANET.MP').write_bytes(terrain)
        context.SMALL.launch_original(driver, spec['video_mode'])
        SETUP.start_world(driver, vision, folder, spec['seed'])
        world = prefs.original.native(driver)
        identities = prefs.original.Identity(world)
        if context.native.read_native(driver) != transition['independent']:
            raise ProtocolError('Original travel has a different opening from its compact Scout control')
        trace = []
        underlay = None
        for step in spec['steps']:
            input_point = perform(driver, step, trace[-1] if trace else None)
            frame = folder / f'{step["id"]}.png'
            settle = context.zoom.settle_lit_cursor if step['view'] == 'map' else SETUP.settle
            point = settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, transition, opening_camera, identities, underlay, transcripts, input_point))
            if step.get('marker_frames'):
                capture_marker_frames(driver, vision, folder, point)
            trace.append(point)
            if step['view'] == 'map':
                with vision.Image.open(frame) as shot:
                    underlay = shot.convert('RGB')
        if context.SMALL.device(driver) != desktop:
            raise ProtocolError('Original travel changed the display')
        metadata = dict(driver.metadata, contract=case['algorithm'], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {'space': prefs.spatial.VIEWPORT_SPACE, 'size': spec['viewport'], 'desktop': desktop,
                          'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Expected only the declared original travel case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='compact-ordered-travel-', dir=args.artifacts))
    metadata, output = capture(args, case, folder)
    write_response(dict(metadata, adapter_sha256=fingerprint()),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
