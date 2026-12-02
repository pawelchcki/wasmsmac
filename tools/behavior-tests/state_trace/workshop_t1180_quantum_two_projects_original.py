#!/usr/bin/env python3
"""Compare genuine default Yes and Yes to All with two matching current projects."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from state_trace import workshop_t1180_quantum_apply_all_original as single
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-quantum-two-projects'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
BASE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-apply-all.json'
prior, dome, working, declined = single.prior, single.dome, single.working, single.declined
original, campaign, paint, require, protected, stock = single.original, single.campaign, single.paint, single.require, single.protected, single.stock
CITY, OAK, OLD, NEW = 35, 36, 72, 74
SIZE = prior.SIZE
CAPITAL_INITIAL = {'base_slot': CITY, 'owner': 1, 'tile': prior.CAPITAL, 'project': -69, 'waiting': [], 'minerals': 0}
OAK_INITIAL = {'base_slot': OAK, 'owner': 1, 'tile': prior.OAK, 'project': OLD, 'waiting': [], 'minerals': 5}
TWO = [{**CAPITAL_INITIAL, 'project': OLD}, OAK_INITIAL]


def fingerprint():
    digest = sha256(single.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, BASE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    suite, archive = read_json(single.CASES), read_json(BASE_ARCHIVE)
    case, = suite['cases']
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == single.fingerprint() and
            (case['id'], campaign.digest(BASE_ARCHIVE), case['input']['source_save_sha256']) ==
            (spec['single_project_case'], spec['single_project_archive_sha256'], spec['source_save_sha256']),
            'Original two-project route requires the exact one-project Yes to All archive')
    source_case, = read_json(prior.CASEFILES[1180])['cases']
    draft_case, = read_json(working.CASES)['cases']
    return source_case['input'], draft_case['input']['working_preview_titles'], validate_observations(archive, suite)[case['id']]


def replace_projects(scope, previous, current, sites):
    covered = {row['base_slot'] for row in scope['queues'] if row['base_slot'] in sites and row['project'] == previous}
    require(covered == sites, 'Original queue transition starts from an unexpected native project')
    return {**scope,
            'queues': [{**q, 'project': current} if q['base_slot'] in sites else q for q in scope['queues']],
            'native': {**scope['native'], 'bases': [{**b, 'project_id': current} if b['runtime_id'] in sites else b
                                                   for b in scope['native']['bases']]}}


def map_view(driver, vision, image):
    elements, _ = prior.probe.map_paint(image, vision, 3281)
    ink = (16, 228, 0)
    for key, search, label in (('capital-label', (468, 328, 584, 343), 'Children of Earth'),
                               ('oak-label', (663, 328, 789, 344), 'Resplendent Oak')):
        elements.append(paint.element(key, 'text', label, paint.bounds(image, search, {ink}), 'glyph-pixels'))
    camera = dome.former.free.source.rover.map_camera.camera(driver)
    width = vision.sealed['native']['map']['width']
    projection = {key: {'tile_xy': tile, 'tile_viewport_point': dome.known.flight.projection(tile, camera, width)}
                  for key, tile in (('capital', prior.CAPITAL), ('oak', prior.OAK))}
    return elements, {'camera': camera, 'city_projection': projection}


def catalogue(driver):
    picker, widgets = dome.picker, dome.city.widgets
    with closing(dome.former.queue_geometry.QueueMemory(driver)) as memory:
        handle = memory.address(picker.PICKER_WINDOW)
        if (memory.word(handle) != memory.address(picker.PICKER_CLASS) or not memory.word(handle + widgets.WIN_VISIBLE) & 1 or
                memory.word(handle + widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original capital Choose Production is hidden')
        owner, active, selected, _, start = struct.unpack('<iIiii', memory.read(handle + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(handle + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + CITY * picker.anchors.BASE_RECORD_BYTES)
        require((owner, active, cols, rows, width, height, count, visible) == (1, address, 5, 4, 135, 108, 27, 20) and
                0 <= selected < count and 0 <= start < count, 'Original capital chooser identity differs')
        lists = [dome.former.read_catalogue_list(memory, handle + picker.PICKER_FIRST_LIST + i * picker.PICKER_LIST_BYTES, count)
                 for i in range(3)]
    options = [{'id': i, 'label': label, 'details': [turns, effect]}
               for (i, label), (_, turns), (_, effect) in zip(*lists, strict=True)]
    require(options[1] == {'id': OLD, 'label': 'Trance Scout Infantry', 'details': ['-No Minerals-', '1-1t-1']},
            'Original Fission Trance project is missing or differs in the capital catalogue')
    return {'selected': selected, 'first': start, 'visible': visible, 'options': options}


def picker_view(image, vision, driver, first, selected):
    picker, city = dome.picker, dome.city
    actual = catalogue(driver)
    if (actual['first'], actual['selected']) != (first, selected):
        raise VisionError(f"Original city picker page/focus differs: {actual['first']}, {actual['selected']}")
    items = []
    for offset, option in enumerate(actual['options'][first:first + actual['visible']]):
        number = offset + first
        area = city.naval.native_cell_region(offset)
        x, y, r, _ = area
        name = f'option-{number}'
        items.extend((paint.element(name, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                                    'painted-frame', native_id=option['id'], selected=number == selected),
                      paint.element(f'{name}-label', 'text', option['label'], paint.bounds(
                          image, (x + 3, y + 5, r - 2, y + 36), picker.TITLE_COLORS | {(218, 134, 119)}),
                                    'native-text-and-glyphs', name)))
        for i, (low, high) in enumerate(((81, 94), (94, 107))):
            details = paint.bounds(image, (x + 2, y + low, r - 2, y + high), {picker.DETAIL_COLOR})
            items.append(paint.element(f'{name}-detail-{i}', 'text', option['details'][i], details,
                                       'native-text-and-glyphs', name))
    if first <= selected < first + actual['visible']:
        area = city.naval.native_cell_region(selected - first)
        items.append(paint.element('focus-outline', 'selection-highlight', actual['options'][selected]['label'],
                                   paint.bounds(image, area, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{selected}'))
    for identity, area in picker.FOOTER:
        x, y, r, b = area
        items.extend(city.control(image, vision, identity, identity.upper(), area, (x + 5, y + 3, r - 5, b - 2)))
    for name, region, color in (('scroll-up', (865, 88, 887, 109), (53, 61, 115)),
                                ('scroll-down', (865, 476, 887, 502), (53, 61, 115)),
                                ('scroll-track', (860, 84, 891, 505), (28, 80, 99))):
        items.append(paint.element(name, 'button' if name != 'scroll-track' else 'scrollbar', None,
                                   paint.bounds(image, region, {color}), 'painted-control'))
    return items, {'capital_picker': actual}


def city_view(image, vision, queued):
    city = dome.city
    elements = [dome.glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH')]
    elements.extend(city.control(image, vision, 'change', 'CHANGE', (137, 712, 239, 736), (148, 717, 228, 731)))
    elements.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    for i, label in enumerate(('TRANCE SCOUT', 'INFANTRY') if queued else ('STOCKPILE', 'ENERGY')):
        top = 638 + i * 15
        color = (53, 61, 115) if queued else (235, 235, 235)
        elements.append(dome.glyph(image, vision, f'project-name-{i + 1}', (10, top, 138, top + 16), color, label))
    if queued:
        elements.append(dome.glyph(image, vision, 'project-estimate', (28, 726, 121, 743), (68, 100, 160), 'NO MINERALS'))
    return elements, {'painted_project': 'Trance Scout Infantry' if queued else 'Stockpile Energy'}


def read_city(driver, vision, name, modal, scope, painter):
    path = vision.path / f'{name}.png'
    previous, detail = None, None
    time.sleep(.65)
    deadline = time.monotonic() + 26
    while time.monotonic() < deadline:
        driver.snapshot(path)
        native = original.native(driver)
        world = prior.support.original_world(driver, vision.controller, native)
        balances = dome.city.energy.balances(driver)
        require(prior.world_scope(world, balances) == scope, 'Original city route changed a guarded native field')
        if (native['turn'], world['all_faction_diplomacy']['modal']) != (1181, modal):
            previous = None
            time.sleep(.25)
            continue
        try:
            image = prior.replay.screenshot(path, vision)
            elements, extra = painter(image)
        except VisionError as fault:
            detail, previous = str(fault), None
            time.sleep(.25)
            continue
        counts = Counter(unit['owner'] for unit in native['units'])
        row = {'id': name, 'modal': modal, 'native_turn': native['turn'], 'viewport_size': SIZE,
               'city_queues': [q for q in world['queues'] if q['owner'] == 1], 'native_world_sha256': typed_digest(scope),
               'all_faction_energy': balances, 'faction_vehicle_counts': {f'player:{i}': counts[i] for i in range(1, 8)},
               'locations': prior.prior.location_set(elements), **extra}
        if row == previous:
            vision.worlds[name] = world
            vision.trace.append(row)
            campaign.write_json(vision.path / f'{name}.private.json', {'observation': row, 'world': world})
            return row
        previous = row
        time.sleep(.25)
    raise ProtocolError(f'Original city control checkpoint {name} did not settle: {detail}')


def second_project(driver, vision, loaded):
    scope = vision.origin
    require(loaded['city_queues'] == [CAPITAL_INITIAL, OAK_INITIAL], 'Original two-project case has a different starting queue')
    point = loaded['city_projection']['capital']['tile_viewport_point']
    require(point == [528, 312], 'Original capital map projection differs')
    index = driver.message_sequence
    driver.click(*point)
    delivery = read_json(Path(driver.log.name).parent / f'control-message-{index}.json')
    require((delivery['ok'], delivery['point'], delivery['messages'], delivery['target']['origin']) ==
            (True, point, [512, 513, 514], [0, 0]), 'Original capital map click receipt differs')
    loaded['input'] = {'control': 'capital-map-tile', 'click_viewport_point': point, 'messages': delivery['messages'],
                       'window_title': delivery['target']['title']}
    city = read_city(driver, vision, 'capital-base-control', 0, scope, lambda im: city_view(im, vision, False))
    prior.attach_click(driver, city, 'change', [187, 724])
    for name, first, click in (('capital-picker', 10, [876, 99]), ('capital-picker-page-1', 5, [877, 96])):
        row = read_city(driver, vision, name, 1, scope, lambda im: picker_view(im, vision, driver, first, 25))
        prior.attach_click(driver, row, 'scroll-up', click)
    page = read_city(driver, vision, 'capital-picker-page-2', 1, scope, lambda im: picker_view(im, vision, driver, 0, 25))
    prior.attach_click(driver, page, 'option-1', [377, 121])
    focus = read_city(driver, vision, 'capital-trance-focused', 1, scope, lambda im: picker_view(im, vision, driver, 0, 1))
    prior.attach_click(driver, focus, 'ok', [561, 515])
    updated = replace_projects(scope, -69, OLD, {CITY})
    queued = read_city(driver, vision, 'capital-trance-queued', 0, updated, lambda im: city_view(im, vision, True))
    require(queued['city_queues'] == TWO, 'Original capital confirmation did not leave two matching projects')
    prior.attach_click(driver, queued, 'close-city', [648, 524])
    vision.origin = updated
    return vision.read_point(driver, 'two-project-map', 0, lambda im, _: map_view(driver, vision, im))


def route(driver, vision, reference, answer):
    sealed = vision.sealed

    def record(name, modal, painter, draft=None):
        row = vision.read_point(driver, name, modal, painter, draft)
        if name in ('production-offer-default', 'production-offer-yes-all-focused', 'production-answer-confirmed'):
            row['observed_trance_designs'] = [entry for entry in vision.worlds[name]['prototype_registry'] if entry['slot'] in (OLD, NEW)]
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

    loaded = record('loaded-map', 0, lambda im, _: map_view(driver, vision, im))
    require(loaded == {k: v for k, v in reference['trace'][0].items() if k != 'input'},
            'Original two-project reload differs from the accepted protected source')
    same_year = second_project(driver, vision, loaded)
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
    matching = [row for row in vision.origin['queues'] if row['owner'] == 1 and row['project'] == OLD]
    require(matching == TWO and offer['city_queues'] == TWO, 'Original production offer needs two real owned active old projects')
    expected = next(row for row in reference['trace'] if row['id'] == 'production-offer-default')
    for key in ('draft', 'observed_trance_designs', 'locations', 'production_offer'):
        require(offer[key] == expected[key], f'Original two-project offer presentation differs for {key}')
    if answer == 'yes-to-all':
        prior.attach_click(driver, offer, 'yes-all', [225, 430])
        current = record('production-offer-yes-all-focused', 2, lambda im, _: declined.prompt(im, vision, 'yes-all'), named)
        require(current['native_world_sha256'] == offer['native_world_sha256'], 'Original Yes to All focus changed state before OK')
    else:
        current = offer
    prior.attach_click(driver, current, 'ok', [511, 460])
    vision.origin = replace_projects(vision.origin, OLD, NEW, {CITY, OAK})
    committed = {**working.WORKING, 'name': declined.NEW_NAME.upper(), 'status': working.TRANCE['status']}
    final = card('production-answer-confirmed', working.QUANTUM, committed, True)
    require(final['city_queues'] == [{**q, 'project': NEW} for q in TWO], 'Original two-project answer assignments differ')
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
            matching = route(driver, vision, reference, spec['production_answer'])
        except ProtocolError:
            world = prior.support.original_world(driver, vision.controller, original.native(driver))
            campaign.write_json(directory / 'stopped-world.private.json', world)
            raise
        require(protected.verify_wine_mapping(driver, source, source_spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['source_save_sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['source_save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'load': loaded, 'isolation': isolation, 'trace': vision.trace, 'answer': spec['production_answer'],
                  'matching_owned_active_projects_before_answer': matching,
                  'registered_recipes_initial': prior.source_recipes(vision.worlds['loaded-map']),
                  'registered_recipes_final': [row for row in vision.worlds['production-answer-confirmed']['prototype_registry']
                                               if row['slot'] in (71, OLD, 73, NEW)]}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 two-project cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original two-project artifacts require owner-only permissions')
    before = fingerprint()
    rows = []
    metadata = None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        reference, output = capture(args, case['input'], directory)
        require(metadata is None or metadata == reference, 'Original two protected instances used different source runtimes')
        metadata = reference
        rows.append({'id': case['id'], 'status': 'ok', 'output': output})
    require(fingerprint() == before, 'Original two-project source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract='reference.workshop_t1180_quantum_two_projects.v1'), rows)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 two-project capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
