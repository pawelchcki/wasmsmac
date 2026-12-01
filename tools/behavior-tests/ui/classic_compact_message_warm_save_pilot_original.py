#!/usr/bin/env python3
"""Measure one original Classic M click in the same process after Save OK."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import iter_differences, read_json
from protocol import ProtocolError, canonical, decode_json, load_request, probe_request, write_response
from ui import classic_compact_landmark_save_load_pilot_original as save_route
from ui import classic_compact_message_actions_pilot_original as actions
from ui import classic_compact_message_save_load_pilot_original as persistence
from ui import classic_compact_zoom_to_message_pilot_original as zoom
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'classic-compact-message-warm-save-pilot.json'
prefix, CLASSIC, camera, build, cache = actions.prefix, actions.CLASSIC, actions.camera, actions.build, actions.cache


def require_intact(paint, baseline):
    if not baseline['build_lines'] or paint['build_lines'] != baseline['build_lines']:
        raise VisionError('Original pre-save build announcement differs from the accepted intact baseline')


def accepted_save(path):
    reference, routes = prefix.trace_record(path, persistence.CASES)
    case, = read_json(persistence.CASES)['cases']
    record = routes[case['id']]
    if record['size'] != [800, 600] or record['load_process'] != 'fresh':
        raise ProtocolError('Warm Save requires the accepted original Save and fresh Load archive')
    names = ('before-buttons', 'after-I', 'intact-after-M', 'save-selector',
             'save-field-empty', 'save-path', 'saved-map')
    selected = record['trace'][:len(names)]
    if tuple(step['id'] for step in selected) != names:
        raise ProtocolError('Warm Save archive lacks the exact original pre-Load checkpoints')
    return reference, case['input'], {step['id']: step for step in selected}


def verify_save_checkpoint(expected, actual, folder):
    expected_json, actual_json = canonical(expected), canonical(actual)
    if actual_json == expected_json:
        return
    name = actual['id']
    if name == 'saved-map':
        # Compare the same normalized values used by the acceptance gate.
        # Only the rejected checkpoint's differing fields leave this helper.
        differences = list(iter_differences(decode_json(expected_json), decode_json(actual_json)))
        diagnostic = {'checkpoint': name, 'differences': differences}
        (folder / 'mismatched-checkpoint.json').write_text(canonical(diagnostic) + '\n', encoding='utf-8')
    raise ProtocolError(f'Warm Save differs from the accepted original {name} checkpoint')


def status_mode(paint, intact, saved, information):
    if paint['build_lines'] and paint['build_lines'] == intact['build_lines']:
        return 'verified-build-announcement'
    if paint['status_rows'] and any(paint['status_rows'] == candidate['status_rows']
                                    for candidate in (saved, information)):
        return 'matches-observed-information-paint'
    if not paint['status_rows']:
        return 'no-sampled-text-bands'
    return 'unqualified-status-paint'


def capture(args, folder, spec):
    reference, prior_spec, accepted = actions.accepted_popup(args.prefix_record)
    saved_reference, save_spec, save_prefix = accepted_save(args.save_prefix_record)
    runtime_keys = ('executable_sha256', 'assets_sha256', 'engine_version', 'ocr_version', 'ocr_model_sha256')
    if spec != save_spec or any(saved_reference[key] != reference[key] for key in runtime_keys):
        raise ProtocolError('Warm Save inputs differ from the accepted original environment')
    _, build_spec, source, rng, expected, controls = prefix.boundary(prior_spec)
    _, cache_routes = prefix.trace_record(build.PREFIX, cache.CASES)
    cache_expected = next(iter(cache_routes.values()))
    source_folder, active_folder = (folder / name for name in ('source', 'save-session'))
    for path in (source_folder, active_folder):
        path.mkdir()
    trace = []
    with ExitStack() as cleanup:
        ocr = cleanup.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        if (ocr.version, ocr.model_sha256) != (reference['ocr_version'], reference['ocr_model_sha256']):
            raise ProtocolError('Original message persistence OCR differs from the accepted environment')

        def guard_runtime(metadata):
            if any(metadata[key] != reference[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
                raise ProtocolError('Original message persistence runtime differs from the accepted fixture')

        def session(location):
            driver = cleanup.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, location)))
            guard_runtime(driver.metadata)
            private_saves = driver.executable.parent / 'saves'
            if private_saves.is_symlink():
                raise ProtocolError('Original private save directory must not be a symlink')
            private_saves.mkdir(exist_ok=True)
            return driver, private_saves

        save, stages, count, source_meta = CLASSIC.source_save.source_capture(args, ocr, source_folder, build_spec)
        guard_runtime(source_meta)
        if (count, len(stages)) != (source['launch_checkpoints'], source['save_checkpoints']):
            raise ProtocolError('Original message persistence save prefix differs')
        initial_digest = save_route.digest(save)
        active, private_saves = session(active_folder)
        copied = private_saves / CLASSIC.original_map.FILE
        if copied.exists() or copied.is_symlink():
            raise ProtocolError('Unexpected original source-save copy')
        shutil.copyfile(save, copied)
        mount, host_file, entered = save_route.mapped_destination(active, spec)
        prefix.startup.load_conquer(active, ocr, active_folder)
        cache_trace, cache_rng = cache.route(active, ocr, active_folder, stages[-1]['world'], build_spec)
        if canonical(cache_trace) != canonical(cache_expected['trace']) or canonical(cache_rng) != canonical(cache_expected['rng_fixture']):
            raise ProtocolError('Original message persistence mineral cache differs')
        built = prefix.replay_build(active, ocr, active_folder, build_spec, cache_trace[-1], expected, rng)
        stable = {key: value for key, value in built[-1].items() if key not in ('id', 'locations')}
        tiles = actions.terrain.terrain(active)
        terrain_rows = [[*xy, *values] for xy, values in sorted(tiles.items())]
        terrain_sha = sha256(canonical(terrain_rows).encode()).hexdigest()

        def bind(driver, location):
            memory = cleanup.enter_context(closing(camera.native.ClassicMemory(driver)))

            def observe(name, reader, point=None, accepted_checkpoint=None, expected_camera=None):
                def read(image):
                    # Require a real original UI state before accepting native readback.
                    paint = reader(image)
                    state = prefix.native_state(driver)
                    current = camera.read_camera(memory)
                    if canonical(state['world']) != canonical(stable['world']) or actions.terrain.terrain(driver) != tiles:
                        raise ProtocolError('Original message persistence changed guarded actor or terrain fields')
                    if canonical(state) != canonical(stable):
                        raise ProtocolError('Original pre-save message state differs from the accepted build')
                    if expected_camera is not None and current != expected_camera:
                        raise VisionError('Original pre-save camera differs from the accepted build')
                    return {**state, 'camera': current, 'paint': paint}

                measured = CLASSIC.settling.settle(driver, ocr, location / f'{name}.png', read)
                step = {'id': name, **measured, **({'input_viewport_point': point} if point else {})}
                if accepted_checkpoint is not None:
                    witness = {**step, 'id': accepted_checkpoint}
                    if canonical(witness) != canonical(accepted[accepted_checkpoint]):
                        raise ProtocolError(f'Original message persistence differs at accepted {accepted_checkpoint}')
                if name in save_prefix:
                    verify_save_checkpoint(save_prefix[name], step, folder)
                trace.append(step)
                (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
                return measured['paint']

            return observe

        observe = bind(active, active_folder)
        before = observe('before-buttons', lambda image: prefix.map_surface(image, ocr, controls),
                         accepted_checkpoint='before-buttons')
        initial_camera = trace[-1]['camera']
        with ocr.Image.open(active_folder / 'before-buttons.png') as frame:
            baseline = frame.convert('RGB')
        turn = prefix.element({'elements': before['display_anchors']}, 'turn-complete-label')['bounds']

        def map_read(image, require_tip=False):
            tip = prefix.verified_m_tooltip(image, ocr, baseline, required=require_tip)
            return prefix.map_surface(image, ocr, controls, tip, baseline, turn)

        def after_information(image):
            if prefix.hud_tooltips(image, baseline):
                raise VisionError('Original I sample still has a tooltip')
            return prefix.map_surface(image, ocr, controls)

        point = prefix.click(active, before['controls']['I']['bounds'])
        prefix.park_pointer(active)
        info = observe('after-I', after_information, point, 'after-I', initial_camera)
        point = prefix.click(active, info['controls']['M']['bounds'])
        prefix.park_pointer(active)
        intact = observe('intact-after-M', lambda image: map_read(image, True), point, 'after-M', initial_camera)
        require_intact(intact, before)

        save_route.key(active, 'ctrl+s')
        selector = observe('save-selector', lambda image: save_route.save_layout(image, ocr, CLASSIC.original_map.FILE),
                           expected_camera=initial_camera)
        field_point = prefix.click(active, selector['field']['bounds'])
        save_route.clear_filename(active)
        observe('save-field-empty', lambda image: save_route.save_layout(image, ocr, None),
                field_point, expected_camera=initial_camera)
        save_route.write_input(active, entered)
        typed = observe('save-path', lambda image: save_route.save_layout(image, ocr, entered),
                        expected_camera=initial_camera)
        save_route.guard_destination(mount, host_file, entered, typed['field']['text']['label'])
        point = prefix.click(active, typed['controls']['ok']['bounds'])

        def saved_map(image):
            if host_file.is_symlink() or not host_file.is_file() or not host_file.stat().st_size:
                raise VisionError('Original Save did not write the dedicated private file')
            return map_read(image)

        saved = observe('saved-map', saved_map, point, expected_camera=initial_camera)
        file_digest = save_route.digest(host_file)
        process = active.process
        point = prefix.click(active, saved['controls']['M']['bounds'])
        prefix.park_pointer(active)

        def after_save_m(image):
            paint = map_read(image)
            return {'map': paint, 'focus': actions.map_focus(image, ocr),
                    'status_mode': status_mode(paint, intact, saved, info)}

        after = observe('warm-after-M', after_save_m, point, expected_camera=initial_camera)
        if active.process is not process or process.poll() is not None:
            raise ProtocolError('Original warm Save did not keep its original game process')
        if any(save_route.digest(path) != initial_digest for path in (save, copied)):
            raise ProtocolError('Original warm M changed a source save')
        if save_route.digest(host_file) != file_digest:
            raise ProtocolError('Original warm M changed the private persistence file')
        metadata = dict(active.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': [800, 600], 'source': source,
                          'terrain_census': {'tile_count': len(terrain_rows), 'fields_sha256': terrain_sha},
                          'accepted_im_sha256': save_route.digest(args.prefix_record),
                          'accepted_save_sha256': save_route.digest(args.save_prefix_record),
                          'load_process': None, 'continued_save_process': True,
                          'caption_comparison': zoom.caption_comparison(intact, after['map']), 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    parser.add_argument('--save-prefix-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic warm Save message case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-message-warm-save-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    sources = (Path(__file__), CASES, Path(actions.__file__), Path(prefix.__file__), prefix.CASES,
               Path(save_route.__file__), Path(zoom.__file__), Path(actions.terrain.__file__),
               Path(persistence.__file__), persistence.CASES)
    adapter = sha256(build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
