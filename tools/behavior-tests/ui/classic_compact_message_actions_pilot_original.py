#!/usr/bin/env python3
"""Follow independently measured Classic compact build-popup rows."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_city_cycle_viewport_original as city
from ui import classic_compact_map_messages_pilot_original as prefix
from ui import classic_natural_landmark_original as terrain
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'classic-compact-message-actions-pilot.json'
CLASSIC, camera, build, cache = prefix.CLASSIC, prefix.camera, prefix.build, prefix.cache


def accepted_popup(path):
    reference, routes = prefix.trace_record(path, prefix.CASES)
    case, = read_json(prefix.CASES)['cases']
    accepted = routes[case['id']]
    if accepted['size'] != [800, 600] or accepted['stop_reason'] != 'popup_opened_and_dismissed':
        raise ProtocolError('Message actions require the accepted Classic popup trace')
    points = {}
    for step in accepted['trace']:
        points[step['id']] = step
        if step['id'] == 'build-caption-click':
            break
    if tuple(points) != ('before-buttons', 'after-I', 'after-M', 'build-caption-click'):
        raise ProtocolError('Accepted original message prefix is incomplete or unordered')
    if tuple(row['label'] for row in points['build-caption-click']['paint']['rows']) != prefix.POPUP_CAPTIONS:
        raise ProtocolError('Accepted original message prefix lacks the exact three popup rows')
    return reference, case['input'], points


def row_input(popup, action):
    matches = [row for row in popup['rows'] if row['label'] == action]
    if len(matches) != 1:
        raise VisionError('Original message popup has no unique requested caption')
    row, = matches
    x1, y1, x2, y2 = row['bounds']
    a, b, c, d = row['sampled_face_bounds']
    if not (a <= x1 < x2 <= c and b <= y1 < y2 <= d):
        raise VisionError('Original message caption lies outside its sampled face')
    return row


def map_focus(image, ocr):
    result = {}
    for name, box in (('tile_coordinates', (185, 509, 239, 531)), ('unit_caption', (10, 469, 126, 486))):
        try:
            result[name] = prefix.compact.text(image, ocr, box, camera.GREEN)
        except VisionError:
            result[name] = None
    return result


def city_surface(image, ocr, base):
    for tab in city.CITY.TAB_LABELS:
        try:
            return city.city_view(image, ocr, base, tab)
        except VisionError:
            continue
    raise VisionError('Original message result has no verified Bunker 118 city view')


def capture(args, folder, spec):
    reference, prior_spec, accepted = accepted_popup(args.prefix_record)
    _, build_spec, source, rng, expected, controls = prefix.boundary(prior_spec)
    _, cache_routes = prefix.trace_record(build.PREFIX, cache.CASES)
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
                raise ProtocolError('Original message actions differ from the accepted runtime or assets')
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original message actions differ from the accepted OCR model or version')
        if (count, len(stages)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Original message actions differ from the accepted save prefix')
        copied = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if copied.exists():
            raise ProtocolError('Unexpected original message action save')
        copied.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, copied)
        prefix.startup.load_conquer(driver, ocr, compact_folder)
        cache_trace, cache_rng = cache.route(driver, ocr, compact_folder, stages[-1]['world'], build_spec)
        if canonical(cache_trace) != canonical(cache_expected['trace']) or canonical(cache_rng) != canonical(cache_expected['rng_fixture']):
            raise ProtocolError('Original message actions differ from the frozen cache prefix')
        build_trace = prefix.replay_build(driver, ocr, follow, build_spec, cache_trace[-1], expected, rng)
        stable = {key: value for key, value in build_trace[-1].items() if key not in ('id', 'locations')}
        base, = [entry for entry in stable['world']['bases'] if entry['name'] == 'Bunker 118']
        tiles = terrain.terrain(driver)
        rows = [[*xy, *values] for xy, values in sorted(tiles.items())]
        terrain_digest = sha256(canonical(rows).encode()).hexdigest()
        memory = cleanup.enter_context(closing(camera.native.ClassicMemory(driver)))
        initial_camera = camera.read_camera(memory)
        trace = []

        def observe(name, reader, point=None, bind=False):
            def read(image):
                state = prefix.native_state(driver)
                current = camera.read_camera(memory)
                if canonical(state) != canonical(stable) or terrain.terrain(driver) != tiles:
                    raise ProtocolError('Original message action changed guarded world or terrain')
                if bind and current != initial_camera:
                    raise ProtocolError('Original message popup prefix changed its native camera')
                return {**state, 'camera': current, 'paint': reader(image)}

            measured = CLASSIC.settling.settle(driver, ocr, follow / f'{name}.png', read)
            observation = {'id': name, **measured, **({'input_viewport_point': point} if point else {})}
            if bind and canonical(observation) != canonical(accepted[name]):
                raise ProtocolError(f'Original message action prefix differs at {name}')
            trace.append(observation)
            (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
            return measured['paint']

        def show(image):
            return prefix.map_surface(image, ocr, controls)

        before = observe('before-buttons', show, bind=True)
        with ocr.Image.open(follow / 'before-buttons.png') as frame:
            baseline = frame.convert('RGB')
        turn = prefix.element({'elements': before['display_anchors']}, 'turn-complete-label')['bounds']

        def map_read(image, require_tip=False):
            tip = prefix.verified_m_tooltip(image, ocr, baseline, required=require_tip)
            return prefix.map_surface(image, ocr, controls, tip, baseline, turn)

        def clear(image):
            if prefix.hud_tooltips(image, baseline):
                raise VisionError('Original pointer tooltip overlaps the I sample')
            return show(image)

        point = prefix.click(driver, before['controls']['I']['bounds'])
        prefix.park_pointer(driver)
        alternate = observe('after-I', clear, point, bind=True)
        point = prefix.click(driver, alternate['controls']['M']['bounds'])
        prefix.park_pointer(driver)
        after = observe('after-M', lambda image: map_read(image, require_tip=True), point, bind=True)
        point = prefix.click(driver, after['build_lines']['build-line1']['bounds'])
        popup = observe('build-caption-click', lambda image: prefix.popup_witness(image, ocr), point, bind=True)
        chosen = row_input(popup, spec['action'])
        point = prefix.click(driver, chosen['bounds'])
        prefix.park_pointer(driver)

        def result(image):
            prefix.require_dismissed(image, ocr, popup)
            try:
                view = map_read(image)
            except VisionError:
                return {'surface': 'bunker-city', 'city': city_surface(image, ocr, base)}
            return {'surface': 'map', 'map': view, 'focus': map_focus(image, ocr)}

        observed = observe('action-result', result, point)
        trace[-1]['chosen_row'] = chosen
        if observed['surface'] == 'bunker-city':
            close = prefix.element(observed['city'], 'close-city')
            observed = observe('city-ok-result', result, prefix.click(driver, close['bounds']))
            if observed['surface'] != 'map':
                raise ProtocolError('Original measured city OK did not show a supported map')
        point = prefix.click(driver, observed['map']['controls']['M']['bounds'])
        prefix.park_pointer(driver)
        observe('verify-with-M', lambda image: {'surface': 'map', 'map': map_read(image),
                                                'focus': map_focus(image, ocr)}, point)
        if save.read_bytes() != copied.read_bytes():
            raise ProtocolError('Original message action altered the private save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': [800, 600], 'source': source,
                          'terrain_census': {'tile_count': len(rows), 'fields_sha256': terrain_digest},
                          'accepted_prefix_sha256': sha256(args.prefix_record.read_bytes()).hexdigest(),
                          'action': spec['action'], 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    allowed = probe_request(read_json(CASES))['cases']
    requested = load_request()['cases']
    if not requested or any(case not in allowed for case in requested):
        raise ProtocolError('Expected only the declared original Classic message action cases')
    args.artifacts.mkdir(parents=True, exist_ok=True)
    records, shared_metadata = [], None
    for case in requested:
        folder = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        metadata, record = capture(args, folder, case['input'])
        if shared_metadata is not None and metadata != shared_metadata:
            raise ProtocolError('Original message action cases differ in runtime')
        shared_metadata = metadata
        records.append({'id': case['id'], 'status': 'ok', 'output': record})
    sources = (Path(__file__), CASES, Path(prefix.__file__), prefix.CASES, Path(city.__file__), Path(terrain.__file__))
    adapter = sha256(build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(shared_metadata, contract=requested[0]['algorithm'], adapter_sha256=adapter), records)


if __name__ == '__main__':
    main()
