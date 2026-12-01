#!/usr/bin/env python3
"""Measure the original compact Classic overwrite warning and explicit refusal."""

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
from ui import classic_compact_drone_riot_continue_pilot_original as guide
from ui import classic_save_overwrite_original as overwrite
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'classic-compact-save-overwrite-refusal-pilot.json'
prefix, CLASSIC, camera, build, cache = actions.prefix, actions.CLASSIC, actions.camera, actions.build, actions.cache


WARM_RECORD = Path(__file__).with_name('observations') / 'smac-gog-classic-compact-message-warm-save.json'
WARNING_SEARCH = (48, 32, 752, 396)


def accepted_warm():
    reference, routes = prefix.trace_record(WARM_RECORD, warm.CASES)
    case, = read_json(warm.CASES)['cases']
    record = routes[case['id']]
    if record['size'] != [800, 600] or not record['continued_save_process']:
        raise ProtocolError('Overwrite refusal requires the accepted Classic warm Save trace')
    names = ('before-buttons', 'after-I', 'intact-after-M', 'save-selector', 'save-field-empty', 'save-path')
    checkpoints = record['trace'][:len(names)]
    if tuple(step['id'] for step in checkpoints) != names:
        raise ProtocolError('Original warm Save archive lacks the exact prefix through submitted path')
    return reference, case['input'], {step['id']: step for step in checkpoints}


def qualified_seed_map(paint):
    return {'surface': 'map', 'controls': paint['controls'], 'dedicated_seed_verified': True}


def qualify_reopened_save(selector):
    field = selector['field']
    prefill = field['prefill']
    blue = prefill['blue_paint']
    if prefill['path_identity'] != 'unresolved' or blue is None:
        return selector
    known_reading = (blue['reading'] == 'unavailable' and 'text' not in blue
                     or blue['reading'] == 'ocr-consensus' and blue.get('text') == 'REEF.SAY')
    if not known_reading:
        return selector
    stable_blue = {key: value for key, value in blue.items() if key not in ('mask_sha256', 'reading', 'text')}
    return {**selector, 'field': {**field, 'prefill': {**prefill, 'blue_paint': stable_blue}}}


def qualify_refusal_return(paint):
    if paint['surface'] != 'save-selector':
        return paint
    selector = paint['selector']
    field = selector['field']
    prefill = field['prefill']
    blue = prefill['blue_paint']
    if (prefill['path_identity'] != 'unresolved' or blue is None or blue['reading'] != 'unavailable'
            or blue['bounds'] != [250, 294, 550, 314] or 'text' in blue or 'mask_sha256' not in blue):
        return paint
    stable_blue = {key: value for key, value in blue.items() if key != 'mask_sha256'}
    return {**paint, 'selector': {**selector, 'field': {
        **field,
        'prefill': {**prefill, 'blue_paint': stable_blue},
    }}}


def guard_existing(mapping, path, digest):
    if (not mapping.is_symlink() or mapping.resolve() != path.parent or path.is_symlink()
            or not path.is_file() or save_route.digest(path) != digest):
        raise ProtocolError('Dedicated original save no longer has the verified bytes and mapping')


def refusal_face(controls):
    labels = [entry['glyph']['text'] if entry['glyph'] else None for entry in controls]
    if labels not in (['OK', 'CANCEL'], ['YES', 'NO']):
        raise VisionError('Original warning does not expose one affirmative and one refusal')
    positive, negative = controls
    left, right = positive['bounds'], negative['bounds']
    if not (left[2] <= right[0] and abs(left[1] - right[1]) <= 2 and abs(left[3] - right[3]) <= 2):
        raise VisionError('Original warning buttons do not measure separate aligned faces')
    return negative


def warning_paint(image, baseline, ocr, basename, entered):
    palette = overwrite.editor
    frame = overwrite.stock.paint.shell(image, baseline, WARNING_SEARCH)
    left, top, right, bottom = frame
    rows = prefix.lines(image, ocr, (left + 4, top + 2, right - 4, bottom - 2), {palette.BLUE})
    titles = [row for row in rows if row['label'] == 'WARNING']
    permitted = {f'{name} ALREADY EXISTS. OVERWRITE?' for name in (basename, entered)}
    prompts = [row for row in rows if row['label'] in permitted]
    if len(titles) != 1 or len(prompts) != 1 or titles[0]['bounds'][3] > prompts[0]['bounds'][1]:
        raise VisionError('Original compact warning does not verify its title and same-file overwrite prompt')
    y = prompts[0]['bounds'][3]
    controls = guide.read_controls(image, ocr, (left, y, right, min(bottom, y + 74)), palette)
    refused = refusal_face(controls)
    return {'measured_shell': frame, 'title': titles[0], 'prompt': prompts[0], 'controls': controls,
            'refusal': refused}


def live_save_shell(image, ocr):
    files = save_route.files.files
    field = files.bounds(image, (248, 292, 552, 316), {files.BLUE})
    controls = {key: prefix.compact.button(image, ocr, search) for key, search in (
        ('ok', (249, 316, 401, 344)), ('cancel', (401, 316, 552, 344)))}
    if [control['label'] for control in controls.values()] != ['OK', 'CANCEL']:
        raise VisionError('Original reopened Save footer is unresolved')
    file_list = files.bounds(image, (245, 2, 554, 292), {files.NAVY})
    if file_list[2] - file_list[0] < 200 or file_list[3] - file_list[1] < 100:
        raise VisionError('Original reopened Save lacks a measured file list')
    icons = CLASSIC.saved.stock.files.ICONS
    icon_ink = files.bounds(image, (249, 3, 270, 289), icons)
    if not (file_list[0] <= icon_ink[0] < icon_ink[2] <= file_list[2]
            and file_list[1] <= icon_ink[1] < icon_ink[3] <= file_list[3]):
        raise VisionError('Original reopened Save list icons lie outside their list')
    return {'field': {'bounds': field}, 'controls': controls,
            'file_list_bounds': file_list, 'list_icon_ink_bounds': icon_ink}


def repeat_selector(image, ocr):
    shell = live_save_shell(image, ocr)
    files = save_route.files.files
    ink = guide.glyph_measurement(image, ocr, (250, 294, 550, 316), {files.BLUE})
    shell['field']['prefill'] = {'path_identity': 'unresolved', 'blue_paint': ink}
    return shell


def clear_reopened_field(driver, field):
    point = prefix.click(driver, field['bounds'])
    # Bounded ordinary input. The measured empty-field guard, not an OCR
    # character count, determines whether replacement can proceed.
    save_route.key(driver, 'End', *(['BackSpace'] * 32))
    return point


def capture(args, folder, spec):
    reference, prior_spec, accepted = actions.accepted_popup(args.prefix_record)
    saved_reference, save_spec, save_prefix = accepted_warm()
    runtime_keys = ('executable_sha256', 'assets_sha256', 'engine_version', 'ocr_version', 'ocr_model_sha256')
    if spec != save_spec or any(saved_reference[key] != reference[key] for key in runtime_keys):
        raise ProtocolError('Overwrite refusal inputs differ from the accepted original environment')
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

            def observe(name, reader, *, point=None, accepted_checkpoint=None, expected_camera=None,
                        qualify_seed=False):
                full_paint = None

                def read(image):
                    nonlocal full_paint
                    # Require a real original UI state before accepting native readback.
                    full_paint = reader(image)
                    paint = qualified_seed_map(full_paint) if qualify_seed else full_paint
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
                if qualify_seed:
                    (folder / 'saved-map-full-paint.json').write_text(
                        canonical({**step, 'paint': full_paint}) + '\n', encoding='utf-8')
                if accepted_checkpoint is not None:
                    witness = {**step, 'id': accepted_checkpoint}
                    if canonical(witness) != canonical(accepted[accepted_checkpoint]):
                        raise ProtocolError(f'Original message persistence differs at accepted {accepted_checkpoint}')
                if name in save_prefix and canonical(step) != canonical(save_prefix[name]):
                    raise ProtocolError(f'Original overwrite refusal differs from accepted {name}')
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
            guard_existing(mount, host_file, file_digest)
            return paint

        observe('saved-map', saved_map, point=point, expected_camera=initial_camera, qualify_seed=True)
        hash_path = folder / 'private-save-hashes.json'
        hash_path.write_text(canonical({'before_refusal': file_digest}) + '\n', encoding='utf-8')
        guard_existing(mount, host_file, file_digest)
        process = active.process
        save_route.key(active, 'ctrl+s')
        reopened = observe('reopened-save', lambda image: repeat_selector(image, ocr),
                           expected_camera=initial_camera)
        (folder / 'reopened-save-full-paint.json').write_text(canonical(trace[-1]) + '\n', encoding='utf-8')
        trace[-1] = {**trace[-1], 'paint': qualify_reopened_save(reopened)}
        (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n', encoding='utf-8')
        field_point = clear_reopened_field(active, reopened['field'])

        def second_layout(image, expected):
            shell = live_save_shell(image, ocr)
            bounds = shell['field']['bounds']
            text = (save_route.empty_filename(image, bounds, save_route.files.files) if expected is None
                    else save_route.private_path_paint(image, ocr, bounds, expected))
            shell['field']['text'] = text
            return shell

        observe('second-field-empty', lambda image: second_layout(image, None),
                point=field_point, expected_camera=initial_camera)
        save_route.write_input(active, entered)
        second = observe('second-save-path', lambda image: second_layout(image, entered),
                         expected_camera=initial_camera)
        if second['field']['text']['label'] != entered:
            raise ProtocolError('Original second Save path differs from the dedicated file')
        guard_existing(mount, host_file, file_digest)
        with ocr.Image.open(active_folder / 'second-save-path.png') as frame:
            before_warning = frame.convert('RGB')
        point = prefix.click(active, second['controls']['ok']['bounds'])

        def read_warning(image):
            guard_existing(mount, host_file, file_digest)
            return warning_paint(image, before_warning, ocr, spec['filename'], entered)

        warning = observe('overwrite-warning', read_warning, point=point, expected_camera=initial_camera)
        refusal = refusal_face(warning['controls'])
        point = prefix.click(active, refusal['bounds'])

        def after_refusal(image):
            guard_existing(mount, host_file, file_digest)
            bounds = warning['title']['bounds']
            try:
                prefix.compact.text(image, ocr, bounds, {overwrite.editor.BLUE}, 'WARNING')
            except VisionError:
                pass
            else:
                raise VisionError('Original overwrite warning remains visible')
            try:
                selector = repeat_selector(image, ocr)
            except VisionError:
                pass
            else:
                return {'surface': 'save-selector', 'selector': selector}
            for label, scope in (('OK', (249, 316, 401, 344)), ('CANCEL', (401, 316, 552, 344))):
                try:
                    button = prefix.compact.button(image, ocr, scope)
                except VisionError:
                    continue
                if button['label'] == label:
                    raise VisionError('Original Save selector footer remains but its return mode is unresolved')
            return {'surface': 'map', 'map': map_read(image), 'focus': actions.map_focus(image, ocr)}

        observe('refusal-return', after_refusal, point=point, expected_camera=initial_camera)
        trace[-1]['refusal_control'] = refusal
        (folder / 'refusal-return-full-paint.json').write_text(canonical(trace[-1]) + '\n', encoding='utf-8')
        trace[-1] = {**trace[-1], 'paint': qualify_refusal_return(trace[-1]['paint'])}
        (folder / 'settled-prefix.json').write_text(canonical(trace) + '\n')
        guard_existing(mount, host_file, file_digest)
        hash_path.write_text(canonical({'before_refusal': file_digest,
                                        'after_refusal': save_route.digest(host_file)}) + '\n', encoding='utf-8')
        if active.process is not process or process.poll() is not None:
            raise ProtocolError('Original overwrite refusal changed the active process')
        if any(save_route.digest(path) != initial_digest for path in (save, copied)):
            raise ProtocolError('Original overwrite refusal changed a source save')
        metadata = dict(active.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        return metadata, {'space': CLASSIC.controls.spatial.VIEWPORT_SPACE, 'size': [800, 600], 'source': source,
                          'terrain_census': {'tile_count': len(terrain_rows), 'fields_sha256': terrain_sha},
                          'accepted_im_sha256': save_route.digest(args.prefix_record),
                          'accepted_warm_sha256': save_route.digest(WARM_RECORD),
                          'dedicated_save_bytes_unchanged': True, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', required=True, type=Path)
    parser.add_argument('--wine', required=True, type=Path)
    parser.add_argument('--prefix-record', required=True, type=Path)
    parser.add_argument('--artifacts', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected only the declared original Classic overwrite refusal case')
    case, = suite['cases']
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='classic-compact-overwrite-refusal-', dir=args.artifacts))
    metadata, output = capture(args, folder, case['input'])
    sources = (Path(__file__), CASES, Path(actions.__file__), Path(prefix.__file__), prefix.CASES,
               Path(save_route.__file__), Path(guide.__file__), Path(actions.terrain.__file__),
               Path(overwrite.__file__), WARM_RECORD, warm.CASES)
    adapter = sha256(build.fingerprint().encode() + b''.join(path.read_bytes() for path in sources)).hexdigest()
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=adapter),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
