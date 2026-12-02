#!/usr/bin/env python3
"""Measure original production Queue Cancel after a native waiting-list edit."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_t1180_capital_queue_edit_original as edit
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-capital-queue-cancel'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
EDIT_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-capital-queue-edit.json'
waiting = edit.waiting
prior, dome, pair = waiting.prior, waiting.dome, waiting.pair
original, campaign, require, protected = waiting.original, waiting.campaign, waiting.require, waiting.protected
TRANCE, POD, PROBE = waiting.OLD, 0, 6
PREFIX_END = edit.PREFIX_END


def fingerprint():
    digest = sha256(edit.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, EDIT_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, prefix = edit.accepted(spec)
    archive = read_json(EDIT_ARCHIVE)
    require(campaign.digest(EDIT_ARCHIVE) == spec['confirmed_edit_archive_sha256'] and archive['repeat'] == 2 and
            archive['reference']['adapter_sha256'] == edit.fingerprint(), 'Original Cancel requires the exact confirmed edit archive')
    reference = validate_observations(archive, read_json(edit.CASES))[spec['confirmed_edit_case']]
    require((prefix['load'], prefix['isolation']) == (reference['load'], reference['isolation']),
            'Original Cancel does not share the verified save load and isolation identity')
    return source_spec, titles, prefix, reference


def cancel_scope(driver, vision, before, edited):
    path = vision.path / 'cancel-settling.png'
    time.sleep(.65)
    deadline = time.monotonic() + 16
    while time.monotonic() < deadline:
        driver.snapshot(path)
        native = original.native(driver)
        world = prior.support.original_world(driver, vision.controller, native)
        if (native['turn'], world['all_faction_diplomacy']['modal']) == (1181, 0):
            scope = prior.world_scope(world, dome.city.energy.balances(driver))
            require(scope in (before, edited), 'Original Cancel reached a different native world')
            return scope
        time.sleep(.30)
    raise ProtocolError('Original Cancel did not return to a readable same-year state')


def route(driver, vision, reference, confirmed_edit, target, expected_result):
    loaded = vision.read_point(driver, 'loaded-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(loaded == {key: value for key, value in reference['trace'][0].items() if key != 'input'},
            'Original queue edit reload differs from the accepted protected source')
    capital_map = waiting.set_waiting(driver, vision, loaded)
    prefix_end = next(i for i, row in enumerate(reference['trace']) if row['id'] == PREFIX_END)
    prefix = reference['trace'][:prefix_end + 1]
    require(vision.trace[:-1] == prefix[:-1] and capital_map == {k: v for k, v in prefix[-1].items() if k != 'input'},
            'Original queue edit does not match the prior one-waiting-item route')
    waiting.open_capital(driver, capital_map)

    def city(name, scope, items):
        row = pair.read_city(driver, vision, name, 0, scope, lambda im: waiting.capital_view(im, vision, items))
        require(row['city_queues'] == edit.active_queues(items), 'Original city queue differs at the accepted checkpoint')
        return row

    def picker(name, scope, items, focus, selection):
        row = pair.read_city(driver, vision, name, 1, scope,
                             lambda im: edit.queue_view(im, vision, driver, items, focus, selection))
        require(row['city_queues'] == edit.active_queues(items), 'Original queue differs at the active chooser checkpoint')
        return row

    def focus_option(row, index, native_id, label):
        option = row['waiting_picker']['options'][index]
        require((option['id'], option['label']) == (native_id, label), 'Original Queue choice differs from its measured native card')
        prior.attach_click(driver, row, f'option-{index}')

    first = vision.origin
    opened = city('capital-one-item-reopened', first, [TRANCE])
    prior.attach_click(driver, opened, 'waiting-row-2-glyph', [180, 619])
    empty = picker('queue-second-row-open', first, [TRANCE], 2, 5)
    focus_option(empty, 5, POD, 'Colony Pod')
    pod = picker('queue-pod-card-focused', first, [TRANCE], 2, 5)
    prior.attach_click(driver, pod, 'insert')
    added = waiting.replace_waiting(first, [TRANCE], [TRANCE, POD])
    inserted = picker('queue-pod-inserted', added, [TRANCE, POD], 3, 5)
    prior.attach_click(driver, inserted, 'ok')
    two = city('capital-two-items-confirmed', added, [TRANCE, POD])
    prior.attach_click(driver, two, 'waiting-row-1-glyph', [180, 605])
    replacement = picker('queue-first-row-open-for-replace', added, [TRANCE, POD], 1, 1)
    focus_option(replacement, 9, PROBE, 'Probe Team')
    preview = picker('queue-probe-card-focused', added, [TRANCE, POD], 1, 9)
    prior.attach_click(driver, preview, 'replace')
    amended = waiting.replace_waiting(added, [TRANCE, POD], [PROBE, POD])
    replaced = picker('queue-first-item-replaced', amended, [PROBE, POD], 1, 9)
    checkpoint, edit_checkpoint, before, after = preview, replaced, added, amended
    if target == 'delete':
        prior.attach_click(driver, replaced, 'ok')
        city_replaced = city('capital-replacement-confirmed', amended, [PROBE, POD])
        prior.attach_click(driver, city_replaced, 'waiting-row-1-glyph', [180, 605])
        deletion = picker('queue-first-row-open-for-delete', amended, [PROBE, POD], 1, 9)
        prior.attach_click(driver, deletion, 'delete')
        removed = waiting.replace_waiting(amended, [PROBE, POD], [POD])
        deleted = picker('queue-first-item-deleted', removed, [POD], 1, 9)
        checkpoint, edit_checkpoint, before, after = deletion, deleted, amended, removed
    expected_rows = confirmed_edit['trace']
    end = next(i for i, row in enumerate(expected_rows) if row['id'] == edit_checkpoint['id'])
    actual_rows = vision.trace[len(prefix) - 1:]
    require(actual_rows[:-1] == expected_rows[:end] and
            edit_checkpoint == {key: value for key, value in expected_rows[end].items() if key != 'input'},
            'Original Cancel fork differs before the measured Cancel input')
    prior.attach_click(driver, edit_checkpoint, 'cancel')
    settled = cancel_scope(driver, vision, before, after)
    items, = [row['waiting'] for row in settled['queues'] if row['base_slot'] == waiting.CITY]
    cancelled = city('capital-after-queue-cancel', settled, items)
    result = 'reverted' if settled == before else 'retained'
    require(result == expected_result, 'Original Cancel differs from the measured queue disposition')
    prior.attach_click(driver, cancelled, 'close-city', [648, 524])
    vision.origin = settled
    game_map = vision.read_point(driver, 'map-after-queue-cancel', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(game_map['city_queues'] == cancelled['city_queues'] and game_map['native_world_sha256'] == cancelled['native_world_sha256'],
            'Original city close changed guarded native state after Queue Cancel')
    return ([row['id'] for row in prefix], [row['id'] for row in expected_rows[:end + 1]],
            (checkpoint, edit_checkpoint, cancelled, game_map), result)


def capture(args, spec, directory):
    source_spec, titles, reference, confirmed_edit = accepted(spec)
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
            prefix, edits, trace, result = route(driver, vision, reference, confirmed_edit, spec['cancel_after'],
                                                 spec['observed_cancel_result'])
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
        output = {'load': loaded, 'isolation': isolation, 'trace': list(trace), 'cancel_after': spec['cancel_after'],
                  'cancel_result': result, 'replayed_prefix': prefix, 'replayed_edit_checkpoints': edits,
                  'final_city_queues': trace[-1]['city_queues']}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 capital queue Cancel cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original capital queue Cancel artifacts require owner-only permissions')
    before = fingerprint()
    rows = []
    metadata = None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        reference, output = capture(args, case['input'], directory)
        require(metadata is None or metadata == reference, 'Original Cancel cases reached different protected source runtimes')
        metadata = reference
        rows.append({'id': case['id'], 'status': 'ok', 'output': output})
    require(fingerprint() == before, 'Original capital queue Cancel source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract='reference.workshop_t1180_capital_queue_cancel.v1'), rows)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 capital queue Cancel capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
