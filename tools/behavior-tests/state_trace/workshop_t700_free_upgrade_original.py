#!/usr/bin/env python3
"""Replay original TRACE700 through the late free Recon Speeder production offer."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import thorny_vineyard_production_original as source
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t700-free-upgrade.json'
DOCUMENT = HERE / 'workshop-t700-free-upgrade-contract.md'
original, prior, replay, campaign, paint = source.original, source.prior, source.replay, source.campaign, source.paint
city, glyph = source.city, source.glyph
WIDTH = [1024, 768]
TITLE = 'PRODUCTION CHIEF'
PREFIX = 'campaign-my2805-recon-speeder-'
OFFER = PREFIX + 'free-upgrade-proposal'
PRIMARY_SELECTED = PREFIX + 'free-upgrade-yes-selected'
PRIMARY_ACCEPTED = PREFIX + 'free-upgrade-accepted'
PRIMARY_PAID_NO = PREFIX + 'paid-upgrade-declined'
START_TURN = 701
FINAL_TURN = 705
OAK = [4, 38]
CHILDREN = [0, 38]
FIRST_LINE = 'SHALL I UPGRADE ALL FUTURE RECON ROVER (2-2-2) PRODUCTION TO THE RECON SPEEDER (2-2-2*2) MODEL'


def opening_offer(image, vision, selection):
    items = [
        paint.element('dialog', 'dialog', 'Production Chief', paint.bounds(image, (150, 251, 872, 548),
                                                                            {(73, 108, 61)}), 'painted-frame'),
        glyph(image, vision, 'title', (350, 260, 674, 281), paint.BLUE, TITLE, 'dialog'),
        glyph(image, vision, 'message-1', (178, 288, 843, 310), paint.BLUE, FIRST_LINE, 'dialog',
              alternate=FIRST_LINE.replace('SHALL I', 'SHALL |')),
        glyph(image, vision, 'message-2', (178, 310, 839, 328), paint.BLUE, 'AT NO COST?', 'dialog'),
    ]
    for identity, caption, top, alternate in (
            ('yes', 'YES.', 340, 'YOS.'), ('no', 'NO.', 362, None), ('yes-to-all', 'YES TO ALL.', 384, None)):
        focused = image.getpixel((700, top + 8)) in city.locator.SELECTED
        if focused != (identity == selection):
            raise VisionError('Original free upgrade choice has not reached the expected painted focus')
        items.extend((
            paint.element(identity, 'option', caption, paint.bounds(image, (180, top, 842, top + 22),
                                                                   paint.spatial.CONTROL_FILL),
                          'painted-control', 'dialog', selected=focused),
            glyph(image, vision, identity + '-label', (183, top + 2, 296, top + 19), paint.BLACK, caption,
                  identity, alternate=alternate),
        ))
    items.extend(city.control(image, vision, 'ok', 'OK', (180, 414, 842, 436), (489, 417, 533, 432)))
    return items


def fingerprint():
    digest = sha256(source.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def source_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE700 replay needs owner-only input files')
    private = replay.private_source
    seals = fixture['source_receipts']
    files = {name: read_json(private(folder / name, digest)) for name, digest in seals.items()}
    save = fixture['save']
    path = private(folder / save['filename'], save['sha256'])
    session = files['session.private.json']
    receipt = files['save-700.private.json']
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != save['filename'] or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            (receipt['year'], receipt['completed_turns']) != (2801, 700) or session['seed'] != 1 or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            (fixture['turns'], fixture['fusion_tech'], fixture['old_design'], fixture['new_design'],
             fixture['oak_tile'], fixture['children_tile']) != (list(range(701, 706)), 10, 65, 64, OAK, CHILDREN)):
        raise ProtocolError('Original TRACE700 runtime or save proof differs')
    offered, selected, accepted, engineer = (files[name + '.private.json'] for name in
                                             (OFFER, PRIMARY_SELECTED, PRIMARY_ACCEPTED, PRIMARY_PAID_NO))
    choices = files[OFFER + '.upgrade-elements.private.json']
    selected_paint = files[PRIMARY_SELECTED + '.focus.private.json']
    notice = files[PRIMARY_PAID_NO + '.reactor-notice-elements.private.json']
    if (offered != selected or choices['checkpoint_sha256'] != seals[OFFER + '.private.json'] or
            selected_paint['state_source_sha256'] != seals[OFFER + '.private.json'] or
            selected_paint['prior_frame_sha256'] != choices['frame_sha256'] or
            notice['checkpoint_sha256'] != seals[PRIMARY_PAID_NO + '.private.json'] or
            files[OFFER + '.ocr-lines.private.json']['frame_sha256'] != choices['frame_sha256']):
        raise ProtocolError('Original primary confirmation evidence is disconnected from the native checkpoints')
    return path, session, {year: files[f'my{year}.private.json']['state'] for year in range(2801, 2805)}, {
        'worlds': {'proposal': offered, 'accepted-pending-paid': accepted, 'engineer-after-paid-no': engineer},
        'choices': choices, 'focus': selected_paint, 'paid_ui': files[PRIMARY_ACCEPTED + '.ocr.private.json'],
        'engineer_ui': notice,
    }


def engineer_notice(image, vision):
    expected = 'ALL OF OUR PROTOTYPES HAVE BEEN MODIFIED TO USE THE NEW FUSION REACTOR.'
    items = [
        paint.element('dialog', 'dialog', 'Chief Engineer',
                      paint.bounds(image, (150, 251, 872, 388), {(73, 108, 61)}), 'painted-frame'),
        glyph(image, vision, 'title', (350, 236, 674, 280), paint.BLUE, 'CHIEF ENGINEER', 'dialog'),
        glyph(image, vision, 'message-1', (178, 286, 844, 310), paint.BLUE, expected, 'dialog'),
        *city.control(image, vision, 'ok', 'OK', (179, 319, 845, 345), (489, 325, 533, 341)),
    ]
    return items


def project_sites(world):
    sites = {}
    for key, location in (('oak', OAK), ('children', CHILDREN)):
        matches = [row for row in world['queues'] if row['tile'] == location and row['owner'] == 1]
        if len(matches) != 1:
            raise ProtocolError('Original TRACE700 Gaian city site is missing or ambiguous')
        sites[key] = matches[0]
    return sites


def gaian_research(world):
    gaia = world['native']['players'][0]
    if gaia['id'] != 1 or not gaia['is_human']:
        raise ProtocolError('Original TRACE700 lost the human Gaian faction')
    return {'fusion_owned': 10 in gaia['owned_tech_ids'], 'research_target': gaia['research_target'],
            'research_accumulated': gaia['research_accumulated']}


def old_rovers(world):
    return [unit for unit in world['native']['units'] if (unit['owner'], unit['prototype_id']) == (1, 65)]


def native_point(driver, vision, folder, controller, label, painter, expected_turn, expected_modal):
    frame = folder / f'{label}.png'
    deadline, error = time.monotonic() + 24, None
    time.sleep(.65)
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            raw = original.native(driver)
            world = source.accepted.source.support.original_world(driver, controller, raw)
            if (raw['turn'], world['all_faction_diplomacy']['modal']) != (expected_turn, expected_modal):
                raise VisionError('Original TRACE700 proposal calendar or mode has not settled')
            image = replay.screenshot(frame, vision)
            if list(image.size) != WIDTH:
                raise ProtocolError('Original TRACE700 replay must use the physical 1024 by 768 frame')
            items = painter(image)
            sites = project_sites(world)
            with closing(original.NativeMemory(driver)) as memory:
                anchors, production = city.naval.map_anchors, source.rover.production
                names = {identity: memory.text(memory.address(production.BASE_TABLE + queue['base_slot'] *
                                                               production.BASE_STRIDE + anchors.BASE_NAME_OFFSET))
                         for identity, queue in sites.items()}
            if names != {'oak': 'Resplendent Oak', 'children': 'Children of Earth'}:
                raise ProtocolError(f'Original TRACE700 native city names differ: {names}')
            balances = city.energy.balances(driver)
            point = {'id': label, 'native_turn': expected_turn, 'modal': expected_modal, 'city_names': names,
                     'cities': sites, 'gaian_research': gaian_research(world), 'all_faction_energy': balances,
                     'old_rovers': old_rovers(world), 'world': prior.traced_world(world),
                     'native_design_registry': world['prototype_registry'],
                     'locations': prior.location_set(items), 'viewport_size': WIDTH}
            if label.startswith('MY'):
                point['camera'] = source.rover.map_camera.camera(driver)
            campaign.write_json(folder / f'{label}.private.json', {'state': world, 'observation': point})
            return point
        except (VisionError, ValueError) as fault:
            error = fault
            time.sleep(.25)
    raise ProtocolError(f'Original TRACE700 checkpoint {label} did not settle: {error}')


def begin_offer(driver, vision, folder, controller):
    replay.pods.stock.prepare_round(driver, vision, folder, 'my2805-review')
    original.timing.hold_units(driver)
    replay.opening.wait_turn_complete(driver, vision, folder / 'my2805-preturn.png')
    driver.click(890, 584)
    return native_point(driver, vision, folder, controller, 'first-offer',
                        lambda image: opening_offer(image, vision, 'yes'), FINAL_TURN, 1)


def run_route(driver, vision, folder, controller):
    trace = []
    for year in range(2801, 2805):
        if year > 2801:
            _, acknowledgments = replay.advance(driver, vision, folder, controller, year)
            if acknowledgments:
                raise ProtocolError('Original TRACE700 ordinary research prefix has an unexpected acknowledgment')
        point = native_point(driver, vision, folder, controller, f'MY{year}',
                             lambda image: source.map_view(image, vision, 'other', year)[0], year - 2100, 0)
        trace.append(point)
    trace[-1]['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    offered = begin_offer(driver, vision, folder, controller)
    trace.append(offered)
    for index in (1, 2):
        city.click(driver, offered, 'no', (224, 372))
        selected = native_point(driver, vision, folder, controller, f'no-{index}-focused',
                                lambda image: opening_offer(image, vision, 'no'), FINAL_TURN, 1)
        trace.append(selected)
        city.click(driver, selected, 'ok', (511, 424))
        if index == 1:
            offered = native_point(driver, vision, folder, controller, 'second-offer',
                                   lambda image: opening_offer(image, vision, 'yes'), FINAL_TURN, 1)
            trace.append(offered)
    trace.append(native_point(driver, vision, folder, controller, 'engineer-after-two-no',
                              lambda image: engineer_notice(image, vision), FINAL_TURN, 1))
    return trace


def registry_changes(before, after):
    left, right = ({row['slot']: row for row in group} for group in (before, after))
    return [{'slot': slot, 'before': left.get(slot), 'after': right.get(slot)}
            for slot in sorted(left.keys() | right.keys()) if left.get(slot) != right.get(slot)]


def primary_outcome(receipts):
    world = receipts['worlds']
    quote, accepted, engineering = (world[name] for name in ('proposal', 'accepted-pending-paid', 'engineer-after-paid-no'))
    before, ordered, after = map(project_sites, (quote, accepted, engineering))
    initial, committed, left = (row['prototype_registry'] for row in (quote, accepted, engineering))
    changes = registry_changes(initial, committed)
    if (before['oak']['project'], ordered['oak']['project'], after['oak']['project']) != (65, 64, 64):
        raise ProtocolError('Original primary Yes-to-All did not retain the observed production substitution')
    if ([stage['oak']['minerals'] for stage in (before, ordered, after)] != [21, 21, 21] or
            not (before['children'] == ordered['children'] == after['children']) or
            any(old_rovers(stage) != old_rovers(quote) for stage in (accepted, engineering)) or
            [entry['slot'] for entry in changes] != [64] or
            (changes[0]['before']['flags'], changes[0]['after']['flags']) != (389, 133)):
        raise ProtocolError('Original primary Yes-to-All or paid No source does not preserve the observed scope')
    points = []
    for phase, observed in world.items():
        energy = {player: row['energy'] for player, row in observed['all_faction_diplomacy']['relationships'].items()}
        if energy['player:1'] != 333:
            raise ProtocolError('Original primary free proposal or paid No has a different treasury')
        point = {'id': 'uninterrupted-' + phase, 'native_turn': observed['native']['turn'],
                 'world': prior.traced_world(observed), 'cities': project_sites(observed),
                 'gaian_research': gaian_research(observed), 'old_rovers': old_rovers(observed),
                 'native_design_registry': observed['prototype_registry'], 'all_faction_energy': energy}
        points.append(point)
    choices = receipts['choices']
    focus = receipts['focus']
    selection = focus['selection_input']
    decision = next(row for row in choices['elements'] if row['id'] == 'yes-to-all')
    x, y = selection
    left_x, top, right_x, bottom = decision['row_bounds']
    if (not left_x <= x < right_x or not top <= y < bottom or
            [row['id'] for row in focus['painted_change_in_choice_row_coordinates'] if row['changed_pixels']] != ['yes-to-all']):
        raise ProtocolError('Original primary Yes-to-All focus lacks a measured input or painted change')
    first_items = [paint.element(row['id'], 'button' if row['id'] == 'ok' else 'option',
                                 row['observed_label'], row['row_bounds'], 'painted-control',
                                 **({'selected': row['id'] == 'yes-to-all'} if row['id'] != 'ok' else {}))
                   for row in choices['elements']]
    points[0]['locations'] = prior.location_set(first_items)
    points[0]['viewport_size'] = WIDTH
    points[0]['yes_to_all_viewport_point'] = selection
    paid_ui = receipts['paid_ui']
    points[1]['locations'] = prior.location_set([
        paint.element(f'paid-choice-{i}', 'button' if label == 'OK' else 'option', label, bounds, 'painted-control')
        for i, (bounds, label) in enumerate(paid_ui['measured_controls'])
    ])
    points[1]['field_upgrade_quote'] = {'cost': 150, 'reserve': 333}
    engineer_ui = receipts['engineer_ui']
    points[2]['locations'] = prior.location_set([
        paint.element('ok', 'button', 'OK', engineer_ui['observed_ok_bounds'], 'painted-control')
    ])
    return {'trace': points, 'free_reply_design_changes': changes,
            'paid_no_to_engineer_design_changes': registry_changes(committed, left)}


def observe_outcome(trace, original_branch):
    before, no_1, offer_2, no_2, finish = trace[4:]
    pieces = ((False, 10, 52), (False, 10, 55), (False, 10, 58), (False, 10, 61))
    for index, (point, tech) in enumerate(zip(trace[:4], pieces, strict=True)):
        if (tuple(point['gaian_research'][key] for key in ('fusion_owned', 'research_target', 'research_accumulated')) != tech
                or point['cities']['oak']['project'] != 65 or point['cities']['oak']['minerals'] != 18 + index or
                point['all_faction_energy']['player:1'] != 318 + 5 * index or
                [row for row in point['native_design_registry'] if 64 <= row['slot'] <= 127] !=
                [row for row in trace[0]['native_design_registry'] if 64 <= row['slot'] <= 127]):
            raise ProtocolError('Original TRACE700 research, production or design prefix differs')
    for point in (before, no_1, offer_2, no_2, finish):
        if (point['gaian_research'] != {'fusion_owned': True, 'research_target': -1, 'research_accumulated': 63} or
                point['cities'] != before['cities'] or point['old_rovers'] != before['old_rovers'] or
                point['all_faction_energy'] != before['all_faction_energy'] or
                any(point['world'][key] != before['world'][key] for key in
                    ('native', 'queues', 'selection', 'tiles', 'entity_locations', 'diplomacy'))):
            raise ProtocolError('Original TRACE700 free refusal changed an unscoped actor, faction or city')
    if (before['all_faction_energy']['player:1'] != 333 or len(before['old_rovers']) != 5 or
            before['cities']['oak']['project'] != 65 or before['cities']['oak']['minerals'] != 21):
        raise ProtocolError('Original TRACE700 free proposal has a different Gaian starting boundary')
    initial, first, again, last = (point['native_design_registry'] for point in (trace[3], before, offer_2, finish))
    for offered, focused in ((before, no_1), (offer_2, no_2)):
        if offered['native_design_registry'] != focused['native_design_registry']:
            raise ProtocolError('Original NO focus unexpectedly changed the registry')
    by_slot = {row['slot']: row for row in first}
    rec = by_slot[64]
    if ((rec['name'], rec['chassis'], rec['weapon'], rec['armor'], rec['reactor'], rec['cost'], rec['flags']) !=
            ('Recon Speeder', 1, 1, 1, 2, 3, 389) or
            (by_slot[65]['name'], by_slot[65]['obsolete'], by_slot[65]['flags']) != ('Recon Rover', 2, 5)):
        raise ProtocolError('Original TRACE700 free proposal has different original blueprint components')
    first_no, second_no = registry_changes(first, again), registry_changes(again, last)
    if ([row['slot'] for row in first_no] != [65] or first_no[0]['after'] != {**first_no[0]['before'], 'flags': 13} or
            [row['slot'] for row in second_no] != [1, 64, 65, 66, 67, 69, 127]):
        raise ProtocolError('Original TRACE700 repeated free proposal boundaries changed')
    ending = {row['slot']: row for row in last}
    primary_end = {row['slot']: row for row in original_branch['trace'][-1]['native_design_registry']}
    if ((ending[64]['flags'], ending[65]['flags'], ending[65]['obsolete']) != (133, 525, 0) or
            (primary_end[64]['flags'], primary_end[65]['flags'], primary_end[65]['obsolete']) != (133, 5, 2) or
            any(ending[slot] != primary_end[slot] for slot in (1, 64, 66, 67, 68, 69, 127))):
        raise ProtocolError('Original TRACE700 independent Engineer boundary or comparison differs')
    return {'tech_boundary_design_changes': registry_changes(initial, first), 'first_no_design_changes': first_no,
            'second_no_to_engineer_design_changes': second_no, 'oak_after_two_no': finish['cities']['oak'],
            'primary_oak_after_yes_to_all_and_paid_no': original_branch['trace'][-1]['cities']['oak'],
            'gaia_reserve_at_both_boundaries': finish['all_faction_energy']['player:1'],
            'paid_prompt_observed_on_independent_route': False}


def compare_opening_prefix(trace, references):
    results = []
    for point in trace[:4]:
        year = 2100 + point['native_turn']
        reference = references[year]
        original_native = point['world']['native']
        observed_units = [{key: value for key, value in unit.items() if key != 'home_base_id'}
                          for unit in original_native['units']]
        truth = reference['native']
        results.append({'year': year, 'primary_gaian_research': gaian_research(reference),
                        'primary_gaian_cities': project_sites(reference),
                        'native_actors_without_added_home_fields_equal': observed_units == truth['units'],
                        'native_cities_equal': original_native['bases'] == truth['bases'],
                        'native_players_equal': original_native['players'] == truth['players'],
                        'native_design_registry_equal': point['native_design_registry'] == reference['prototype_registry']})
    return results


def capture(args, fixture, directory):
    save, session, references, primary = source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE700 replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE700 runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original TRACE700 replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE700 replay has another slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save']['sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original TRACE700 initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2801)
        controller = campaign.Campaign(driver, vision, directory, saves)
        actual = source.accepted.source.support.original_world(driver, controller, raw)
        comparison = source.cityless.loaded_comparison(actual, references[2801])
        trace = run_route(driver, vision, directory, controller)
        branch = primary_outcome(primary)
        outcome = observe_outcome(trace, branch)
        for path in (save, copied):
            replay.private_source(path, fixture['save']['sha256'])
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        result = {'load': loaded, 'source_comparison': comparison, 'trace': trace,
                  'opening_prefix_primary_comparison': compare_opening_prefix(trace, references),
                  'uninterrupted': branch, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE700 upgrade request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE700 replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE700 replay adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE700 free Production Chief replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
