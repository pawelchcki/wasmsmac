#!/usr/bin/env python3
"""Measure original capital Queue fills and a visibly supported boundary attempt."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_capital_queue_cancel_original as cancel
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-capital-queue-capacity'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
CANCEL_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-capital-queue-cancel.json'
edit, waiting = cancel.edit, cancel.waiting
prior, dome, pair = waiting.prior, waiting.dome, waiting.pair
original, campaign, require, protected = waiting.original, waiting.campaign, waiting.require, waiting.protected
TRANCE = waiting.OLD
queue_ui, paint = waiting.queue_ui, waiting.paint
BUTTON_SIGNS = {'insert': '3ed207f55087c640ddde98f744068d472227e382131a4c1de04c93de3ca36947',
                'cancel': '6204878983e7db622911dea13a05491259e2632cece01a15da73ae03de7c48e2'}
ROWS = range(598, 710, 14)
PREFIX_END = edit.PREFIX_END


def fingerprint():
    digest = sha256(cancel.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, CANCEL_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, prefix, _ = cancel.accepted(spec)
    archived = read_json(CANCEL_ARCHIVE)
    require(campaign.digest(CANCEL_ARCHIVE) == spec['cancel_archive_sha256'] and archived['repeat'] == 2 and
            archived['reference']['adapter_sha256'] == cancel.fingerprint(),
            'Original capacity route requires the exact measured Cancel archive')
    return source_spec, titles, prefix


def native_footer(driver):
    picker, widgets = dome.picker, dome.city.widgets
    with closing(queue_ui.QueueMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        tree = widgets.collect(memory, root, lambda address, parent, index: ('queue-picker', 'picker') if address == root else None)
    children = [{**entry, 'bounds': widgets.viewport_bounds(entry['local_bounds'], (149, 65))}
                for entry in tree if entry['parent'] == 'queue-picker']
    require(tree[0]['subtree_visible'], 'Original Queue registry root is invisible')
    footer = {}
    for name, (left, top, right, bottom) in queue_ui.FOOTER:
        matched = [child for child in children if left <= child['bounds'][0] < child['bounds'][2] <= right and
                   top <= child['bounds'][1] < child['bounds'][3] <= bottom]
        require(len(matched) == 1, f'Original Queue {name} has no unique native footer rectangle: {children}')
        child = matched[0]
        footer[name] = {'bounds': child['bounds'], 'native_visible': child['subtree_visible'],
                        'registry_index': child['registry_index'], 'space': 'viewport-pixels-top-left'}
    return footer


def queue_view(image, vision, driver, waiting_items):
    city, picker = dome.city, dome.picker
    catalogue = pair.catalogue(driver)
    if catalogue['first'] != 0:
        raise VisionError('Original Queue capacity route needs the measured first option page')
    focus = [i for i, top in enumerate(ROWS, 1) if image.getpixel((150, top)) in queue_ui.city.SELECTED_TAB]
    if len(focus) > 1:
        raise VisionError('Original Queue has more than one painted waiting selection')
    items = [dome.glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH'),
             dome.glyph(image, vision, 'project-name', (12, 638, 138, 655), (53, 61, 115), 'SCOUT PATROL'),
             dome.glyph(image, vision, 'project-estimate', (28, 726, 121, 743), (68, 100, 160), 'NO MINERALS')]
    items.extend(city.control(image, vision, 'queue', 'QUEUE', (140, 570, 240, 596), (151, 578, 226, 593)))
    items.append(paint.element('queue-pane', 'panel', 'Production waiting list', paint.bounds(
        image, (139, 570, 242, 713), {queue_ui.city.OUTLINE, queue_ui.city.INSET}), 'painted-frame'))
    for i, top in enumerate(ROWS, 1):
        native_id = waiting_items[i - 1] if i <= len(waiting_items) else None
        selected = focus == [i]
        color = queue_ui.BLACK if selected else (queue_ui.FILLED_INK if native_id is not None else queue_ui.EMPTY_INK)
        right = 238
        if selected:
            face = paint.bounds(image, (143, top, 239, top + 14), queue_ui.city.SELECTED_TAB)
            items.append(paint.element('waiting-focus', 'selection-highlight', None, face, 'painted-highlight', 'queue-pane'))
            right = face[2]
        glyph = paint.bounds(image, (149, top + 2, right, top + 14), {color})
        items.append(paint.element(f'waiting-row-{i}-glyph', 'text', 'Empty slot' if native_id is None else None,
                                   glyph, 'glyph-pixels', 'queue-pane', native_id=native_id, selected=selected))
    selected = catalogue['selected']
    for index, option in enumerate(catalogue['options'][:catalogue['visible']]):
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        name = f'option-{index}'
        items.extend((paint.element(name, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['id'], selected=index == selected),
                      paint.element(f'{name}-label', 'text', option['label'], paint.bounds(
                          image, (x + 3, y + 5, right - 2, y + 36), picker.TITLE_COLORS | {(218, 134, 119)}),
                                    'native-text-and-glyphs', name)))
    selected_area = city.naval.native_cell_region(selected)
    items.append(paint.element('focus-outline', 'selection-highlight', catalogue['options'][selected]['label'],
                               paint.bounds(image, selected_area, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{selected}'))
    native = native_footer(driver)
    for name, area in queue_ui.FOOTER:
        native_control = native[name]
        x, y, right, bottom = area
        bounds = native_control['bounds']
        if not native_control['native_visible']:
            continue
        signature = sha256(image.crop(bounds).tobytes()).hexdigest()
        native_control['face_sha256'] = signature
        if name in BUTTON_SIGNS:
            native_control['matches_previously_used_face'] = signature == BUTTON_SIGNS[name]
        try:
            painted = city.control(image, vision, name, name.upper(), area, (x + 5, y + 3, right - 5, bottom - 2))
        except VisionError:
            require(name == 'insert' and not native_control['matches_previously_used_face'],
                    'Original visible Queue footer paint differs')
            painted = [paint.element(name, 'button', None, bounds, 'native-visible-rectangle')]
        require(painted[0]['bounds'] == bounds, 'Original Queue footer native and visual geometry disagree')
        items.extend(painted)
    return items, {'waiting_focused_slot': focus[0] if focus else None, 'selected_card': selected,
                   'native_catalogue': catalogue, 'footer': native, 'visible_waiting_rows': len(ROWS)}


def sample_scope(driver, vision, baseline, modal):
    path = vision.path / 'queue-settling.png'
    initial, = [row['waiting'] for row in baseline['queues'] if row['base_slot'] == waiting.CITY]
    previous = None
    time.sleep(.65)
    deadline = time.monotonic() + 16
    while time.monotonic() < deadline:
        driver.snapshot(path)
        native = original.native(driver)
        world = prior.support.original_world(driver, vision.controller, native)
        if (native['turn'], world['all_faction_diplomacy']['modal']) != (1181, modal):
            previous = None
            time.sleep(.30)
            continue
        scope = prior.world_scope(world, dome.city.energy.balances(driver))
        actual, = [row['waiting'] for row in scope['queues'] if row['base_slot'] == waiting.CITY]
        require(scope == waiting.replace_waiting(baseline, initial, actual), 'Original Queue changed a guarded nonwaiting field')
        if scope == previous:
            return scope, actual
        previous = scope
        time.sleep(.30)
    raise ProtocolError('Original Queue response did not settle in the measured view')


def route(driver, vision, reference, spec):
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
        return pair.read_city(driver, vision, name, 1, scope, lambda im: queue_view(im, vision, driver, items))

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
    additions = []
    for option in spec['insert_order']:
        design = option['id']
        require(row['footer']['insert']['native_visible'] and row['waiting_focused_slot'] == len(items) + 1,
                'Original Queue does not offer the next measured empty row')
        selected = focus_card(row, option)
        focused = picker(f'capacity-card-{design}-focused', current, items)
        require(focused['selected_card'] == selected and face_matches(focused, 'insert'),
                'Original card or active Insert face differs before the measured Insert')
        prior.attach_click(driver, focused, 'insert')
        updated, next_items = sample_scope(driver, vision, current, 1)
        row = picker(f'capacity-insert-{design}', updated, next_items)
        require(next_items == [*items, design], 'Original Queue changed the ordered waiting list unexpectedly')
        additions.append(design)
        current, items = updated, next_items
    require(len(items) == row['visible_waiting_rows'] == spec['observed_capacity'] and row['waiting_focused_slot'] is None
            and row['footer']['insert']['native_visible'], 'Original eight-row capacity presentation differs')
    boundary = {'checkpoint': row['id'], 'waiting_order': items, 'insert_face_matches': face_matches(row, 'insert'),
                'visible_rows': row['visible_waiting_rows']}
    extra = spec['extra_insert_candidate']
    selected = focus_card(row, extra)
    candidate = picker('capacity-extra-card-focused', current, items)
    require(candidate['selected_card'] == selected and face_matches(candidate, 'insert'),
            'Original extra capacity card or previously used Insert face differs')
    prior.attach_click(driver, candidate, 'insert')
    after_extra, actual = sample_scope(driver, vision, current, 1)
    row = picker('capacity-after-extra-insert', after_extra, actual)
    require(after_extra == current and row['selected_card'] == selected and row['waiting_focused_slot'] is None,
            'Original extra Insert differs from the measured full-list response')
    boundary['extra_insert'] = {'candidate_design': extra['id'], 'waiting_order': actual, 'native_count': len(actual)}
    require(face_matches(row, 'cancel'), 'Original Cancel face differs at the capacity checkpoint')
    prior.attach_click(driver, row, 'cancel')
    last, restored = sample_scope(driver, vision, after_extra, 0)
    returned = city('capacity-after-cancel', last, restored)
    require(last == baseline, 'Original Cancel did not restore the measured pre-insertion world')
    prior.attach_click(driver, returned, 'close-city', [648, 524])
    vision.origin = last
    game_map = vision.read_point(driver, 'capacity-returned-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(game_map['native_world_sha256'] == returned['native_world_sha256'], 'Original City OK altered the post-Cancel world')
    boundary['after_cancel'] = {'waiting_order': restored, 'restored_initial_scope': last == baseline}
    return [row['id'] for row in prefix], additions, boundary


def capture(args, spec, directory):
    source_spec, titles, reference = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    require(shutil.disk_usage(directory).free >= 4 * (2**30), 'Insufficient storage for protected original evidence')
    with ExitStack() as cleanup:
        setup = original.base.FactionVision()
        vision = prior.QuantumVision(directory, {**source_spec, 'recon_view_flags': [197, 197], 'working_preview_titles': titles}, sealed)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, source_spec)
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
        prior.prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source, vision.turn)
        require(loaded == reference['load'] and isolation == reference['isolation'], 'Original protected Load route differs')
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        try:
            prefix, additions, boundary = route(driver, vision, reference, spec)
        except (ProtocolError, VisionError):
            driver.snapshot(directory / 'stopped.png')
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            campaign.write_json(directory / 'stopped-world.private.json', world)
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace[len(prefix) - 1:],
                  'replayed_prefix': prefix, 'successful_insertions': additions, 'capacity_boundary': boundary}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 capital queue capacity cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original capital queue capacity artifacts require owner-only permissions')
    before = fingerprint()
    case, = request['cases']
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original capital queue capacity source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 capital queue capacity capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
