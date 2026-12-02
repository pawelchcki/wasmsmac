"""Normalize the owner-typed original Crossfire T1550–T1580 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import oak_queue
from state_trace.post_retirement_t1540_t1550_extract import (
    canonical_digest, normalized_snapshot, project_market,
)
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

PRIOR_ARCHIVES = {
    1560: 'cea562f83cc4eeb9a4e08b1131b933110989124b8e3c3868b8b3d42c22072a33',
    1570: '4208306f624e566418cc1f179ba01812d265dbb1de1ebbbc98e0542973125d8b',
    1580: '0783232e3ab399643880c40f4bb49124dbd721e522c416cc09b92a083394b95a',
}
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


WINDOWS = {1560: {'typed_sha': 'd926a49dd936c487e66a8b56dfa78678b2fef78149ca6224977c2d7ac57c78c8',
        'typed_bytes': 4160612,
        'source': {'archive_sha': '42dc09fa3523daf0c21c7bda9217d2c972a6292843980add9f2f4affd4b9f3a2',
                   'manifest_sha': 'd990f1d19fcc0ab814f92da4d5a8adfac0976b88399ce92bc41b66ed4124226f',
                   'timeline_sha': 'cff3f1a81683a52cee3fce9d9c52dd13cbbaebeb7b8e356152eac4fd5e3d0cc6'},
        'proof': {'exact_prior_seal': '332f3851185295be02d06063b420748939e9e4aeff0cab234ad5e40f0417dad1',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2301,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3661,
                  'last_native_turn': 1561,
                  'prior_files_unchanged': 161,
                  'confirmed_original_action': 3198,
                  'save_sha256': '50f569734e5633cf1cf6a7d23296a242738102ced7ffb22aa972b667fbac56fa',
                  'strict_world_sha256': '4eabe9665930a8c718b6bf498ce36a991bba90c273c1a29035d8d0ae3f0f0412',
                  'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 36,
                  'recovered_ordinary_turns': 354,
                  'all_market_notices': 10},
        'prior_save': '0be395e472c7c30a9b4064febc239ca9a609fb30360499d47ffceacbbff71d36',
        'journal': (3152, 3198),
        'journal_sha': '03f3d3bd5f6b77047f7d63eb6edfc730c46cf76fc8a678af0f954b5d5ab7f8a4',
        'receipt_sha': '0a74b2070ef622af8e6dbdc8ed12634d0f4e44f8ef3cce35a54600d1cdad6fe1',
        'reserve': 13709,
        'stake': 3990,
        'deadline': 1580,
        'market_stakes': (3676, 3697, 3712, 3733, 3901, 3916, 3938, 3953, 3975, 3990),
        'special_sha': 'f1d2d705eb581526ac23ccb1572c7cdf3b3937c67c60fcfca401dd25878db5ce'},
 1570: {'typed_sha': 'a3fead6297079a012b36f0207ac652fd2bc11c4b93d6b0f6ba0a840ff7cbaabf',
        'typed_bytes': 4140639,
        'source': {'archive_sha': 'd4ebbe1c8f084408527bd88a7f104f1ecd0842be5b9b4450d926e4be9b4bb520',
                   'manifest_sha': 'a5b3f3d9c015f73a2ce0db7802f093743bc051d429066e987ba299dc5675b610',
                   'timeline_sha': '9e0d37801583d10bf92096ab5cc73bc4952ce81201447fd93f8eed3e2c35d0b0'},
        'proof': {'exact_prior_seal': '42dc09fa3523daf0c21c7bda9217d2c972a6292843980add9f2f4affd4b9f3a2',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2317,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3671,
                  'last_native_turn': 1571,
                  'prior_files_unchanged': 162,
                  'confirmed_original_action': 3241,
                  'save_sha256': '2a118a12d76d648b28e5980a93724229f505ce5a61231ece0db03ecc25b0c1a2',
                  'strict_world_sha256': '7dd1d4cdcb20b014619db25dfdcc9282abc10d2b239d9002e2f538906aa40966',
                  'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 37,
                  'recovered_ordinary_turns': 364,
                  'all_market_notices': 10},
        'prior_save': '50f569734e5633cf1cf6a7d23296a242738102ced7ffb22aa972b667fbac56fa',
        'journal': (3199, 3241),
        'journal_sha': '1c7ce3bf94aa3548922b29a8b9b6d9ac14895df541e67cb0beef16ae714449c0',
        'receipt_sha': '3deb9f25501504b49fa7f6f4bf4fcecb69e7a15632914293ba246f8cc44d13de',
        'reserve': 21244,
        'stake': 4332,
        'deadline': 1590,
        'market_stakes': (4005, 4027, 4042, 4064, 4239, 4255, 4278, 4293, 4316, 4332),
        'special_sha': '235e2c27f7d53b88041524e7b64b60e36f2b50737aec7f63a8f0920f22ae4bfe'},
 1580: {'typed_sha': 'a0483170cc0bc9bf1a4933dc027f1ba3b37491c5d6b13e13464df3b8cc26eddd',
        'typed_bytes': 4158538,
        'source': {'archive_sha': '134782d6706dd8bd3b3fcd8a72c6b88dff5aca552253029a05b9a2eaf7373ae2',
                   'manifest_sha': '9c8e8326e4b703c5b10b90171acac53316e32aa0dfbd9ea6faa05bcb4bb348b1',
                   'timeline_sha': 'f3434376fa048f9a76e1742a8ece4563850d485184d8f3cd1d07e8505e4f473c'},
        'proof': {'exact_prior_seal': 'd4ebbe1c8f084408527bd88a7f104f1ecd0842be5b9b4450d926e4be9b4bb520',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2380,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3681,
                  'last_native_turn': 1581,
                  'prior_files_unchanged': 163,
                  'confirmed_original_action': 3291,
                  'save_sha256': 'bd4ed8e19c6f35a246b39f5219cb92eaca9b8676efd39740e2f5482463f43e5e',
                  'strict_world_sha256': '1542497238803a43c026f7dafec75d68032f50c3f95cbdf563d8845e87f729ce',
                  'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 38,
                  'recovered_ordinary_turns': 374,
                  'all_market_notices': 10},
        'prior_save': '2a118a12d76d648b28e5980a93724229f505ce5a61231ece0db03ecc25b0c1a2',
        'journal': (3242, 3291),
        'journal_sha': '67074e14bee17a9c878a00bcd35a4daa156edc2e78357c7f61ad3b0acaded774',
        'receipt_sha': 'e8829691e30c93e0e0f2a0f906aefe84e4f187d1cec350fecb469e755a316f6f',
        'reserve': 21198,
        'stake': 4688,
        'deadline': 1600,
        'market_stakes': (4347, 4370, 4386, 4409, 4592, 4608, 4632, 4648, 4672, 4688),
        'special_sha': '4c60b859fdd3252843f6379882e15715643e3b15ded165bfc51868d168d3ff82'}}

def window_years(turn):
    return tuple(range(turn + 2091, turn + 2102))


def prior_hash(turn):
    return PRIOR_ARCHIVES[turn]


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': {3198: 13, 3241: 11, 3291: 15}[last], 'decision-required': {3198: 13, 3241: 11, 3291: 14}[last], 'turn-complete': 10, 'settled': 10, 'key': 1},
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


def project(typed, prior, turn):
    config = WINDOWS[turn]
    years = window_years(turn)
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
                 'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': 37, 'unit_count': 2048},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [74])] if year == 3679 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    episodes = project_events(typed['special_events'], journal, route, worlds, turn, notices, market)
    growth = project_growth(typed['growth_city_samples'], route, worlds)
    scheduled = project_save(typed['save'], journal, turn)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': prior_hash(turn)},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'growth_city_samples': growth, 'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
    validate(doc, turn)
    return doc


def market_journal_year(year):
    return year - 1 if year in (3660, 3661) else year


def project_measurements(markets, riots, journal, years):
    actions = {a['index']: a for a in journal}
    result = []
    require(riots == [], 'Original window has no detected routine riot controls')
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], market_journal_year(year), mid + 1)})
    return result


def project_save(save, journal, turn):
    config = WINDOWS[turn]
    proof = config['proof']
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (turn + 1, turn + 2101, turn, 333600, config['journal'][1], proof['prior_files_unchanged'])
            and save['sha256'] == proof['save_sha256'] and save['original_rendered_exact_filename'] == f'TRACE{turn}.SAV'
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
                  row('filename-glyphs', f'TRACE{turn}.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': f'recovery:MY{turn + 2101}', 'paint': paint}


def validate(doc, turn=None):
    turn = doc['route'][-1]['year'] - 2101 if turn is None else turn
    config = WINDOWS[turn]
    years = window_years(turn)
    first, last = config['journal']
    route, worlds, journal, audit = (doc[k] for k in ('route', 'worlds', 'original_journal', 'audit'))
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': prior_hash(turn)}
            and audit['source'] == config['source'] and audit['source_verification'] == config['proof']
            and [s['id'] for s in route] == [f'{EPOCH}:MY{y}' for y in years]
            and {s['world'] for s in route} == worlds.keys(), 'Original normalized continuation scope differs')
    for year, stage in zip(years, route, strict=True):
        world = worlds[stage['world']]
        native = world['native']
        require(stage['epoch'] == EPOCH and stage['year'] == year
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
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
    require(project_growth(audit['growth_city_samples'], route, worlds) == audit['growth_city_samples'],
            'Original normalized growth samples differ')
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('measurement', 'source')} for e in episodes}
    require(project_events(raw_events, journal, route, worlds, turn, measurements, market) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': config['stake'], 'deadline_turn': config['deadline']},
            'Original terminal Hive Market readback differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal, turn) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original normalized Save Game differs')


def project_events(raw, journal, route, worlds, turn, notices, market):
    require(canonical_digest(raw) == WINDOWS[turn]['special_sha'], 'Original typed event evidence differs')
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

    for offset, stage in enumerate(route):
        year = stage['year']
        world = snapshot(year)
        native = world['native']
        cap, oak = world['queues'][35], oak_queue(world)
        design, = [r for r in world['prototype_registry'] if r['slot'] == 75]
        player = native['players'][0]
        expected_research = (74, 36 + 12 * (year - 3651)) if year < 3679 else (63, 7 + 12 * (year - 3679))
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, 4 + turn - 1560 + offset)
                and (design['flags'], design['prototyped']) == (5, True)
                and all(a['prototype_id'] != 75 for a in native['units'] if a['owner'] == 1)
                and (player['research_target'], player['research_accumulated']) == expected_research,
                'Original production, actor or research settlement differs')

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
                and original['native_reserves']['player:1'] == before['measurement']['faction_energy']['player:1']
                and after['measurement']['faction_energy']['player:1'] == original['native_reserves']['player:1'] + 7
                and (action['native_year'], action['point']) == (market_journal_year(year), [511, 432])
                and native['captured_before_original_notice_ack'] is True
                and original['native_market'] == native['observed_market_fields']
                    == after['measurement']['faction_market_native_fields']
                and original['native_reserves'] == native['all_faction_reserves']
                and all(original['native_reserves'][f'player:{i}'] == after['measurement']['faction_energy'][f'player:{i}']
                        for i in range(2, 8) if (year, i) != (3660, 2))
                and original['native_market']['player:2'] == {'stake': WINDOWS[turn]['market_stakes'][year - route[0]['year'] - 1],
                                                          'deadline_turn': deadline},
                'Original pending Market notice, input or following native readback differs')
        for claimed, settled in ((entry['prior_ordinary'], before), (entry['followed_ordinary'], after)):
            measured = settled['measurement']
            require(claimed['source']['sha256'] == settled['source']['sha256']
                    and claimed['native_market'] == measured['faction_market_native_fields']
                    and claimed['native_reserves'] == measured['faction_energy'],
                    'Original staggered Market settlement differs')
        chain['acknowledgments'].append(action)

    if turn == 1560:
        require((markets_by_year[3660]['measurement']['native_market_before_ack']['all_faction_reserves']['player:2'],
                 market[-2]['measurement']['faction_energy']['player:2']) == (48772, 12193),
                'Original sampled Hive reserve comparison differs')
        project_orbitals(event_for, snapshot, stages, indexed)
    if turn == 1580:
        project_genetics_and_mutagen(event_for, snapshot, stages, indexed)
    return list(episodes.values())


def project_growth(samples, route, worlds):
    require(set(samples) == {str(stage['year']) for stage in route}, 'Original growth receipt inventory differs')
    result = {}
    for stage in route:
        year = stage['year']
        entry = samples[str(year)]
        measured = entry['measurement']
        source = checked_ref(entry['source'])
        require((measured['year'], measured['native_turn'], measured['checkpoint_sha256'], measured['frame_sha256']) ==
                (year, stage['native']['turn'], stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                and measured['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
                and measured['observed_only'] is True and measured['global_stored_dust_word'] == 0,
                'Original growth receipt does not match the strict settlement')
        cities = []
        native = worlds[stage['world']]['native']
        for city, slot, tile, name in zip(measured['original_gaian_cities'], (35, 36),
                                         ([0, 38], [4, 38]), ('Children of Earth', 'Resplendent Oak'), strict=True):
            digest_fields(city, ('raw_native_row_sha256',))
            require(city['native_city'] == native['bases'][slot] and city['native_city']['runtime_id'] == slot
                    and [city['native_city']['x'], city['native_city']['y']] == city['tile'] == tile
                    and city['city_name'] == name and len(city['stored_intakes']) == 3
                    and all(type(value) is int for value in city['stored_intakes']),
                    'Original growth city row or measured intakes differ')
            cities.append({k: city[k] for k in ('city_name', 'raw_native_row_sha256', 'native_city', 'tile', 'stored_intakes')})
        capital, oak = cities
        expected_pop = 8 + sum(year >= boundary for boundary in (3655, 3665, 3675))
        require(capital['native_city']['population'] == expected_pop and oak['native_city']['population'] == 6,
                'Original sampled city population differs')
        boundaries = {3654: (66, [22, 2, 3]), 3655: (7, [25, 2, 3]),
                      3664: (70, [25, 2, 3]), 3665: (8, [28, 2, 3]),
                      3674: (80, [28, 2, 3]), 3675: (9, [31, 2, 3])}
        if year in boundaries:
            require((capital['native_city']['raw_nutrients'], capital['stored_intakes']) == boundaries[year],
                    'Original growth boundary stock or intake differs')
        result[str(year)] = {'source': source, 'measurement': measured | {'original_gaian_cities': cities}}
    require([result[str(stage['year'])]['measurement']['original_gaian_cities'][1]['stored_intakes']
             for stage in route] == [[13, 2, 3]] * len(route),
            'Original settled Oak stored intakes differ')
    return result


def event_paint(lines):
    return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]


def bind_event(event, actions, ordinal, journal_year, source_frame, point, bounds):
    action = actions[ordinal]
    require((action['action'], action['native_year'], action['point']) == ('click', journal_year, point),
            'Original measured event action differs')
    checked_click_inside(point, bounds)
    event['acknowledgment'] = action
    event['input'] = frame_match(actions, source_frame, point, journal_year, ordinal)


def project_orbitals(event_for, snapshot, stages, indexed):
    for year, pending, project, start, end, following in (
            (3660, 3185, -65, 82590, 82998, -67), (3661, 3191, -67, 82998, 83406, 131)):
        event = event_for(f'orbital-build-{pending}.measured-control')
        m = event['measurement']
        prior, current = snapshot(year - 1)['queues'][8], snapshot(year)['queues'][8]
        require((m['year'], m['native_pending_turn'], m['actual_original_native_turn']) ==
                (year, year - 2100, year - 2101)
                and (m['original_city_name'], m['original_tile'], m['native_slot']) == ('Morgan Collections', [1, 53], 8)
                and m['project'] == project and (prior['project'], prior['minerals']) == (project, start)
                and m['prior_queue'] == prior and m['pending_queue'] == prior | {'minerals': end}
                and current == prior | {'project': following, 'minerals': end}
                and m['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and indexed[pending]['action'] == 'decision-required'
                and m['original_ok_bounds'] == OK and m['next_measured_point'] == [511, 432],
                'Original Morgan Collections orbital notice differs')
        digest_fields(m, ('pending_snapshot_sha256', 'original_frame_sha256'))
        event['paint'] = event_paint([m['original_title'], m['original_notice']]) + [row('ok', 'OK', OK)]
        bind_event(event, indexed, pending + 1, year - 1, {'sha256': m['original_frame_sha256']}, [511, 432], OK)


def project_genetics_and_mutagen(event_for, snapshot, stages, indexed):
    award = event_for('award.native-and-unlock')
    picker = event_for('surface.actual-route')
    h, c = award['measurement'], picker['measurement']
    cards = event_for('surface.actual-cards')['measurement']
    science = event_for('award-and-centauri-psi-selection')['measurement']
    options = c['original_research_choices']
    require((h['original_awarded_id'], h['observed_targets'], h['observed_labs']) == (74, [74, -1], [360, 365])
            and [e['native_id'] for e in options] == [63, 82]
            and [e['geometry'] for e in options] == cards['first_card_row']
            and c['selected_original_card'] == options[0] and c['selected_tech_id'] == 63
            and c['frame']['sha256'] == cards['frame_sha256']
            and science['exact_selected_tech_and_labs'] == [63, 7]
            and science['native_world_sources'][-1]['sha256'] == stages[3679]['source']['checkpoint_sha256']
            and h['original_sources'][0]['sha256'] == stages[3678]['source']['checkpoint_sha256']
            and c['chooser_world']['sha256'] == h['original_sources'][1]['sha256'] == cards['checkpoint_sha256'],
            'Original Genetics award or directed research scope differs')
    later = science['later_same_year_world_changes']
    before, after = snapshot(3678), snapshot(3679)
    require(later['oak_queue'] == [oak_queue(before), oak_queue(after)]
            and later['oak_raw_nutrients'] == [w['native']['bases'][36]['raw_nutrients'] for w in (before, after)]
            and later['gaian_credited_treasury'] == [w['relationships']['player:1']['energy'] for w in (before, after)],
            'Original adjacent Oak or treasury measurements differ')
    award['paint'] = event_paint([h['headline'], h['title'], *h['painted_unlocks']])
    award['paint'].append(row('ok', 'OK', h['original_ok_bounds']))
    picker['paint'] = [row(f"card-{e['native_id']}", e['original_label'], e['geometry']['card_bounds']) for e in options]
    bind_event(award, indexed, 3274, 3679, h['original_sources'][2], [512, 658], h['original_ok_bounds'])
    bind_event(picker, indexed, 3275, 3679, c['frame'], [340, 190], picker['paint'][0]['bounds'])

    auth = event_for('authorization.measured-control')
    completion = event_for('completion.measured-control')
    a, b = auth['measurement'], completion['measurement']
    native_auth = event_for('authorization.native-secret-project')
    native_completion = event_for('completion.native-secret-project')
    installed = event_for('completion.named-project')['measurement']
    phases = event_for('authorization-completion-and-installed')['measurement']
    require(a['site'] == b['site'] == {'name': 'The Hive', 'tile': [1, 3], 'slot': 0, 'owner': 2}
            and a['project_id'] == b['project_id'] == installed['original_catalogue_id'] == 86
            and (a['observed_notice_year'], a['pending_native_turn'], b['actual_notice_year'], b['pending_native_turn']) ==
                (3680, 1579, 3681, 1580)
            and phases['authorization']['sha256'] == auth['source']['sha256']
            and phases['completion']['sha256'] == completion['source']['sha256'],
            'Original Pholus project site, clocks or source links differ')
    settled = phases['original_settled_worlds']
    for sample, year in zip(settled, (3679, 3680, 3681), strict=True):
        require(sample['year'] == year and sample['world']['sha256'] == stages[year]['source']['checkpoint_sha256']
                and sample['direct_original_queue'] == snapshot(year)['queues'][0],
                'Original Pholus strict queue sample differs')
    for sample, clock, location, project, stock in zip(phases['native_registry_samples'],
            (1579, 1580, 1581), (-1, 0, 0), (-86, -86, 131), (24297, 24092, 24092), strict=True):
        require((sample['native_turn'], sample['installed']) == (clock, location)
                and sample['native_queue'] == [{'base_slot': 0, 'owner': 2, 'tile': [1, 3],
                                               'project': project, 'waiting': [], 'minerals': stock}],
                'Original Pholus registry or queue boundary differs')
    for event, native, sample, index, year, point, refs in (
            (auth, native_auth, phases['native_registry_samples'][0], 3279, 3679, [511, 432], a['original_sources']),
            (completion, native_completion, phases['native_registry_samples'][1], 3285, 3680, [511, 498], b['original_samples'])):
        m, n = event['measurement'], native['measurement']
        require(n['project_location_slot'] == sample['installed'] and n['native_turn'] == sample['native_turn']
                and n['project_city_queues'] == sample['native_queue']
                and native['source']['sha256'] == sample['source']['sha256']
                and n['frame_sha256'] == refs[0]['sha256'] and n['checkpoint_sha256'] == refs[1]['sha256']
                and m['original_pending_action']['index'] == index - 1
                and indexed[index - 1]['action'] == 'decision-required' and m['next_original_point'] == point,
                'Original Pholus named and native source receipts differ')
        lines = m['original_body'] if 'original_body' in m else [m['original_notice_raw_ocr']]
        event['paint'] = event_paint([m['original_title'], *lines, m['original_ok']])
        event['paint'].append(row('ok', 'OK', m['original_control_bounds']))
        bind_event(event, indexed, index, year, refs[0], point, m['original_control_bounds'])
    site = installed['installed_at']['state']
    require(installed['installed_at']['name'] == 'The Hive' and installed['all_queued_sites'] == [site]
            and (site['runtime_id'], site['owner'], site['x'], site['y'], site['project_id'], site['raw_minerals']) ==
                (0, 2, 1, 3, -86, 24092)
            and installed['checkpoint_sha256'] == native_completion['measurement']['checkpoint_sha256'],
            'Original installed Pholus location differs')
    completion['named_project_readback'] = {k: installed[k] for k in (
        'original_catalogue_id', 'original_catalogue_label', 'installed_at', 'all_queued_sites')}


def serialize(typed_path, prior_path, turn):
    config = WINDOWS[turn]
    typed = pinned_json(typed_path, config['typed_sha'], config['typed_bytes'])
    prior = pinned_json(prior_path, prior_hash(turn))
    output = (json.dumps(project(typed, prior, turn), ensure_ascii=True,
                         separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(output) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--turn', type=int, choices=WINDOWS, required=True)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    output = serialize(args.typed, args.prior_archive, args.turn)
    with args.out.open('xb') as stream:
        stream.write(output)
    stored = args.out.read_bytes()
    require(stored == output, 'Stored normalized output differs')
    validate(json.loads(stored), args.turn)
    print(sha256(stored).hexdigest())


if __name__ == '__main__':
    main()
