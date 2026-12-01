#!/usr/bin/env python3
"""Replay original TRACE700 through the actual paid field Recon Speeder upgrade."""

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
from state_trace import workshop_t700_free_upgrade_original as free
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t700-paid-upgrade.json'
DOCUMENT = HERE / 'workshop-t700-paid-upgrade-contract.md'
SOURCE_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t700-free-upgrade.json'
original, prior, replay, campaign, paint = free.original, free.prior, free.replay, free.campaign, free.paint
city, glyph = free.city, free.glyph
WIDTH = free.WIDTH
PRICE, RESERVE = 150, 333
OLD, NEW = 65, 64


def paid_offer(image, vision, selection):
    items = [
        paint.element('dialog', 'dialog', 'Operations Director',
                      paint.bounds(image, (150, 251, 872, 539), {(73, 108, 61)}), 'painted-frame'),
        glyph(image, vision, 'title', (350, 259, 674, 281), paint.BLUE, 'OPERATIONS DIRECTOR', 'dialog'),
    ]
    for index, (region, caption, alternate) in enumerate((
            ((386, 288, 849, 311), 'SHALL WE UPGRADE ALL OF OUR OBSOLETE RECON ROVER (2-2-2) UNITS TO', None),
            ((386, 309, 849, 331), 'THE NEW RECON SPEEDER (2-2-2*2) MODEL AT A COST OF 150 ENERGY', None),
            ((386, 331, 849, 352), 'CREDITS? (333 AVAILABLE).', 'CREDITS? (333 AVAILABLE}.')), 1):
        items.append(glyph(image, vision, f'message-{index}', region, paint.BLUE, caption, 'dialog', alternate=alternate))
    for identity, caption, top, shape, ink in (
            ('field-no', 'NO, WE CAN’T AFFORD THAT.', 421, (179, 419, 844, 443), (184, 426, 472, 441)),
            ('field-yes', 'YES, WE NEED TO MODERNIZE OUR WEAPONRY.', 442, (179, 442, 844, 465), (184, 445, 529, 461))):
        selected = image.getpixel((700, top + 9)) in city.locator.SELECTED
        if selected != (identity == selection):
            raise VisionError('Original field upgrade choices have not reached the measured focus')
        items.extend((
            paint.element(identity, 'option', caption, paint.bounds(image, shape, paint.spatial.CONTROL_FILL),
                          'painted-control', 'dialog', selected=selected),
            glyph(image, vision, identity + '-label', ink, paint.BLACK, caption, identity),
        ))
    items.extend(city.control(image, vision, 'ok', 'OK', (179, 469, 844, 493), (489, 476, 533, 491)))
    return items


def verify_eligible(world, energy, project):
    old = free.old_rovers(world)
    sites = free.project_sites(world)
    if (world['native']['turn'], world['all_faction_diplomacy']['modal'], energy['player:1'],
            sites['oak']['project'], sites['oak']['minerals']) != (705, 1, RESERVE, project, 21):
        raise ProtocolError('Original case does not have the measured field upgrade eligibility')
    if ([unit['runtime_id'] for unit in old] != [42, 43, 44, 45, 46] or
            not all(([unit['x'], unit['y']], unit['home_base_id']) == (free.CHILDREN, -1) for unit in old)):
        raise ProtocolError('Original field upgrade does not have the verified five source actors')
    registry = {row['slot']: row for row in world['prototype_registry']}
    if (registry[NEW]['name'], registry[NEW]['reactor'], registry[OLD]['name'], registry[OLD]['obsolete']) != (
            'Recon Speeder', 2, 'Recon Rover', 2):
        raise ProtocolError('Original field upgrade has different source and destination models')


def fingerprint():
    digest = sha256(free.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, SOURCE_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(free.CASES)
    source_case, = suite['cases']
    if (spec['source_case'], spec['source_archive_sha256'], spec['save_sha256'], spec['pending_native_turn'],
            spec['source_design_id'], spec['replacement_design_id'], spec['quoted_price'], spec['quoted_reserve'],
            spec['standing_tile'], spec['target_actor_slots'], spec['production_city_tile']) != (
            source_case['id'], campaign.digest(SOURCE_ARCHIVE), source_case['input']['save']['sha256'], 705,
            OLD, NEW, PRICE, RESERVE, free.CHILDREN, [42, 43, 44, 45, 46], free.OAK):
        raise ProtocolError('Original paid field upgrade case differs from the verified free proposal')
    archived = read_json(SOURCE_ARCHIVE)
    outputs = validate_observations(archived, suite)
    if archived['repeat'] != 2:
        raise ProtocolError('Original paid field upgrade needs the exact two-repeat opening')
    return outputs[source_case['id']], free.source_inputs(folder, source_case['input'])


def opening_trace(driver, vision, folder, controller, frozen):
    trace = []
    for year in range(2801, 2805):
        if year > 2801:
            _, acknowledgments = replay.advance(driver, vision, folder, controller, year)
            if acknowledgments:
                raise ProtocolError('Original paid field upgrade has an unexpected prefix acknowledgment')
        point = free.native_point(driver, vision, folder, controller, f'MY{year}',
                                  lambda image: free.source.map_view(image, vision, 'other', year)[0], year - 2100, 0)
        trace.append(point)
    trace[-1]['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    offered = free.begin_offer(driver, vision, folder, controller)
    trace.append(offered)
    for index, (point, archived) in enumerate(zip(trace, frozen[:5], strict=True)):
        compared = {key: value for key, value in archived.items() if not (index == 4 and key == 'input')}
        if point != compared:
            raise ProtocolError(f'Original paid field upgrade does not reproduce the opening at {point["id"]}')
    return offered


def verified_receipt(folder, point, project):
    world = read_json(folder / f'{point["id"]}.private.json')['state']
    verify_eligible(world, point['all_faction_energy'], project)
    return world


def field_route(driver, vision, folder, controller, opening):
    verified_receipt(folder, opening, OLD)
    city.click(driver, opening, 'yes-to-all', (224, 394))
    selected = free.native_point(driver, vision, folder, controller, 'free-yes-to-all-focused',
                                 lambda image: free.opening_offer(image, vision, 'yes-to-all'), 705, 1)
    verified_receipt(folder, selected, OLD)
    if selected['world'] != opening['world'] or selected['native_design_registry'] != opening['native_design_registry']:
        raise ProtocolError('Original free Yes-to-All focus changes native state in this replay')
    city.click(driver, selected, 'ok', (511, 424))
    paid = free.native_point(driver, vision, folder, controller, 'paid-offer',
                             lambda image: paid_offer(image, vision, 'field-no'), 705, 1)
    verified_receipt(folder, paid, NEW)
    paid['quote'] = {'cost': PRICE, 'reserve': RESERVE}
    city.click(driver, paid, 'field-yes', (405, 451))
    paid_selected = free.native_point(driver, vision, folder, controller, 'paid-yes-focused',
                                      lambda image: paid_offer(image, vision, 'field-yes'), 705, 1)
    verified_receipt(folder, paid_selected, NEW)
    if (paid_selected['world'] != paid['world'] or
            paid_selected['native_design_registry'] != paid['native_design_registry'] or
            paid_selected['all_faction_energy'] != paid['all_faction_energy']):
        raise ProtocolError('Original paid Yes focus changes a native balance, design or actor')
    paid_selected['quote'] = paid['quote']
    city.click(driver, paid_selected, 'ok', (511, 482))
    finish = free.native_point(driver, vision, folder, controller, 'engineer-after-paid-yes',
                               lambda image: free.engineer_notice(image, vision), 705, 1)
    finish['refitted_actors'] = [row for row in finish['world']['native']['units']
                                 if (row['owner'], row['prototype_id']) == (1, NEW)]
    return [opening, selected, paid, paid_selected, finish]


def verify_result(trace, refusal):
    opening, _, paid, focus, engineer = trace
    source, pending, settled = (point['world'] for point in (opening, paid, engineer))
    if (opening['all_faction_energy'] != paid['all_faction_energy'] or
            opening['old_rovers'] != paid['old_rovers'] or
            paid['cities']['oak'] != {**opening['cities']['oak'], 'project': NEW} or
            opening['cities']['children'] != paid['cities']['children']):
        raise ProtocolError('Original free Yes to All did not isolate the future production substitution')
    other_base_rows = [{**row, 'project_id': NEW} if row['runtime_id'] == paid['cities']['oak']['base_slot'] else row
                       for row in source['native']['bases']]
    other_queues = [paid['cities']['oak'] if row['base_slot'] == paid['cities']['oak']['base_slot'] else row
                    for row in source['queues']]
    free_change = free.registry_changes(opening['native_design_registry'], paid['native_design_registry'])
    if (pending['native'] != {**source['native'], 'bases': other_base_rows} or pending['queues'] != other_queues or
            any(pending[key] != source[key] for key in ('tiles', 'selection', 'entity_locations', 'diplomacy')) or
            [row['slot'] for row in free_change] != [NEW] or
            free_change[0]['after'] != {**free_change[0]['before'], 'flags': 133}):
        raise ProtocolError('Original free production confirmation changed a different native scope')
    old = paid['old_rovers']
    changed = [{**row, 'prototype_id': NEW, 'prototype_name': 'Recon Speeder'} for row in old]
    slots = {row['runtime_id'] for row in old}
    proposed_units = [{**row, 'prototype_id': NEW, 'prototype_name': 'Recon Speeder'}
                      if row['runtime_id'] in slots else row for row in pending['native']['units']]
    if (engineer['refitted_actors'] != changed or engineer['old_rovers'] or
            settled['native'] != {**pending['native'], 'units': proposed_units} or
            any(settled[key] != pending[key] for key in ('queues', 'selection', 'tiles', 'entity_locations')) or
            engineer['cities'] != paid['cities']):
        raise ProtocolError('Original paid refit did not preserve the exact positions or other actor fields')
    expected_balances = {**focus['all_faction_energy'], 'player:1': RESERVE - PRICE}
    expected_diplomacy = pending['diplomacy']
    groups = expected_diplomacy['relationships']
    observed_diplomacy = {**expected_diplomacy, 'relationships': {
        **groups, 'player:1': {**groups['player:1'], 'energy': RESERVE - PRICE}
    }}
    if engineer['all_faction_energy'] != expected_balances or settled['diplomacy'] != observed_diplomacy:
        raise ProtocolError('Original paid refit did not debit precisely the quoted amount and only the Gaian reserve')
    changes = free.registry_changes(paid['native_design_registry'], engineer['native_design_registry'])
    ending = {row['slot']: row for row in engineer['native_design_registry']}
    original_no = {row['slot']: row for row in refusal['native_design_registry']}
    if ([row['slot'] for row in changes] != [1, 65, 66, 67, 127] or
            (ending[65]['name'], ending[65]['reactor']) != ('Laser Needlejet', 2) or 69 in ending or
            (original_no[65]['name'], original_no[65]['reactor'], original_no[69]['name']) != (
                'Recon Rover', 1, 'Laser Needlejet') or engineer['cities'] != refusal['cities']):
        raise ProtocolError('Original current and declined field upgrade registry comparison differs')
    return {'free_production_changes': free_change, 'paid_quote': paid['quote'], 'reserve_after': RESERVE - PRICE,
            'refit': [{'before': a, 'after': b} for a, b in zip(old, changed, strict=True)],
            'paid_reply_through_engineer_design_changes': changes, 'production_at_engineer': engineer['cities'],
            'primary_declined_field_upgrade': {
                'city_queues': refusal['cities'], 'old_rovers': refusal['old_rovers'],
                'all_faction_energy': refusal['all_faction_energy'],
                'original_designs': {str(slot): original_no[slot] for slot in (64, 65, 66, 67, 68, 69, 127)},
            }}


def capture(args, spec, directory):
    reference, originals = sources(args.inputs, spec)
    save, session, worlds, _ = originals
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original TRACE700 paid replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original paid TRACE700 runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original paid TRACE700 replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original paid TRACE700 replay has another slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, spec['save_sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original paid TRACE700 initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2801)
        controller = campaign.Campaign(driver, vision, directory, saves)
        actual = free.source.accepted.source.support.original_world(driver, controller, raw)
        compared = free.source.cityless.loaded_comparison(actual, worlds[2801])
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        if loaded != reference['load'] or compared != reference['source_comparison']:
            raise ProtocolError('Original paid TRACE700 did not reproduce the exact Load')
        opening = opening_trace(driver, vision, directory, controller, reference['trace'])
        trace = field_route(driver, vision, directory, controller, opening)
        refusal = reference['uninterrupted']['trace'][-1]
        outcome = verify_result(trace, refusal)
        for path in (save, copied):
            replay.private_source(path, spec['save_sha256'])
        result = {'verified_opening': {'phases': [point['id'] for point in reference['trace'][:5]],
                                        'archive_sha256': spec['source_archive_sha256'], 'source_comparison': compared},
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=spec['save_sha256'], map_sha256=session['map_sha256'],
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
        raise ProtocolError('Undeclared original TRACE700 paid field request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original paid TRACE700 replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original paid TRACE700 adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE700 paid field replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
