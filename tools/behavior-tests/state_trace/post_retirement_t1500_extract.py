"""Normalize the owner-typed original Crossfire T1490–T1500 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import DESIGN, locations, oak_queue, validate_workers
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


PRIOR_SHA = '9e4fc32a2321c47e2b05958c1e6f0d32e6643495cec6cb45d3841733ad177154'
ACTOR_COUNTS = (1980, 1987, 1995, 2028, 2034) + (2048,) * 6
OAK_STOCKS = (42, 43, 44, 45, 46, 47, 0, 1, 2, 3, 4)
YEARS = tuple(range(3591, 3602))
CONFIG = {'typed_sha': '6138957f85bed27c64e17a5ab73a14c78c834669e11d2d9f013e8610689b1de8',
 'typed_bytes': 4186473,
 'source': {'archive_sha': 'ec8661bf6361f9719cc0a33d116c391f95cc0d3d68a91cb9aba9149941662b01',
            'manifest_sha': 'b6166cafbe3ed8b91b4178ee9aeaf9291e87da237d2f7213b39ce5afe933943d',
            'timeline_sha': 'bd34010e8e01be788b1aa069b899f60f2773909cb07f2fb418fa9535c68e1e04'},
 'proof': {'exact_prior_seal': '8615476eb9435c77e3485dee80eba2d9a9381dcfaf338b589a57b72a4ed182ae',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 2415,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3601,
           'last_native_turn': 1501,
           'prior_files_unchanged': 155,
           'confirmed_original_action': 2774,
           'save_sha256': '8d5986979d5ad8d667054970e81fb5bb637237c63086987f409d982b9edd3e77',
           'strict_world_sha256': '46b5226bc176361cacf4164d8bc34376c52c8d4349d0337c994f6a7bfde73740',
           'original_actor_counts': [1980,
                                     1987,
                                     1995,
                                     2028,
                                     2034,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048],
           'recovered_cadence_saves': 30,
           'recovered_ordinary_turns': 294},
 'prior_save': '610b8311db95bb03427423682aa6938eccf7ced91c4087098741ca5c7ffe5349',
 'journal': (2630, 2774),
 'journal_sha': '07944b2d4a37813353a6f11b5d6c1c8e0d89c67781d7eaf0f1cbc7ae40821f29',
 'receipt_sha': '0eba48bf779452415123a8ebc8175733cfd593ddab02e89aea31f0f37d12ebb4',
 'reserve': 46624,
 'deadline': 1520,
 'special_sha': 'faabfa7d0967ffb57c2eca46a875e5f2bf3af5c1c00f6895af63928f84eaf056'}


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 67, 'decision-required': 57, 'turn-complete': 10, 'settled': 10, 'key': 1},
            'Original continuation journal inventory differs')
    for entry in entries:
        require(set(entry) == ORDINARY[entry['action']] | {'index', 'action'}, 'Unexpected typed action field')
        if 'point' in entry:
            position(entry['point'])
        if entry['action'] == 'click':
            checked_ref(entry['actual_frame'])
    require([(r['year'], r['point']) for r in entries if r['action'] == 'turn-complete'] ==
                [(year, [890, 584]) for year in years[:-1]]
            and [(r['year'], r['completed']) for r in entries if r['action'] == 'settled'] ==
                [(year, year - 2101) for year in years[1:]]
            and [(r['index'], r['key'], r['native_year']) for r in entries if r['action'] == 'key'] ==
                [(last - 2, 'ctrl+s', years[-1])],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    config = CONFIG
    years = YEARS
    first, last = config['journal']
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, config['proof'], config['source']), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'], years, first, last)
    require(checked_ref(typed['journal_source'])['sha256'] ==
            config['journal_sha'],
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == f'recovery:MY{years[0]}' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == config['prior_save']
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == first - 1
            and prior['original_journal'][-1]['index'] == first - 1
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 330064, 'sha256': config['prior_save']}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen prior save seam differs')
    for ref in typed['previous_anchor'].values():
        checked_ref(ref)
    route, worlds = [], {}
    previous = None
    for year, w in zip(years, typed['worlds'], strict=True):
        require((w['epoch'], w['year'], w['native_turn'], w['completed_turns'], w['native']['turn']) ==
                (EPOCH, year, year - 2100, year - 2101, year - 2100)
                and w['hud']['size'] == VIEWS['viewport_size'] and w['hud']['space'] == VIEWS['paint']
                and [w['diplomacy'][k] for k in DIPLOMACY] == [0, 0, 0, 2],
                'Original strict native calendar, diplomacy, or viewport differs')
        world = normalized_snapshot(w)
        digest = world_hash(world)
        worlds.setdefault(digest, world)
        source, frame = checked_ref(w['source']), checked_ref(w['frame'])
        stage = {'id': f'{EPOCH}:MY{year}', 'epoch': EPOCH, 'year': year, 'world': digest,
                 'source': {'checkpoint_sha256': source['sha256'], 'frame_sha256': frame['sha256']},
                 'source_receipt': source, 'frame_receipt': frame,
                 'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': 37, 'unit_count': ACTOR_COUNTS[year - YEARS[0]]},
                 'paint': controls(w['hud']['elements']), 'native_diplomacy': {k: w['diplomacy'][k] for k in DIPLOMACY},
                 'active_selection': w['active_selection'], 'research_changes': w['research_changes']}
        route.append(stage)
        players = world['native']['players']
        if previous is None:
            require(stage == {k: v for k, v in anchor.items() if k != 'market_witness'}
                    and prior['worlds'][anchor['world']] == world,
                    'Original overlapped settled world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == [],
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    episodes = project_events(typed['special_events'], journal, route, worlds, notices, market)
    validate_historical(typed['special_events'], prior)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
    validate(doc)
    return doc


def project_measurements(markets, riots, journal, years):
    actions = {a['index']: a for a in journal}
    result = []
    riot_years = years[1:]
    riot_by_year = dict(zip(riot_years, riots, strict=True))
    for year, market in zip(years[1:], markets, strict=True):
        m = market['measurement']
        mid = m['original_pending_action']
        require(m['native_pending'] == year - 2100 and actions[mid]['action'] == 'decision-required'
                and m['measured_ok_bounds'] == OK and m['next_original_point'] == [511, 432],
                'Original Market notice scope differs')
        checked_ref(market['source'])
        for key in ('measured_paint', 'exact_calibration', 'world'):
            digest_fields(m[key], ('sha256',))
        glyph = m['painted_deadline']
        result.append(market | {'id': f'{EPOCH}:MY{year}:market', 'epoch': EPOCH, 'year': year,
                                'paint': [row('deadline', glyph['text'], glyph['bounds']), row('ok', 'OK', OK)],
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year == 3592), mid + 1)})
        riot = riot_by_year[year]
        r = riot['measurement']
        rid = r['original_pending_action']
        require(r['native_pending'] == year - 2100 and mid < rid
                and actions[rid]['action'] == 'decision-required'
                and r['controls'] == [[511, 452], [675, 482]]
                and r['exact_paint_region'] == [175, 255, 843, 497], 'Original routine riot scope differs')
        checked_ref(riot['source'])
        for key in ('before', 'before_world', 'selected_paint', 'selected_world',
                    'focus_calibration', 'expected_offer_calibration'):
            digest_fields(r[key], ('sha256',))
        region = row('dialog-region', 'Measured Civil Disorder region', r['exact_paint_region'])
        result.append(riot | {'id': f'{EPOCH}:MY{year}:civil-disorder', 'epoch': EPOCH, 'year': year, 'phases': [
            {'id': 'offer', 'paint': [region], 'input': frame_match(actions, r['before'], [511, 452], year, rid + 1)},
            {'id': 'proceed-focused', 'paint': [region],
             'input': frame_match(actions, r['selected_paint'], [675, 482], year, rid + 2)},
        ]})
    return result


def project_market(samples, route, worlds, years):
    result = []
    require(set(samples) == {str(y) for y in years}, 'Original Market settlement inventory differs')
    for stage in route:
        year = stage['year']
        entry = samples[str(year)]
        measured = entry['measurement']
        checked_ref(entry['source'])
        world = worlds[stage['world']]
        require((measured['year'], measured['native_turn'], measured['checkpoint_sha256'], measured['frame_sha256']) ==
                (year, year - 2100, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                and measured['actual_diplomacy_context'] == stage['native_diplomacy']
                and measured['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
                and measured['faction_energy'] == {k: v['energy'] for k, v in world['relationships'].items()}
                and measured['faction_market_native_fields'].keys() == world['relationships'].keys(),
                'Original independent Market receipt differs from settled world')
        for hq in measured['original_installed_headquarters']:
            require(hq['native_base'] in world['native']['bases']
                    and hq['tile'] == [hq['native_base']['x'], hq['native_base']['y']],
                    'Original headquarters location differs')
        stage['market_witness'] = {k: measured[k] for k in ('actual_diplomacy_context',
                                                           'faction_market_native_fields', 'faction_energy',
                                                           'original_installed_headquarters')}
        result.append({'stage': stage['id'], **entry})
    return result


def project_save(save, journal):
    config = CONFIG
    proof = config['proof']
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (1501, 3601, 1500, 333600, 2774, 155)
            and save['sha256'] == proof['save_sha256'] and save['original_rendered_exact_filename'] == 'TRACE1500.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == config['receipt_sha']
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, config['journal'][1], [437, 512])
            and save['original_actual_point'] == action['point']
            and checked_ref(save['actual_before_frame']) == action['actual_frame']
            and checked_ref(save['observed_named_frame']) != save['actual_before_frame'],
            'Original actual or named Save Game provenance differs')
    paint = controls(save['original_controls'])
    rgb = save['region_rgb_sha256']
    require(set(rgb) == {e['id'] for e in paint} == {'ok', 'ok-label', 'cancel', 'cancel-label'},
            'Original Save RGB region inventory differs')
    digest_fields(rgb, rgb.keys())
    button, = [e for e in paint if e['id'] == 'ok']
    checked_click_inside(action['point'], button['bounds'])
    paint.extend([row('filename-field', 'Save filename field', save['original_filename_field']),
                  row('filename-glyphs', 'TRACE1500.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3601', 'paint': paint}


def validate(doc):
    config = CONFIG
    years = YEARS
    first, last = config['journal']
    route, worlds, journal, audit = (doc[k] for k in ('route', 'worlds', 'original_journal', 'audit'))
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA}
            and audit['source'] == config['source'] and audit['source_verification'] == config['proof']
            and [s['id'] for s in route] == [f'{EPOCH}:MY{y}' for y in years]
            and {s['world'] for s in route} == worlds.keys(), 'Original normalized continuation scope differs')
    for year, stage in zip(years, route, strict=True):
        world = worlds[stage['world']]
        native = world['native']
        require(stage['epoch'] == EPOCH and stage['year'] == year
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': ACTOR_COUNTS[year - YEARS[0]]}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and normalized_snapshot({'native': native, 'queues': world['queues'],
                                      'prototype_registry': world['prototype_registry'],
                                      'diplomacy': {'relationships': world['relationships']},
                                      'native_world_tile_count': 1600,
                                      'native_world_tiles_typed_sha256': world['tile_grid_sha256']}) == world
                and world_hash(world) == stage['world'], 'Original normalized settled world differs')
    stripped = [{k: v for k, v in e.items() if k != 'epoch'} for e in journal]
    require(checked_journal(stripped, years, first, last) == journal
            and doc['original_inputs'] == [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
            'Original normalized journal differs')
    measurements = audit['ui_measurements']
    def raw_notices(kind):
        return [{k: e[k] for k in ('source', 'measurement')} for e in measurements
                if e['id'].endswith(kind)]
    require(project_measurements(raw_notices(':market'), raw_notices(':civil-disorder'), journal, years)
            == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds, years) == market and route_copy == route,
            'Original Market witness differs')
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('measurement', 'source')} for e in episodes}
    require(project_events(raw_events, journal, route, worlds, measurements, market) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 2508, 'deadline_turn': config['deadline']},
            'Original terminal Hive Market readback differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original normalized Save Game differs')


def normalized_snapshot(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: ACTOR_COUNTS[native['turn'] - 1491] - 14}
            and len(registry) == len(w['prototype_registry']) == 187
            and [r for r in w['prototype_registry'] if r['slot'] == 74] == [DESIGN]
            and all(a['prototype_id'] in registry for a in native['units'])
            and len(w['queues']) == 37 and set(w['diplomacy']['relationships']) == {f'player:{i}' for i in range(1, 8)}
            and w['native_world_tile_count'] == 1600 and SHA256.fullmatch(w['native_world_tiles_typed_sha256']),
            'Original native roster, registry or terrain provenance differs')
    for base, queue in zip(native['bases'], w['queues'], strict=True):
        require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
                (base['runtime_id'], base['owner'], [base['x'], base['y']], base['project_id'], base['raw_minerals'])
                and isinstance(queue['waiting'], list), 'Original native queue differs')
    return {'native': native, 'queues': w['queues'], 'prototype_registry': w['prototype_registry'],
            'relationships': w['diplomacy']['relationships'], 'entity_locations': locations(native),
            'tile_grid_sha256': w['native_world_tiles_typed_sha256']}


def project_events(raw, journal, route, worlds, notices, market):
    canonical = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    require(sha256(canonical).hexdigest() == CONFIG['special_sha'], 'Original typed event evidence differs')
    episodes = {name: raw[name] | {'source_id': name, 'epoch': EPOCH, 'year': int(name[11:15])}
                for name in sorted(raw)}
    for event in episodes.values():
        checked_ref(event['source'])
    stages = {s['year']: s for s in route}
    indexed = {a['index']: a for a in journal}

    def event_for(suffix):
        event, = [e for name, e in episodes.items() if name.endswith(suffix)]
        return event

    def snapshot(year):
        return worlds[stages[year]['world']]

    calendar = event_for('gravship-two-city-settled-production')['measurement']['samples']
    for offset, (sample, stage) in enumerate(zip(calendar, route, strict=True)):
        world = snapshot(stage['year'])
        native = world['native']
        scouts = [a for a in native['units'] if a['owner'] == 1 and a['prototype_id'] in (74, 75)]
        scout, = scouts
        cap = world['queues'][35]
        oak = oak_queue(world)
        require((sample['year'], sample['native_turn'], sample['ordinary_source']['sha256']) ==
                (stage['year'], stage['native']['turn'], stage['source']['checkpoint_sha256'])
                and sample['source']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['children_of_earth_original_tile_sample'] ==
                    {'queue': cap, 'native_city': native['bases'][35]}
                and sample['resplendent_oak_original_tile_sample'] ==
                    {'queue': oak, 'native_city': native['bases'][36]}
                and (cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) ==
                    ([4, 38], 75, OAK_STOCKS[offset])
                and sample['original_slot75_registry'] == [r for r in world['prototype_registry'] if r['slot'] == 75]
                and sample['observed_gaian_scout_and_skybase'] == scouts
                and (scout['prototype_id'], scout['x'], scout['y']) == (74, 4, 38)
                and sample['actor_count_by_player'] == [14, len(native['units']) - 14, 0, 0, 0, 0, 0]
                and sample['total'] == len(native['units']), 'Original production calendar or actor scope differs')
        player = native['players'][0]
        design, = sample['original_slot75_registry']
        require((design['flags'], design['prototyped']) == (5, True),
                'Original settled prototype readback differs')
        require((player['research_target'], player['research_accumulated']) ==
                (47, 36 + 12 * offset), 'Original settled Gaian research differs')

    chain = event_for('original-market-notice-chain')
    chain['acknowledgments'] = []
    markets_by_year = {e['year']: e for e in notices if e['id'].endswith(':market')}
    for entry, before, after in zip(chain['measurement']['original_samples'], market[:-1], market[1:], strict=True):
        year = after['measurement']['year']
        notice = markets_by_year[year]
        m = notice['measurement']
        native = m['native_market_before_ack']
        original, = entry['original_notices']
        action = indexed[m['original_pending_action'] + 1]
        deadline = year - 2081
        require(entry['actual_original_year'] == year
                and original['notice_geometry']['sha256'] == notice['source']['sha256']
                and original['native_world']['sha256'] == native['source_captured_world']['sha256'] == m['world']['sha256']
                and original['native_turn'] == native['observed_raw_native_turn'] == year - 2101
                and original['painted_deadline'] == m['painted_deadline']
                and f'M.Y. {deadline + 2100}' in m['painted_deadline']['text']
                and all(original['original_control'][k] == action[k] for k in ('index', 'action', 'point', 'native_year'))
                and (action['native_year'], action['point']) == (year - (year == 3592), [511, 432])
                and native['captured_before_original_notice_ack'] is True
                and original['native_market'] == native['observed_market_fields']
                    == after['measurement']['faction_market_native_fields']
                and original['native_reserves'] == native['all_faction_reserves']
                and (year == 3599 or original['native_reserves'] == after['measurement']['faction_energy'])
                and original['native_market']['player:2'] == {'stake': 2508, 'deadline_turn': deadline},
                'Original pending Market notice, input or following native readback differs')
        for claimed, settled in ((entry['prior_ordinary'], before), (entry['followed_ordinary'], after)):
            measured = settled['measurement']
            require(claimed['source']['sha256'] == settled['source']['sha256']
                    and claimed['native_market'] == measured['faction_market_native_fields']
                    and claimed['native_reserves'] == measured['faction_energy']
                    and claimed['native_reserves']['player:1'] == 0,
                    'Original staggered Market settlement differs')
        chain['acknowledgments'].append(action)

    after = next(r['measurement']['faction_energy']['player:2'] for r in market
                 if r['measurement']['year'] == 3599)
    pending = markets_by_year[3599]['measurement']['native_market_before_ack']['all_faction_reserves']['player:2']
    require((pending, after) == (172954, 43238)
            and pending // 4 == after, 'Original MY3599 sampled reserve comparison differs')
    chain['my3599_hive_reserves'] = [pending, after]
    project_special(episodes, indexed, stages, snapshot, notices)
    return list(episodes.values())


def serialize(typed_path, prior_path):
    config = CONFIG
    typed = pinned_json(typed_path, config['typed_sha'], config['typed_bytes'])
    prior = pinned_json(prior_path, PRIOR_SHA)
    output = (json.dumps(project(typed, prior), ensure_ascii=True,
                         separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(output) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    output = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(output)
    stored = args.out.read_bytes()
    require(stored == output, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


def validate_historical(events, prior):
    old = prior['audit']['episodes']
    strike = next(e for e in old if e['source_id'].endswith('nessus-strike.measured-control'))
    prior_census = next(e['measurement'] for e in old if e['source_id'].endswith('launch-notices-census'))
    census = next(e['measurement'] for k, e in events.items() if k.endswith('launch-notices-census'))
    require(census['later_original_asteroid_notice']['sha256'] == strike['source']['sha256']
            and census['native_checkpoints'][:2] == prior_census['native_checkpoints'][-2:],
            'Original historical Nessus series differs from the frozen prior archive')


def project_special(episodes, indexed, stages, snapshot, notices):
    def event_for(suffix):
        event, = [e for k, e in episodes.items() if k.endswith(suffix)]
        return event

    def stage_pair(year):
        source = stages[year]['source']
        return source['checkpoint_sha256'], source['frame_sha256']

    reset = event_for('second-stock-reset-no-observed-actor')['measurement']
    market, riot = [e for e in notices if e['year'] == 3597]
    mm, rm = market['measurement'], riot['measurement']
    frame_pairs = [stage_pair(3596), (mm['world']['sha256'], mm['measured_paint']['sha256']),
                   (rm['before_world']['sha256'], rm['before']['sha256']),
                   (rm['selected_world']['sha256'], rm['selected_paint']['sha256']), stage_pair(3597)]
    require(reset['elapsed_years_between_observed_resets'] == 48
            and reset['exact_sampled_oak_mineral_values'] == [47] * 4 + [0]
            and reset['exact_sampled_prototype_flags'] == [5] * 5
            and [r['sha256'] for r in reset['actual_measured_controls']] ==
                [market['source']['sha256'], riot['source']['sha256']]
            and [a['index'] for a in reset['actual_original_actions']] == list(range(2735, 2742)),
            'Original second Oak reset evidence differs')
    for sample, pair, clock, year in zip(reset['actual_original_sources'], frame_pairs,
                                         (1496, 1496, 1497, 1497, 1497),
                                         (3596, 3596, 3596, 3596, 3597), strict=True):
        world = snapshot(year)
        design, = [r for r in world['prototype_registry'] if r['slot'] == 75]
        require((sample['original_snapshot']['sha256'], sample['original_frame']['sha256']) == pair
                and sample['native_turn'] == clock and sample['prototype_registry_design'] == design
                and sample['original_gaian_queues'] == world['queues'][35:37]
                and sample['owners_actual_actor_count'] == [14, 2034, 0, 0, 0, 0, 0]
                and sample['observed_gaian_actors_design75'] == [], 'Original sampled Oak reset phase differs')
    for receipt in reset['actual_original_actions']:
        require(all(indexed[receipt['index']][k] == v for k, v in receipt.items() if k not in ('screen', 'detail')),
                'Original Oak reset action differs')

    notice = event_for('capital-severe-haze-notice-and-native-city')
    m = notice['measurement']
    closure = event_for('capital-haze-notice-and-settled-native')['measurement']
    settled = closure['original_settlements']
    require(closure['pending_notice']['sha256'] == notice['source']['sha256']
            and closure['native_pending_rows'] == m['pending_original_two_city_native_rows']
            and m['sampled_original_dust_word'] == [0, 0]
            and m['native_turn'] == 1500 and m['affected_city_tile'] == [0, 38]
            and m['original_sources'][0]['sha256'] == settled[0]['haze_readings']['sha256'],
            'Original Haze notice or paired native evidence differs')
    for phase, year, raw, energy in zip(settled, (3599, 3600, 3601), (0, 10, 9), (3, 2, 2), strict=True):
        require((phase['year'], phase['native_turn'], phase['sampled_world']['sha256']) ==
                (year, stages[year]['native']['turn'], stages[year]['source']['checkpoint_sha256'])
                and phase['stored_original_global_dust'] == 0,
                'Original Haze settled scope differs')
        for city, slot, tile, byte, intakes in zip(phase['cities'], (35, 36),
                ([0, 38], [4, 38]), (raw, 0), ([40, 2, energy], [31, 2, 2]), strict=True):
            base = snapshot(year)['native']['bases'][slot]
            digest_fields(city, ('original_native_row_sha256',))
            require((city['slot'], city['tile'], city['native_292'], city['stored_intakes']) ==
                    (slot, tile, byte, intakes)
                    and (base['runtime_id'], [base['x'], base['y']]) == (slot, tile)
                    and len({tuple(t) for t in city['original_radius_terrain_slots']}) == 21,
                    'Original settled city Haze fields differ')
    for prior, pending, city, raw in zip(m['prior_two_city_native_rows'],
            m['pending_original_two_city_native_rows'], settled[0]['cities'], (10, 0), strict=True):
        digest_fields(pending, ('row_sha256',))
        require((prior['tile'], prior['raw_292'], prior['stored_intakes'], prior['row_sha256']) ==
                (city['tile'], city['native_292'], city['stored_intakes'], city['original_native_row_sha256'])
                and (pending['slot'], pending['tile'], pending['raw_292'], pending['stored_intakes']) ==
                    (city['slot'], city['tile'], raw, prior['stored_intakes']),
                'Original pending Haze city readback differs')
    action = indexed[2760]
    ack = closure['original_actual_ack']
    require(m['original_notice_action']['index'] == 2759 and indexed[2759]['action'] == 'decision-required'
            and all(ack[k] == action[k] for k in ('index', 'action', 'point', 'native_year'))
            and action['point'] == m['measured_next_point'] == [511, 432],
            'Original Haze acknowledgment differs')
    glyphs = [m['original_title'], *m['observed_notice_body']]
    notice['paint'] = [row(f'line-{i}', g['text'], g['bounds']) for i, g in enumerate(glyphs)]
    notice['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
    notice['acknowledgment'] = action
    notice['input'] = frame_match(indexed, m['original_sources'][2], action['point'], 3600, 2760)
    require(notice['input'] is not None, 'Original Haze pre-click frame differs')

    orbital = [e for key, e in episodes.items() if '-orbital-build-' in key]
    require(Counter(e['year'] for e in orbital) == {3592: 28, 3593: 6}, 'Original orbital notice count differs')
    by_source = {}
    for event in orbital:
        r = event['measurement']
        year, slot = r['year'], r['native_slot']
        index = int(event['source_id'].split('-orbital-build-')[1].split('.')[0]) + 1
        action = indexed[index]
        require(r['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and (r['actual_original_native_turn'], r['native_pending_turn']) == (year - 2101, year - 2100)
                and r['prior_queue'] == snapshot(year - 1)['queues'][slot]
                and (r['pending_queue']['owner'], r['pending_queue']['base_slot'], r['pending_queue']['tile'],
                     r['pending_queue']['project']) == (2, slot, r['original_tile'], -66)
                and indexed[index - 1]['action'] == 'decision-required'
                and (action['native_year'], action['point']) == (year - 1, r['next_measured_point']),
                'Original orbital site, queue or acknowledgment differs')
        event['paint'] = [row(k, r[k]['text'], r[k]['bounds']) for k in ('original_title', 'original_notice')]
        event['paint'].append(row('ok', 'OK', r['original_ok_bounds']))
        event['acknowledgment'] = action
        event['input'] = frame_match(indexed, {'sha256': r['original_frame_sha256']}, action['point'], year - 1, index)
        by_source[event['source']['sha256']] = event
    linked = set()
    census = event_for('launch-notices-census')['measurement']
    for entry, year in zip(census['native_checkpoints'][2:], YEARS[1:], strict=True):
        claims = entry['observed_announcements']
        require(entry['year'] == year
                and entry['original_settled_checkpoint']['sha256'] == stages[year]['source']['checkpoint_sha256']
                and entry['original_actor_count_by_faction'] ==
                    [14, len(snapshot(year)['native']['units']) - 14, 0, 0, 0, 0, 0]
                and len(claims) == entry['unique_hive_sites'] == len({tuple(n['tile']) for n in claims}),
                'Original annual Nessus census differs')
        for claim in claims:
            digest = claim['observed_source']['sha256']
            r = by_source[digest]['measurement']
            require(digest not in linked and r['year'] == year and claim['tile'] == r['original_tile']
                    and claim['original_visual_notice'] == r['original_notice']
                    and claim['actual_named_hive_city'] == r['original_city_name'],
                    'Original Nessus notice site or paint differs')
            linked.add(digest)
    require(linked == by_source.keys(), 'Original Nessus census source inventory differs')


if __name__ == '__main__':
    main()
