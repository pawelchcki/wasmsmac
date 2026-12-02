#!/usr/bin/env python3
"""Select the original Yes to All for the single matching Quantum production project."""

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
from state_trace import workshop_t1180_quantum_apply_yes_original as affirmative

from ui.vision import VisionError

declined = affirmative.declined
HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-quantum-apply-all'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
YES_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-apply-yes.json'
working, prior, dome, protected, stock = declined.working, declined.prior, declined.dome, declined.protected, declined.stock
original, campaign, paint, require = declined.original, declined.campaign, declined.paint, declined.require
NEW_SLOT, OLD_SLOT = declined.NEW_SLOT, declined.OLD_SLOT
SIZE = prior.SIZE
PREFIX = affirmative.PREFIX


def fingerprint():
    digest = sha256(affirmative.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, YES_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, record = read_json(affirmative.CASES), read_json(YES_ARCHIVE)
    case, = suite['cases']
    require(record['repeat'] == 2 and record['reference']['adapter_sha256'] == affirmative.fingerprint() and
            (case['id'], campaign.digest(YES_ARCHIVE), case['input']['source_save_sha256']) ==
            (spec['affirmative_case'], spec['affirmative_archive_sha256'], spec['source_save_sha256']),
            'Original Yes to All must start at the repeat-backed default Yes production offer')
    source_spec, titles, _ = affirmative.accepted(case['input'])
    return source_spec, titles, validate_observations(record, suite)[case['id']]


def route(driver, vision, reference):
    sealed = vision.sealed

    def map_view(image, _):
        rows, _ = prior.probe.map_paint(image, vision, 3281)
        ink = (16, 228, 0)
        for identity, area, name in (('capital-label', (468, 328, 584, 343), 'Children of Earth'),
                                     ('oak-label', (663, 328, 789, 344), 'Resplendent Oak')):
            rows.append(paint.element(identity, 'text', name, paint.bounds(image, area, {ink}), 'glyph-pixels'))
        camera = dome.former.free.source.rover.map_camera.camera(driver)
        width = sealed['native']['map']['width']
        return rows, {'camera': camera, 'city_projection': {
            key: {'tile_xy': tile, 'tile_viewport_point': dome.known.flight.projection(tile, camera, width)}
            for key, tile in (('capital', prior.CAPITAL), ('oak', prior.OAK))}}

    def record(name, modal, painter, draft=None):
        row = vision.read_point(driver, name, modal, painter, draft)
        if name in ('production-offer-default', 'production-offer-yes-all-focused', 'production-yes-all-confirmed'):
            row['observed_trance_designs'] = [entry for entry in vision.worlds[name]['prototype_registry']
                                             if entry['slot'] in (OLD_SLOT, NEW_SLOT)]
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

    loaded = record('loaded-map', 0, map_view)
    prior.attach_key(driver, loaded, 'design-workshop', 'u')
    initial = card('workshop-default-draft', working.INITIAL, working.DEFAULT)
    trance_card, = (item['id'] for item in initial['roster'] if item['label'] == '9. TRANCE')
    prior.attach_click(driver, initial, trance_card)
    existing = card('fission-trance', working.FISSION, working.TRANCE, True)
    prior.attach_click(driver, existing, 'reactor')
    picker = record('fission-picker', 2, lambda im, observed: prior.picker(im, vision.vision, observed), working.FISSION)
    prior.attach_click(driver, picker, 'reactor-3')
    draft = card('quantum-working-draft', working.QUANTUM, working.WORKING, True, True)
    before = vision.origin
    recipes = sorted([*({**row, 'obsolete': 2} if row['slot'] == OLD_SLOT else row for row in before['prototype_registry']),
                      declined.NEW_ROW], key=lambda row: row['slot'])
    prior.attach_click(driver, draft, 'apply')
    vision.sealed = {**sealed, 'prototype_registry': recipes}
    vision.origin = {**before, 'prototype_registry': recipes}
    named = {**working.QUANTUM, 'custom_name': declined.NEW_NAME}
    offer = record('production-offer-default', 2, lambda im, _: declined.prompt(im, vision, 'yes'), named)
    for observed, expected in zip(vision.trace, reference['trace'][:len(PREFIX)], strict=True):
        require({k: v for k, v in observed.items() if k != 'input'} == {k: v for k, v in expected.items() if k != 'input'},
                'Original Yes route differs before the default offer is confirmed')
    matching = [row for row in before['queues'] if row['owner'] == 1 and row['project'] == OLD_SLOT]
    require(matching == [{'base_slot': 36, 'owner': 1, 'tile': prior.OAK, 'project': OLD_SLOT, 'waiting': [], 'minerals': 5}],
            'Original Yes to All offer does not match the observed single current project')
    oak, = matching
    prior.attach_click(driver, offer, 'yes-all', [225, 430])
    focus = record('production-offer-yes-all-focused', 2, lambda im, _: declined.prompt(im, vision, 'yes-all'), named)
    require(focus['native_world_sha256'] == offer['native_world_sha256'] and focus['observed_trance_designs'] == offer['observed_trance_designs'],
            'Original Yes to All focus changed the native world before OK')
    prior.attach_click(driver, focus, 'ok', [511, 460])
    queue = [{**row, 'project': NEW_SLOT} if row == oak else row for row in before['queues']]
    cities = [{**row, 'project_id': NEW_SLOT} if row['runtime_id'] == oak['base_slot'] else row
              for row in before['native']['bases']]
    vision.origin = {**vision.origin, 'queues': queue, 'native': {**before['native'], 'bases': cities}}
    committed = {**working.WORKING, 'name': declined.NEW_NAME.upper(), 'status': working.TRANCE['status']}
    final = card('production-yes-all-confirmed', working.QUANTUM, committed, True)
    default_yes = reference['trace'][-1]
    require({k: v for k, v in final.items() if k != 'id'} == {k: v for k, v in default_yes.items() if k != 'id'},
            'Original single-project Yes to All result differs from the measured default Yes result')
    return matching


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
            matching = route(driver, vision, reference)
        except ProtocolError:
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            campaign.write_json(directory / 'stopped-world.private.json', world)
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace, 'replayed_checkpoints': list(PREFIX),
                  'matching_owned_active_projects_before_answer': matching,
                  'registered_recipes_initial': prior.source_recipes(vision.worlds['loaded-map']),
                  'registered_recipes_final': [row for row in vision.worlds['production-yes-all-confirmed']['prototype_registry']
                                               if row['slot'] in (71, OLD_SLOT, 73, NEW_SLOT)]}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 Quantum Yes to All case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original Quantum Yes to All artifacts require owner-only permissions')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original Quantum Yes to All source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 Quantum Yes to All capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
