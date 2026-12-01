#!/usr/bin/env python3
"""Replay original BR641 through full funded Rover Formers production."""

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
from state_trace import ai_late_solar_flares_original as solar
from state_trace import thorny_vineyard_production_original as organic
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/thorny-vineyard-funded-production.json'
SOURCE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-thorny-vineyard-production.json'
DOCUMENT = HERE / 'thorny-vineyard-funded-production-contract.md'
original, prior, replay, campaign, paint = organic.original, organic.prior, organic.replay, organic.campaign, organic.paint
city = organic.city
PRICE, RESERVE = 296, 315
CITY, SITE, DESIGN = organic.CITY, organic.SITE, organic.DESIGN
TURN = 643
SIZE = organic.VIEWPORT
PREFIX_PHASES = organic.PHASES[:organic.PHASES.index('funded-quote') + 1]


def fingerprint():
    digest = sha256((organic.fingerprint() + solar.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SOURCE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def source_fixture(spec):
    source_suite = read_json(organic.CASES)
    source_case, = source_suite['cases']
    source = source_case['input']
    if (spec['source_case'], spec['source_archive_sha256'], spec['save_sha256'], spec['funded_native_turn'],
            spec['funded_price'], spec['starting_reserve'], spec['starting_stock'], spec['design_id'],
            spec['city_slot'], spec['city_tile']) != (
            source_case['id'], campaign.digest(SOURCE_ARCHIVE), source['save']['sha256'], TURN, PRICE,
            RESERVE, 2, DESIGN, CITY, SITE):
        raise ProtocolError('Original funded Thorny Vineyard source identity differs')
    recorded = read_json(SOURCE_ARCHIVE)
    outputs = validate_observations(recorded, source_suite)
    if recorded['repeat'] != 2:
        raise ProtocolError('Original funded Thorny Vineyard requires the exact two-repeat prefix')
    return source, outputs[source_case['id']]


def observed_funded_prefix(driver, vision, source):
    observe = vision.observe

    def map_point(phase, year):
        return observe(phase, lambda image: organic.map_view(image, vision, phase, year), 0)

    def city_point(phase, project='ROVER FORMERS', returned=False):
        return observe(phase, lambda image: organic.city_view(image, vision, project, returned), 0)

    def key(point, name):
        point['input_key'] = name
        original.base.raw_key(driver, name)

    point = map_point('loaded', 2742)
    key(point, 'b')
    point = observe('naming', lambda image: organic.naming_view(driver, image, vision, vision.naming), 1)
    city.click(driver, point, 'ok', (390, 344))
    point = observe('founded-notice', lambda image: organic.founded_notice(image, vision), 1)
    city.click(driver, point, 'ok', (511, 432))
    point = city_point('city-open', 'RECON ROVER')
    city.click(driver, point, 'change', (187, 724))
    point = observe('picker-open', lambda image: organic.picker_view(driver, image, vision, 2), 1)
    city.click(driver, point, 'option-5', (242, 232))
    point = observe('picker-focused', lambda image: organic.picker_view(driver, image, vision, 5), 1)
    city.click(driver, point, 'ok', (561, 515))
    point = city_point('queued')
    city.click(driver, point, 'hurry', (187, 746))
    point = observe('shortfall-quote', lambda image: organic.quote_view(image, vision, False), 1)
    key(point, 'Escape')
    point = city_point('shortfall-dismissed', returned=True)
    key(point, 'Escape')
    point = map_point('pre-turn-map', 2742)
    point['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    _, acknowledgments = replay.advance(driver, vision, vision.path, vision.controller, 2743)
    if acknowledgments:
        raise ProtocolError('Original funded Thorny Vineyard prefix has unexpected acknowledgment')
    point = map_point('post-turn-map', 2743)
    key(point, 'ctrl+b')
    point = observe('locator', lambda image: organic.locator_view(image, vision), 1)
    city.click(driver, point, 'zoom', (567, 334))
    point = city_point('city-reopened')
    city.click(driver, point, 'hurry', (187, 746))
    quote = observe('funded-quote', lambda image: organic.quote_view(image, vision, True), 1)
    recorded = source['trace'][:len(PREFIX_PHASES)]
    for index, (live, previous) in enumerate(zip(vision.trace, recorded, strict=True)):
        if index == len(PREFIX_PHASES) - 1:
            previous = {key: value for key, value in previous.items() if key != 'input_key'}
        if live != previous:
            raise ProtocolError(f'Original live prefix differs at {live["id"]} from the exact organic trace')
    return quote


def snapshot_state(vision, label, world, items, camera=False, **details):
    native = world['native']
    stack = organic.gaian_stack(native)
    registered, = (row for row in world['prototype_registry'] if row['slot'] == DESIGN)
    point = {'id': label, 'native_turn': native['turn'], 'modal': world['all_faction_diplomacy']['modal'],
             'city': vision.native_city(world), 'existing_design': registered,
             'all_faction_energy': city.energy.balances(vision.driver), 'gaian_units': stack,
             'selection': world['active_selection'], 'world': prior.traced_world(world),
             'locations': prior.location_set(items), 'viewport_size': SIZE, **details}
    if camera:
        point['camera'] = organic.rover.map_camera.camera(vision.driver)
    campaign.write_json(vision.path / f'{label}.private.json', {'state': world, 'observation': point})
    return point


class FundedVision(organic.ThornyVision):
    def __init__(self, path, driver, saves, primary_city):
        super().__init__(path, driver, saves, primary_city)
        self.pending_year = None
        self.notices = []

    def close_known_prompt(self, driver, image):
        if self.pending_year != 2744:
            return super().close_known_prompt(driver, image)
        rgb = image.convert('RGB')
        try:
            items = solar.announcement(rgb, self)
        except VisionError:
            return super().close_known_prompt(driver, image)
        raw = original.native(driver)
        world = organic.accepted.source.support.original_world(driver, self.controller, raw)
        if world['all_faction_diplomacy']['modal'] != 1 or self.notices:
            raise ProtocolError('Original funded Thorny Vineyard Solar Flares notice has an unverified mode')
        flare, intakes = solar.native_values(driver, raw)
        point = snapshot_state(self, 'solar-flares-notice', world, items, pending_year=self.pending_year,
                               flare_word=flare, native_city_intakes=intakes)
        rgb.save(self.path / 'solar-flares-notice.png')
        ok = organic.accepted.source.support.center(items, 'ok')
        city.click(driver, point, 'ok', ok)
        campaign.write_json(self.path / 'solar-flares-notice.json', point)
        self.notices.append(point)
        return True


def selected_full_payment(image, vision):
    glyph = organic.glyph
    cost_area, reserve_area = (210, 325, 817, 344), (208, 345, 460, 364)
    if (paint.text(image, cost_area, paint.BLUE, vision.vision) !=
            'THORNY VINEYARD CAN COMPLETE ROVER FORMERS RAPIDLY AT AN ENERGY COST OF 296. WE HAV' or
            paint.text(image, reserve_area, paint.BLUE, vision.vision) != '315 ENERGY CREDITS IN RESERVE.'):
        raise VisionError('Original selected full-payment quote text has not settled')
    items = [
        glyph(image, vision, 'title', (393, 298, 630, 317), paint.BLUE, 'OPERATIONS DIRECTOR'),
        paint.element('cost', 'text', 'Thorny Vineyard can complete Rover Formers rapidly at an energy cost of 296.',
                      paint.bounds(image, cost_area, {paint.BLUE}), 'glyph-pixels'),
        glyph(image, vision, 'reserves', reserve_area, paint.BLUE, '315 ENERGY CREDITS IN RESERVE.'),
    ]
    rows = [('never-mind', 'NEVER MIND.', 'EVER MIND.', 381),
            ('spend', 'SPEND 296 ENERGY CREDITS.', 'PEND 296 ENERGY CREDITS.', 408),
            ('partial', 'MAKE PARTIAL PAYMENT.', 'LAKE PARTIAL PAYMENT.', 408)]
    for index, (identity, label, alternate, right) in enumerate(rows):
        y = 376 + index * 22
        selected = image.getpixel((800, y + 17)) in city.locator.SELECTED
        if selected != (identity == 'spend'):
            raise VisionError('The original full 296-credit option does not have exclusive focus')
        items.extend((
            paint.element(identity, 'option', label, paint.bounds(image, (210, y - 1, 812, y + 20),
                                                                   paint.spatial.CONTROL_FILL),
                          'painted-control', selected=selected),
            glyph(image, vision, f'{identity}-label', (225, y + 3, right, y + 18), paint.BLACK, label,
                  identity, alternate=alternate),
        ))
    items.extend(city.control(image, vision, 'ok', 'OK', (208, 449, 812, 472), (475, 452, 548, 469)))
    return items, {'quote': {'cost': PRICE, 'reserve': RESERVE, 'selected': 'spend', 'full_payment_visible': True}}


def observe(vision, label, painter, modal, native_turn, minerals, reserve, camera=False):
    frame = vision.path / f'{label}.png'
    deadline, error = time.monotonic() + 22, None
    time.sleep(.65)
    while time.monotonic() < deadline:
        vision.driver.snapshot(frame)
        try:
            raw = original.native(vision.driver)
            world = organic.accepted.source.support.original_world(vision.driver, vision.controller, raw)
            site = vision.native_city(world)
            energy = city.energy.balances(vision.driver)
            if (world['all_faction_diplomacy']['modal'] != modal or not site or
                    (raw['turn'], energy['player:1'], site['queue']['project'], site['queue']['minerals']) != (
                    native_turn, reserve, DESIGN, minerals)):
                raise VisionError('Original funded Thorny Vineyard native state is still settling')
            image = replay.screenshot(frame, vision)
            if list(image.size) != SIZE:
                raise ProtocolError('Original funded Thorny Vineyard must use the physical 1024 by 768 viewport')
            items, details = painter(image)
            return snapshot_state(vision, label, world, items, camera, **details)
        except (VisionError, ValueError) as fault:
            error = fault
            time.sleep(.25)
    raise ProtocolError(f'Original funded Thorny Vineyard {label} did not settle: {error}')


def capture(args, spec, directory):
    fixture, source = source_fixture(spec)
    save, session, primary, primary_found, direct_city = organic.source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original funded Thorny Vineyard replay')
    with ExitStack() as cleanup:
        menu = original.base.FactionVision()
        cleanup.callback(menu.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original funded Thorny Vineyard runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original funded Thorny Vineyard replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original funded Thorny Vineyard replay has an unrelated slot in its selector')
        copied = saves / organic.SAVE
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, spec['save_sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original funded Thorny Vineyard initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        vision = FundedVision(directory, driver, saves, direct_city)
        cleanup.callback(vision.vision.close)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = organic.load(driver, vision, directory)
        initial = organic.accepted.source.support.original_world(driver, vision.controller, raw)
        compared = {'reloaded': organic.cityless.loaded_comparison(initial, primary)}
        quote = observed_funded_prefix(driver, vision, source)
        found = read_json(directory / 'founded-notice.private.json')['state']
        compared['founded'] = organic.cityless.loaded_comparison(found, primary_found)
        if loaded != source['load'] or compared != source['source_comparison']:
            raise ProtocolError('Original funded Thorny Vineyard Load or founding projection differs')
        trace, outcome = paid_route(driver, vision, quote)
        for path in (save, copied):
            replay.private_source(path, spec['save_sha256'])
        output = {'verified_prefix': {'phases': list(PREFIX_PHASES), 'source_sha256': spec['source_archive_sha256'],
                                      'source_comparison': compared},
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=spec['save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original funded Thorny Vineyard request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original funded Thorny Vineyard replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original funded Thorny Vineyard adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


def birth_view(image, vision):
    items, _ = organic.map_view(image, vision, 'final-map', 2744)
    for identity, area, label in (
            ('unit-name', (12, 640, 123, 652), 'ROVER FORMERS'),
            ('unit-stats', (12, 652, 123, 667), '(0-1-2)'),
            ('unit-home', (12, 669, 120, 680), 'THORNY VINEYARD'),
            ('unit-moves', (12, 681, 132, 695), 'MOVES: 2'),
            ('unit-orders', (12, 696, 123, 708), 'NO ORDERS'),
    ):
        items.append(organic.glyph(image, vision, identity, area, organic.accepted.UNIT_INK, label))
    return items, {}


def paid_route(driver, vision, quote):
    city.click(driver, quote, 'spend', (280, 408))
    selected = observe(vision, 'full-payment-selected', lambda image: selected_full_payment(image, vision),
                       1, TURN, 2, RESERVE)
    if (selected['world'] != quote['world'] or selected['all_faction_energy'] != quote['all_faction_energy'] or
            any(unit['prototype_id'] == DESIGN for unit in selected['gaian_units'])):
        raise ProtocolError('Original full-payment focus unexpectedly altered the funded source')
    city.click(driver, selected, 'ok', (510, 460))
    paid = observe(vision, 'paid-city', lambda image: organic.city_view(image, vision, 'ROVER FORMERS'),
                   0, TURN, 40, RESERVE - PRICE)
    paid['input_key'] = 'Escape'
    original.base.raw_key(driver, 'Escape')
    preturn = observe(vision, 'paid-map', lambda image: organic.map_view(image, vision, 'pre-turn-map', 2743),
                      0, TURN, 40, RESERVE - PRICE, camera=True)
    preturn['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    vision.pending_year = 2744
    _, acknowledgments = replay.advance(driver, vision, vision.path, vision.controller, 2744)
    if acknowledgments != 1 or len(vision.notices) != 1:
        raise ProtocolError('Original funded Thorny Vineyard transition has different acknowledgment count')
    notice, = vision.notices
    born = observe(vision, 'born', lambda image: birth_view(image, vision), 0, 644, 2, 20, camera=True)
    trace = [quote, selected, paid, preturn, notice, born]
    return trace, verify_result(trace)


def verify_result(trace):
    quote, selected, paid, preturn, notice, born = trace
    source_world, paid_world = selected['world'], paid['world']
    expected_bases = [{**base, 'raw_minerals': 40} if base['runtime_id'] == CITY else base
                      for base in source_world['native']['bases']]
    expected_queues = [paid['city']['queue'] if row['base_slot'] == CITY else row for row in source_world['queues']]
    if (paid_world['native'] != {**source_world['native'], 'bases': expected_bases} or
            paid_world['queues'] != expected_queues or
            any(paid_world[key] != source_world[key] for key in ('tiles', 'prototypes', 'selection', 'entity_locations')) or
            paid_world != preturn['world']):
        raise ProtocolError('Original full payment altered unscoped native actors, positions or projects')
    gaia = 'player:1'
    expected_energy = {**selected['all_faction_energy'], gaia: RESERVE - PRICE}
    expected_diplomacy = {**source_world['diplomacy'], 'modal': 0}
    original_relationships = expected_diplomacy['relationships']
    expected_diplomacy['relationships'] = {**original_relationships,
                                           gaia: {**original_relationships[gaia], 'energy': RESERVE - PRICE}}
    if ((quote['all_faction_energy'], paid['all_faction_energy'], preturn['all_faction_energy']) !=
            (selected['all_faction_energy'], expected_energy, expected_energy) or
            paid_world['diplomacy'] != expected_diplomacy):
        raise ProtocolError('Original full payment changed another faction or did not debit the measured 296')
    if (notice['native_turn'], notice['pending_year'], notice['modal'], notice['flare_word']) != (644, 2744, 1, 1):
        raise ProtocolError('Original Solar Flares notice has an unverified calendar or flare flag')
    if notice['city']['queue'] != paid['city']['queue'] or notice['all_faction_energy'][gaia] != 19:
        raise ProtocolError('Original Solar Flares pause changed the held Gaian production state before birth')
    if any(unit['prototype_id'] == DESIGN for point in trace[:-1] for unit in point['gaian_units']):
        raise ProtocolError('Original Rover Formers was already present before the measured notice acknowledgment')
    matches = [unit for unit in born['gaian_units'] if unit['prototype_id'] == DESIGN]
    if len(matches) != 1:
        raise ProtocolError('Original settled turn did not contain exactly one new Rover Formers')
    actor, = matches
    if (actor['runtime_id'], actor['owner'], [actor['x'], actor['y']], actor['home_base_id'],
            actor['movement_spent'], actor['order_code'], actor['damage'], actor['work']) != (
            148, 1, SITE, CITY, 0, 0, 0, 0):
        raise ProtocolError('Original newly built Rover Formers has different native identity or location')
    if (born['selection'] != {'mode': 1, 'selected_native_slot': actor['runtime_id']} or
            [unit for unit in born['gaian_units'] if unit['runtime_id'] != actor['runtime_id']] != notice['gaian_units'] or
            born['city']['queue'] != {**paid['city']['queue'], 'minerals': 2} or
            any(point['existing_design'] != quote['existing_design'] for point in trace)):
        raise ProtocolError('Original first Rover Formers settlement altered the design or unaffected stack')
    if born['all_faction_energy'] != {**notice['all_faction_energy'], gaia: 20}:
        raise ProtocolError('Original funded production did not preserve the verified settled faction balances')
    return {'price': PRICE, 'actor': actor, 'paid_city': paid['city'], 'settled_city': born['city'],
            'design': born['existing_design'], 'birth_before_chief_planetologist_ok': False}


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original funded Thorny Vineyard replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
