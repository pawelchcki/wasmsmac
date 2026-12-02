#!/usr/bin/env python3
"""Measure original full waiting queue through protected Save and a cold original Load."""

import argparse
import os
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_capital_queue_middle_original as middle
from state_trace import workshop_t1180_capital_queue_capacity_original as capacity
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-capital-queue-save'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
CONFIRM_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-capital-queue-middle.json'
TARGET = Path('/tmp/q/QUEUE8.SAV')
TYPED = r'Z:\tmp\q\QUEUE8.SAV'
SIZE = [1024, 768]
waiting, prior, dome, pair = capacity.waiting, capacity.prior, capacity.dome, capacity.pair
original, campaign, require, protected = capacity.original, capacity.campaign, capacity.require, capacity.protected
TRANCE, PREFIX_END = capacity.TRANCE, capacity.PREFIX_END


def fingerprint():
    digest = sha256(middle.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, CONFIRM_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, prefix, full_prefix = middle.accepted(spec)
    archived = read_json(CONFIRM_ARCHIVE)
    require(spec['new_filename'] == TARGET.name and campaign.digest(CONFIRM_ARCHIVE) == spec['full_confirm_archive_sha256'] and
            archived['repeat'] == 2 and archived['reference']['adapter_sha256'] == middle.fingerprint(),
            'Original Save requires the exact full-queue confirmation archive')
    accepted_confirm = validate_observations(archived, read_json(middle.CASES))[spec['full_confirm_case']]
    return source_spec, titles, prefix, full_prefix, accepted_confirm


def cursor(driver):
    raw = subprocess.check_output(['xdotool', 'getmouselocation', '--shell'], env=driver.env, stderr=driver.log,
                                  text=True, timeout=10).splitlines()
    reported = dict(line.split('=', 1) for line in raw)
    point = [int(reported['X']), int(reported['Y'])]
    require(all(0 <= value < size for value, size in zip(point, SIZE, strict=True)), 'Original desktop pointer is outside its viewport')
    return point


def mark_map(row, vision, driver):
    row['system_cursor_viewport_point'] = cursor(driver)
    row['native_map_cursor'] = vision.worlds[row['id']]['active_selection']
    return row


def selector_rows(image, filename, selected_file):
    paint = capacity.paint
    group = [paint.element('file-list', 'list', 'Visible file list',
                           paint.bounds(image, (357, 182, 666, 475), {paint.NAVY}), 'painted-fill')]
    for index, (identity, label, y) in enumerate((('parent-row', '..', 186), ('file-row', filename, 208))):
        selected = image.getpixel((650, y + 7)) in paint.SELECTED_FILL
        if selected != (index == int(selected_file)):
            raise VisionError('Original file selector row focus differs')
        palette = paint.NAVY if selected else paint.BLUE
        icon = paint.bounds(image, (363, y - 1, 381, y + 17), paint.ICON)
        ink = paint.bounds(image, (382, y + 1, 489, y + 16), {palette})
        bounds = paint.bounds(image, (355, y - 3, 666, y + 19), paint.SELECTED_FILL) if selected else paint.union([icon, ink])
        group.extend((paint.element(identity, 'option', label, bounds,
                                    'painted-highlight' if selected else 'visible-content-union', 'file-list', selected=selected),
                      paint.element(f'{identity}-icon', 'image', label, icon, 'painted-icon', identity),
                      paint.element(f'{identity}-label', 'text', label, ink, 'glyph-pixels', identity)))
    return group


def save_paint(image, backdrop, vision, named):
    paint = capacity.paint
    overlay = paint.shell(image, backdrop, (327, 131, 703, 565))
    field = paint.bounds(image, (359, 473, 666, 498), {paint.BLUE})
    shade = paint.BLUE if named else paint.NAVY
    if named:
        name_box = (365, 481, 488, 493)
        ink_hash = sha256(bytes(pixel == shade for pixel in image.crop(name_box).getdata())).hexdigest()
        if ink_hash != 'a256c78d788ac1cb4e81de90bb61cd1bfd52a1f1224f74fcdf8b8af2dd8c76a2':
            raise VisionError(f'Original Save typed path glyph mask differs: {ink_hash}')
        label = TYPED
    else:
        left = next((x for x in range(365, field[2] - 1) if image.getpixel((x, 479)) == paint.BLUE), None)
        if left is None:
            raise VisionError('Original Save filename selection is not visible')
        right = next((x for x in range(left, field[2] - 1) if image.getpixel((x, 479)) != paint.BLUE), field[2] - 1)
        selection = paint.bounds(image, (left, 479, right, 493), {paint.BLUE})
        name_box = (left, 481, right, 492)
        label = paint.text(image, name_box, shade, vision.vision, compact=True).upper().replace('.5AV', '.SAV')
        if label != 'TRACE3281.SAV':
            raise VisionError(f'Original selected default Save filename differs: {label}')
        ink_hash = None
    filename = paint.bounds(image, name_box, {shade})
    controls = [paint.element('save-dialog', 'dialog', 'Save', overlay, 'painted-composite-difference'),
                paint.element('save-frame', 'frame', 'Visible Save outline', paint.outer_frame(image, overlay),
                              'contiguous-visible-frame', 'save-dialog'),
                dome.glyph(image, vision, 'save-title', (478, 162, 545, 178), paint.TEAL, 'SAVE', 'save-dialog'),
                paint.element('save-filename', 'field', 'Filename', field, 'painted-frame', 'save-dialog', focused=True),
                paint.element('save-filename-ink', 'text', TYPED if named else label, filename, 'glyph-pixels', 'save-filename'),
                *selector_rows(image, 'TRACE1180.SAV', False), *paint.buttons(image, vision.vision, False)]
    if not named:
        controls.append(paint.element('save-selection', 'text-selection', label, selection,
                                      'painted-highlight', 'save-filename', selected=True))
    return controls, {'filename_paint': label, 'typed_glyph_mask_sha256': ink_hash}


def actual_save(driver, vision, directory, scope, start):
    old = prior.replay.screenshot(directory / f"{start['id']}.png", vision)
    require(TARGET.parent.is_dir() and not list(TARGET.parent.iterdir()) and os.access(TARGET.parent, os.W_OK) and
            not TARGET.exists(), 'Original Save output is not an empty private folder')
    checked = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']) / 'python.exe'
    code = f"from pathlib import Path; p=Path({TYPED!r}); print(p.parent.is_dir(), p.exists(), list(p.parent.iterdir()))"
    visible = subprocess.check_output([str(driver.wine), str(checked), '-c', code], env=driver.env, stderr=driver.log,
                                      text=True, timeout=30).strip()
    require(visible == 'True False []', 'Original Wine Save destination is not the isolated empty directory')
    original.base.raw_key(driver, 'ctrl+s')
    start['input'] = {'control': 'save', 'kind': 'key', 'key': 'ctrl+s'}
    opened = pair.read_city(driver, vision, 'save-open', 1, scope, lambda im: save_paint(im, old, vision, False))
    opened['system_cursor_viewport_point'] = cursor(driver)
    subprocess.run(['xdotool', 'type', '--clearmodifiers', '--delay', '90', '--', TYPED],
                   env=driver.env, stderr=driver.log, check=True, timeout=14)
    opened['input'] = {'control': 'save-filename', 'kind': 'type', 'text': TYPED}
    typed = pair.read_city(driver, vision, 'save-typed', 1, scope, lambda im: save_paint(im, old, vision, True))
    typed['system_cursor_viewport_point'] = cursor(driver)
    require(not TARGET.exists(), 'Original Save output already exists before the click')
    prior.attach_click(driver, typed, 'ok')
    deadline = time.monotonic() + 24
    previous = None
    while time.monotonic() < deadline:
        driver.snapshot(directory / 'save-waiting.png')
        if TARGET.is_file() and not TARGET.is_symlink() and TARGET.stat().st_size:
            record = {'byte_count': TARGET.stat().st_size, 'sha256': campaign.digest(TARGET)}
            if record == previous:
                break
            previous = record
        time.sleep(.35)
    else:
        raise ProtocolError('Original Save did not create its isolated named file')
    require(list(TARGET.parent.iterdir()) == [TARGET] and TARGET.stat().st_mode & 0o077 == 0,
            'Original Save changed the new-output inventory or permissions')
    returned = vision.read_point(driver, 'save-returned-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    mark_map(returned, vision, driver)
    require(returned['native_world_sha256'] == start['native_world_sha256'], 'Original Save changed guarded typed gameplay')
    return record


def route(driver, vision, reference, full_reference, confirm_reference, spec):
    loaded = vision.read_point(driver, 'loaded-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(loaded == {key: value for key, value in reference['trace'][0].items() if key != 'input'},
            'Original Queue capacity reload differs from its protected source')
    view_map = waiting.set_waiting(driver, vision, loaded)
    prefix_end = next(i for i, row in enumerate(reference['trace']) if row['id'] == PREFIX_END)
    prefix = reference['trace'][:prefix_end + 1]
    require(vision.trace[:-1] == prefix[:-1] and view_map == {k: v for k, v in prefix[-1].items() if k != 'input'},
            'Original capacity route differs before the measured one-waiting-item map')
    waiting.open_capital(driver, view_map)

    def city(name, scope, items):
        return pair.read_city(driver, vision, name, 0, scope, lambda im: waiting.capital_view(im, vision, items))

    def picker(name, scope, items):
        return pair.read_city(driver, vision, name, 1, scope, lambda im: capacity.queue_view(im, vision, driver, items))

    def focus_card(row, design):
        native = row['native_catalogue']
        indexes = [i for i, option in enumerate(native['options'][:native['visible']])
                   if (option['id'], option['label']) == (design['id'], design['label'])]
        require(len(indexes) == 1, 'Original fill candidate does not identify a unique visible catalogue option')
        picked = indexes[0]
        prior.attach_click(driver, row, f'option-{picked}')
        return picked

    def face_matches(row, control):
        received = row['footer'][control]
        return received['native_visible'] and received.get('matches_previously_used_face', False)

    baseline = vision.origin
    current, items = baseline, [TRANCE]
    opened = city('capacity-capital-reopened', current, items)
    prior.attach_click(driver, opened, 'waiting-row-2-glyph', [180, 619])
    row = picker('capacity-first-empty-row', current, items)
    for option in spec['insert_order']:
        design = option['id']
        require(row['footer']['insert']['native_visible'] and row['waiting_focused_slot'] == len(items) + 1,
                'Original Queue does not offer the next measured empty row')
        selected = focus_card(row, option)
        focused = picker(f'capacity-card-{design}-focused', current, items)
        require(focused['selected_card'] == selected and face_matches(focused, 'insert'),
                'Original card or active Insert face differs before the measured Insert')
        prior.attach_click(driver, focused, 'insert')
        updated, next_items = capacity.sample_scope(driver, vision, current, 1)
        row = picker(f'capacity-insert-{design}', updated, next_items)
        require(next_items == [*items, design], 'Original Queue changed the ordered waiting list unexpectedly')
        current, items = updated, next_items
    require(len(items) == row['visible_waiting_rows'] == spec['observed_capacity'] and row['waiting_focused_slot'] is None
            and row['footer']['insert']['native_visible'], 'Original eight-row capacity presentation differs')
    full_checkpoint = row['id']
    expected = full_reference['trace']
    cut = next(i for i, stage in enumerate(expected) if stage['id'] == full_checkpoint)
    actual_trace = vision.trace[len(prefix) - 1:]
    require(actual_trace[:-1] == expected[:cut] and row == {k: v for k, v in expected[cut].items() if k != 'input'},
            'Original middle edit fork differs before the measured full-queue OK')
    prior.attach_click(driver, row, 'ok')
    full = city('capital-full-queue-confirmed', current, items)
    accepted_full = next(stage for stage in confirm_reference['trace'] if stage['id'] == full['id'])
    require(full == {key: value for key, value in accepted_full.items() if key != 'input'},
            'Original confirmed full-queue city differs before Save')
    prior.attach_click(driver, full, 'close-city', [648, 524])
    vision.origin = current
    start = vision.read_point(driver, 'map-before-save', 0, lambda im, _: pair.map_view(driver, vision, im))
    mark_map(start, vision, driver)
    require(start['native_world_sha256'] == full['native_world_sha256'], 'Original City OK altered the full waiting order')
    return [row['id'] for row in prefix], [row['id'] for row in expected[:cut + 1]], len(prefix) - 1 + cut, current, start


def load_generated(driver, vision, path, source):
    paint, persistence = capacity.paint, prior.prior.persistence
    fresh = path / 'fresh-original-map.png'
    original.stable(driver, vision, fresh, 45, 1)
    backdrop = prior.replay.screenshot(fresh, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = path / 'load-open.png'
    persistence.wait_text(driver, vision, frame, persistence.TITLE_BOX, 'LOAD')
    image = prior.replay.screenshot(frame, vision)
    opened = {'id': 'fresh-load-open', 'viewport_size': SIZE, 'system_cursor_viewport_point': cursor(driver),
              'native_turn': original.native(driver)['turn'],
              'locations': prior.prior.location_set(selector_rows(image, source.name, True))}
    prior.attach_click(driver, opened, 'file-row', [425, 216])
    frame = path / 'load-selected.png'
    driver.snapshot(frame)
    image = prior.replay.screenshot(frame, vision)
    field = paint.bounds(image, (359, 473, 666, 498), {paint.BLUE})
    left = next((x for x in range(365, field[2] - 1) if image.getpixel((x, 479)) == paint.BLUE), None)
    require(left is not None, 'Original fresh Load filename selection is not visible')
    right = next((x for x in range(left, field[2] - 1) if image.getpixel((x, 479)) != paint.BLUE), field[2] - 1)
    selection = paint.bounds(image, (left, 479, right, 493), {paint.BLUE})
    file_ink = paint.bounds(image, (382, 211, 479, 223), {paint.NAVY})
    field_ink = paint.bounds(image, (left, 481, right, 493), {paint.NAVY})
    masks = [sha256(bytes(255 * (pixel == paint.NAVY) for pixel in image.crop(bounds).getdata())).hexdigest()
             for bounds in (file_ink, field_ink)]
    require(image.getpixel((650, 215)) in paint.SELECTED_FILL and masks == [
        'ae639031dd34ca21897bb65067d922d78c716577b0dce54825f8730a75fb273d'] * 2,
        'Original fresh Load does not focus the measured generated-file glyphs')
    elements = [paint.element('selector', 'dialog', 'Load', paint.shell(image, backdrop, (327, 131, 703, 565)),
                              'painted-composite-difference'),
                dome.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD', 'selector'),
                *selector_rows(image, source.name, True),
                paint.element('filename', 'text', source.name, file_ink, 'glyph-pixels', 'file-row'),
                paint.element('load-filename-field', 'field', 'Filename', field, 'painted-frame', 'selector', focused=True),
                paint.element('load-filename-selection', 'text-selection', source.name, selection,
                              'painted-highlight', 'load-filename-field', selected=True),
                paint.element('input-field-text', 'text', source.name, field_ink, 'glyph-pixels', 'load-filename-selection'),
                *paint.buttons(image, vision.vision, False)]
    selected = {'id': 'fresh-load-selected', 'viewport_size': SIZE, 'system_cursor_viewport_point': cursor(driver),
                'native_turn': original.native(driver)['turn'], 'file_glyph_mask_sha256': masks[0],
                'locations': prior.prior.location_set(elements)}
    prior.attach_click(driver, selected, 'ok', [438, 512])
    summary_path = path / 'load-summary.png'
    persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary_layout = paint.locate(prior.replay.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)
    require(next(row['label'] for row in summary_layout['elements'] if row['id'] == 'mission-year') == f'MISSION YEAR {vision.turn + 2100}'
            and original.native(driver)['turn'] == vision.turn, 'Original fresh Load summary date differs')
    summary = {'id': 'fresh-load-summary', 'viewport_size': SIZE, 'system_cursor_viewport_point': cursor(driver),
               'native_turn': vision.turn, 'locations': summary_layout}
    prior.attach_click(driver, summary, 'ok')
    original.stable(driver, vision, path / 'reloaded-map.png', 45, vision.turn)
    return {'opened': opened, 'selector': selected, 'summary': summary, 'filename': source.name}


def inspect_loaded(driver, vision, scope):
    vision.origin = scope
    loaded = mark_map(vision.read_point(driver, 'fresh-load-returned-map', 0, lambda im, _: pair.map_view(driver, vision, im)), vision, driver)
    items, = [entry['waiting'] for entry in scope['queues'] if entry['base_slot'] == waiting.CITY]
    waiting.open_capital(driver, loaded)
    city = pair.read_city(driver, vision, 'fresh-load-capital', 0, scope, lambda im: waiting.capital_view(im, vision, items))
    city['system_cursor_viewport_point'] = cursor(driver)
    prior.attach_click(driver, city, 'waiting-row-4-glyph', [180, 647])
    chooser = pair.read_city(driver, vision, 'fresh-load-queue-row-4', 1, scope,
                            lambda im: capacity.queue_view(im, vision, driver, items))
    chooser['system_cursor_viewport_point'] = cursor(driver)
    require(chooser['waiting_focused_slot'] == 4 and chooser['native_catalogue']['options'][chooser['selected_card']]['id'] == items[3],
            'Original fresh Load Queue focus differs from the painted waiting row and its native design')
    prior.attach_click(driver, chooser, 'cancel')
    home = pair.read_city(driver, vision, 'fresh-load-queue-closed', 0, scope, lambda im: waiting.capital_view(im, vision, items))
    prior.attach_click(driver, home, 'close-city', [648, 524])
    mark_map(vision.read_point(driver, 'fresh-load-final-map', 0, lambda im, _: pair.map_view(driver, vision, im)), vision, driver)


def original_stage(args, spec, directory):
    source_spec, titles, reference, full_reference, confirm_reference = accepted(spec)
    original_save, session, sealed = prior.sources(args.inputs, source_spec)
    stage, folder = args.stage, directory / args.stage
    folder.mkdir(mode=0o700)
    saved = directory / 'native-save' / spec['new_filename']
    if stage == 'writer':
        require(TARGET.parent.samefile(saved.parent), 'Original writer destination mount differs')
        source, expected = original_save, source_spec
    else:
        write = read_json(directory / 'writer.private.json')
        record = write['file']
        require(saved.stat().st_size == record['byte_count'] and campaign.digest(saved) == record['sha256'] and
                saved.stat().st_mode & 0o777 == 0o400, 'Original staged read-only Save bytes differ')
        source, expected = saved, {'save': {'sha256': record['sha256']}}
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(shutil.disk_usage(directory).free >= 4 * (2**30), 'Insufficient storage for protected original evidence')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(folder, {**source_spec, 'recon_view_flags': [197, 197], 'working_preview_titles': titles}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, expected)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.prior.workshop.setup(driver, setup, vision, folder, 1)
        vision.controller = campaign.Campaign(driver, vision, folder, local)
        try:
            if stage == 'writer':
                loaded = protected.load_read_only(driver, vision, folder, source, vision.turn)
                require(loaded == reference['load'] and isolation == reference['isolation'], 'Original protected source Load differs')
                prefix, filled, start, scope, displayed = route(driver, vision, reference, full_reference, confirm_reference, spec)
                record = actual_save(driver, vision, folder, scope, displayed)
                details = {'load': loaded, 'isolation': isolation, 'scope': scope, 'trace': vision.trace[start:], 'file': record,
                           'replayed_prefix': prefix, 'replayed_capacity_checkpoints': filled}
            else:
                before = cursor(driver)
                loaded = load_generated(driver, vision, folder, source)
                after = cursor(driver)
                inspect_loaded(driver, vision, write['scope'])
                details = {'load': loaded, 'trace': vision.trace, 'file': record, 'source_read_only': isolation['source_read_only'],
                           'isolated_pointer': {'viewport_size': SIZE, 'before_load_viewport_point': before,
                                                'after_summary_viewport_point': after}}
        except (ProtocolError, VisionError):
            driver.snapshot(folder / 'stopped.png')
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            campaign.write_json(folder / 'stopped-world.private.json', world)
            raise
        require(protected.verify_wine_mapping(driver, source, expected) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(original_save) == spec['source_save_sha256'], 'Original protected source inventory changed')
        require(campaign.digest(saved) == record['sha256'] and saved.stat().st_size == record['byte_count'],
                'Original generated native Save changed during the phase')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / f'{stage}.private.json',
                            {'reference': metadata, 'private_process': {'work': str(driver.work), 'pid': driver.process.pid},
                             **details})


def capture(args, spec, directory):
    payload = directory / 'native-save'
    payload.mkdir(mode=0o700)
    saved = payload / spec['new_filename']
    for stage in ('writer', 'reader'):
        result = subprocess.run([str(args.launcher), stage, str(directory), str(Path(__file__).resolve()),
                                 '--stage', stage, '--inputs', str(args.inputs), '--assets', str(args.assets),
                                 '--wine', str(args.wine), '--artifacts', str(directory)], timeout=520)
        require(result.returncode == 0, f'Original isolated {stage} exited with code {result.returncode}')
        if stage == 'writer':
            require(list(payload.iterdir()) == [saved] and saved.stat().st_mode & 0o077 == 0,
                    'Original writer left an unexpected native Save inventory')
            saved.chmod(0o400)
            payload.chmod(0o500)
    write, read = (read_json(directory / f'{name}.private.json') for name in ('writer', 'reader'))
    require(write['reference'] == read['reference'] and write['file'] == read['file'] and
            campaign.digest(saved) == read['file']['sha256'] and saved.stat().st_size == read['file']['byte_count'],
            'Original fresh readers did not load exactly the generated Save')
    require(write['private_process']['work'] != read['private_process']['work'],
            'Original writer and reader reused the same private game or Wine prefix')
    loads = [read['load'][name] for name in ('opened', 'selector', 'summary')]
    result = {'source_load': write['load'], 'source_isolation': write['isolation'], 'fresh_original_process': True,
              'file': {'name': saved.name, 'byte_count': read['file']['byte_count'], 'same_bytes_in_fresh_original': True},
              'fresh_source_read_only': read['source_read_only'], 'fresh_load_pointer': read['isolated_pointer'],
              'trace': [*write['trace'], *loads, *read['trace']], 'replayed_prefix': write['replayed_prefix'],
              'replayed_capacity_checkpoints': write['replayed_capacity_checkpoints']}
    campaign.write_json(directory / 'completed-case.json', {'reference': write['reference'], 'output': result})
    return write['reference'], result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('inputs', 'assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--launcher', type=Path)
    parser.add_argument('--stage', choices=('writer', 'reader'))
    args = parser.parse_args()
    suite = read_json(CASES)
    case, = suite['cases']
    if args.stage:
        original_stage(args, case['input'], args.artifacts)
        return
    require(args.launcher is not None and load_request() == probe_request(suite), 'Unexpected original protected Save request')
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original protected Save artifacts must be owner-only')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    reference, result = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original protected Save source changed during capture')
    write_response(dict(reference, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': result}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original TRACE1180 protected Queue Save failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
