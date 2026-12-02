#!/usr/bin/env python3
"""Measure genuine capital Queue Replace and Delete in protected TRACE1180."""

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
from state_trace import workshop_t1180_quantum_waiting_project_original as waiting
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-capital-queue-edit'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
WAITING_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-waiting-project.json'
prior, dome, pair = waiting.prior, waiting.dome, waiting.pair
original, campaign, require, protected = waiting.original, waiting.campaign, waiting.require, waiting.protected
TRANCE, POD, PROBE = waiting.OLD, 0, 6
PREFIX_END = 'waiting-project-map'


def fingerprint():
    digest = sha256(waiting.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, WAITING_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, _ = waiting.accepted({**spec, 'production_answer': 'default-yes'})
    archive, suite = read_json(WAITING_ARCHIVE), read_json(waiting.CASES)
    require(campaign.digest(WAITING_ARCHIVE) == spec['waiting_prefix_archive_sha256'] and archive['repeat'] == 2 and
            archive['reference']['adapter_sha256'] == waiting.fingerprint(), 'Original edit requires the exact protected waiting prefix')
    return source_spec, titles, validate_observations(archive, suite)[spec['waiting_prefix_case']]


def active_queues(items):
    return [{**waiting.CAPITAL_SCOUT, 'waiting': items}, pair.OAK_INITIAL]


def queue_view(image, vision, driver, waiting_items, expected_focus, expected_selection):
    selected_rows = [i for i, top in enumerate(range(598, 710, 14), 1)
                     if image.getpixel((150, top)) in waiting.queue_ui.city.SELECTED_TAB]
    actual = pair.catalogue(driver)
    if selected_rows != [expected_focus] or actual['selected'] != expected_selection:
        raise VisionError(f'Original waiting selection differs: {selected_rows}, option {actual["selected"]}')
    return waiting.queue_view(image, vision, driver, waiting_items, selected_rows[0], actual['selected'])


def route(driver, vision, reference):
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
        require(row['city_queues'] == active_queues(items), 'Original city queue differs at the accepted checkpoint')
        return row

    def picker(name, scope, items, focus, selection):
        row = pair.read_city(driver, vision, name, 1, scope,
                             lambda im: queue_view(im, vision, driver, items, focus, selection))
        require(row['city_queues'] == active_queues(items), 'Original queue differs at the active chooser checkpoint')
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
    prior.attach_click(driver, replaced, 'ok')
    city_replaced = city('capital-replacement-confirmed', amended, [PROBE, POD])
    prior.attach_click(driver, city_replaced, 'waiting-row-1-glyph', [180, 605])
    deletion = picker('queue-first-row-open-for-delete', amended, [PROBE, POD], 1, 9)
    prior.attach_click(driver, deletion, 'delete')
    removed = waiting.replace_waiting(amended, [PROBE, POD], [POD])
    deleted = picker('queue-first-item-deleted', removed, [POD], 1, 9)
    prior.attach_click(driver, deleted, 'ok')
    city('capital-deletion-confirmed', removed, [POD])
    return [row['id'] for row in prefix]


def capture(args, spec, directory):
    source_spec, titles, reference = accepted(spec)
    source, session, sealed = prior.sources(args.inputs, source_spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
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
            prefix = route(driver, vision, reference)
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
                  'replayed_prefix': prefix, 'final_city_queues': active_queues([POD]),
                  'all_faction_roster_guard': 'exact typed original world except the deliberate capital queue edits'}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 capital queue edit cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original capital queue edit artifacts require owner-only permissions')
    before = fingerprint()
    case, = request['cases']
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original capital queue edit source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 capital queue edit capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
