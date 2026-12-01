#!/usr/bin/env python3
"""Measure the compact Classic I and M controls following a genuine city build."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_map_camera_original as camera
from ui import classic_mineral_completion_viewport_original as build
from ui import crossfire_compact_build_notice_original as witness
from ui import crossfire_datalinks_viewport_original as compact
from ui import workshop_tooltips_original as tips
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-compact-map-messages-pilot.json'
BUILD = UI / 'observations/smac-gog-classic-mineral-completion-viewport.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
CROSS = UI / 'observations/smacx-gog-2.0-crossfire-compact-build-notice.json'
CLASSIC, cache, startup = build.CLASSIC, build.cache, build.startup
PANE = (265, 413, 502, 510)
NEUTRAL_POINTER = [10, 10]  # OriginalDriver.click parks here.
POPUP_CAPTIONS = ('ZOOM TO MESSAGE', 'ERASE MESSAGE', 'ZOOM AND ERASE')
TOOLTIP_SEARCH = (250, 380, 800, 520)
M_TOOLTIP_FRAME = (402, 404, 640, 418)
M_TOOLTIP_GLYPH = [406, 407, 636, 416]
M_TOOLTIP_TEXT = 'SHOW EVENTS WHICH HAVE OCCURRED THIS TURN'
BUTTON_SEARCH = {'M': (503, 411, 534, 440), 'I': (503, 482, 534, 509)}
BUILD_LINES = {
    'build-line1': ('GOVERNOR OF BUNKER 118 BUILDS SCOUT', (289, 417, 499, 431)),
    'build-line2': ('PATROL.', (290, 432, 345, 445)),
}


def trace_record(path, suite_path):
    record = read_json(path)
    suite = read_json(suite_path)
    return record['reference'], validate_observations(record, suite)


def boundary(spec):
    reference, routes = trace_record(BUILD, build.CASES)
    route = routes[spec['build_case']]
    case, = read_json(build.CASES)['cases']
    _, maps = trace_record(MAP, CLASSIC.original_map.CASES)
    opening = next(iter(maps.values()))['trace']
    loaded = next(step for step in opening if step['id'] == 'map-loaded')
    ids = {'M': 'messages', 'I': 'information'}
    controls = {key: next(item['bounds'] for item in loaded['locations']['elements'] if item['id'] == value)
                for key, value in ids.items()}
    _, cross = trace_record(CROSS, witness.CASES)
    for branch in cross.values():
        actions = {point['id']: point for point in branch['trace']}
        measured = actions['view-messages']['native_controls']
        if (measured['message-control']['viewport_bounds'], measured['information-control']['viewport_bounds']) != (
                controls['M'], controls['I']):
            raise ProtocolError('Compact cross-edition I/M control locations disagree')
    prefix = []
    for step in route['trace']:
        prefix.append(step)
        if step['id'] == spec['build_checkpoint']:
            break
    if route['size'] != spec['viewport'] or prefix[-1]['id'] != spec['build_checkpoint']:
        raise ProtocolError('Classic M pilot does not bind the frozen compact build checkpoint')
    return reference, case['input'], route['source'], route['rng_fixture'], prefix, controls


def element(layout, identity):
    matches = [item for item in layout['elements'] if item['id'] == identity]
    if len(matches) != 1:
        raise VisionError(f'Original Classic expected one {identity} control')
    return matches[0]


def click(driver, box):
    left, top, right, bottom = box
    if not (0 <= left < right <= 800 and 0 <= top < bottom <= 600):
        raise ProtocolError('Original Classic M pilot input lacks a measured viewport face')
    point = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*point)
    return point


def native_state(driver):
    world = CLASSIC.saved.scenario.state(driver)
    waypoints, tiles = build.travel.native_observe(driver, world, build.TRACKED_TILES)
    return {'world': world, 'tiles': tiles, 'waypoints': waypoints,
            'exploration_flags': cache.explore.exploration_flags(driver, world)}


def replay_build(driver, ocr, folder, spec, prior, expected, rng):
    trace = []
    inputs = (
        ('funded-project-before-turn', build.pending_map, (), None),
        ('end-turn-warning', build.travel.warning, (False,), 'turn-complete'),
        ('end-turn-confirmation', build.travel.warning, (True,), 'yes'),
        ('gaian-incoming', build.incoming, (False,), 'ok'),
        ('gaian-close-focused', build.incoming, (True,), 'close'),
        ('gaian-hostility-notice', build.hostile, (), 'ok'),
        ('new-scout-hints', build.hints, (), 'ok'),
        ('new-scout-selected', build.scout_map, (), 'close-hints'),
    )
    for (name, reader, arguments, control), frozen in zip(inputs, expected, strict=True):
        if name != frozen['id']:
            raise ProtocolError('Original Classic M pilot prefix checkpoint order differs')
        if name == 'gaian-incoming':
            seed = spec['rng_seed_before_end_turn']
            readback = build.travel.seed_before_turn(driver, folder, seed)
            if canonical({'seed': seed, 'checkpoint': 'end-turn-confirmation', 'readback': readback}) != canonical(rng):
                raise ProtocolError('Original Classic M pilot turn seed receipt differs')
        if control is not None:
            click(driver, element(trace[-1]['locations'], control)['bounds'])
        layout = startup.settled(driver, ocr, folder, name, reader, ocr, *arguments)
        point = {'id': name, 'locations': layout, **native_state(driver)}
        if canonical(point) != canonical(frozen):
            raise ProtocolError(f'Original Classic M pilot build prefix differs at {name}')
        trace.append(point)
    if trace[0]['locations']['elements'][:-2] != prior['locations']['elements']:
        raise ProtocolError('Original Classic M pilot starts from a different funded map')
    return trace


def button_faces(image, expected):
    controls = {}
    for key, search in BUTTON_SEARCH.items():
        face = build.hud.bounds(image, search, CLASSIC.controls.spatial.CONTROL_FILL)
        if face != expected[key]:
            raise VisionError(f'Original Classic {key} face differs from the frozen compact HUD')
        controls[key] = {'frozen_glyph': key, 'bounds': face}
    return controls


def lines(image, ocr, region, colors):
    left, top, right, bottom = region
    pixels = image.load()
    bands = []
    for y in range(top, bottom):
        if sum(pixels[x, y] in colors for x in range(left, right)) < 3:
            continue
        if not bands or y - bands[-1][-1] > 2:
            bands.append([])
        bands[-1].append(y)
    observed = []
    for band in bands:
        if not 5 <= len(band) <= 16:
            continue
        search = (left, band[0], right, band[-1] + 1)
        bounds = CLASSIC.controls.spatial.measure_bounds(image, search, colors.__contains__)
        mask = bytes(pixels[x, y] in colors for y in range(bounds[1], bounds[3]) for x in range(bounds[0], bounds[2]))
        try:
            label = compact.text(image, ocr, search, colors)['label']
        except VisionError:
            label = None
        observed.append({'bounds': bounds, 'label': label, 'glyph_sha256': sha256(mask).hexdigest()})
    return observed


def verified_build_lines(image, ocr):
    result = {}
    for identity, (label, search) in BUILD_LINES.items():
        try:
            result[identity] = compact.text(image, ocr, search, witness.BUILD_COLOR, label)
        except VisionError:
            return None
    return result


def map_surface(image, ocr, expected, tooltip=None, baseline=None, turn_bounds=None):
    painter = build.Paint(image, ocr)
    build.travel.campaign(painter, 2170)
    if tooltip is None:
        build.travel.end_button(painter)
        turn = None
    else:
        turn = exposed_turn_label(image, baseline, turn_bounds, tooltip['bounds'])
    pane = painter.frame('status-pane', 'Original central status pane', PANE, colors={build.hud.GREEN_OUTLINE})
    return {'controls': button_faces(image, expected), 'status_pane': pane,
            'display_anchors': painter.elements, 'status_rows': lines(image, ocr, (269, 415, 500, 508),
                witness.BUILD_COLOR | {build.hud.GREEN_TEXT}),
            'build_lines': verified_build_lines(image, ocr),
            'tooltip': tooltip, 'qualified_turn_label': turn}


def popup_rows(image, ocr):
    return lines(image, ocr, (265, 405, 600, 530), witness.CHOICE_COLOR)


def popup_witness(image, ocr):
    rows = popup_rows(image, ocr)
    matches = [[row for row in rows if row['label'] == label] for label in POPUP_CAPTIONS]
    if any(len(group) != 1 for group in matches):
        raise VisionError('Original Classic build-row popup lacks the three verified captions')
    faces = []
    for group in matches:
        row, = group
        x1, y1, x2, y2 = row['bounds']
        box = (max(265, x1 - 14), y1 - 4, min(600, x2 + 14), y2 + 4)
        bounds = witness.popup.bounds(image, box, witness.popup.NORMAL | witness.popup.SELECTED)
        if not (bounds[0] <= x1 < x2 <= bounds[2] and bounds[1] <= y1 < y2 <= bounds[3]):
            raise VisionError('Original Classic popup caption lacks surrounding row paint')
        faces.append({**row, 'sampled_face_bounds': bounds})
    if any(first['bounds'][3] > second['bounds'][1] for first, second in zip(faces, faces[1:])):
        raise VisionError('Original Classic popup captions do not form ordered rows')
    sampled = [row['sampled_face_bounds'] for row in faces]
    return {'rows': faces, 'sampled_popup_bounds': [min(row[0] for row in sampled),
            min(row[1] for row in sampled), max(row[2] for row in sampled), max(row[3] for row in sampled)]}


def hud_tooltips(image, baseline):
    return [frame for frame in tips.tooltip_frames(image, baseline) if tips.overlaps(frame, TOOLTIP_SEARCH)]


def tooltip_sample(image, ocr, baseline):
    observations = []
    for frame in hud_tooltips(image, baseline):
        try:
            elements = tips.tooltip_elements(image, ocr, frame, {}, 'unqualified-hud-tooltip')
        except VisionError:
            elements = None
        observations.append({'bounds': list(frame), 'elements': elements})
    return observations


def verified_m_tooltip(image, ocr, baseline, required=False):
    frames = hud_tooltips(image, baseline)
    if not frames and not required:
        return None
    if frames != [M_TOOLTIP_FRAME]:
        raise VisionError('Original HUD does not paint the calibrated M tooltip frame')
    root, glyph = tips.tooltip_elements(image, ocr, M_TOOLTIP_FRAME, {}, 'M')
    if root['label'] != M_TOOLTIP_TEXT or glyph['bounds'] != M_TOOLTIP_GLYPH:
        raise VisionError('Original HUD M tooltip glyph or caption differs from the measured witness')
    return {'label': root['label'], 'bounds': root['bounds'], 'glyph_bounds': glyph['bounds']}


def exposed_turn_label(image, baseline, bounds, obstruction):
    left, top, right, bottom = bounds
    x1, y1, x2, y2 = obstruction
    if not tips.overlaps(bounds, obstruction):
        raise VisionError('Original tooltip does not overlap the measured TURN COMPLETE glyph')
    old, live = baseline.load(), image.load()
    visible = []
    for y in range(top, bottom):
        for x in range(left, right):
            if x1 <= x < x2 and y1 <= y < y2:
                continue
            orange = old[x, y] == build.hud.ORANGE_TEXT
            if (live[x, y] == build.hud.ORANGE_TEXT) != orange:
                raise VisionError('Exposed TURN COMPLETE pixels differ from the clear baseline')
            if orange:
                visible.append((x, y))
    if not visible:
        raise VisionError('Original tooltip leaves no measurable TURN COMPLETE glyph pixels')
    xs, ys = zip(*visible)
    return {'baseline_label': 'TURN COMPLETE', 'qualification': 'tooltip-obstructed',
            'obstruction_bounds': obstruction, 'visible_glyph_bounds': [min(xs), min(ys), max(xs) + 1, max(ys) + 1],
            'visible_ink_pixels': len(visible)}


def park_pointer(driver):
    tips.move(driver, NEUTRAL_POINTER)
    if tips.input_position(driver) != NEUTRAL_POINTER:
        raise ProtocolError('Original Classic M pilot pointer did not reach the neutral position')


def require_dismissed(image, ocr, popup):
    if any(row['label'] in POPUP_CAPTIONS for row in popup_rows(image, ocr)):
        raise VisionError('Original Classic build-row popup remains visible')
    pixels = image.load()
    for row in popup['rows']:
        left, top, right, bottom = row['bounds']
        mask = bytes(pixels[x, y] in witness.CHOICE_COLOR
                     for y in range(top, bottom) for x in range(left, right))
        if sha256(mask).hexdigest() == row['glyph_sha256']:
            raise VisionError('Original Classic popup glyph paint remains visible')


def capture(args, folder, spec):
    reference, build_spec, source, rng, expected, controls = boundary(spec)
    _, cache_routes = trace_record(build.PREFIX, cache.CASES)
    cache_expected = next(iter(cache_routes.values()))
    source_folder, compact_folder, follow = (folder / name for name in ('source', 'compact', 'follow'))
    for path in (source_folder, compact_folder, follow):
        path.mkdir()
    with ExitStack() as cleanup:
        ocr = cleanup.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        driver = cleanup.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact_folder)))
        save, stages, count, source_meta = CLASSIC.source_save.source_capture(args, ocr, source_folder, build_spec)
        for metadata in (driver.metadata, source_meta):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Original Classic M pilot differs from the accepted runtime or assets')
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original Classic M pilot differs from the accepted OCR model or version')
        if (count, len(stages)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Original Classic M pilot differs from the accepted save prefix')
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Unexpected original Classic M pilot save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        startup.load_conquer(driver, ocr, compact_folder)
        cache_trace, cache_rng = cache.route(driver, ocr, compact_folder, stages[-1]['world'], build_spec)
        if canonical(cache_trace) != canonical(cache_expected['trace']) or canonical(cache_rng) != canonical(cache_expected['rng_fixture']):
            raise ProtocolError('Original Classic M pilot differs from the frozen minerals-cache prefix')
        prefix = replay_build(driver, ocr, follow, build_spec, cache_trace[-1], expected, rng)
        stable = {key: value for key, value in prefix[-1].items() if key not in ('id', 'locations')}
        memory = cleanup.enter_context(closing(camera.native.ClassicMemory(driver)))
        initial_camera = camera.read_camera(memory)
        if initial_camera['target_tile_xy'] != list(build.SCOUT_TILE):
            raise ProtocolError('Original Classic build camera does not target Bunker 118')
        trace = []

        def guarded_state():
            state = native_state(driver)
            if canonical(state) != canonical(stable) or camera.read_camera(memory) != initial_camera:
                raise ProtocolError('Original Classic M pilot changed the guarded world, paths or camera')
            return {**state, 'camera': initial_camera}

        def observe(name, reader, point=None):
            def read(image):
                return {**guarded_state(), 'paint': reader(image)}
            measured = CLASSIC.settling.settle(driver, ocr, follow / f'{name}.png', read)
            trace.append({'id': name, **measured, **({'input_viewport_point': point} if point else {})})
            (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
            return measured['paint']

        def show(image):
            return map_surface(image, ocr, controls)

        before = observe('before-buttons', show)
        if before['build_lines'] is None:
            raise ProtocolError('Original Classic M pilot requires the genuine build notice before the probe')
        with ocr.Image.open(follow / 'before-buttons.png') as frame:
            baseline = frame.convert('RGB')

        def clear_hud(image):
            if hud_tooltips(image, baseline):
                raise VisionError('Original HUD tooltip still covers the status sample')
            return show(image)

        point = click(driver, before['controls']['I']['bounds'])
        park_pointer(driver)
        alternate = observe('after-I', clear_hud, point)
        point = click(driver, alternate['controls']['M']['bounds'])
        park_pointer(driver)
        turn_bounds = element({'elements': before['display_anchors']}, 'turn-complete-label')['bounds']

        def with_m_tooltip(image, required=False):
            tooltip = verified_m_tooltip(image, ocr, baseline, required)
            return map_surface(image, ocr, controls, tooltip, baseline, turn_bounds)

        def restored_m(image):
            sample = with_m_tooltip(image, required=True)
            if sample['build_lines'] != before['build_lines']:
                raise VisionError('Original Classic M did not restore the measured build lines')
            return sample

        after = observe('after-M', restored_m, point)
        stop = 'build_caption_unavailable_after_M'
        if after['build_lines'] is not None and alternate['build_lines'] is None:
            # The Crossfire route establishes primary-clicking its build
            # caption. Classic must independently expose the same choices.
            point = click(driver, after['build_lines']['build-line1']['bounds'])
            popup = observe('build-caption-click', lambda image: popup_witness(image, ocr), point)

            def dismissed(image):
                require_dismissed(image, ocr, popup)
                sample = with_m_tooltip(image)
                if sample['build_lines'] != before['build_lines']:
                    raise VisionError('Original Classic retained announcement differs after Escape')
                return sample

            driver.key('Escape')
            sampled = follow / 'popup-escape-tooltip-sample.png'
            driver.snapshot(sampled)
            guarded_state()
            with ocr.Image.open(sampled) as frame:
                if frame.size != (800, 600):
                    raise ProtocolError('Original Classic tooltip sample has an unexpected viewport')
                diagnostic = tooltip_sample(frame.convert('RGB'), ocr, baseline)
            (follow / 'popup-escape-tooltip-sample.json').write_text(canonical(diagnostic) + '\n')
            park_pointer(driver)
            before_close = observe('popup-escape', dismissed)
            if before_close['build_lines'] is None:
                raise ProtocolError('Original Classic build caption did not return after closing the popup')
            stop = 'popup_opened_and_dismissed'
        elif after['build_lines'] is not None:
            stop = 'build_caption_visible_without_distinct_switch'
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original Classic M pilot altered the private save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source, 'build_prefix': [step['id'] for step in prefix],
                          'rng_fixture': rng, 'stop_reason': stop, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic M case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-map-m-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    sources = (Path(__file__), CASES, BUILD, MAP, CROSS, witness.CASES, Path(tips.__file__))
    adapter = sha256(build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
