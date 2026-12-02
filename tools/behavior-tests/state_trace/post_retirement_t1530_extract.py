"""Normalize the owner-typed original Crossfire T1520–T1530 continuation."""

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


PRIOR_SHA = 'cfad9511fbbda95b39f66b5afddfb5e05718e610b4098c06135ed69f63791362'
ACTOR_COUNTS = (2048,) * 11
OAK_STOCKS = tuple(range(24, 35))
HIVE_STAKES = (2568, 2594, 2611, 2637, 2654, 2672, 2697, 2715, 2740, 2758)
YEARS = tuple(range(3621, 3632))
CONFIG = {'typed_sha': '13d558a7bcd0eb584998e960eb9fc5f4c97c5ed19f070c4d7bc9e350e61cf79f',
 'typed_bytes': 4162524,
 'source': {'archive_sha': '877a79f2f2337c1ad628044931af814281b548f74319b52471c50665d8620906',
            'manifest_sha': 'c92e0933481b7a9cbbc9d94d541d932ef741f543b8ab971e49cb865dbc762d7b',
            'timeline_sha': '881bba04e4447cfbf64aae6e335aa0689d467339a131105df9b43f4dae2bef2f'},
 'proof': {'exact_prior_seal': '10fd012889ef7d7237578c8894f44afe01e0e6f16716850fb5c4b27a4044549d',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 2279,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3631,
           'last_native_turn': 1531,
           'prior_files_unchanged': 158,
           'confirmed_original_action': 3013,
           'save_sha256': 'c5e349d0aa0e381379f7958ebb488d82ca7f191e1187edd4935261fd3f098b1d',
           'strict_world_sha256': '393a4691a47d480d933e038830ab5e128d5d2edfc4898b422297ac8344b2be44',
           'original_actor_counts': [2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048],
           'recovered_cadence_saves': 33,
           'recovered_ordinary_turns': 324,
           'all_market_notices': 10},
 'prior_save': '49e03aa01415430f1fe29c3870256862a2434d41dc65c85e29560a1a0e0d68de',
 'journal': (2939, 3013),
 'journal_sha': 'd798aa468374edc2780c464288a01693cb8ae6a4d07f2370d6cb8df2ea07f3b1',
 'receipt_sha': '65f1bae4ec937b910d8bfd7eaa41605fcb3837aff4824d5d016f1a7abc66559e',
 'reserve': 109823,
 'deadline': 1550,
 'special_sha': 'e0c387185cad6d4a7b0789d76460af0f84d115d12b07b715f7a9218a4a7a5bd5'}


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 32, 'decision-required': 22, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': config['prior_save']}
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
    events = typed['special_events']
    validate_history(events, prior)
    episodes = project_events(events, journal, route, worlds)
    chain = project_market_chain(events, notices, market, journal)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'market_notice_chain': chain, 'save_game': scheduled}}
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year, mid + 1)})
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
            (1531, 3631, 1530, 333600, 3013, 158)
            and save['sha256'] == proof['save_sha256'] and save['original_rendered_exact_filename'] == 'TRACE1530.SAV'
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
                  row('filename-glyphs', 'TRACE1530.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3631', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds) == episodes,
            'Original special event projection differs')
    require(project_market_chain(raw_events, measurements, market, journal) == audit['market_notice_chain'],
            'Original Market notice chain differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 2758, 'deadline_turn': config['deadline']},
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
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: ACTOR_COUNTS[native['turn'] - 1521] - 14}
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


def project_events(raw, journal, route, worlds):
    canonical = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    require(sha256(canonical).hexdigest() == CONFIG['special_sha'], 'Original typed event evidence differs')
    episodes = {name: raw[name] | {'source_id': name, 'epoch': EPOCH, 'year': int(name[11:15]) if name.startswith('campaign-my') else 3601}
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

    for offset, stage in enumerate(route):
        world = snapshot(stage['year'])
        cap, oak = world['queues'][35:37]
        player = world['native']['players'][0]
        design, = [r for r in world['prototype_registry'] if r['slot'] == 75]
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, OAK_STOCKS[offset])
                and (design['flags'], design['prototyped']) == (5, True)
                and all(a['prototype_id'] != 75 for a in world['native']['units'])
                and (player['research_target'], player['research_accumulated']) == (76, 36 + 12 * offset),
                'Original strict city queues, prototype or science differ')

    project_special(episodes, indexed, stages, snapshot)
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


def same_action(receipt, actual):
    return all(actual[k] == v for k, v in receipt.items() if k not in ('screen', 'detail'))


def project_market_chain(events, notices, market, journal):
    indexed = {a['index']: a for a in journal}
    chain = next(e['measurement']['original_samples'] for k, e in events.items() if k.endswith('notice-chain'))
    result = []
    markets = [e for e in notices if e['id'].endswith(':market')]
    for claim, notice, before, after in zip(chain, markets, market[:-1], market[1:], strict=True):
        year = notice['year']
        m = notice['measurement']
        native = m['native_market_before_ack']
        pre, post = before['measurement'], after['measurement']
        actual, = claim['original_notices']
        action = indexed[m['original_pending_action'] + 1]
        deadline = year - 2081
        stake = HIVE_STAKES[year - 3622]
        require(claim['actual_original_year'] == year
                and (pre['year'], post['year'], native['observed_raw_native_turn']) == (year - 1, year, year - 2101)
                and native['source_captured_world'] == m['world']
                and actual['native_world']['sha256'] == m['world']['sha256']
                and actual['notice_geometry']['sha256'] == notice['source']['sha256']
                and actual['native_turn'] == native['observed_raw_native_turn']
                and native['captured_before_original_notice_ack'] is True
                and same_action(actual['original_control'], action)
                and (action['native_year'], action['point']) == (year, [511, 432])
                and native['observed_market_fields'] == actual['native_market'] == post['faction_market_native_fields']
                and native['all_faction_reserves'] == actual['native_reserves']
                and all(native['all_faction_reserves'][f'player:{i}'] == post['faction_energy'][f'player:{i}']
                        for i in range(2, 8))
                and post['faction_market_native_fields']['player:2'] == {'stake': stake, 'deadline_turn': deadline}
                and actual['painted_deadline'] == m['painted_deadline']
                and f'M.Y. {deadline + 2100}' in m['painted_deadline']['text'],
                'Original Market prior clock, pending or following readback differs')
        for side, entry in (('prior_ordinary', before), ('followed_ordinary', after)):
            source = claim[side]
            settled = entry['measurement']
            require(source['source']['sha256'] == entry['source']['sha256']
                    and source['native_market'] == settled['faction_market_native_fields']
                    and source['native_reserves'] == settled['faction_energy'],
                    'Original Market chain settlement differs')
        gaian = [pre['faction_energy']['player:1'], native['all_faction_reserves']['player:1'],
                 post['faction_energy']['player:1']]
        require(gaian == [10 * (year - 3619)] * 2 + [10 * (year - 3618)],
                'Original Gaian Market reserve bracket differs')
        result.append({'year': year, 'notice': notice['id'], 'acknowledgment': action,
                       'notice_source': notice['source'], 'prior_stage': before['stage'],
                       'following_stage': after['stage'], 'prior_source': before['source'],
                       'following_source': after['source'], 'gaian_reserves': gaian})
    return result


def check_garrison_sample(sample, stage, world):
    actors = Counter((a['x'], a['y']) for a in world['native']['units']
                     if (a['owner'], a['prototype_id']) == (2, 131))
    design, = [r for r in world['prototype_registry'] if r['slot'] == 131]
    require(sample['year'] == stage['year']
            and sample['world']['sha256'] == stage['source']['checkpoint_sha256']
            and sample['native_city_slot_8_queue'] == world['queues'][8]
            and sample['original_native_prototype'] == design
            and design['name'] == 'ECM Stasis Garrison'
            and sample['design_131_total'] == sum(actors.values()) == 1264
            and sample['design_131_at_city'] == actors[1, 53]
            and sample['all_design_131_world_tile_counts'] ==
                [[x, y, count] for (x, y), count in sorted(actors.items())],
            'Original garrison site, world positions or queue differs')


def validate_history(events, prior):
    past = {s['year']: s for s in prior['route']}
    m = next(e['measurement'] for k, e in events.items() if k.endswith('dome-to-stasis-garrison-queue'))
    dome = next(e for e in prior['audit']['episodes'] if e['source_id'].endswith('completion-and-installed'))
    require(m['original_xenoempathy_sequence']['sha256'] == dome['source']['sha256'],
            'Frozen original Xenoempathy Dome receipt differs')
    for sample, year in zip(m['original_settlements'][:3], (3618, 3619, 3620), strict=True):
        stage = past[year]
        check_garrison_sample(sample, stage, prior['worlds'][stage['world']])
    crop = next(e['measurement'] for k, e in events.items() if k.endswith('capital-crops-settled-calendar'))
    old_crop = next(e['measurement'] for e in prior['audit']['episodes']
                    if e['source_id'].endswith('capital-crops-settled-calendar'))
    require(crop['onset'] == old_crop['onset']
            and crop['original_settlements'][:12] == old_crop['original_settlements'],
            'Frozen original crop history differs')


def project_special(episodes, indexed, stages, snapshot):
    def event_for(suffix):
        event, = [e for k, e in episodes.items() if k.endswith(suffix)]
        return event

    forecast = event_for('hercules-perihelion.measured-control')
    m = forecast['measurement']
    actual = indexed[2999]
    require(m['previous_notice_year'] == 3550 and m['actual_pending_year'] == 3630
            and m['actual_pending_year'] - m['previous_notice_year'] == m['elapsed_observed_approach_years'] == 80
            and m['observed_native_turn'] == 1530 and indexed[2998]['action'] == 'decision-required'
            and (actual['native_year'], actual['point']) == (3630, m['original_ack']),
            'Original Hercules forecast chronology differs')
    checked_click_inside(actual['point'], m['observed_control'])
    forecast['paint'] = [row(f'line-{i}', glyph['text'], glyph['bounds'])
                         for i, glyph in enumerate(m['actual_rendered_notice_lines'])]
    forecast['paint'].append(row('ok', 'OK', m['observed_control']))
    forecast['acknowledgment'] = actual
    forecast['input'] = frame_match(indexed, {'sha256': m['current_frame_sha256']}, m['original_ack'], 3630, 2999)

    garrison = event_for('dome-to-stasis-garrison-queue')
    m = garrison['measurement']
    require(m['actual_city'] == {'name': 'Morgan Collections', 'tile': [1, 53], 'native_slot': 8, 'owner': 2}
            and len(m['original_settlements']) == 14
            and [r['design_131_at_city'] for r in m['original_settlements'][-4:]] == [21, 23, 24, 24],
            'Original Morgan Collections site or local census differs')
    for sample, year in zip(m['original_settlements'][3:], YEARS, strict=True):
        world = snapshot(year)
        check_garrison_sample(sample, stages[year], world)
        require(world['queues'][8]['project'] == 131, 'Original post-installation queue differs')

    expiry = event_for('capital-crops-settled-calendar')['measurement']
    require(expiry['first_later_sampled_zero'] == 3621
            and len(expiry['original_settlements']) == 22, 'Original crop expiry scope differs')
    for sample, year in zip(expiry['original_settlements'][-11:], YEARS, strict=True):
        require((sample['year'], sample['native_turn'], sample['world']['sha256'], sample['global_stored_dust_word'])
                == (year, year - 2100, stages[year]['source']['checkpoint_sha256'], 0)
                and [(c['slot'], c['tile'], c['raw_city_byte_292'], c['stored_intakes']) for c in sample['cities']]
                    == [(35, [0, 38], 0, [40, 2, 3]), (36, [4, 38], 0, [31, 2, 2])]
                and [c['actual_native_queue'] for c in sample['cities']] == snapshot(year)['queues'][35:37],
                'Original strict city climate and intake fields differ')


if __name__ == '__main__':
    main()
