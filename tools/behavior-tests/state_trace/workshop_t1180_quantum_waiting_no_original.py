#!/usr/bin/env python3
"""Record genuine No with one active and one waiting Fission Trance project."""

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
STEM = 'workshop-t1180-quantum-waiting-no'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
WAITING_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-waiting-project.json'
PREVIOUS_NO_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-apply-no.json'
prior, dome, working, declined = waiting.prior, waiting.dome, waiting.working, waiting.declined
original, campaign, require, protected, stock = waiting.original, waiting.campaign, waiting.require, waiting.protected, waiting.stock
OLD, NEW = waiting.OLD, waiting.NEW
SIZE = waiting.SIZE
QUEUES = [waiting.CAPITAL_WAITING, waiting.pair.OAK_INITIAL]
PUBLISHED = ('capital-waiting-confirmed', 'production-offer-default', 'production-offer-no-focused',
             'production-no-confirmed')


def fingerprint():
    digest = sha256(waiting.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, WAITING_ARCHIVE, PREVIOUS_NO_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, _ = waiting.accepted({**spec, 'production_answer': 'default-yes'})
    cases = validate_observations(read_json(WAITING_ARCHIVE), read_json(waiting.CASES))
    previous_case, = read_json(declined.CASES)['cases']
    decline = validate_observations(read_json(PREVIOUS_NO_ARCHIVE), read_json(declined.CASES))[previous_case['id']]
    for path, digest, adapter in ((WAITING_ARCHIVE, spec['waiting_prefix_archive_sha256'], waiting),
                                  (PREVIOUS_NO_ARCHIVE, spec['previous_no_archive_sha256'], declined)):
        archive = read_json(path)
        require(campaign.digest(path) == digest and archive['repeat'] == 2 and
                archive['reference']['adapter_sha256'] == adapter.fingerprint(),
                'Original refusal requires the exact protected waiting and earlier No evidence')
    expected_waiting = cases[spec['waiting_prefix_case']]
    require((expected_waiting['load'], expected_waiting['isolation']) == (decline['load'], decline['isolation']),
            'Original refusal does not share the verified save load and isolation identity')
    return source_spec, titles, expected_waiting, decline


def route(driver, vision, reference, earlier_no):
    sealed = vision.sealed

    def record(name, modal, painter, draft=None):
        row = vision.read_point(driver, name, modal, painter, draft)
        if name in PUBLISHED[1:]:
            row['observed_trance_designs'] = [entry for entry in vision.worlds[name]['prototype_registry']
                                             if entry['slot'] in (OLD, NEW)]
        return row

    def card(name, draft, spec, readouts=False, variant=False):
        def measure(image, observed):
            if variant:
                title, bounds = prior.fusion.COMPONENT.read_ink(image, (369, 204, 655, 226), stock.WORKSHOP_TEXT, vision.vision)
                if title not in vision.spec['working_preview_titles']:
                    raise VisionError(f'Original Quantum working preview title differs: {title}')
                components, fields = prior.workshop(driver, image, vision, observed, {**spec, 'name': title})
                components = [item for item in components if item['id'] != 'preview-name']
                del fields['preview']['name']
                fields['preview']['title_varies_between_captures'] = True
                campaign.write_json(vision.path / f'{name}-title.private.json', {'title': title, 'bounds': bounds, 'size': SIZE,
                                    'frame_sha256': campaign.digest(vision.path / f'{name}.png')})
            else:
                components, fields = prior.workshop(driver, image, vision, observed, spec)
            if readouts:
                fields['preview_readouts'] = working.preview_readouts(image, vision, observed['reactor_id'])
            return components, fields
        return record(name, 1, measure, draft)

    loaded = record('loaded-map', 0, lambda im, _: waiting.pair.map_view(driver, vision, im))
    require(loaded == {k: v for k, v in reference['trace'][0].items() if k != 'input'},
            'Original waiting-branch refusal reload differs from the accepted protected source')
    same_year = waiting.set_waiting(driver, vision, loaded)
    prior.attach_key(driver, same_year, 'design-workshop', 'u')
    initial = card('workshop-default-draft', working.INITIAL, working.DEFAULT)
    trance_card, = (item['id'] for item in initial['roster'] if item['label'] == '9. TRANCE')
    prior.attach_click(driver, initial, trance_card)
    existing = card('fission-trance', working.FISSION, working.TRANCE, True)
    prior.attach_click(driver, existing, 'reactor')
    picker = record('fission-picker', 2, lambda im, observed: prior.picker(im, vision.vision, observed), working.FISSION)
    prior.attach_click(driver, picker, 'reactor-3')
    draft = card('quantum-working-draft', working.QUANTUM, working.WORKING, True, True)
    pre = vision.origin
    recipes = sorted([*({**row, 'obsolete': 2} if row['slot'] == OLD else row for row in pre['prototype_registry']),
                      declined.NEW_ROW], key=lambda row: row['slot'])
    prior.attach_click(driver, draft, 'apply')
    vision.sealed = {**sealed, 'prototype_registry': recipes}
    vision.origin = {**pre, 'prototype_registry': recipes}
    named = {**working.QUANTUM, 'custom_name': declined.NEW_NAME}
    offer = record('production-offer-default', 2, lambda im, _: declined.prompt(im, vision, 'yes'), named)
    require(offer['city_queues'] == QUEUES, 'Original production refusal needs both guarded project references')
    prefix = reference['trace'][:-1]
    require(len(vision.trace) == len(prefix) and all(actual == expected for actual, expected in
            zip(vision.trace[:-1], prefix[:-1], strict=True)) and
            offer == {key: value for key, value in prefix[-1].items() if key != 'input'},
            'Original refusal changed the accepted current and waiting prefix before the decision')
    prior.attach_click(driver, offer, 'no', [222, 408])
    focused = record('production-offer-no-focused', 2, lambda im, _: declined.prompt(im, vision, 'no'), named)
    require(focused['native_world_sha256'] == offer['native_world_sha256'], 'Original No focus changed state before OK')
    expected_no = {row['id']: row for row in earlier_no['trace']}
    for key in ('draft', 'observed_trance_designs', 'locations', 'production_offer'):
        require(focused[key] == expected_no[focused['id']][key], f'Original No focus differs for {key}')
    prior.attach_click(driver, focused, 'ok', [511, 460])
    final_recipes = {row['slot']: row for row in expected_no['production-no-confirmed']['observed_trance_designs']}
    settled = [{**entry, **final_recipes.get(entry['slot'], {})} for entry in recipes]
    vision.origin = {**pre, 'prototype_registry': settled}
    vision.sealed = {**sealed, 'prototype_registry': settled}
    committed = {**working.WORKING, 'name': declined.NEW_NAME.upper(), 'status': working.TRANCE['status']}
    final = card('production-no-confirmed', working.QUANTUM, committed, True)
    require(final['city_queues'] == QUEUES, 'Original No changed a guarded active project or waiting entry')
    return [row['id'] for row in prefix]


def capture(args, spec, directory):
    source_spec, titles, reference, earlier_no = accepted(spec)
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
            prefix = route(driver, vision, reference, earlier_no)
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
        output = {'load': loaded, 'isolation': isolation, 'trace': [row for row in vision.trace if row['id'] in PUBLISHED],
                  'answer': spec['production_answer'], 'replayed_prefix': prefix,
                  'matching_owned_production_before_answer': QUEUES,
                  'registered_recipes_initial': prior.source_recipes(vision.worlds['loaded-map']),
                  'registered_recipes_final': [row for row in vision.worlds['production-no-confirmed']['prototype_registry']
                                               if row['slot'] in (71, OLD, 73, NEW)]}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 waiting-No cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original waiting-No artifacts require owner-only permissions')
    before = fingerprint()
    case, = request['cases']
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original waiting-No source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 waiting-No capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
