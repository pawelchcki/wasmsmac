#!/usr/bin/env python3
"""Measure one original Classic M click after dismissing Save with Cancel."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_compact_landmark_save_load_pilot_original as save_route
from ui import classic_compact_message_actions_pilot_original as actions
from ui import classic_compact_message_warm_save_pilot_original as warm
from ui import classic_compact_zoom_to_message_pilot_original as zoom
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'classic-compact-message-save-cancel-pilot.json'
prefix, CLASSIC, camera, build, cache = actions.prefix, actions.CLASSIC, actions.camera, actions.build, actions.cache


WARM_RECORD = Path(__file__).with_name('observations') / 'smac-gog-classic-compact-message-warm-save.json'
WARM_SHA256 = '2859a59095b67bd5144736534308b29d5b3d0ea82e54812ebf40c9a800dec7b2'


def accepted_selector():
    if save_route.digest(WARM_RECORD) != WARM_SHA256:
        raise ProtocolError('Save Cancel requires the accepted original warm Save archive')
    reference, routes = prefix.trace_record(WARM_RECORD, warm.CASES)
    case, = read_json(warm.CASES)['cases']
    record = routes[case['id']]
    names = ('before-buttons', 'after-I', 'intact-after-M', 'save-selector')
    replay = record['trace'][:len(names)]
    if tuple(step['id'] for step in replay) != names:
        raise ProtocolError('Save Cancel archive lacks the accepted selector prefix')
    return reference, {step['id']: step for step in replay}


def save_inventory(directory):
    if directory.is_symlink() or not directory.is_dir():
        raise ProtocolError('Original private save directory is unavailable or linked')
    files = {}
    for path in sorted(directory.rglob('*')):
        if path.is_symlink():
            raise ProtocolError('Original private save set contains a link')
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = save_route.digest(path)
    return files


def verify_inventory(directory, expected):
    if save_inventory(directory) != expected:
        raise ProtocolError('Original Save Cancel changed the private save byte set')


def cancel_face(selector):
    face = selector['controls']['cancel']
    if face['label'] != 'CANCEL':
        raise VisionError('Original Save selector has no verified Cancel face')
    return face


def require_selector_closed(image, ocr, selector):
    for key, search in (('ok', (249, 316, 401, 344)), ('cancel', (401, 316, 552, 344))):
        try:
            live = save_route.compact.SETUP.button(image, ocr, search)
        except VisionError:
            continue
        if live['label'] == selector['controls'][key]['label']:
            raise VisionError('Original Save selector footer still paints over the map')

def qualify_cancelled_map(paint):
    visible_map = paint['map']
    if visible_map['build_lines'] is not None:
        raise VisionError('Original first cancelled map already verifies the Bunker build caption')
    return {'save_selector_closed': True, 'build_lines': None, 'm_control': visible_map['controls']['M']}


def capture(args, folder, spec):
    reference, prior_spec, accepted = actions.accepted_popup(args.prefix_record)
    saved_reference, save_prefix = accepted_selector()
    if spec != {'viewport': [800, 600], 'action': 'CANCEL'}:
        raise ProtocolError('Expected the physical 800×600 Save Cancel input')
    runtime_keys = ('executable_sha256', 'assets_sha256', 'engine_version', 'ocr_version', 'ocr_model_sha256')
    if any(saved_reference[key] != reference[key] for key in runtime_keys):
        raise ProtocolError('Save Cancel inputs differ from the accepted original environment')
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

            def observe(name, reader, point=None, accepted_checkpoint=None, expected_camera=None, qualify=None):
                full_sample = None

                def read(image):
                    nonlocal full_sample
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
                    full_sample = paint
                    return {**state, 'camera': current, 'paint': qualify(paint) if qualify else paint}

                measured = CLASSIC.settling.settle(driver, ocr, location / f'{name}.png', read)
                step = {'id': name, **measured, **({'input_viewport_point': point} if point else {})}
                if qualify is not None:
                    private = {**step, 'paint': full_sample}
                    (folder / f'{name}-full-paint.json').write_text(canonical(private) + '\n', encoding='utf-8')
                if accepted_checkpoint is not None:
                    witness = {**step, 'id': accepted_checkpoint}
                    if canonical(witness) != canonical(accepted[accepted_checkpoint]):
                        raise ProtocolError(f'Original message persistence differs at accepted {accepted_checkpoint}')
                if name in save_prefix and canonical(step) != canonical(save_prefix[name]):
                    raise ProtocolError(f'Original Save Cancel differs from the accepted {name} checkpoint')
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
        warm.require_intact(intact, before)
        private_before = save_inventory(private_saves)

        save_route.key(active, 'ctrl+s')
        selector = observe('save-selector', lambda image: save_route.save_layout(image, ocr, CLASSIC.original_map.FILE),
                           expected_camera=initial_camera)
        trace[-1]['input_key'] = 'ctrl+s'
        verify_inventory(private_saves, private_before)
        chosen = cancel_face(selector)
        process = active.process
        point = prefix.click(active, chosen['bounds'])
        prefix.park_pointer(active)

        def returned_map(image):
            require_selector_closed(image, ocr, selector)
            return {'map': map_read(image), 'focus': actions.map_focus(image, ocr)}

        cancelled = observe('cancelled-map', returned_map, point, expected_camera=initial_camera,
                            qualify=qualify_cancelled_map)
        trace[-1]['clicked_control'] = 'CANCEL'
        trace[-1]['clicked_control_bounds'] = chosen['bounds']
        verify_inventory(private_saves, private_before)
        point = prefix.click(active, cancelled['m_control']['bounds'])
        prefix.park_pointer(active)
        after = observe('cancel-after-M', returned_map, point, expected_camera=initial_camera)
        trace[-1]['clicked_control'] = 'M'
        trace[-1]['clicked_control_bounds'] = cancelled['m_control']['bounds']
        verify_inventory(private_saves, private_before)
        if active.process is not process or process.poll() is not None:
            raise ProtocolError('Original Save Cancel did not keep its original game process')
        if any(save_route.digest(path) != initial_digest for path in (save, copied)):
            raise ProtocolError('Original Save Cancel changed a source save')
        (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
        metadata = dict(active.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
                          'source': source, 'terrain_census': {'tile_count': len(terrain_rows), 'fields_sha256': terrain_sha},
                          'accepted_im_sha256': save_route.digest(args.prefix_record), 'accepted_warm_sha256': WARM_SHA256,
                          'private_save_set': {'relative_files': sorted(private_before), 'bytes_unchanged': True},
                          'continued_save_process': True, 'trace': trace,
                          'caption_comparison': {
                              'cancel-after-M': zoom.caption_comparison(intact, after['map']),
                          }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic Save Cancel message case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-message-save-cancel-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    sources = (Path(__file__), CASES, Path(actions.__file__), Path(prefix.__file__), prefix.CASES,
               Path(save_route.__file__), Path(zoom.__file__), Path(actions.terrain.__file__),
               Path(warm.__file__), warm.CASES, WARM_RECORD)
    adapter = sha256(build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
