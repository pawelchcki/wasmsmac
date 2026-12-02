"""Normalize the owner-typed original Crossfire T1580–T1600 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import DESIGN, locations, oak_queue, validate_workers
from state_trace.post_retirement_t1540_t1550_extract import (
    canonical_digest, project_market,
)
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

PRIOR_ARCHIVES = {
    1590: '6daac405d394a7c7413623c3926394e65182d1074ed7d8b3e4fbad68602f93cc',
    1600: '6f65ee3c7b0fd8e64ae9cb81254c9a53cb7efb66fc0d8e74b6761f8d88a01cd3',
}
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
OAK_STOCKS = (44, 45, 46, 47, 0, 1, 2, 3, 4, 5, 6)
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


WINDOWS = {1590: {'typed_sha': '5c44e7ba92f611a33ced91b619b5621aea6872a4f6fd0fe3115851eee68c81f7',
        'typed_bytes': 4151946,
        'source': {'archive_sha': '32c5e07d14b1a0b9ff0f37a9f37f6133c58db5821707a3842c7e7aae1c393064',
                   'manifest_sha': '0dc824e851697a6480258006a7a9d2d57659826cbb3c4de0b50e50f2066e13c9',
                   'timeline_sha': '4329271c03dc3d74f4482d1cf946b6d7b3ac7c620a3d6632bafed60c470af5b4'},
        'proof': {'exact_prior_seal': '134782d6706dd8bd3b3fcd8a72c6b88dff5aca552253029a05b9a2eaf7373ae2',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2464,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3691,
                  'last_native_turn': 1591,
                  'prior_files_unchanged': 164,
                  'confirmed_original_action': 3355,
                  'save_sha256': '806e37ce3b1870b4748b73d76dbe67b2437ffec752c54dfd8d9e727a45b9ab00',
                  'strict_world_sha256': '98de5b6bea7e3101dc7def1ae163aa9be0f034a960ff93f9b1c415a36dcc3cab',
                  'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 39,
                  'recovered_ordinary_turns': 384,
                  'all_market_notices': 10},
        'prior_save': 'bd4ed8e19c6f35a246b39f5219cb92eaca9b8676efd39740e2f5482463f43e5e',
        'journal': (3292, 3355),
        'journal_sha': '767bd84c5e39c7c2d3f79de9d2a40c0197a75eb81c6f77ccde4fab4cdb9e007c',
        'receipt_sha': '698b29ed0a0377b165ad8918660b92f5e5ef44724b0e2405c1c8edd6ecf241be',
        'reserve': 33845,
        'stake': 2642,
        'deadline': 1610,
        'market_stakes': (4704, 3867, 3879, 3892, 2599, 2612, 2616, 2625, 2634, 2642),
        'special_sha': '2777078247831ed717500debcbdd1e41104895cabf599e7c75aa14b07196cb83'},
 1600: {'typed_sha': '7b4fb5c1b52056c8cafbc4f6f1584e4f3264e8da374d8382111f451eb6ef74ad',
        'typed_bytes': 4160700,
        'source': {'archive_sha': '60502ef2b021817fcdad280fc74393bf10f27f756a483f7b0a5b90941d6fafd9',
                   'manifest_sha': '0911a8c83c669816e4b9c992018486067341ee4c2d7e67f596a9af1a9b8b9f05',
                   'timeline_sha': '69ca3e66c9a767c1f6dc12e6746401df8dd4a2050dbe735b67627ab6d230d7ff'},
        'proof': {'exact_prior_seal': '32c5e07d14b1a0b9ff0f37a9f37f6133c58db5821707a3842c7e7aae1c393064',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2540,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3701,
                  'last_native_turn': 1601,
                  'prior_files_unchanged': 165,
                  'confirmed_original_action': 3428,
                  'save_sha256': 'bb79cff0d4fa49d7b8f86bf2cc1d9de1c61f21da7de0378f94465b4f3c64b6f3',
                  'strict_world_sha256': '9b676d7d0a728426025ca8e70530e9ddd80e4de7e90994a16ae58e809f7d5008',
                  'original_actor_counts': [2048, 2048, 2041, 2040, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 40,
                  'recovered_ordinary_turns': 394,
                  'all_market_notices': 10},
        'prior_save': '806e37ce3b1870b4748b73d76dbe67b2437ffec752c54dfd8d9e727a45b9ab00',
        'journal': (3356, 3428),
        'journal_sha': '5521d8115f4c020bd337d2f3299a68e9f9781dba4ff9bb417e28fe286fae76ed',
        'receipt_sha': '78e49f10c79ccf8edace8c3f5684c34ec1664199011eaf6b4439d8ee829333c0',
        'reserve': 53928,
        'stake': 2826,
        'deadline': 1620,
        'market_stakes': (2656, 2664, 2673, 2677, 2776, 2790, 2798, 2808, 2816, 2826),
        'special_sha': '0065cece6f1b5bdcaa29f83ac751719172cccd5005704137fa53ccaca687f126'}}

def window_years(turn):
    return tuple(range(turn + 2091, turn + 2102))


def prior_hash(turn):
    return PRIOR_ARCHIVES[turn]


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': {3355: 25, 3428: 31}[last], 'decision-required': {3355: 18, 3428: 21}[last], 'turn-complete': 10, 'settled': 10, 'key': 1},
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
        world = normalized_snapshot(w, actor_count(year))
        digest = world_hash(world)
        worlds.setdefault(digest, world)
        source, frame = checked_ref(w['source']), checked_ref(w['frame'])
        stage = {'id': f'{EPOCH}:MY{year}', 'epoch': EPOCH, 'year': year, 'world': digest,
                 'source': {'checkpoint_sha256': source['sha256'], 'frame_sha256': frame['sha256']},
                 'source_receipt': source, 'frame_receipt': frame,
                 'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': 37, 'unit_count': actor_count(year)},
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


def project_measurements(markets, riots, journal, years):
    actions = {a['index']: a for a in journal}
    result = []
    riot_years = years[4:] if years[0] == 3681 else years[1:]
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
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': actor_count(year)}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and normalized_snapshot({'native': native, 'queues': world['queues'],
                                      'prototype_registry': world['prototype_registry'],
                                      'diplomacy': {'relationships': world['relationships']},
                                      'native_world_tile_count': 1600,
                                      'native_world_tiles_typed_sha256': world['tile_grid_sha256']}, actor_count(year)) == world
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


def actor_count(year):
    return {3693: 2041, 3694: 2040}.get(year, 2048)


def normalized_snapshot(w, total):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: total - 14}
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
        expected_research = (63, 31 + 12 * (year - 3681))
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, (34 + offset if turn == 1590 else OAK_STOCKS[offset]))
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
                and after['measurement']['faction_energy']['player:1'] == original['native_reserves']['player:1'] + (7 if year == 3682 else 6)
                and (action['native_year'], action['point']) == (year, [511, 432])
                and native['captured_before_original_notice_ack'] is True
                and original['native_market'] == native['observed_market_fields']
                    == after['measurement']['faction_market_native_fields']
                and original['native_reserves'] == native['all_faction_reserves']
                and all(original['native_reserves'][f'player:{i}'] == after['measurement']['faction_energy'][f'player:{i}']
                        for i in range(2, 8))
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

    if turn == 1600:
        project_reset(event_for('fourth-stock-reset-no-observed-actor'), snapshot, stages, indexed, notices)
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
        expected_pop = 11 + sum(year >= boundary for boundary in (3685, 3695))
        require(capital['native_city']['population'] == expected_pop
                and oak['native_city']['population'] == (6 if year == 3681 else 7),
                'Original sampled city population differs')
        boundaries = {3684: (90, [31, 2, 3]), 3685: (10, [34, 2, 3]),
                      3694: (100, [34, 2, 3]), 3695: (11, [37, 2, 3])}
        if year in (3681, 3682):
            require((oak['native_city']['raw_nutrients'], oak['stored_intakes']) ==
                    {3681: (35, [13, 2, 3]), 3682: (2, [16, 2, 3])}[year],
                    'Original Oak growth boundary differs')
        if year in boundaries:
            require((capital['native_city']['raw_nutrients'], capital['stored_intakes']) == boundaries[year],
                    'Original growth boundary stock or intake differs')
        result[str(year)] = {'source': source, 'measurement': measured | {'original_gaian_cities': cities}}
    return result


def project_reset(event, snapshot, stages, indexed, notices):
    measured = event['measurement']
    digest_fields(measured['previous_observed_reset'], ('sha256',))
    require(measured['elapsed_mission_years_since_previous_observed_reset'] == 3695 - 3647,
            'Original reset comparison year differs')
    claims = measured['actual_actions']
    require([a['index'] for a in claims] == list(range(3377, 3384)), 'Original reset journal scope differs')
    for claim in claims:
        action = indexed[claim['index']]
        require(all(action[key] == claim[key] for key in action.keys() & claim.keys()),
                'Original reset journal action differs')

    market, riot = [e for e in notices if e['year'] == 3695]
    m, r = market['measurement'], riot['measurement']
    require([ref['sha256'] for ref in measured['measured_controls']] ==
            [market['source']['sha256'], riot['source']['sha256']]
            and (m['original_pending_action'], r['original_pending_action']) == (3378, 3380),
            'Original reset surrounding controls differ')
    references = [
        (stages[3694]['source']['checkpoint_sha256'], stages[3694]['source']['frame_sha256']),
        (m['world']['sha256'], m['measured_paint']['sha256']),
        (r['before_world']['sha256'], r['before']['sha256']),
        (r['selected_world']['sha256'], r['selected_paint']['sha256']),
        (stages[3695]['source']['checkpoint_sha256'], stages[3695]['source']['frame_sha256']),
    ]
    samples = measured['native_original_samples']
    prototype, = [r for r in snapshot(3694)['prototype_registry'] if r['slot'] == 75]
    require((prototype['flags'], prototype['prototyped']) == (5, True)
            and [r for r in snapshot(3695)['prototype_registry'] if r['slot'] == 75] == [prototype],
            'Original reset registry endpoints differ')
    for i, (sample, reference) in enumerate(zip(samples, references, strict=True)):
        role = ('prior_settled', 'market_pending', 'riot_pending', 'riot_proceed_focused', 'next_settled')[i]
        for key in ('source', 'source_frame'):
            digest_fields(sample[key], ('sha256',))
        require((sample['role'], sample['native_turn'], sample['native_modal']) ==
                (role, 1594 if i < 2 else 1595, 0 if i in (0, 4) else 1)
                and (sample['source']['sha256'], sample['source_frame']['sha256']) == reference
                and sample['observed_gaian_queues'] ==
                    snapshot(3694 if i < 4 else 3695)['queues'][35:37]
                and sample['observed_gaian_populations'] == [12 if i < 2 else 13, 7]
                and sample['observed_prototype'] == prototype
                and sample['observed_gaian_actors_design75'] == []
                and sample['native_actors_per_faction'] == [14, 2026 if i == 0 else 2034, 0, 0, 0, 0, 0],
                'Original reset sampled phase differs')

    changes = measured['prior_to_market_pending_census_net_changes']
    require([(r['owner'], r['design'], r['net_added_in_sample']) for r in changes] ==
            [(2, 131, 5), (2, 155, 1), (2, 162, 1), (2, 181, 1)]
            and sum(r['net_added_in_sample'] for r in changes) ==
                samples[1]['native_actors_per_faction'][1] - samples[0]['native_actors_per_faction'][1],
            'Original owner-attested pending census changes differ')

    def hive_counts(year):
        return Counter(a['prototype_id'] for a in snapshot(year)['native']['units'] if a['owner'] == 2)

    before, after = hive_counts(3694), hive_counts(3695)
    delta = {key: after[key] - before[key] for key in sorted(before.keys() | after.keys())
             if after[key] != before[key]}
    require(delta == {131: 5, 155: 1, 162: 1, 181: 1}, 'Original strict endpoint design changes differ')
    event['strict_hive_design_counts'] = [
        {'stage': stages[year]['id'], 'world_sha256': stages[year]['world'],
         'checkpoint_sha256': stages[year]['source']['checkpoint_sha256'],
         'counts_by_design': {str(key): value for key, value in counts.items()}}
        for year, counts in ((3694, before), (3695, after))
    ]
    event['pending_design_change_basis'] = 'owner-attested typed deltas and census totals'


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
