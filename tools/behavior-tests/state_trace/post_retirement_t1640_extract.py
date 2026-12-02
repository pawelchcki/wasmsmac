"""Normalize the owner-typed original Crossfire T1630–T1640 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import DESIGN, locations, validate_workers
from state_trace.post_retirement_t1540_t1550_extract import (
    canonical_digest, normalized_snapshot, project_market,
)
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

PRIOR_SHA = '29862179a30a95e83b2d13d27e7f47355ac80cdadf727b01b81a8b9d604222b1'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


CONFIG = {'typed_sha': '82a73de72185ef58017b83038ffb7e32de5bdb98124fe3c1063d460c7d04a3ef',
 'typed_bytes': 4292592,
 'source': {'archive_sha': '34b0503f83f61d893bd56e5e6894191afa19f83b641562194555c5e99fb34aa5',
            'manifest_sha': 'ad6e69e57555399df397cec6f0b1b488322d294af77039d5a2a79adae850469d',
            'timeline_sha': '0b77653c5fc43a3c608e9a3e238f8d5dec33263da903cd62464247209aa5d90c'},
 'proof': {'exact_prior_seal': '4c331630470f6608108848561c30252e10ddc0ee8bd40a9ece12ee0c982c53f7',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 3026,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3741,
           'last_native_turn': 1641,
           'prior_files_unchanged': 169,
           'confirmed_original_action': 4072,
           'save_sha256': 'bffc5e991bfab46fdc440665c1737a159b83f694b07a454066f11e74d5015d4d',
           'strict_world_sha256': '4b1b120a1ec2de3eeaf0ed78e79ca9ec342c9e9a549e5c1599d70d8ac448815f',
           'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 1997],
           'recovered_cadence_saves': 44,
           'recovered_ordinary_turns': 434,
           'all_market_notices': 10,
           'city_counts': [37, 37, 37, 37, 37, 37, 37, 37, 37, 37, 36],
           'surviving_asteroid_site_city': None,
           'observed_asteroid_adjacent_changed_cells': 599,
           'observed_previous_research_item_changes': 524},
 'prior_save': 'f6195970bffb1f3a219bcea4156b0cb1df67df54995a63fcc2c07a5aa6d99596',
 'journal': (3975, 4072),
 'journal_sha': '88eabf451c2bcd2a9333bd6d9244842e0f43e4134cc12e731125f4e093082fb5',
 'receipt_sha': '65e6944627347150c3ebcc731bea3b87836f2a9bdc4ee2d1c06e4eac5f73a92e',
 'reserve': 116643,
 'stake': 3619,
 'deadline': 1660,
 'market_stakes': (3528, 3538, 3548, 3558, 3569, 3583, 3588, 3599, 3609, 3619),
 'special_sha': '554e0e789892b2993d181fd98ec33556bbd9d3022321c171269e127a1c61787a',
 'asteroid_sha': '9b7eda95d82ca5ed77d380c02cedeee2fe74f31439c82c51553c1579710ec8a9'}
YEARS = tuple(range(3731, 3742))
GAIAN_BALANCES = (835, 841, 847, 853, 859, 865, 871, 877, 883, 889, 894)


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 44, 'decision-required': 33, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
        world = snapshot_at(w, year)
        digest = world_hash(world)
        worlds.setdefault(digest, world)
        source, frame = checked_ref(w['source']), checked_ref(w['frame'])
        stage = {'id': f'{EPOCH}:MY{year}', 'epoch': EPOCH, 'year': year, 'world': digest,
                 'source': {'checkpoint_sha256': source['sha256'], 'frame_sha256': frame['sha256']},
                 'source_receipt': source, 'frame_receipt': frame,
                 'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': city_count(year), 'unit_count': actor_count(year)},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [64])] if year == 3740 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    growth = project_growth(typed['growth_city_samples'], route, worlds)
    episodes = project_events(typed['special_events'], journal, route, worlds, notices, market)
    scheduled = project_save(typed['save'], journal)
    asteroid = project_asteroid(typed['original_asteroid_supplement'], journal, route, worlds,
                               notices, episodes, growth, scheduled)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'growth_city_samples': growth, 'original_asteroid_supplement': asteroid, 'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], market_journal_year(year), mid + 1)})
        if year not in riot_by_year:
            continue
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
        require(r['before_world']['sha256'] == r['selected_world']['sha256']
                and [(actions[i]['action'], actions[i]['native_year'], actions[i]['point']) for i in (rid + 1, rid + 2)]
                    == [('click', year, point) for point in r['controls']],
                'Original riot focus or acknowledgment differs')
        region = row('dialog-region', 'Measured Civil Disorder region', r['exact_paint_region'])
        result.append(riot | {'id': f'{EPOCH}:MY{year}:civil-disorder', 'epoch': EPOCH, 'year': year, 'phases': [
            {'id': 'offer', 'paint': [region], 'acknowledgment': actions[rid + 1], 'input': frame_match(actions, r['before'], [511, 452], year, rid + 1)},
            {'id': 'proceed-focused', 'paint': [region], 'acknowledgment': actions[rid + 2],
             'input': frame_match(actions, r['selected_paint'], [675, 482], year, rid + 2)},
        ]})
    return result


def project_save(save, journal):
    turn = 1640
    config = CONFIG
    proof = config['proof']
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (turn + 1, turn + 2101, turn, 330648, config['journal'][1], proof['prior_files_unchanged'])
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
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': city_count(year), 'unit_count': actor_count(year)}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and snapshot_at({'native': native, 'queues': world['queues'],
                                      'prototype_registry': world['prototype_registry'],
                                      'diplomacy': {'relationships': world['relationships']},
                                      'native_world_tile_count': 1600,
                                      'native_world_tiles_typed_sha256': world['tile_grid_sha256']}, year) == world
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
    require(project_events(raw_events, journal, route, worlds, measurements, market) == episodes,
            'Original special event projection differs')
    asteroid = audit['original_asteroid_supplement']
    raw_asteroid = {k: asteroid[k] for k in ('archive', 'index', 'index_source', 'settled_dust')}
    require(project_asteroid(raw_asteroid, journal, route, worlds, measurements, episodes,
                             audit['growth_city_samples'], audit['save_game']) == asteroid,
            'Original asteroid supplement projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': config['stake'], 'deadline_turn': config['deadline']},
            'Original terminal Hive Market readback differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original normalized Save Game differs')


def city_count(year):
    return 36 if year == 3741 else 37


def actor_count(year):
    return 1997 if year == 3741 else 2048


def snapshot_at(w, year):
    if year != 3741:
        return normalized_snapshot(w)
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 36 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: 1983}
            and len(registry) == len(w['prototype_registry']) == 187
            and [r for r in w['prototype_registry'] if r['slot'] == 74] == [DESIGN]
            and all(a['prototype_id'] in registry for a in native['units'])
            and len(w['queues']) == 36 and set(w['diplomacy']['relationships']) == {f'player:{i}' for i in range(1, 8)}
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
    require(canonical_digest(raw) == CONFIG['special_sha'], 'Original typed event evidence differs')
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
        cap, oak = world['queues'][-2:]
        design, = [r for r in world['prototype_registry'] if r['slot'] == 75]
        player = native['players'][0]
        expected_research = (64, 278 + 12 * offset) if offset < 9 else (51, (15, 42)[offset - 9])
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, 36 + offset)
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
                and after['measurement']['faction_energy']['player:1'] == GAIAN_BALANCES[year - YEARS[0]]
                and (action['native_year'], action['point']) == (market_journal_year(year), [511, 432])
                and native['captured_before_original_notice_ack'] is True
                and original['native_market'] == native['observed_market_fields']
                    == after['measurement']['faction_market_native_fields']
                and original['native_reserves'] == native['all_faction_reserves']
                and all(original['native_reserves'][f'player:{i}'] == after['measurement']['faction_energy'][f'player:{i}']
                        for i in range(2, 8))
                and original['native_market']['player:2'] == {'stake': CONFIG['market_stakes'][year - route[0]['year'] - 1],
                                                          'deadline_turn': deadline},
                'Original pending Market notice, input or following native readback differs')
        for claimed, settled in ((entry['prior_ordinary'], before), (entry['followed_ordinary'], after)):
            measured = settled['measurement']
            require(claimed['source']['sha256'] == settled['source']['sha256']
                    and claimed['native_market'] == measured['faction_market_native_fields']
                    and claimed['native_reserves'] == measured['faction_energy'],
                    'Original staggered Market settlement differs')
        chain['acknowledgments'].append(action)

    require(market[-1]['measurement']['faction_energy']['player:1'] == 894,
            'Original terminal Gaian reserve differs')
    project_builds(episodes, indexed, stages, snapshot)
    project_research(event_for, indexed, stages, snapshot, notices)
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
                and measured['observed_only'] is True and measured['global_stored_dust_word'] == (10 if year == 3741 else 0),
                'Original growth receipt does not match the strict settlement')
        cities = []
        native = worlds[stage['world']]['native']
        for city, slot, tile, name in zip(measured['original_gaian_cities'], (city_count(year) - 2, city_count(year) - 1),
                                         ([0, 38], [4, 38]), ('Children of Earth', 'Resplendent Oak'), strict=True):
            digest_fields(city, ('raw_native_row_sha256',))
            require(city['native_city'] == native['bases'][slot] and city['native_city']['runtime_id'] == slot
                    and [city['native_city']['x'], city['native_city']['y']] == city['tile'] == tile
                    and city['city_name'] == name and len(city['stored_intakes']) == 3
                    and all(type(value) is int for value in city['stored_intakes']),
                    'Original growth city row or measured intakes differ')
            cities.append({k: city[k] for k in ('city_name', 'raw_native_row_sha256', 'native_city', 'tile', 'stored_intakes')})
        capital, oak = cities
        require(capital['native_city']['population'] == 14
                and oak['native_city']['population'] == 9,
                'Original sampled city population differs')
        result[str(year)] = {'source': source, 'measurement': measured | {'original_gaian_cities': cities}}
    return result


def market_journal_year(year):
    return year - 1 if year in (3733, 3735, 3736) else year


def paint_lines(lines):
    return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]


def bind(event, indexed, index, year, point, bounds, frame):
    action = indexed[index]
    require((action['action'], action['native_year'], action['point']) == ('click', year, point),
            'Original event activation differs')
    checked_click_inside(point, bounds)
    event['acknowledgment'] = action
    event['input'] = frame_match(indexed, frame, point, year, index)



def project_builds(episodes, indexed, stages, snapshot):
    builds = [e for k, e in episodes.items() if '-orbital-build-' in k]
    counts = Counter()
    require(len(builds) == 10, 'Original build notice inventory differs')
    for event in builds:
        m = event['measurement']
        pending = int(event['source_id'].split('-orbital-build-')[1].split('.')[0])
        year, slot = m['year'], m['native_slot']
        prior, current = m['prior_queue'], m['pending_queue']
        require((m['native_pending_turn'], m['actual_original_native_turn']) == (year - 2100, year - 2101)
                and m['original_tile'] == prior['tile'] == current['tile']
                and prior == snapshot(year - 1)['queues'][slot]
                and (current['base_slot'], current['owner'], current['project']) == (slot, 2, m['project'])
                and m['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and indexed[pending]['action'] == 'decision-required'
                and m['next_measured_point'] == [511, 432]
                and m['original_ok_bounds'] == OK,
                'Original measured orbital build notice differs')
        digest_fields(m, ('pending_snapshot_sha256', 'original_frame_sha256'))
        event['paint'] = paint_lines([m['original_title'], m['original_notice']]) + [row('ok', 'OK', OK)]
        bind(event, indexed, pending + 1, year - 1, [511, 432], OK, {'sha256': m['original_frame_sha256']})
        counts[year, m['project']] += 1
    require(sum(counts.values()) == 10 and {year for year, _ in counts} == set(range(3732, 3737)),
            'Original observed announcement counts differ')


def checked_tiles(rows, expected_count):
    tiles = [tuple(r['tile']) for r in rows]
    require(len(tiles) == len(set(tiles)) == expected_count
            and all(type(x) is int and type(y) is int and 0 <= x < 40 and 0 <= y < 80
                    and x % 2 == y % 2 for x, y in tiles),
            'Original changed tile inventory or coordinates differ')


def project_research(event_for, indexed, stages, snapshot, notices):
    award = event_for('award.native-and-unlock')
    picker = event_for('surface.actual-route')
    cards = event_for('surface.actual-cards')['measurement']
    science = event_for('selection-and-map-observation')['measurement']
    h, c = award['measurement'], picker['measurement']
    option, = c['original_research_choices']
    require((h['original_awarded_id'], h['observed_targets'], h['observed_labs']) == (64, [64, -1], [374, 379])
            and (option['native_id'], option['geometry']['card_bounds']) == (51, [344, 143, 678, 651])
            and [option['geometry']] == cards['first_card_row']
            and c['selected_original_card'] == option and c['selected_tech_id'] == 51
            and c['frame']['sha256'] == cards['frame_sha256']
            and science['chosen_native_id_and_labs'] == [51, 15]
            and science['actual_award']['sha256'] == award['source']['sha256']
            and science['actual_choice']['sha256'] == picker['source']['sha256']
            and h['original_sources'][0]['sha256'] == stages[3739]['source']['checkpoint_sha256']
            and c['chooser_world']['sha256'] == h['original_sources'][1]['sha256'] == cards['checkpoint_sha256'],
            'Original Secrets award or sole Biomachinery card differs')
    before, after = snapshot(3739), snapshot(3740)
    require(set(after['native']['players'][0]['owned_tech_ids']) ==
                set(before['native']['players'][0]['owned_tech_ids']) | {64}
            and 64 not in before['native']['players'][0]['owned_tech_ids']
            and science['contemporaneous_original_oak_changes'] ==
                [w['native']['bases'][36] for w in (before, after)]
            and science['observed_gaian_cash_before_after_card'] ==
                [w['relationships']['player:1']['energy'] for w in (before, after)],
            'Original award ownership, adjacent Oak or reserve measurements differ')
    market, riot = [e['measurement'] for e in notices if e['year'] == 3740]
    sources = science['full_original_stage_sources']
    require([sources[i]['sha256'] for i in (0, 1, 2, 3, 4, 5, 7)] ==
            [stages[3739]['source']['checkpoint_sha256'], market['world']['sha256'],
             riot['before_world']['sha256'], riot['selected_world']['sha256'],
             h['original_sources'][1]['sha256'], c['chooser_world']['sha256'],
             stages[3740]['source']['checkpoint_sha256']],
            'Original visibility and research stage sources differ')
    changes = science['earlier_market_to_riot_exact_original_item_changes']
    checked_tiles(changes, 524)
    require(science['observed_map_visibility_masks_unchanged_on_sites'] == 1600
            and all(r['items_before'] ^ r['items_pending'] == r['xor_raw'] == 2 for r in changes),
            'Original earlier Market-to-Riot item deltas differ')
    award['paint'] = paint_lines([h['headline'], h['title'], *h['painted_unlocks']])
    award['paint'].append(row('ok', 'OK', h['original_ok_bounds']))
    picker['paint'] = [row('card-51', option['original_label'], option['geometry']['card_bounds'])]
    bind(award, indexed, 4058, 3740, [512, 658], h['original_ok_bounds'], h['original_sources'][2])
    bind(picker, indexed, 4059, 3740, [511, 190], picker['paint'][0]['bounds'], c['frame'])


def project_asteroid(raw, journal, route, worlds, notices, episodes, growth, save):
    require(canonical_digest(raw) == CONFIG['asteroid_sha'], 'Original asteroid supplement differs')
    checked_ref(raw['archive'])
    checked_ref(raw['index_source'])
    index = raw['index']
    members = index['original_source_members']
    require(len(members) == 29, 'Original asteroid supplement receipt inventory differs')
    for key, reference in members.items():
        require(key == 'campaign/' + reference['name'] and '/' not in reference['name'],
                'Original asteroid supplement member name differs')
        checked_ref({field: reference[field] for field in ('bytes', 'sha256')})

    def member(reference):
        require(members['campaign/' + reference['name']] == reference,
                'Original asteroid supplement member reference differs')
        return reference

    indexed = {a['index']: a for a in journal}
    strike, = [e for e in episodes if e['source_id'].endswith('strike.measured-control')]
    dust, = [e for e in episodes if e['source_id'].endswith('strike.dust-cloud')]
    m = strike['measurement']
    pending_dust, settled_dust = dust['measurement'], raw['settled_dust']
    before, after = (worlds[stage['world']] for stage in route[-2:])
    market = next(e['measurement'] for e in notices if e['id'].endswith('3741:market'))
    require(index['t1640_main_seal']['sha256'] == CONFIG['source']['archive_sha']
            and index['t1640_main_manifest']['sha256'] == CONFIG['source']['manifest_sha']
            and (index['t1640_exact_save']['bytes'], index['t1640_exact_save']['sha256']) ==
                (save['byte_count'], save['sha256'])
            and member(index['original_notice_and_geometry'])['sha256'] == strike['source']['sha256']
            and (index['named_site'], index['tile']) == (m['original_city_named'], m['original_city_tile'])
                == ('Morgan Antimatter', [4, 76])
            and (m['original_actual_year'], m['native_turn'], m['original_pending_action']['index']) ==
                (3741, 1641, 4064)
            and m['original_control_bounds'] == OK and m['measured_next_point'] == [511, 432],
            'Original asteroid named site, notice, or milestone scope differs')
    controls_claim = index['actual_original_modal_actions']
    require([c['index'] for c in controls_claim] == list(range(4062, 4069))
            and index['actual_original_settlement']['index'] == 4069 and index['actual_save_input']['index'] == 4072,
            'Original asteroid journal scope differs')
    for claim in [*controls_claim, index['actual_original_settlement'], index['actual_save_input']]:
        action = indexed[claim['index']]
        require(all(claim[k] == action[k] for k in claim.keys() & action.keys()),
                'Original asteroid surrounding journal action differs')
    inputs = []
    for ordinal in (4063, 4065, 4067, 4068):
        action = indexed[ordinal]
        pre, post = (members[f'campaign/action-{ordinal}-{part}.png'] for part in ('before', 'after'))
        require({k: pre[k] for k in ('sha256', 'bytes')} == action['actual_frame'],
                'Original asteroid adjacent actual pre-click frame differs')
        inputs.append(action | {'actual_after_frame': post})

    source_hashes = (route[-2]['source']['checkpoint_sha256'], market['world']['sha256'],
                     member(m['source_native_world'])['sha256'], route[-1]['source']['checkpoint_sha256'])
    for i, phase in enumerate(index['phases']):
        require((phase['phase'], phase['native_turn'], phase['city_count'], member(phase['source'])['sha256']) ==
                (('prior_settled', 'adjacent_market_pending', 'strike_pending', 'after_ack_and_riot_settled')[i],
                 (1640, 1640, 1641, 1641)[i], (37, 37, 36, 36)[i], source_hashes[i])
                and phase['actor_counts'] == [14, 2034 if i < 2 else 1983, 0, 0, 0, 0, 0]
                and phase['faction_slots'] == list(range(1, 8))
                and [(b['runtime_id'], b['owner'], b['x'], b['y']) for b in phase['gaian_grid_city_matches']] ==
                    [(35 if i < 2 else 34, 1, 0, 38), (36 if i < 2 else 35, 1, 4, 38)],
                'Original asteroid phase census or Gaian site scope differs')
        site = phase['affected_site_city']
        if i < 2:
            require((site['runtime_id'], site['owner'], site['x'], site['y'], site['population']) == (4, 2, 4, 76, 42),
                    'Original affected city differs')
        else:
            require(site is None, 'Original affected site remained present')
    phases = index['phases']
    require(len(phases) == 4 and phases[0]['affected_site_city'] == before['native']['bases'][4]
            and phases[1]['affected_site_city'] == m['prior_live_city']
            and not any((c['x'], c['y']) == (4, 76) for c in after['native']['bases'])
            and m['prior_and_pending_actor_totals_per_slot'] == [p['actor_counts'] for p in phases[:3]]
            and [member(ref)['sha256'] for ref in m['prior_sources']] == list(source_hashes[:2]),
            'Original named-site or signed phase comparison differs')
    for sample, world in ((phases[0], before), (phases[-1], after)):
        require(sample['gaian_grid_city_matches'] == world['native']['bases'][-2:]
                and sample['native_research'] == [[p['id'], p['research_target'], p['research_accumulated']]
                                                 for p in world['native']['players']],
                'Original asteroid strict phase world differs')

    changes = m['observed_changed_map_cells']
    checked_tiles(changes, 599)
    columns = Counter()
    for change in changes:
        deltas = change['exact_changed_original_columns']
        require(deltas and all(len(pair) == 2 and pair[0] != pair[1] for pair in deltas.values()),
                'Original changed map column values differ')
        columns.update(deltas.keys())
    require(columns == m['observed_changed_original_columns'] ==
                {'items': 569, 'territory_owner_slot': 101, 'landmarks': 43, 'climate': 15, 'contour': 23, 'occupant_slot': 8},
            'Original changed map columns differ')

    require(member(m['original_live_dust_and_intakes'])['sha256'] == dust['source']['sha256']
            and member(m['previous_dust_source'])['sha256'] == growth['3740']['source']['sha256']
            and index['observed_only_dust_by_phase'] ==
                [growth['3740']['measurement']['global_stored_dust_word'], None,
                 pending_dust['stored_dust_cloud_word'], settled_dust['stored_dust_cloud_word']] == [0, None, 10, 10]
            and pending_dust['checkpoint_sha256'] == source_hashes[2]
            and pending_dust['frame_sha256'] == member(m['source_frame'])['sha256']
            and settled_dust['checkpoint_sha256'] == source_hashes[3]
            and settled_dust['frame_sha256'] == route[-1]['source']['frame_sha256']
            and settled_dust['native_treasuries'] == {k: v['energy'] for k, v in after['relationships'].items()},
            'Original asteroid dust phase observations differ')
    dust_cities = settled_dust['city_stored_intakes']
    for reading, city in zip(dust_cities, after['native']['bases'], strict=True):
        require((reading['slot'], reading['owner'], reading['tile']) ==
                (city['runtime_id'], city['owner'], [city['x'], city['y']]),
                'Original terminal dust intake city identity differs')
    for reading, sample in zip(dust_cities[-2:], growth['3741']['measurement']['original_gaian_cities'], strict=True):
        require([reading['intake'][k] for k in ('nutrients', 'minerals', 'energy')] == sample['stored_intakes'],
                'Original terminal Gaian dust intake differs')
    projected = {'year': 3741}
    bind(projected, indexed, 4065, 3741, [511, 432], OK, m['source_frame'])
    return raw | {'terminal_stage': route[-1]['id'], 'observed_site': {'name': index['named_site'],
                  'owner': 2, 'prior_slot': 4, 'tile': index['tile']},
                  'adjacent_inputs': inputs, 'notice': projected | {
                      'paint': paint_lines(m['original_ocr_lines']) + [row('ok', 'OK', OK)]}}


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


if __name__ == '__main__':
    main()
