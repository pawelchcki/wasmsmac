#!/usr/bin/env python3
"""Measure Classic overwrite acceptance and independent fresh Load camera readback."""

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
from ui import classic_compact_save_overwrite_refusal_pilot_original as refusal_route
from ui import classic_compact_message_save_load_pilot_original as persistence
from ui import classic_compact_message_save_cancel_pilot_original as cancel_route
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'classic-compact-save-overwrite-acceptance-pilot.json'
prefix, CLASSIC, camera, build, cache = actions.prefix, actions.CLASSIC, actions.camera, actions.build, actions.cache


REFUSAL_RECORD = Path(__file__).with_name('observations') / 'smac-gog-classic-compact-save-overwrite-refusal.json'
REFUSAL_SHA256 = 'eb6b11f61e490e7b2e62c286ece7093ce1ad6079617dfcb2a4dfec02b2b01ab4'


def refusal_witness():
    if save_route.digest(REFUSAL_RECORD) != REFUSAL_SHA256:
        raise ProtocolError('Overwrite acceptance requires the exact accepted refusal archive')
    reference, routes = prefix.trace_record(REFUSAL_RECORD, refusal_route.CASES)
    case, = read_json(refusal_route.CASES)['cases']
    record = routes[case['id']]
    if record['size'] != [800, 600] or not record['dedicated_save_bytes_unchanged']:
        raise ProtocolError('Accepted original refusal archive does not bind the private-file guard')
    points = {point['id']: point for point in record['trace']}
    return reference, case['input'], points


def zoom_witness(before, after):
    return (before['zoom_factor'] == 0 and before['pixels_per_tile_xy'] == [96, 48]
            and after['zoom_factor'] == 2 and after['pixels_per_tile_xy'] == [112, 56]
            and after['pixels_per_half_tile_xy'] == [56, 28]
            and after['target_tile_xy'] == before['target_tile_xy'])


def affirmative_face(warning, frozen, entered):
    if entered != save_route.PRIVATE_FILENAME or warning['prompt']['label'] != f'{entered} ALREADY EXISTS. OVERWRITE?':
        raise ProtocolError('Overwrite warning does not identify the exact owned absolute target')
    for key in ('title', 'prompt', 'controls', 'refusal'):
        if warning[key] != frozen[key]:
            raise VisionError(f'Original overwrite warning differs from the accepted {key}')
    negative = refusal_route.refusal_face(warning['controls'])
    positive = warning['controls'][0]
    if positive['glyph']['text'] != 'OK' or negative['glyph']['text'] != 'CANCEL':
        raise VisionError('Original warning lacks the exact distinct OK/Cancel controls')
    return positive


def fresh_camera_result(seed, changed, loaded):
    if loaded == changed:
        return 'matches-second-camera'
    if loaded == seed:
        return 'matches-first-camera'
    return 'different-camera'


def capture(args, folder, spec):
    reference, prior_spec, accepted = actions.accepted_popup(args.prefix_record)
    saved_reference, save_spec, frozen_refusal = refusal_witness()
    save_prefix = {key: frozen_refusal[key] for key in ('before-buttons', 'after-I', 'intact-after-M',
                                                         'save-selector', 'save-field-empty', 'save-path',
                                                         'saved-map')}
    runtime_keys = ('executable_sha256', 'assets_sha256', 'engine_version', 'ocr_version', 'ocr_model_sha256')
    if spec != save_spec or any(saved_reference[key] != reference[key] for key in runtime_keys):
        raise ProtocolError('Overwrite refusal inputs differ from the accepted original environment')
    _, build_spec, source, rng, expected, controls = prefix.boundary(prior_spec)
    _, cache_routes = prefix.trace_record(build.PREFIX, cache.CASES)
    cache_expected = next(iter(cache_routes.values()))
    source_folder, active_folder, fresh_folder = (folder / name for name in ('source', 'save-session', 'fresh-session'))
    for path in (source_folder, active_folder, fresh_folder):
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

        def bind(driver, location, fresh=False):
            memory = cleanup.enter_context(closing(camera.native.ClassicMemory(driver)))

            def observe(name, reader, *, point=None, accepted_checkpoint=None, expected_camera=None,
                        qualify_seed=False):
                full_paint = None

                def read(image):
                    nonlocal full_paint
                    # Require a real original UI state before accepting native readback.
                    full_paint = reader(image)
                    paint = refusal_route.qualified_seed_map(full_paint) if qualify_seed else full_paint
                    state = prefix.native_state(driver)
                    current = camera.read_camera(memory)
                    if canonical(state['world']) != canonical(stable['world']) or actions.terrain.terrain(driver) != tiles:
                        raise ProtocolError('Original message persistence changed guarded actor or terrain fields')
                    if not fresh and canonical(state) != canonical(stable):
                        raise ProtocolError('Original pre-save message state differs from the accepted build')
                    if expected_camera is not None and current != expected_camera:
                        raise VisionError('Original pre-save camera differs from the accepted build')
                    return {**state, 'camera': current, 'paint': paint}

                measured = CLASSIC.settling.settle(driver, ocr, location / f'{name}.png', read)
                step = {'id': name, **measured, **({'input_viewport_point': point} if point else {})}
                if qualify_seed:
                    (folder / f'{name}-full-paint.json').write_text(
                        canonical({**step, 'paint': full_paint}) + '\n', encoding='utf-8')
                if accepted_checkpoint is not None:
                    witness = {**step, 'id': accepted_checkpoint}
                    if canonical(witness) != canonical(accepted[accepted_checkpoint]):
                        raise ProtocolError(f'Original message persistence differs at accepted {accepted_checkpoint}')
                if name in save_prefix and canonical(step) != canonical(save_prefix[name]):
                    raise ProtocolError(f'Original overwrite acceptance differs from accepted {name}')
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
        info = observe('after-I', after_information, point=point,
                       accepted_checkpoint='after-I', expected_camera=initial_camera)
        point = prefix.click(active, info['controls']['M']['bounds'])
        prefix.park_pointer(active)
        intact = observe('intact-after-M', lambda image: map_read(image, True), point=point,
                         accepted_checkpoint='after-M', expected_camera=initial_camera)
        warm.require_intact(intact, before)

        save_route.key(active, 'ctrl+s')
        selector = observe('save-selector', lambda image: save_route.save_layout(image, ocr, CLASSIC.original_map.FILE),
                           expected_camera=initial_camera)
        field_point = prefix.click(active, selector['field']['bounds'])
        save_route.clear_filename(active)
        observe('save-field-empty', lambda image: save_route.save_layout(image, ocr, None),
                point=field_point, expected_camera=initial_camera)
        save_route.write_input(active, entered)
        typed = observe('save-path', lambda image: save_route.save_layout(image, ocr, entered),
                        expected_camera=initial_camera)
        save_route.guard_destination(mount, host_file, entered, typed['field']['text']['label'])
        point = prefix.click(active, typed['controls']['ok']['bounds'])

        file_digest = None

        def saved_map(image):
            nonlocal file_digest
            if host_file.is_symlink() or not host_file.is_file() or not host_file.stat().st_size:
                raise VisionError('Original Save did not write the dedicated private file')
            for label, scope in (('OK', (249, 316, 401, 344)), ('CANCEL', (401, 316, 552, 344))):
                try:
                    visible = prefix.compact.button(image, ocr, scope)
                except VisionError:
                    continue
                if visible['label'] == label:
                    raise VisionError('Original first Save selector still paints over the map')
            paint = map_read(image)
            if file_digest is None:
                file_digest = save_route.digest(host_file)
            refusal_route.guard_existing(mount, host_file, file_digest)
            return paint

        observe('saved-map', saved_map, point=point, expected_camera=initial_camera, qualify_seed=True)
        hash_path = folder / 'private-save-hashes.json'
        hash_path.write_text(canonical({'before_refusal': file_digest}) + '\n', encoding='utf-8')
        refusal_route.guard_existing(mount, host_file, file_digest)
        process = active.process
        # The frozen Classic camera recorder supplies Z and both scale
        # witnesses. Retain the actual new camera origin and target readback.
        CLASSIC.saved.press(active, ['z'], CLASSIC.original_map.FILE)
        observe('zoomed-before-overwrite', map_read)
        changed_camera = trace[-1]['camera']
        trace[-1]['input_key'] = 'z'
        if not zoom_witness(initial_camera, changed_camera):
            raise ProtocolError('Original Z did not produce the independently witnessed native zoom change')

        save_route.key(active, 'ctrl+s')
        reopened = observe('reopened-save', lambda image: refusal_route.repeat_selector(image, ocr),
                           expected_camera=changed_camera)
        (folder / 'reopened-save-full-paint.json').write_text(canonical(trace[-1]) + '\n', encoding='utf-8')
        trace[-1] = {**trace[-1], 'paint': refusal_route.qualify_reopened_save(reopened)}
        field_point = refusal_route.clear_reopened_field(active, reopened['field'])

        def second_layout(image, expected):
            shell = refusal_route.live_save_shell(image, ocr)
            bounds = shell['field']['bounds']
            text = (save_route.empty_filename(image, bounds, save_route.files.files) if expected is None
                    else save_route.private_path_paint(image, ocr, bounds, expected))
            shell['field']['text'] = text
            return shell

        observe('second-field-empty', lambda image: second_layout(image, None),
                point=field_point, expected_camera=changed_camera)
        save_route.write_input(active, entered)
        second = observe('second-save-path', lambda image: second_layout(image, entered),
                         expected_camera=changed_camera)
        if (second['field']['text']['label'] != entered or entered != save_route.PRIVATE_FILENAME
                or second != frozen_refusal['second-save-path']['paint']):
            raise ProtocolError('Original second Save path or footer differs from the accepted dedicated submit')
        left, top, right, bottom = second['controls']['ok']['bounds']
        submit_point = [(left + right) // 2, (top + bottom) // 2]
        if submit_point != frozen_refusal['overwrite-warning']['input_viewport_point']:
            raise ProtocolError('Original second Save input differs from the accepted selector submit')
        refusal_route.guard_existing(mount, host_file, file_digest)
        with ocr.Image.open(active_folder / 'second-save-path.png') as frame:
            before_warning = frame.convert('RGB')
        point = prefix.click(active, second['controls']['ok']['bounds'])

        def read_warning(image):
            refusal_route.guard_existing(mount, host_file, file_digest)
            return refusal_route.warning_paint(image, before_warning, ocr, spec['filename'], entered)

        warning = observe('overwrite-warning', read_warning, point=point, expected_camera=changed_camera)
        approval = affirmative_face(warning, frozen_refusal['overwrite-warning']['paint'], entered)
        refusal_route.guard_existing(mount, host_file, file_digest)
        point = prefix.click(active, approval['bounds'])

        def overwritten_map(image):
            if (not mount.is_symlink() or mount.resolve() != host_file.parent or host_file.is_symlink()
                    or not host_file.is_file() or host_file.stat().st_size == 0):
                raise ProtocolError('Original overwrite no longer has a regular owned save')
            cancel_route.require_selector_closed(image, ocr, second)
            try:
                prefix.compact.text(image, ocr, warning['title']['bounds'], {refusal_route.overwrite.editor.BLUE}, 'WARNING')
            except VisionError:
                return map_read(image)
            raise VisionError('Original overwrite warning remains visible')

        observe('overwrite-return', overwritten_map, point=point, expected_camera=changed_camera, qualify_seed=True)
        trace[-1]['accepted_control'] = approval
        overwritten_digest = save_route.digest(host_file)
        refusal_route.guard_existing(mount, host_file, overwritten_digest)
        hash_path.write_text(canonical({'first_save': file_digest, 'second_save': overwritten_digest}) + '\n',
                             encoding='utf-8')
        if active.process is not process or process.poll() is not None:
            raise ProtocolError('Original overwrite did not stay in the saving process')

        fresh, fresh_saves = session(fresh_folder)
        candidate = fresh_saves / spec['filename']
        if candidate.is_symlink() or any(path.is_file() for path in fresh_saves.iterdir()):
            raise ProtocolError('Original fresh Load directory already contains a save')
        shutil.copyfile(host_file, candidate)
        persistence.check_unique_save(candidate, overwritten_digest)
        CLASSIC.viewport.start(fresh)
        centers = CLASSIC.viewport.classic.MAIN_CENTERS
        CLASSIC.viewport.settled(fresh, ocr, fresh_folder / 'title.png', centers, 'START GAME', 0)
        for _ in range(3):
            fresh.key('ArrowDown')
        CLASSIC.viewport.settled(fresh, ocr, fresh_folder / 'title-load-focused.png', centers, 'START GAME', 3)
        fresh.key('Enter')
        load = CLASSIC.settling.settle(fresh, ocr, fresh_folder / 'load-selector.png',
            lambda image: save_route.load_landmark_view(image, ocr, spec['filename']))
        persistence.check_unique_save(candidate, overwritten_digest)
        point = prefix.click(fresh, load['controls']['ok']['bounds'])
        trace.append({'id': 'fresh-load-selector', 'paint': load, 'input_viewport_point': point})
        observe_fresh = bind(fresh, fresh_folder, fresh=True)
        observe_fresh('fresh-loaded-map', lambda image: {'map': map_read(image),
                                                        'focus': actions.map_focus(image, ocr)})
        loaded_camera = trace[-1]['camera']
        if any(save_route.digest(path) != initial_digest for path in (save, copied)):
            raise ProtocolError('Original overwrite acceptance changed a source save')
        if any(save_route.digest(path) != overwritten_digest for path in (host_file, candidate)):
            raise ProtocolError('Original fresh Load changed the accepted target save')
        metadata = dict(fresh.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': [800, 600], 'source': source,
                          'terrain_census': {'tile_count': len(terrain_rows), 'fields_sha256': terrain_sha},
                          'accepted_im_sha256': save_route.digest(args.prefix_record), 'refusal_sha256': REFUSAL_SHA256,
                          'dedicated_save_bytes_changed': file_digest != overwritten_digest, 'trace': trace,
                          'fresh_load_camera_result': fresh_camera_result(initial_camera, changed_camera, loaded_camera)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic overwrite acceptance case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-overwrite-acceptance-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    sources = (Path(__file__), CASES, Path(actions.__file__), Path(prefix.__file__), prefix.CASES,
               Path(save_route.__file__), Path(refusal_route.__file__), refusal_route.CASES, REFUSAL_RECORD,
               Path(persistence.__file__), Path(cancel_route.__file__), Path(actions.terrain.__file__))
    adapter = sha256(build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
