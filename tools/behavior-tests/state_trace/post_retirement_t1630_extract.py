"""Normalize the owner-typed original Crossfire T1620–T1630 continuation."""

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

PRIOR_SHA = 'f7f51d6132ca92a3b4ebc5dfffa038c9cf09c5b32a14ddbcb7b039ca37b05749'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


CONFIG = {'typed_sha': 'eede9b472f0f58a1e74ca7c43c7ed9b14e0ae1e3c3edc4322a944ea51b62c349',
 'typed_bytes': 4376973,
 'source': {'archive_sha': '4c331630470f6608108848561c30252e10ddc0ee8bd40a9ece12ee0c982c53f7',
            'manifest_sha': 'f277db9635c047a9056fa9ee70d5a85454e21cb695ef39e7ecc4de96a0d2884b',
            'timeline_sha': '1d77349cb1f42fd9dca7b9416ce75dfe2e518fa4089e94f6b8af7e09a080e87c'},
 'proof': {'exact_prior_seal': '4bcf9b65a44e222ae8632325f8abc6b3897d6714f3d46749b937f646a92f7033',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 3372,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3731,
           'last_native_turn': 1631,
           'prior_files_unchanged': 168,
           'confirmed_original_action': 3974,
           'save_sha256': 'f6195970bffb1f3a219bcea4156b0cb1df67df54995a63fcc2c07a5aa6d99596',
           'strict_world_sha256': '0110a4b8f08da181096879f014e2afa70fe40f7e41f116b46dd1e4447ec8d280',
           'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
           'recovered_cadence_saves': 43,
           'recovered_ordinary_turns': 424,
           'all_market_notices': 10,
           'actual_hercules_receded_action': 3956},
 'prior_save': 'be31a48772a10b1e5bd247a41629e3d0be96f7049cab2e472d2c90c79872ab67',
 'journal': (3744, 3974),
 'journal_sha': 'c4e9e86ecc9d9e363c1bf9550d5eebc9d04845bdbc8ef04bcae268d2985c07df',
 'receipt_sha': '0b2645af03309c65c05058e88c40617d46e93a2bf677cf94c063a33ae0d581dd',
 'reserve': 100065,
 'stake': 3368,
 'deadline': 1650,
 'market_stakes': (3271, 3281, 3291, 3300, 3310, 3325, 3344, 3354, 3364, 3368),
 'special_sha': 'b196aa27d5a521bad949a32be1ad276707da0701fa2d50c81c1f23c99556f3e4',
 'shared_sha': 'e67fa9ffd1e1681da4ff233b5443f51c3d7865715c46b8387551c9573495a3be'}
YEARS = tuple(range(3721, 3732))
GAIAN_BALANCES = (768, 774, 780, 786, 792, 801, 811, 817, 823, 829, 835)


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 114, 'decision-required': 96, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
    shared = project_shared(typed['prior_post_save_original_satellite'], journal, anchor,
                            prior['audit']['post_save_original_satellite'])
    episodes = project_events(compact_paint(typed['special_events']), journal, route, worlds, notices, market, growth, shared)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'growth_city_samples': growth, 'shared_prior_post_save_satellite': shared, 'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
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
    turn = 1630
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
    shared = audit['shared_prior_post_save_satellite']
    require(project_shared(shared['evidence'], journal, route[0]) == shared,
            'Original shared navigation differs')
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('measurement', 'source')} for e in episodes}
    require(project_events(raw_events, journal, route, worlds, measurements, market,
                           audit['growth_city_samples'], shared) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': config['stake'], 'deadline_turn': config['deadline']},
            'Original terminal Hive Market readback differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original normalized Save Game differs')


def project_events(raw, journal, route, worlds, notices, market, growth, shared):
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
        expected_research = (64, (150, 162, 174, 186, 198, 214, 231, 242, 254, 266, 278)[offset])
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, 26 + offset)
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

    require(market[-1]['measurement']['faction_energy']['player:1'] == 835,
            'Original terminal Gaian reserve differs')
    project_storm(event_for, indexed, stages, snapshot, growth, market, shared)
    project_builds(episodes, indexed, stages, snapshot,
                   event_for('storm-energy-and-observed-orbital-builds')['measurement'])
    project_recession(event_for('hercules-receded.measured-control'), indexed)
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
                and oak['native_city']['population'] == (8 if year < 3731 else 9),
                'Original sampled city population differs')
        result[str(year)] = {'source': source, 'measurement': measured | {'original_gaian_cities': cities}}
    return result


def market_journal_year(year):
    return year - 1 if year in (3727, 3729, 3730, 3731) else year


def paint_lines(lines):
    return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]


def bind(event, indexed, index, year, point, bounds, frame):
    action = indexed[index]
    require((action['action'], action['native_year'], action['point']) == ('click', year, point),
            'Original event activation differs')
    checked_click_inside(point, bounds)
    event['acknowledgment'] = action
    event['input'] = frame_match(indexed, frame, point, year, index)



def compact_paint(events):
    def digit_receipt(n):
        projected = {k: v for k, v in n.items() if k != 'mask'}
        if 'mask' in n:
            x0, y0, x1, y1 = n['bounds']
            width, height = x1 - x0, y1 - y0
            mask = n['mask']
            require(len(mask) == height and all(len(line) == width and set(line) <= {'0', '1'} for line in mask),
                    'Original digit mask geometry differs')
            projected['mask_receipt'] = {'sha256': canonical_digest(mask), 'width': width, 'height': height}
        return projected

    result = events.copy()
    for key, event in events.items():
        if key.endswith('digit-verified-report'):
            report = event['measurement']
            rows = [r | {'cells': [c | {'verified_numerals': [digit_receipt(n) for n in c['verified_numerals']]}
                                   for c in r['cells']]} for r in report['rows']]
            result[key] = event | {'measurement': report | {'rows': rows}}
    return result


def project_shared(evidence, journal, anchor, prior=None):
    require(canonical_digest(evidence) == CONFIG['shared_sha']
            and evidence['before']['sha256'] == anchor['source']['checkpoint_sha256'],
            'Original shared navigation source differs')
    references = evidence['actual_frame_references']
    pointers = []
    for action, claim, ordinal in zip(journal[:4], evidence['actual_actions'], range(3744, 3748), strict=True):
        require(action['index'] == ordinal
                and all(action[k] == claim[k] for k in ('index', 'action', 'point', 'native_year')),
                'Original shared report action differs')
        before, after = (checked_ref(references[f'campaign/action-{ordinal}-{part}.png'])
                         for part in ('before', 'after'))
        require(action['actual_frame'] == before, 'Original shared pre-click frame differs')
        pointers.append({'index': ordinal, 'actual_frame': before, 'actual_after_frame': after})
    if prior is not None:
        previous_return, = [e for k, e in prior['original_measurements'].items()
                            if k.endswith('satellite-exact-return.private.json')]
        require(prior['after_save_action'] == 3743 and prior['settled_stage'] == anchor['id']
                and prior['index']['before_full_native_world'] == evidence['before']
                and prior['index']['after_full_native_world'] == evidence['returned']
                and prior['index']['original_report_faction_rows'] == evidence['report_rows']
                and previous_return['source'] == {k: evidence['report_source'][k] for k in ('bytes', 'sha256')}
                and prior['index']['scoped_actual_original_report_actions'] == evidence['actual_actions'],
                'Original preceding normalized supplement differs')
        for pointer, action in zip(pointers, prior['post_save_inputs'], strict=True):
            require(pointer['index'] == action['index']
                    and all(pointer[k] == {field: action[k][field] for field in ('bytes', 'sha256')}
                            for k in ('actual_frame', 'actual_after_frame')),
                    'Original cross-archive shared frame differs')
    return {'archive_sha256': PRIOR_SHA, 'epoch': EPOCH, 'stage': anchor['id'],
            'scope': 'Shared T1620 post-Save navigation', 'evidence': evidence, 'action_pointers': pointers}


def project_recession(event, indexed):
    m = event['measurement']
    require((m['actual_pending_year'], m['observed_native_turn'], m['paired_earlier_observed_notice_year'],
             m['elapsed_actual_notice_years']) == (3730, 1630, 3710, 20)
            and indexed[3955]['action'] == 'decision-required'
            and m['observed_control'] == OK and m['original_ack'] == [511, 432],
            'Original Hercules recession chronology differs')
    digest_fields(m, ('prior_original_approach_sha256', 'current_frame_sha256', 'world_sha256'))
    event['historical_forecast'] = {'year': 3710, 'original_action_index': 3592,
                                    'source_sha256': m['prior_original_approach_sha256']}
    event['paint'] = paint_lines(m['actual_rendered_notice_lines']) + [row('ok', 'OK', OK)]
    bind(event, indexed, 3956, 3730, [511, 432], OK, {'sha256': m['current_frame_sha256']})


def project_storm(event_for, indexed, stages, snapshot, growth, market, shared):
    storm = event_for('major-solar-storm.measured-control')
    returned = event_for('satellite-exact-return')
    report = event_for('digit-verified-report')
    summary = event_for('storm-energy-and-observed-orbital-builds')['measurement']
    m, back, survey = (event['measurement'] for event in (storm, returned, report))
    require((m['original_actual_year'], m['native_turn'], m['original_pending_action']['index']) ==
            (3725, 1625, 3772) and indexed[3772]['action'] == 'decision-required'
            and indexed[3774]['action'] == 'decision-required'
            and m['original_control_bounds'] == OK and m['measured_next_point'] == [511, 432]
            and back['original_storm_announcement']['sha256'] == summary['storm']['sha256'] == storm['source']['sha256']
            and back['original_report']['sha256'] == report['source']['sha256']
            and summary['same_year_report_and_return']['sha256'] == returned['source']['sha256']
            and back['prior_original_settlement']['sha256'] == stages[3725]['source']['checkpoint_sha256'],
            'Original Storm notice or same-year return provenance differs')
    storm['paint'] = paint_lines(m['original_exact_calibrated_text_bounds']) + [row('ok', 'OK', OK)]
    bind(storm, indexed, 3773, 3725, [511, 432], OK, m['source_frame'])

    combined = [['1', '0', '0', '0/0', '0'], ['60', '62', '0', '0/0', '35']] + [['0', '0', '0', '0/0', '0']] * 5
    require((survey['year'], survey['native_turn'], survey['original_active_tab']) ==
            (3725, 1625, 'satellite-summary')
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
                receipt = n['mask_receipt']
                digest_fields(receipt, ('sha256',))
                x0, y0, x1, y1 = n['bounds']
                require((receipt['width'], receipt['height']) == (x1 - x0, y1 - y0)
                        and 'mask' not in n, 'Original digit receipt geometry differs')
    report['paint'] = paint_lines([survey['original_title']]) + counts + [
        row(c['role'], c['glyph']['text'], c['painted_bounds']) for c in survey['measure_control_bounds']]
    close, = [c for c in survey['measure_control_bounds'] if c['role'] == 'close']
    bind(report, indexed, 3781, 3725, [636, 520], close['painted_bounds'], survey['original_frame'])
    for suffix, index, point, claim in zip(
            ('map.measured-control', 'main-menu.measured-control', 'hq-menu.measured-control'),
            (3778, 3779, 3780), ([60, 539], [27, 375], [260, 231]),
            back['original_menu_measurements'], strict=True):
        event = event_for('satellite-' + suffix)
        menu = event['measurement']
        require(claim['sha256'] == event['source']['sha256']
                and menu['next_actual_original_input'] == point, 'Original Satellite menu source differs')
        event['paint'] = paint_lines([menu['actual_label']]) + [
            row('measured-control-region', menu['actual_label']['text'], menu['exact_painted_comparison_region'])]
        bind(event, indexed, index, 3725, point, menu['exact_painted_comparison_region'],
             {'sha256': menu['original_frame_sha256']})
    require([a['index'] for a in back['actual_original_report_actions']] == list(range(3778, 3782))
            and all(a['point'] == indexed[a['index']]['point'] for a in back['actual_original_report_actions'])
            and back['actual_storm_ack']['point'] == indexed[3773]['point']
            and back['prior_rebuilt_report'] == shared['evidence']['report_source']
            and summary['earlier_direct_rebuilt_orbit'] == back['prior_rebuilt_report'],
            'Original Satellite report input or rebuilt reference differs')
    for suffix, checkpoint, frame, claim in zip(
            ('satellite-report.native-secret-project', 'return-map.native-secret-project'),
            (survey['original_world'], back['exact_return']), (survey['original_frame'], back['original_return_map']),
            back['verified_project_slot_same_in_report_and_after'], strict=True):
        entry = event_for(suffix)
        p = entry['measurement']
        require(entry['source'] == {k: claim[k] for k in ('bytes', 'sha256')}
                and (p['checkpoint_sha256'], p['frame_sha256']) == (checkpoint['sha256'], frame['sha256'])
                and (p['native_turn'], p['year'], p['native_name'], p['project_id'], p['project_location_slot']) ==
                    (1625, 3725, 'The Pholus Mutagen', 86, 0)
                and p['project_city_queues'] == [snapshot(3725)['queues'][0]]
                and (snapshot(3725)['queues'][0]['owner'], snapshot(3725)['queues'][0]['tile']) == (2, [1, 3]),
                'Original repeat Storm Pholus readbacks differ')
    first_turn = summary['complete_original_first_post_storm_turn_actions']
    require([a['index'] for a in first_turn] == list(range(3782, 3789))
            and [indexed[i]['action'] for i in range(3782, 3789)] ==
                ['turn-complete', 'decision-required', 'click', 'decision-required', 'click', 'click', 'settled']
            and all(all(indexed[a['index']][k] == a[k] for k in indexed[a['index']].keys() & a.keys())
                    for a in first_turn),
            'Original first post-storm ordinary turn differs')

    for sample, year, energy in zip(summary['ordinary_settlements'], range(3724, 3732),
                                   ([3, 2], [3, 2], [9, 6], *([[3, 2]] * 5)), strict=True):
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
    require(len(builds) == 73, 'Original build notice inventory differs')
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
    require(counts == {(3727, -67): 24, (3728, -67): 20, (3728, -68): 15,
                       (3729, -67): 2, (3729, -68): 8, (3730, -67): 2, (3731, -67): 2},
            'Original observed announcement counts differ')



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
