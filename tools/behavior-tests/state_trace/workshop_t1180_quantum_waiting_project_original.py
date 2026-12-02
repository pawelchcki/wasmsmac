#!/usr/bin/env python3
"""Compare genuine default Yes and Yes to All with one active and one waiting project."""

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
from state_trace import workshop_t1180_quantum_two_projects_original as pair
from ui import production_queue_locations_original as queue_ui
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1180-quantum-waiting-project'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
PAIR_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t1180-quantum-two-projects.json'
prior, dome, working, declined = pair.prior, pair.dome, pair.working, pair.declined
original, campaign, paint, require, protected, stock = pair.original, pair.campaign, pair.paint, pair.require, pair.protected, pair.stock
CITY, OAK, OLD, NEW = pair.CITY, pair.OAK, pair.OLD, pair.NEW
SCOUT = 2
SIZE = pair.SIZE
CAPITAL_SCOUT = {**pair.CAPITAL_INITIAL, 'project': SCOUT}
CAPITAL_WAITING = {**CAPITAL_SCOUT, 'waiting': [OLD]}


def fingerprint():
    digest = sha256(pair.fingerprint().encode('ascii'))
    for path in (Path(__file__), Path(queue_ui.__file__), CASES, DOCUMENT, PAIR_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def accepted(spec):
    source_spec, titles, _ = pair.accepted(spec)
    suite, archive = read_json(pair.CASES), read_json(PAIR_ARCHIVE)
    require(archive['repeat'] == 2 and archive['reference']['adapter_sha256'] == pair.fingerprint() and
            campaign.digest(PAIR_ARCHIVE) == spec['two_project_archive_sha256'],
            'Original waiting-project route requires the exact two-current-project archive')
    case = f'{pair.STEM}-{spec["production_answer"]}'
    return source_spec, titles, validate_observations(archive, suite)[case]


def replace_waiting(scope, before, after):
    home, = [q for q in scope['queues'] if q['base_slot'] == CITY]
    require(home == {**CAPITAL_SCOUT, 'waiting': before}, 'Original capital waiting list starts in an unexpected state')
    return {**scope, 'queues': [{**q, 'waiting': after} if q['base_slot'] == CITY else q for q in scope['queues']]}


def capital_view(image, vision, waiting, focus=None):
    city = dome.city
    elements = [dome.glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'CHILDREN OF EARTH'),
                dome.glyph(image, vision, 'project-name', (12, 638, 138, 655), (53, 61, 115), 'SCOUT PATROL'),
                dome.glyph(image, vision, 'project-estimate', (28, 726, 121, 743), (68, 100, 160), 'NO MINERALS')]
    elements.extend(city.control(image, vision, 'queue', 'QUEUE', (140, 570, 240, 596), (151, 578, 226, 593)))
    if focus is None:
        elements.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    elements.append(paint.element('queue-pane', 'panel', 'Production waiting list', paint.bounds(
        image, (139, 570, 242, 713), {queue_ui.city.OUTLINE, queue_ui.city.INSET}), 'painted-frame'))
    for index, top in enumerate(range(598, 710, 14), 1):
        selected = image.getpixel((150, top)) in queue_ui.city.SELECTED_TAB
        if selected != (index == focus):
            raise VisionError('Original waiting row focus differs')
        native_id = waiting[index - 1] if index <= len(waiting) else None
        color = queue_ui.BLACK if selected else (queue_ui.FILLED_INK if native_id is not None else queue_ui.EMPTY_INK)
        right = 238
        if selected:
            highlight = paint.bounds(image, (143, top, 239, top + 14), queue_ui.city.SELECTED_TAB)
            elements.append(paint.element('waiting-focus', 'selection-highlight', None, highlight,
                                          'painted-highlight', 'queue-pane'))
            # Keep black glyph pixels inside the selected face, away from the adjacent black trim.
            right = highlight[2]
        glyph = paint.bounds(image, (149, top + 2, right, top + 14), {color})
        elements.append(paint.element(f'waiting-row-{index}-glyph', 'text', 'Empty slot' if native_id is None else None,
                                      glyph, 'glyph-pixels', 'queue-pane', native_id=native_id, selected=selected))
    return elements, {'painted_project': 'Scout Patrol', 'waiting_focused_slot': focus}


def queue_view(image, vision, driver, waiting, focus, selected):
    city, picker = dome.city, dome.picker
    catalogue = pair.catalogue(driver)
    if (catalogue['first'], catalogue['selected']) != (0, selected):
        raise VisionError('Original waiting catalogue focus differs')
    elements, extra = capital_view(image, vision, waiting, focus)
    for index, option in enumerate(catalogue['options'][:catalogue['visible']]):
        area = city.naval.native_cell_region(index)
        x, y, r, _ = area
        name = f'option-{index}'
        elements.append(paint.element(name, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                                      'painted-frame', native_id=option['id'], selected=index == selected))
        elements.append(paint.element(f'{name}-label', 'text', option['label'], paint.bounds(
            image, (x + 3, y + 5, r - 2, y + 36), picker.TITLE_COLORS | {(218, 134, 119)}),
                                      'native-text-and-glyphs', name))
        for detail, (low, high) in enumerate(((81, 94), (94, 107))):
            elements.append(paint.element(f'{name}-detail-{detail}', 'text', option['details'][detail], paint.bounds(
                image, (x + 2, y + low, r - 2, y + high), {picker.DETAIL_COLOR}), 'native-text-and-glyphs', name))
    box = city.naval.native_cell_region(selected)
    elements.append(paint.element('focus-outline', 'selection-highlight', catalogue['options'][selected]['label'],
                                  paint.bounds(image, box, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{selected}'))
    for identity, area in queue_ui.FOOTER:
        x, y, r, b = area
        elements.extend(city.control(image, vision, identity, identity.upper(), area, (x + 5, y + 3, r - 5, b - 2)))
    for name, region, color in (('scroll-up', (865, 88, 887, 109), (53, 61, 115)),
                                ('scroll-down', (865, 476, 887, 502), (53, 61, 115)),
                                ('scroll-track', (860, 84, 891, 505), (28, 80, 99))):
        elements.append(paint.element(name, 'button' if name != 'scroll-track' else 'scrollbar', None,
                                      paint.bounds(image, region, {color}), 'painted-control'))
    return elements, {**extra, 'waiting_picker': catalogue}


def open_capital(driver, row):
    point = row['city_projection']['capital']['tile_viewport_point']
    require(point == [528, 312], 'Original capital map projection differs')
    sequence = driver.message_sequence
    driver.click(*point)
    delivery = read_json(Path(driver.log.name).parent / f'control-message-{sequence}.json')
    require((delivery['ok'], delivery['point'], delivery['messages'], delivery['target']['origin']) ==
            (True, point, [512, 513, 514], [0, 0]), 'Original capital map click receipt differs')
    row['input'] = {'control': 'capital-map-tile', 'click_viewport_point': point, 'messages': delivery['messages'],
                    'window_title': delivery['target']['title']}


def set_waiting(driver, vision, loaded):
    scope = vision.origin
    require(loaded['city_queues'] == [pair.CAPITAL_INITIAL, pair.OAK_INITIAL], 'Original waiting study has different starting queues')
    open_capital(driver, loaded)
    city = pair.read_city(driver, vision, 'capital-stockpile', 0, scope, lambda im: pair.city_view(im, vision, False))
    prior.attach_click(driver, city, 'change', [187, 724])
    for i, first, point in ((0, 10, [876, 99]), (1, 5, [877, 96])):
        page = pair.read_city(driver, vision, f'change-page-{i}', 1, scope,
                              lambda im: pair.picker_view(im, vision, driver, first, 25))
        prior.attach_click(driver, page, 'scroll-up', point)
    page = pair.read_city(driver, vision, 'change-page-2', 1, scope, lambda im: pair.picker_view(im, vision, driver, 0, 25))
    prior.attach_click(driver, page, 'option-4', [782, 121])
    focused = pair.read_city(driver, vision, 'change-scout-focus', 1, scope,
                             lambda im: pair.picker_view(im, vision, driver, 0, 4))
    require(focused['capital_picker']['options'][4]['id'] == SCOUT, 'Original capital choice is not Scout Patrol')
    prior.attach_click(driver, focused, 'ok', [561, 515])
    active = pair.replace_projects(scope, -69, SCOUT, {CITY})
    city = pair.read_city(driver, vision, 'capital-scout-active', 0, active, lambda im: capital_view(im, vision, []))
    require(city['city_queues'] == [CAPITAL_SCOUT, pair.OAK_INITIAL], 'Original Change did not set the intended active project')
    prior.attach_click(driver, city, 'close-city', [648, 524])
    vision.origin = active
    mapped = vision.read_point(driver, 'capital-scout-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    open_capital(driver, mapped)
    city = pair.read_city(driver, vision, 'capital-scout-reopened', 0, active, lambda im: capital_view(im, vision, []))
    prior.attach_click(driver, city, 'queue', [190, 585])
    page = pair.read_city(driver, vision, 'queue-picker', 1, active, lambda im: queue_view(im, vision, driver, [], 1, 5))
    prior.attach_click(driver, page, 'option-1', [377, 121])
    focused = pair.read_city(driver, vision, 'queue-trance-focus', 1, active, lambda im: queue_view(im, vision, driver, [], 1, 1))
    prior.attach_click(driver, focused, 'insert', [562, 515])
    inserted = replace_waiting(active, [], [OLD])
    row = pair.read_city(driver, vision, 'queue-trance-inserted', 1, inserted,
                         lambda im: queue_view(im, vision, driver, [OLD], 2, 1))
    prior.attach_click(driver, row, 'ok', [356, 515])
    city = pair.read_city(driver, vision, 'capital-waiting-confirmed', 0, inserted, lambda im: capital_view(im, vision, [OLD]))
    require(city['city_queues'] == [CAPITAL_WAITING, pair.OAK_INITIAL], 'Original Queue OK did not preserve the new waiting item')
    prior.attach_click(driver, city, 'close-city', [648, 524])
    vision.origin = inserted
    return vision.read_point(driver, 'waiting-project-map', 0, lambda im, _: pair.map_view(driver, vision, im))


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

    loaded = record('loaded-map', 0, lambda im, _: pair.map_view(driver, vision, im))
    require(loaded == {k: v for k, v in reference['trace'][0].items() if k != 'input'},
            'Original waiting-project reload differs from the accepted protected source')
    same_year = set_waiting(driver, vision, loaded)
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
    matching = [row for row in vision.origin['queues'] if row['owner'] == 1 and (row['project'] == OLD or OLD in row['waiting'])]
    require(matching == [CAPITAL_WAITING, pair.OAK_INITIAL] and offer['city_queues'] == matching,
            'Original production offer needs one owned active and one independent waiting old project')
    expected = next(row for row in reference['trace'] if row['id'] == 'production-offer-default')
    for key in ('draft', 'observed_trance_designs', 'locations', 'production_offer'):
        require(offer[key] == expected[key], f'Original waiting-project offer presentation differs for {key}')
    if answer == 'yes-to-all':
        prior.attach_click(driver, offer, 'yes-all', [225, 430])
        current = record('production-offer-yes-all-focused', 2, lambda im, _: declined.prompt(im, vision, 'yes-all'), named)
        require(current['native_world_sha256'] == offer['native_world_sha256'], 'Original Yes to All focus changed state before OK')
    else:
        current = offer
    prior.attach_click(driver, current, 'ok', [511, 460])
    vision.origin = replace_waiting(pair.replace_projects(vision.origin, OLD, NEW, {OAK}), [OLD], [NEW])
    committed = {**working.WORKING, 'name': declined.NEW_NAME.upper(), 'status': working.TRANCE['status']}
    final = card('production-answer-confirmed', working.QUANTUM, committed, True)
    require(final['city_queues'] == [{**CAPITAL_SCOUT, 'waiting': [NEW]}, {**pair.OAK_INITIAL, 'project': NEW}],
            'Original waiting-project answer assignments differ')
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
                  'matching_owned_production_before_answer': matching,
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
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1180 waiting-project cases')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original waiting-project artifacts require owner-only permissions')
    before = fingerprint()
    rows = []
    metadata = None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        reference, output = capture(args, case['input'], directory)
        require(metadata is None or metadata == reference, 'Original two protected instances used different source runtimes')
        metadata = reference
        rows.append({'id': case['id'], 'status': 'ok', 'output': output})
    require(fingerprint() == before, 'Original waiting-project source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract='reference.workshop_t1180_quantum_waiting_project.v1'), rows)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1180 waiting-project capture failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
