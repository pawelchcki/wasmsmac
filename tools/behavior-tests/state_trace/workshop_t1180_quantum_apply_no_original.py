#!/usr/bin/env python3
"""Apply the Quantum Trance design and decline the original production change."""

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
from state_trace import workshop_t1180_quantum_draft_cancel_original as working
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-quantum-apply-no'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
DRAFT_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-draft-cancel.json'
prior, dome, protected, stock = working.prior, working.dome, working.protected, working.stock
original, campaign, paint, require = working.original, working.campaign, working.paint, working.require
NEW_SLOT, OLD_SLOT = 74, 72
SIZE = prior.SIZE
NEW_NAME = 'Trance Scout Squad'
NEW_ROW = {'slot': NEW_SLOT, 'name': NEW_NAME, 'chassis': 0, 'weapon': 0, 'armor': 0,
           'reactor': 3, 'capacity': 0, 'cost': 6, 'abilities': 262144, 'obsolete': 0, 'flags': 261, 'prototyped': True}


def fingerprint():
    digest = sha256(working.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, DRAFT_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, record = read_json(working.CASES), read_json(DRAFT_ARCHIVE)
    case, = suite['cases']
    require(record['repeat'] == 2 and record['reference']['adapter_sha256'] == working.fingerprint() and
            (case['id'], campaign.digest(DRAFT_ARCHIVE), case['input']['source_save_sha256']) ==
            (spec['working_case'], spec['working_archive_sha256'], spec['source_save_sha256']),
            'Original Apply needs the pinned repeat-backed Quantum working draft')
    source_spec, _ = working.accepted(case['input'])
    return source_spec, case['input']['working_preview_titles'], validate_observations(record, suite)[case['id']]


def prompt(image, vision, focused):
    title = 'PRODUCTION CHIEF'
    title_bounds = paint.bounds(image, (176, 294, 847, 320), {(49, 78, 44)})
    body_bounds = paint.bounds(image, (176, 321, 847, 446), {(49, 78, 44)})
    result = [paint.element('prompt-title-panel', 'panel', title, title_bounds, 'painted-frame'),
              dome.glyph(image, vision, 'prompt-title', (395, 297, 627, 315), paint.BLUE, title, 'prompt-title-panel'),
              paint.element('prompt-body-panel', 'panel', 'Production upgrade decision', body_bounds, 'painted-frame')]
    ocr = vision.vision
    for number, area, expected in (
            (1, (180, 325, 840, 345), 'SHALL I UPGRADE ALL FUTURE TRANCE SCOUT INFANTRY (1-1T-1 TRANCE) PRODUCTION TO THE TRANCE SCOUT'),
            (2, (180, 346, 840, 365), 'SQUAD (1-1T-1*3 TRANCE) MODEL AT NO COST?')):
        text, ink = prior.fusion.COMPONENT.read_ink(image, area, paint.BLUE, ocr)
        cleaned = text.replace(' | ', ' I ').replace('}', ')').replace('1-1F-1*3', '1-1T-1*3')
        if cleaned != expected:
            raise VisionError(f'Original Production Chief line {number} differs: {text}')
        result.append(paint.element(f'prompt-line-{number}', 'text', expected, ink, 'glyph-pixels', 'prompt-body-panel'))
    for identity, label, y in (('yes', 'YES.', 376), ('no', 'NO.', 398), ('yes-all', 'YES TO ALL.', 420)):
        selected = image.getpixel((800, y + 9)) in paint.SELECTED_FILL
        if selected != (focused == identity):
            raise VisionError('Original Production Chief prompt focus differs')
        region = (178, y, 843, y + 20)
        color = paint.SELECTED_FILL if selected else {(103, 91, 181), (28, 80, 99)}
        face = paint.bounds(image, region, color)
        text, ink = prior.fusion.COMPONENT.read_ink(image, (183, y + 2, 300, y + 18), paint.BLACK, ocr)
        if text != label and (identity, text) != ('yes', 'YOS.'):
            raise VisionError(f'Original Production Chief choice differs: {text}')
        result.extend((paint.element(identity, 'option', label, face, 'painted-control', 'prompt-body-panel', selected=selected),
                       paint.element(f'{identity}-label', 'text', label, ink, 'glyph-pixels', identity)))
    result.extend(dome.city.control(image, vision, 'ok', 'OK', (178, 450, 843, 470), (485, 453, 535, 469)))
    return result, {'production_offer': {'old_design': OLD_SLOT, 'target_design': NEW_SLOT, 'energy_quote': 0, 'focus': focused}}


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
        sites = {'capital': prior.CAPITAL, 'oak': prior.OAK}
        return rows, {'camera': camera, 'city_projection': {
            key: {'tile_xy': tile, 'tile_viewport_point': dome.known.flight.projection(tile, camera, width)}
            for key, tile in sites.items()}}

    def record(name, modal, painter, draft=None):
        row = vision.read_point(driver, name, modal, painter, draft)
        if name not in PREFIX:
            row['observed_trance_designs'] = [entry for entry in vision.worlds[name]['prototype_registry']
                                             if entry['slot'] in (OLD_SLOT, NEW_SLOT)]
        return row

    def card(name, draft, spec, readouts=False, variant=False, roster_target=False):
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
            if roster_target:
                cell, = (element for element in components if element['id'] == 'roster-3')
                left, top, right, _ = cell['bounds']
                text, bounds = prior.fusion.COMPONENT.read_ink(image, (left + 3, top + 2, right - 2, top + 15),
                                                               prior.nested.ROSTER_GLYPH, vision.vision)
                if text != '11. TRANCE':
                    raise VisionError(f'Original new Trance roster label differs: {text}')
                cell['label'] = text
                label, = (element for element in components if element['id'] == 'roster-3-label')
                label.update(label=text, bounds=bounds)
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
    before, = (option for option in picker['reactor_options'] if option['reactor_id'] == 3)
    require(before['available'] and not before['selected'] and before['label'] == 'QUANTUM CHAMBER',
            'Original Quantum reactor option differs before Apply')
    prior.attach_click(driver, picker, 'reactor-3')
    draft = card('quantum-working-draft', working.QUANTUM, working.WORKING, True, True)
    for observed, expected in zip((loaded, initial, existing, picker, draft), reference['trace'][:5], strict=True):
        require({k: v for k, v in observed.items() if k != 'input'} == {k: v for k, v in expected.items() if k != 'input'},
                'Original Apply route differs from the accepted working draft prefix')

    baseline = vision.origin
    original_recipes = baseline['prototype_registry']
    require(all(row['slot'] != NEW_SLOT for row in original_recipes), 'Original Apply starts with slot74 registered')

    def expect_registry(old_changes):
        recipes = sorted([*({**row, **old_changes} if row['slot'] == OLD_SLOT else row for row in original_recipes),
                          NEW_ROW], key=lambda row: row['slot'])
        vision.sealed = {**sealed, 'prototype_registry': recipes}
        vision.origin = {**baseline, 'prototype_registry': recipes}

    prior.attach_click(driver, draft, 'apply')
    expect_registry({'obsolete': 2})
    named = {**working.QUANTUM, 'custom_name': NEW_NAME}
    default = record('production-offer-default', 2, lambda im, _: prompt(im, vision, 'yes'), named)
    prior.attach_click(driver, default, 'no', [222, 408])
    no = record('production-offer-no-focused', 2, lambda im, _: prompt(im, vision, 'no'), named)
    prior.attach_click(driver, no, 'ok', [511, 460])
    expect_registry({'obsolete': 0, 'flags': 13})
    committed = {**working.WORKING, 'name': NEW_NAME.upper(), 'status': working.TRANCE['status']}
    post = card('production-no-confirmed', working.QUANTUM, committed, True)
    prior.attach_click(driver, post, 'done')
    closed = record('workshop-done', 0, map_view)
    prior.attach_key(driver, closed, 'design-workshop', 'u')
    reopened = card('workshop-reopened', {**working.INITIAL, 'slot': 75},
                    {**working.DEFAULT, 'status': 'DESIGNING NEW UNIT (SLOT #12)'}, roster_target=True)
    prior.attach_click(driver, reopened, 'roster-3')
    card('registered-quantum-reopened', working.QUANTUM, committed, True)


PREFIX = (*working.BASE_PHASES, 'quantum-working-draft')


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
            route(driver, vision, reference)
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
                  'registered_recipes_initial': prior.source_recipes(vision.worlds['loaded-map']),
                  'registered_recipes_final': [row for row in vision.worlds['registered-quantum-reopened']['prototype_registry']
                                               if row['slot'] in (71, OLD_SLOT, 73, NEW_SLOT)]}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 Quantum Apply case')
    case, = request['cases']
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original Quantum Apply artifacts require owner-only permissions')
    before = fingerprint()
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original Quantum Apply source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract=case['algorithm']),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 Quantum Apply capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
