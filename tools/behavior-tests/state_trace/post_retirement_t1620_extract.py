"""Normalize the owner-typed original Crossfire T1610–T1620 continuation."""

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

PRIOR_SHA = '9974df5857fca482a0bf992d6e67c7771c3a280193fb3e51ff042f9bfd16306a'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


CONFIG = {'typed_sha': '646a71072b57f9f865966a0fa8e5439e4163f1b3c2ed73b3750fd6b1dd2d7472',
 'typed_bytes': 4223275,
 'source': {'archive_sha': '4bcf9b65a44e222ae8632325f8abc6b3897d6714f3d46749b937f646a92f7033',
            'manifest_sha': '542ffded4f35648aaebc33d32ed0bfc8ab7255c3a5bd3c0e56bf3af807c911c1',
            'timeline_sha': 'ec680139bc6cc32034b319024ce94ec621295387000d6ac9bff5a358f59e7dde'},
 'proof': {'exact_prior_seal': 'f2a3549ae73b1e161a93670f71817244f4b914b722b7e7dfe6ac2112e827b7c1',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 2866,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3721,
           'last_native_turn': 1621,
           'prior_files_unchanged': 167,
           'confirmed_original_action': 3743,
           'save_sha256': 'be31a48772a10b1e5bd247a41629e3d0be96f7049cab2e472d2c90c79872ab67',
           'strict_world_sha256': '44c4ed3674f84890906037d7c02d35311d866a8647f8128d1d16c8a189a20ff8',
           'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
           'recovered_cadence_saves': 42,
           'recovered_ordinary_turns': 414,
           'all_market_notices': 10},
 'prior_save': 'bef279de7d7b482a8a464b99130f0f6508e36b1e42656dd1a56851ad68c0c762',
 'journal': (3649, 3743),
 'journal_sha': 'd10ab7e86628efcaf1847a7260d24592da7bca4c6778fb1a6ea77465aedd0b92',
 'receipt_sha': '732c750e3fc3208e5d981bc68e17c7b6f6350e2569b9e52338c961f69a48654a',
 'reserve': 83790,
 'stake': 3262,
 'deadline': 1640,
 'market_stakes': (3169, 3179, 3194, 3203, 3213, 3218, 3228, 3242, 3252, 3262),
 'special_sha': '28ef5a7b8b520d21202b23839567699c8de0b6f1bbdf8b3099aa251290c9ba82',
 'post_save_sha': '28f953d073f124a85434f4648ce2e82052a9d65447b25c5c3c652e01b26b56ce'}
YEARS = tuple(range(3711, 3722))


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 42, 'decision-required': 32, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == [],
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    growth = project_growth(typed['growth_city_samples'], route, worlds)
    episodes = project_events(typed['special_events'], journal, route, worlds, notices, market)
    scheduled = project_save(typed['save'], journal)
    supplemental = project_post_save(compact_post_save(typed['post_save_original_satellite']), scheduled, journal[-1],
                                    route[-1], worlds[route[-1]['world']], episodes)
    prior_return, = [e for e in prior['audit']['episodes'] if e['source_id'].endswith('satellite-exact-return')]
    require(prior_return['source']['sha256'] == supplemental['historical_comparison']['source_sha256']
            and prior_return['measurement']['current_original_satellite_rows'][1] == HISTORICAL_HIVE,
            'Original prior Storm report anchor differs')
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'growth_city_samples': growth, 'post_save_original_satellite': supplemental, 'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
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
    turn = 1620
    config = CONFIG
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
    require(project_events(raw_events, journal, route, worlds, measurements, market) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': config['stake'], 'deadline_turn': config['deadline']},
            'Original terminal Hive Market readback differs')
    save = audit['save_game']
    post_save = audit['post_save_original_satellite']
    raw_post_save = {k: post_save[k] for k in ('supplement', 'supplement_index', 'index', 'original_measurements')}
    require(project_post_save(raw_post_save, save, journal[-1], route[-1], worlds[route[-1]['world']], episodes)
            == post_save, 'Original post-Save normalization differs')
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original normalized Save Game differs')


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
        cap, oak = world['queues'][35], oak_queue(world)
        design, = [r for r in world['prototype_registry'] if r['slot'] == 75]
        player = native['players'][0]
        expected_research = (64, 30 + 12 * offset)
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, 16 + offset)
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
                and after['measurement']['faction_energy']['player:1'] == original['native_reserves']['player:1'] + 6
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

    require(market[-1]['measurement']['faction_energy']['player:1'] == 768,
            'Original terminal Gaian reserve differs')
    project_builds(episodes, indexed, stages, snapshot)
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
        require(capital['native_city']['population'] == 14
                and oak['native_city']['population'] == 8,
                'Original sampled city population differs')
        result[str(year)] = {'source': source, 'measurement': measured | {'original_gaian_cities': cities}}
    return result


def market_journal_year(year):
    return year - 1 if year in (3714, 3715, 3716) else year


def paint_lines(lines):
    return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]


def bind(event, indexed, index, year, point, bounds, frame):
    action = indexed[index]
    require((action['action'], action['native_year'], action['point']) == ('click', year, point),
            'Original event activation differs')
    checked_click_inside(point, bounds)
    event['acknowledgment'] = action
    event['input'] = frame_match(indexed, frame, point, year, index)


HISTORICAL_HIVE = ['60', '62', '0', '0/0', '35']
REPORT_ROWS = [['1', '0', '0', '0/0', '0'], ['60', '62', '60', '18/18', '35']] + [['0', '0', '0', '0/0', '0']] * 5


def project_builds(episodes, indexed, stages, snapshot):
    counts = Counter()
    for name, event in episodes.items():
        if '-orbital-build-' not in name:
            continue
        pending = int(name.split('-orbital-build-')[1].split('.')[0])
        m = event['measurement']
        year, slot = m['year'], m['native_slot']
        prior, current = m['prior_queue'], m['pending_queue']
        require((m['native_pending_turn'], m['actual_original_native_turn']) == (year - 2100, year - 2101)
                and m['original_tile'] == prior['tile'] == current['tile']
                and prior == snapshot(year - 1)['queues'][slot]
                and (current['base_slot'], current['owner'], current['project']) == (slot, 2, -67)
                and m['project'] == -67 and m['original_native_catalogue_label'] == 'Orbital Power Transmitter'
                and m['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and indexed[pending]['action'] == 'decision-required'
                and m['next_measured_point'] == [511, 432] and m['original_ok_bounds'] == OK,
                'Original Power Transmitter notice differs')
        digest_fields(m, ('pending_snapshot_sha256', 'original_frame_sha256'))
        event['paint'] = paint_lines([m['original_title'], m['original_notice']]) + [row('ok', 'OK', OK)]
        bind(event, indexed, pending + 1, year - 1, [511, 432], OK, {'sha256': m['original_frame_sha256']})
        counts[year] += 1
    require(counts == {3712: 2, 3713: 2, 3714: 2, 3715: 2, 3716: 2, 3717: 1},
            'Original measured Power Transmitter notice counts differ')


def compact_post_save(raw):
    measurements = raw['original_measurements'].copy()
    name, = [name for name in measurements if name.endswith('digit-verified-report.private.json')]
    entry = measurements[name]
    report = entry['measurement']
    def project_cell(cell, keep_receipt):
        digits = []
        for digit in cell['verified_numerals']:
            projected = {k: v for k, v in digit.items() if k != 'mask'}
            if keep_receipt:
                x0, y0, x1, y1 = digit['bounds']
                width, height = x1 - x0, y1 - y0
                mask = digit['mask']
                require(len(mask) == height and all(len(line) == width and set(line) <= {'0', '1'}
                                                    for line in mask),
                        'Original reported glyph mask dimensions differ')
                projected['mask_receipt'] = {'sha256': canonical_digest(mask), 'width': width, 'height': height}
            digits.append(projected)
        return cell | {'verified_numerals': digits}

    rows = [r | {'cells': [project_cell(c, r['owner'] == 2 and c['column'] == 'Orbital Defense Pod')
                          for c in r['cells']]} for r in report['rows']]
    measurements[name] = entry | {'measurement': report | {'rows': rows}}
    index = raw['index']
    selected = project_cell(index['selected_hive_defense_mask_counter'], True)
    return raw | {'original_measurements': measurements,
                  'index': index | {'selected_hive_defense_mask_counter': selected}}


def project_post_save(raw, save, save_action, terminal, world, episodes):
    require(canonical_digest(raw) == CONFIG['post_save_sha'], 'Original post-Save supplement differs')
    for key in ('supplement', 'supplement_index'):
        checked_ref(raw[key])
    index = raw['index']
    members = index['original_source_members']
    require(len(members) == 40, 'Original supplement member count differs')
    for key, reference in members.items():
        require(key == 'campaign/' + reference['name'] and '/' not in reference['name'],
                'Original supplement member name differs')
        checked_ref({field: reference[field] for field in ('bytes', 'sha256')})

    def member(reference):
        require(members['campaign/' + reference['name']] == reference,
                'Original supplemental source reference differs')
        return reference

    def measured(suffix):
        name, = [name for name in raw['original_measurements'] if name.endswith(suffix)]
        entry = raw['original_measurements'][name]
        member({'name': name, **checked_ref(entry['source'])})
        return entry

    returned = measured('satellite-exact-return.private.json')['measurement']
    report_entry = measured('digit-verified-report.private.json')
    report = report_entry['measurement']
    require(index['t1620_main_seal']['sha256'] == CONFIG['source']['archive_sha']
            and index['t1620_main_manifest']['sha256'] == CONFIG['source']['manifest_sha']
            and (index['t1620_exact_save']['sha256'], index['t1620_exact_save']['bytes']) == (save['sha256'], save['byte_count'])
            and returned['t1620_exact_save']['sha256'] == save['receipt']['sha256']
            and all(index['main_seal_original_save_action'][k] == save_action[k]
                    for k in ('index', 'action', 'point', 'native_year'))
            and index['before_full_native_world'] == returned['prior_original_settlement']
            and index['before_full_native_world']['sha256'] == terminal['source']['checkpoint_sha256']
            and index['after_full_native_world'] == member(returned['exact_return'])
            and returned['original_report']['sha256'] == report_entry['source']['sha256'],
            'Original supplemental seal, Save anchor, or native return receipt differs')

    for pair, keys in ((index['original_render_byte_equality'], ('original_frame', 'original_repeat_frame')),
                       (index['original_report_world_byte_equality'], ('original_world', 'original_repeat_world'))):
        require(pair == [member(report[k]) for k in keys]
                and pair[0]['name'] != pair[1]['name']
                and all(pair[0][field] == pair[1][field] for field in ('bytes', 'sha256')),
                'Original repeated report equality differs')

    require((report['year'], report['native_turn'], report['original_active_tab']) == (3721, 1621, 'satellite-summary')
            and [[c['painted_value'] for c in r['cells']] for r in report['rows']]
                == index['original_report_faction_rows'] == returned['current_original_satellite_rows'] == REPORT_ROWS
            and [r['owner'] for r in report['rows']] == returned['all_factions'] == list(range(1, 8))
            and returned['all_actor_counts'] == {'1': 14, '2': 2034}
            and report['rows'][1]['cells'][3] == index['selected_hive_defense_mask_counter'],
            'Original restored Satellite Summary differs')
    paint = paint_lines([report['original_title']])
    for r in report['rows']:
        for column, cell in enumerate(r['cells']):
            digits = cell['verified_numerals']
            require(''.join(n['character'] for n in digits) ==
                    ('' if cell['painted_value'] == '0/0' else cell['painted_value']),
                    'Original report digit sequence differs')
            for n in digits:
                _, _, x1, y1 = n['bounds']
                x0, y0 = n['bounds'][:2]
                row('digit', n['character'], n['bounds'])
                require('mask' not in n, 'Unexpected literal glyph mask in normalized report')
                if r['owner'] == 2 and cell['column'] == 'Orbital Defense Pod':
                    receipt = n['mask_receipt']
                    digest_fields(receipt, ('sha256',))
                    require((receipt['width'], receipt['height']) == (x1 - x0, y1 - y0),
                            'Original reported glyph receipt dimensions differ')
                else:
                    require('mask_receipt' not in n, 'Unexpected glyph receipt in normalized report')
            paint.append(row(f"faction-{r['owner']}-{column}", cell['painted_value'], cell['bounds']))
    defense = report['rows'][1]['cells'][3]['verified_numerals']
    require(defense[1]['mask_receipt']['sha256'] == defense[4]['mask_receipt']['sha256'] and defense[1]['raw_ocr'] == defense[4]['raw_ocr']
            and {vote['read'] for vote in defense[1]['raw_ocr']} == {'', '4', '5'},
            'Original repeated eight glyph evidence differs')
    paint.extend(row(c['role'], c['glyph']['text'], c['painted_bounds']) for c in report['measure_control_bounds'])
    close, = [c for c in report['measure_control_bounds'] if c['role'] == 'close']

    actions = []
    require(index['scoped_actual_original_report_actions'] == returned['actual_original_report_actions'],
            'Original post-Save journal copies differ')
    menus = ('satellite-map', 'satellite-main-menu', 'satellite-hq-menu')
    for offset, (action, point) in enumerate(zip(index['scoped_actual_original_report_actions'],
            ([60, 539], [27, 375], [260, 231], [636, 520]), strict=True)):
        index_no = 3744 + offset
        require((action['index'], action['action'], action['native_year'], action['point']) ==
                (index_no, 'click', 3721, point), 'Original post-Save action differs')
        before, after = (members[f'campaign/action-{index_no}-{part}.png'] for part in ('before', 'after'))
        if offset < 3:
            menu = measured(menus[offset] + '.measured-control.private.json')
            m = menu['measurement']
            require(menu['source']['sha256'] == member(returned['original_menu_measurements'][offset])['sha256']
                    and m['next_actual_original_input'] == point, 'Original post-Save menu measurement differs')
            bounds, frame = m['exact_painted_comparison_region'], m['original_frame_sha256']
            phase_paint = paint_lines([m['actual_label']]) + [row('measured-control-region', m['actual_label']['text'], bounds)]
        else:
            bounds, frame, phase_paint = close['painted_bounds'], report['original_frame']['sha256'], paint
        checked_click_inside(point, bounds)
        actions.append(action | {'epoch': EPOCH, 'actual_frame': before, 'actual_after_frame': after,
                                 'paint': phase_paint, 'measured_frame_sha256': frame,
                                 'input': {'epoch': EPOCH, 'index': index_no, 'before_frame': before}
                                 if before['sha256'] == frame else None})

    projects = []
    for suffix, checkpoint, frame, claim in zip(
            ('satellite-report.native-secret-project.private.json', 'return-map.native-secret-project.private.json'),
            (report['original_world'], returned['exact_return']), (report['original_frame'], returned['original_return_map']),
            returned['verified_project_slot_same_in_report_and_after'], strict=True):
        entry = measured(suffix)
        m = entry['measurement']
        require(entry['source']['sha256'] == member(claim)['sha256']
                and (m['checkpoint_sha256'], m['frame_sha256']) == (checkpoint['sha256'], member(frame)['sha256'])
                and (m['native_turn'], m['year'], m['native_name'], m['project_id'], m['project_location_slot']) ==
                    (1621, 3721, 'The Pholus Mutagen', 86, 0)
                and m['project_city_queues'] == [world['queues'][0]]
                and (world['queues'][0]['owner'], world['queues'][0]['tile']) == (2, [1, 3]),
                'Original paired Pholus registry or city scope differs')
        projects.append(entry)
    builds = [e for e in episodes if '-orbital-build-' in e['source_id']]
    for brief, event in zip(index['separate_later_11_power_notice_sources_in_main_seal'], builds, strict=True):
        m, action = event['measurement'], event['acknowledgment']
        require(brief['main_seal_source']['sha256'] == event['source']['sha256']
                and (brief['name'], brief['tile'], brief['year']) == (m['original_city_name'], m['original_tile'], m['year'])
                and all(brief['original_actual_ack'][k] == action[k] for k in ('index', 'action', 'point', 'native_year')),
                'Original cross-scope build receipt differs')
    return raw | {'epoch': EPOCH, 'after_save_action': save_action['index'], 'settled_stage': terminal['id'],
                  'post_save_inputs': actions, 'project_readbacks': projects,
                  'historical_comparison': {'year': 3708, 'hive_rows': HISTORICAL_HIVE,
                                            'source_sha256': returned['prior_storm_day_original_report']['sha256']}}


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
