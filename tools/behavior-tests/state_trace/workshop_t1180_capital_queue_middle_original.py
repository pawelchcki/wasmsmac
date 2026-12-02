#!/usr/bin/env python3
"""Measure original full Queue Replace and Delete at a middle waiting row."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_capital_queue_capacity_original as capacity
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-capital-queue-middle'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
CAPACITY_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-capital-queue-capacity.json'
waiting, prior, dome, pair = capacity.waiting, capacity.prior, capacity.dome, capacity.pair
original, campaign, require, protected = capacity.original, capacity.campaign, capacity.require, capacity.protected
TRANCE, PREFIX_END = capacity.TRANCE, capacity.PREFIX_END


def fingerprint():
    digest = sha256(capacity.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, CAPACITY_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, prefix = capacity.accepted(spec)
    archive = read_json(CAPACITY_ARCHIVE)
    require(campaign.digest(CAPACITY_ARCHIVE) == spec['capacity_archive_sha256'] and archive['repeat'] == 2 and
            archive['reference']['adapter_sha256'] == capacity.fingerprint(), 'Original middle edit requires the exact capacity archive')
    reference = validate_observations(archive, read_json(capacity.CASES))[spec['capacity_case']]
    require((prefix['load'], prefix['isolation']) == (reference['load'], reference['isolation']),
            'Original middle edit does not share the verified save load and isolation identity')
    return source_spec, titles, prefix, reference


def route(driver, vision, reference, full_reference, spec):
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
    index = spec['middle_waiting_row'] - 1
    control = f'waiting-row-{index + 1}-glyph'
    prior.attach_click(driver, full, control, [180, 647])
    middle = picker('queue-middle-row-open-for-replace', current, items)
    source = middle['native_catalogue']['options'][middle['selected_card']]
    expected_source = spec['middle_original_design']
    require(middle['waiting_focused_slot'] == index + 1 and source['id'] == items[index] and
            (source['id'], source['label']) == (expected_source['id'], expected_source['label']),
            'Original Queue does not focus the measured middle entry')
    design = spec['middle_probe_design']
    selected = focus_card(middle, design)
    preview = picker('queue-middle-probe-card-focused', current, items)
    require(preview['waiting_focused_slot'] == index + 1 and preview['selected_card'] == selected,
            'Original middle-row replacement preview differs')
    prior.attach_click(driver, preview, 'replace')
    replaced_scope, changed = capacity.sample_scope(driver, vision, current, 1)
    replaced = picker('queue-middle-item-replaced', replaced_scope, changed)
    require(changed == [*items[:index], design['id'], *items[index + 1:]] and
            (replaced['waiting_focused_slot'], replaced['selected_card']) == (index + 1, selected),
            'Original middle Replace differs from the measured order or focus')
    prior.attach_click(driver, replaced, 'ok')
    confirmed = city('capital-middle-replacement-confirmed', replaced_scope, changed)
    prior.attach_click(driver, confirmed, control, [180, 647])
    deletion = picker('queue-middle-row-open-for-delete', replaced_scope, changed)
    require(deletion['waiting_focused_slot'] == index + 1 and deletion['selected_card'] == selected,
            'Original Delete does not focus the actual replacement')
    prior.attach_click(driver, deletion, 'delete')
    deleted_scope, remaining = capacity.sample_scope(driver, vision, replaced_scope, 1)
    deleted = picker('queue-middle-item-deleted', deleted_scope, remaining)
    require(remaining == [*changed[:index], *changed[index + 1:]] and
            (deleted['waiting_focused_slot'], deleted['selected_card']) == (index + 1, selected),
            'Original middle Delete differs from the measured order or focus')
    prior.attach_click(driver, deleted, 'ok')
    finished = city('capital-middle-deletion-confirmed', deleted_scope, remaining)
    prior.attach_click(driver, finished, 'close-city', [648, 524])
    vision.origin = deleted_scope
    game_map = vision.read_point(driver, 'map-after-middle-queue-deletion', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(game_map['native_world_sha256'] == finished['native_world_sha256'], 'Original city close altered confirmed native waiting order')
    return [row['id'] for row in prefix], [row['id'] for row in expected[:cut + 1]], len(prefix) - 1 + cut


def capture(args, spec, directory):
    source_spec, titles, reference, full_reference = accepted(spec)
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
            prefix, filled, start = route(driver, vision, reference, full_reference, spec)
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
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace[start:], 'replayed_prefix': prefix,
                  'replayed_capacity_checkpoints': filled, 'middle_waiting_row': spec['middle_waiting_row'],
                  'final_city_queues': vision.trace[-1]['city_queues']}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 capital queue middle edit cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original capital queue middle edit artifacts require owner-only permissions')
    before = fingerprint()
    case, = request['cases']
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original capital queue middle edit source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 capital queue middle edit capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
