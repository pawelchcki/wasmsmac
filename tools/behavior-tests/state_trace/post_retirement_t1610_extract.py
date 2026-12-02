"""Normalize the owner-typed original Crossfire T1600–T1610 continuation."""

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

PRIOR_SHA = 'c4ac15c9c1f7872e1850f939c1805b603a43bdf67d9fd93cf519b55accdbcb61'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


CONFIG = {'typed_sha': 'b5cfc6be1029e6b3a6eb719ac04e36a27b57723dc2a3ec25d66d105ae5f42999',
 'typed_bytes': 4370387,
 'source': {'archive_sha': 'f2a3549ae73b1e161a93670f71817244f4b914b722b7e7dfe6ac2112e827b7c1',
            'manifest_sha': 'bfa0d1b18a284ae10ebca032fed8ddb06ec1ea80f04fc4741ab034923485a375',
            'timeline_sha': '4f425b698882582888338a4a238ddb4cb0d342239cc3051f7f5d50b06662ce68'},
 'proof': {'exact_prior_seal': '60502ef2b021817fcdad280fc74393bf10f27f756a483f7b0a5b90941d6fafd9',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 3143,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3711,
           'last_native_turn': 1611,
           'prior_files_unchanged': 166,
           'confirmed_original_action': 3648,
           'save_sha256': 'bef279de7d7b482a8a464b99130f0f6508e36b1e42656dd1a56851ad68c0c762',
           'strict_world_sha256': 'bbfed6a2527a8d86fb3e1b50da162d84d6051118e981e6c7de1f8452fe3a53ab',
           'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
           'recovered_cadence_saves': 41,
           'recovered_ordinary_turns': 404,
           'all_market_notices': 10},
 'prior_save': 'bb79cff0d4fa49d7b8f86bf2cc1d9de1c61f21da7de0378f94465b4f3c64b6f3',
 'journal': (3429, 3648),
 'journal_sha': '9ab2d4cc13195476cb71a056ee67f2f9d169a7a2c3f5e42d9b47a9d0f7f9b2d1',
 'receipt_sha': 'edb06d4f8805dfb755c76fd5f0eeaff59a3ae3d2a8e5d9623a45f45e05c2dfa7',
 'reserve': 68685,
 'stake': 3160,
 'deadline': 1630,
 'market_stakes': (2835, 2843, 2853, 2954, 2964, 2977, 2987, 2992, 3010, 3160),
 'special_sha': 'ef7eed5068666822170ef7456494198973ad16674dd2a92d27331b022fb95821',
 'calibration_sha': '72b600cd001e3b871a0ab7321a62c5c398b7177a26857152c595001667565de1'}
YEARS = tuple(range(3701, 3712))


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 107, 'decision-required': 92, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [63])] if year == 3709 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    growth = project_growth(typed['growth_city_samples'], route, worlds)
    calibration = checked_calibration(typed['independent_solar_storm_calibration'])
    episodes = project_events(compact_paint(typed['special_events']), journal, route, worlds, notices, market, growth, calibration)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'growth_city_samples': growth, 'independent_solar_storm_calibration': calibration, 'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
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
    turn = 1610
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
    require(project_events(raw_events, journal, route, worlds, measurements, market,
                           audit['growth_city_samples'], checked_calibration(audit['independent_solar_storm_calibration'])) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': config['stake'], 'deadline_turn': config['deadline']},
            'Original terminal Hive Market readback differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original normalized Save Game differs')


def project_events(raw, journal, route, worlds, notices, market, growth, calibration):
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
        expected_research = ((63, 271 + 12 * offset) if offset < 8 else (64, (0, 18, 30)[offset - 8]))
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, 6 + offset)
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
                and after['measurement']['faction_energy']['player:1'] == original['native_reserves']['player:1'] + {3709: 9, 3710: 11}.get(year, 6)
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

    require(market[-1]['measurement']['faction_energy']['player:1'] == 708,
            'Original terminal Gaian reserve differs')
    project_storm(event_for, indexed, stages, snapshot, growth, market, calibration)
    project_builds(episodes, indexed, stages, snapshot,
                   event_for('settled-energy-and-observed-orbital-builds')['measurement'])
    project_psi(event_for, indexed, stages, snapshot)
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
        require(capital['native_city']['population'] == (13 if year < 3704 else 14)
                and oak['native_city']['population'] == (7 if year < 3710 else 8),
                'Original sampled city population differs')
        result[str(year)] = {'source': source, 'measurement': measured | {'original_gaian_cities': cities}}
    return result


def market_journal_year(year):
    return year - 1 if year in (3708, 3710) else year


def compact_paint(events):
    result = events.copy()
    for key, event in events.items():
        if key.endswith('digit-verified-report'):
            report = event['measurement']
            rows = [r | {'cells': [c | {'verified_numerals': [
                {k: n[k] for k in ('character', 'bounds', 'authority', 'raw_ocr')}
                for n in c['verified_numerals']]} for c in r['cells']]} for r in report['rows']]
            result[key] = event | {'measurement': report | {'rows': rows}}
    return result


def checked_calibration(calibration):
    require(canonical_digest(calibration) == CONFIG['calibration_sha'],
            'Original independent calibration index differs')
    for key in ('supplement', 'supplement_index'):
        checked_ref(calibration[key])
    for key in ('dark_frame_archive', 'original_current_source_index'):
        for reference in calibration[key].values():
            checked_ref(reference)
    return calibration


def paint_lines(lines):
    return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]


def bind(event, indexed, index, year, point, bounds, frame):
    action = indexed[index]
    require((action['action'], action['native_year'], action['point']) == ('click', year, point),
            'Original event activation differs')
    checked_click_inside(point, bounds)
    event['acknowledgment'] = action
    event['input'] = frame_match(indexed, frame, point, year, index)


def project_storm(event_for, indexed, stages, snapshot, growth, market, calibration):
    storm = event_for('major-solar-storm.measured-control')
    returned = event_for('satellite-exact-return')
    report = event_for('digit-verified-report')
    summary = event_for('settled-energy-and-observed-orbital-builds')['measurement']
    m, back, survey = (event['measurement'] for event in (storm, returned, report))
    require((m['original_actual_year'], m['native_turn'], m['original_pending_action']['index']) ==
            (3708, 1608, 3476) and indexed[3476]['action'] == 'decision-required'
            and indexed[3478]['action'] == 'decision-required'
            and m['original_control_bounds'] == OK and m['measured_next_point'] == [511, 432]
            and back['original_storm_announcement']['sha256'] == summary['storm']['sha256'] == storm['source']['sha256']
            and back['original_report']['sha256'] == report['source']['sha256']
            and summary['same_year_report_and_return']['sha256'] == returned['source']['sha256']
            and back['prior_original_settlement']['sha256'] == stages[3708]['source']['checkpoint_sha256'],
            'Original Storm notice or same-year return provenance differs')
    storm['paint'] = paint_lines(m['original_ocr_lines']) + [row('ok', 'OK', OK)]
    bind(storm, indexed, 3477, 3708, [511, 432], OK, m['source_frame'])

    combined = [['1', '0', '0', '0/0', '0'], ['60', '62', '0', '0/0', '35']] + [['0', '0', '0', '0/0', '0']] * 5
    require((survey['year'], survey['native_turn'], survey['original_active_tab']) ==
            (3708, 1608, 'satellite-summary')
            and [r['owner'] for r in survey['rows']] == list(range(1, 8))
            and [[c['painted_value'] for c in r['cells']] for r in survey['rows']]
                == back['current_original_satellite_rows'] == combined
            and back['all_factions'] == list(range(1, 8)) and back['all_actor_counts'] == {'1': 14, '2': 2034},
            'Original Satellite Summary rows or native scope differs')
    counts = []
    columns = ('Sky Hydroponics Lab', 'Nessus Mining Station', 'Orbital Power Transmitter',
               'Orbital Defense Pod', 'Geosynchronous Survey Pod')
    for r in survey['rows']:
        require([c['column'] for c in r['cells']] == list(columns), 'Original Satellite Summary columns differ')
        for c in r['cells']:
            require(''.join(n['character'] for n in c['verified_numerals']) ==
                    ('' if c['painted_value'] == '0/0' else c['painted_value']),
                    'Original separated numeral evidence differs')
            counts.append(row(f"faction-{r['owner']}-{columns.index(c['column'])}",
                              c['painted_value'], c['bounds']))
            for n in c['verified_numerals']:
                row('digit', n['character'], n['bounds'])
    report['paint'] = paint_lines([survey['original_title']]) + counts + [
        row(c['role'], c['glyph']['text'], c['painted_bounds']) for c in survey['measure_control_bounds']]
    close, = [c for c in survey['measure_control_bounds'] if c['role'] == 'close']
    bind(report, indexed, 3485, 3708, [636, 520], close['painted_bounds'], survey['original_frame'])
    for suffix, index, point, claim in zip(
            ('map.measured-control', 'main-menu.measured-control', 'hq-menu.measured-control'),
            (3482, 3483, 3484), ([60, 539], [27, 375], [260, 231]),
            back['original_menu_measurements'], strict=True):
        event = event_for('satellite-' + suffix)
        menu = event['measurement']
        require(claim['sha256'] == event['source']['sha256']
                and menu['next_actual_original_input'] == point, 'Original Satellite menu source differs')
        event['paint'] = paint_lines([menu['actual_label']]) + [
            row('measured-control-region', menu['actual_label']['text'], menu['exact_painted_comparison_region'])]
        bind(event, indexed, index, 3708, point, menu['exact_painted_comparison_region'],
             {'sha256': menu['original_frame_sha256']})
    require([a['index'] for a in back['actual_original_report_actions']] == list(range(3482, 3486))
            and all(a['point'] == indexed[a['index']]['point'] for a in back['actual_original_report_actions'])
            and back['actual_storm_ack']['point'] == indexed[3477]['point']
            and calibration['actual_journal_indices'] == [3476, 3477, 3482, 3483, 3484, 3485, 3514, 3515, 3516, 3517],
            'Original Satellite report input or calibration scope differs')
    source_index = calibration['original_current_source_index']
    for ref in (survey['original_frame'], survey['original_world'], back['exact_return'], back['original_return_map'],
                m['source_frame'], m['source_native_world'], *back['verified_project_slot_same_in_report_and_after']):
        require(source_index['campaign/' + ref['name']]['sha256'] == ref['sha256'],
                'Original Satellite or Storm source index differs')

    for sample, year, energy in zip(summary['ordinary_settlements'], range(3707, 3712),
                                   ([3, 2], [3, 2], [9, 6], [3, 2], [3, 2]), strict=True):
        city = growth[str(year)]
        measured = city['measurement']['original_gaian_cities']
        require((sample['year'], sample['native_turn'], sample['phase']) == (year, year - 2100, 'settled')
                and sample['world']['sha256'] == stages[year]['source']['checkpoint_sha256']
                and sample['source_intakes']['sha256'] == city['source']['sha256']
                and sample['source_treasuries']['sha256'] == market[year - YEARS[0]]['source']['sha256']
                and sample['all_faction_reserves'] == {k: v['energy'] for k, v in snapshot(year)['relationships'].items()}
                and [c['stored_direct_city_intakes'][2] for c in sample['cities']] == energy,
                'Original Storm energy settlement differs')
        for left, right in zip(sample['cities'], measured, strict=True):
            require((left['name'], left['tile'], left['city_slot'], left['population'],
                     left['stored_direct_city_intakes'], left['raw_city_sha256']) ==
                    (right['city_name'], right['tile'], right['native_city']['runtime_id'],
                     right['native_city']['population'], right['stored_intakes'], right['raw_native_row_sha256']),
                    'Original Storm city readback does not match the direct sample')


def project_builds(episodes, indexed, stages, snapshot, summary):
    builds = [e for k, e in episodes.items() if '-orbital-build-' in k]
    counts = Counter()
    require(len(builds) == 68, 'Original build notice inventory differs')
    for event, brief in zip(builds, summary['actual_measured_build_notices'], strict=True):
        m = event['measurement']
        pending = int(event['source_id'].split('-orbital-build-')[1].split('.')[0])
        year, slot = m['year'], m['native_slot']
        prior, current = m['prior_queue'], m['pending_queue']
        require((m['native_pending_turn'], m['actual_original_native_turn']) == (year - 2100, year - 2101)
                and brief['year'] == year and brief['original_city_slot'] == slot
                and brief['original_label'] == m['original_notice']['text']
                and brief['original_control']['sha256'] == event['source']['sha256']
                and brief['original_tile'] == m['original_tile'] == prior['tile'] == current['tile']
                and prior == snapshot(year - 1)['queues'][slot]
                and (current['base_slot'], current['owner'], current['project']) == (slot, 2, m['project'])
                and brief['observed_native_queues'] == [prior, current]
                and m['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and indexed[pending]['action'] == 'decision-required'
                and brief['actual_ack']['index'] == pending + 1 and brief['actual_ack']['native_year'] == year - 1
                and brief['actual_ack']['point'] == m['next_measured_point'] == [511, 432]
                and m['original_ok_bounds'] == OK,
                'Original measured orbital build notice differs')
        digest_fields(m, ('pending_snapshot_sha256', 'original_frame_sha256'))
        event['paint'] = paint_lines([m['original_title'], m['original_notice']]) + [row('ok', 'OK', OK)]
        bind(event, indexed, pending + 1, year - 1, [511, 432], OK, {'sha256': m['original_frame_sha256']})
        counts[year, m['project']] += 1
    require(counts == {(3708, -65): 1, (3709, -67): 11, (3710, -67): 31,
                       (3710, -68): 4, (3711, -67): 7, (3711, -68): 14},
            'Original observed announcement counts differ')


def project_psi(event_for, indexed, stages, snapshot):
    award = event_for('award.native-and-unlock')
    picker = event_for('surface.actual-route')
    cards = event_for('surface.actual-cards')['measurement']
    science = event_for('award-and-secrets-selection')['measurement']
    h, c = award['measurement'], picker['measurement']
    options = c['original_research_choices']
    require((h['original_awarded_id'], h['observed_targets'], h['observed_labs']) == (63, [63, -1], [355, 371])
            and [e['native_id'] for e in options] == [64, 51, 82]
            and [e['geometry'] for e in options] == cards['first_card_row']
            and c['selected_original_card'] == options[0] and c['selected_tech_id'] == 64
            and c['frame']['sha256'] == cards['frame_sha256']
            and science['exact_selected_tech_and_labs'] == [64, 0]
            and science['native_world_sources'][-1]['sha256'] == stages[3709]['source']['checkpoint_sha256']
            and h['original_sources'][0]['sha256'] == stages[3708]['source']['checkpoint_sha256']
            and c['chooser_world']['sha256'] == h['original_sources'][1]['sha256'] == cards['checkpoint_sha256']
            and science['later_same_year_gaian_reserve'] == [690, snapshot(3709)['relationships']['player:1']['energy']],
            'Original Centauri Psi award or chosen research differs')
    award['paint'] = paint_lines([h['headline'], h['title'], *h['painted_unlocks']])
    award['paint'].append(row('ok', 'OK', h['original_ok_bounds']))
    picker['paint'] = [row(f"card-{e['native_id']}", e['original_label'], e['geometry']['card_bounds']) for e in options]
    bind(award, indexed, 3515, 3709, [512, 658], h['original_ok_bounds'], h['original_sources'][2])
    bind(picker, indexed, 3516, 3709, [190, 205], picker['paint'][0]['bounds'], c['frame'])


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
