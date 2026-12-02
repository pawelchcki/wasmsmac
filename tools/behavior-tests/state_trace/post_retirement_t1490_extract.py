"""Normalize the owner-typed original Crossfire T1480–T1490 continuation."""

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


PRIOR_SHA = 'a0d78cf7968db077556c4c1e3b89be34e06d644a7c93a48ee6c0fbdbef33e7ea'
ACTOR_COUNTS = (2048,) * 9 + (1976, 1980)
YEARS = tuple(range(3581, 3592))
CONFIG = {'typed_sha': 'bb9491d039577d92b096a3b040f68a9d7ee0f9f9b2de7f6a8b29d48b4608ba28',
 'typed_bytes': 4768234,
 'source': {'archive_sha': '8615476eb9435c77e3485dee80eba2d9a9381dcfaf338b589a57b72a4ed182ae',
            'manifest_sha': '8ef500474e08162b4fcd4bca33402b35d59a2d77c9f74215acea59ed0b5dd287',
            'timeline_sha': '9e24ef2b9af99c48c9c859292361953b5130d080e2edba3c4a28387ebabce583'},
 'proof': {'exact_prior_seal': 'f85e80332b86de1d8a81a290a5b2e5d6737454f73cede973bb5ff68c90da5bbc',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 2248,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3591,
           'last_native_turn': 1491,
           'prior_files_unchanged': 154,
           'confirmed_original_action': 2629,
           'save_sha256': '610b8311db95bb03427423682aa6938eccf7ced91c4087098741ca5c7ffe5349',
           'strict_world_sha256': '0cebc8c9c37984558d12c933ed7292f9e4bc478caf3729d9f422c961aa283820',
           'original_actor_counts': [2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     2048,
                                     1976,
                                     1980],
           'recovered_cadence_saves': 29,
           'recovered_ordinary_turns': 284},
 'prior_save': '54f3bd4533cb772262c57f32ad543a4cec2ff76d33f19f1fdc446d9404c5c4f3',
 'journal': (2489, 2629),
 'journal_sha': '6b05c8b6c5b8a703180b349ad85fe61cd3d6f10c180165d12817ce498e874e98',
 'receipt_sha': 'fa9b40bad253082ff68441c86fa4cb5a56bcc07dd71f4d368d11205027d1d48c',
 'reserve': 147194,
 'deadline': 1510,
 'special_sha': '91fe39f6e34b0421d1e76e0f7da1df09a5fc1941a10a1a07eff4bd4cc665eb91'}


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 66, 'decision-required': 54, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [58])] if year == 3588 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    episodes = project_events(compact_events(typed['special_events'], route, worlds), journal, route, worlds, notices, market)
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
            (1491, 3591, 1490, 330064, 2629, 154)
            and save['sha256'] == proof['save_sha256'] and save['original_rendered_exact_filename'] == 'TRACE1490.SAV'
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
                  row('filename-glyphs', 'TRACE1490.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3591', 'paint': paint}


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
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: ACTOR_COUNTS[native['turn'] - 1481] - 14}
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
                    ([4, 38], 75, 32 + offset)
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
                ((58, 264 + 12 * offset) if offset < 7 else (47, 12 * (offset - 7))), 'Original settled Gaian research differs')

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
                and (action['native_year'], action['point']) == (year, [511, 432])
                and native['captured_before_original_notice_ack'] is True
                and original['native_market'] == native['observed_market_fields']
                    == after['measurement']['faction_market_native_fields']
                and original['native_reserves'] == native['all_faction_reserves']
                and (year == 3582 or original['native_reserves'] == after['measurement']['faction_energy'])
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

    before, after = [r['measurement']['faction_energy']['player:2'] for r in market[:2]]
    pending = markets_by_year[3582]['measurement']['native_market_before_ack']['all_faction_reserves']['player:2']
    require((before, pending, after) == (510577, 512963, 128240)
            and pending // 4 == after, 'Original MY3582 sampled reserve comparison differs')
    chain['my3582_hive_reserves'] = [before, pending, after]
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


def compact_events(events, route, worlds):
    result = {}
    for name, event in events.items():
        m = event['measurement']
        if name.endswith('physical-attempt'):
            m = {k: m[k] for k in ('attempt_armed_at', 'original_point', 'physical_single_click',
                                    'prior_actual_primary_journal_index')}
        elif name.endswith('meditation-selected'):
            stage = route[7]
            world = worlds[stage['world']]
            grid = sha256(json.dumps(m['world_tiles'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            require(grid == world['tile_grid_sha256'] and len(m['world_tiles']['tiles']) == 1600
                    and all(m[k] == world[k] for k in ('native', 'queues', 'prototype_registry'))
                    and m['all_faction_diplomacy']['relationships'] == world['relationships']
                    and {k: m['all_faction_diplomacy'][k] for k in DIPLOMACY} == stage['native_diplomacy']
                    and m['active_selection'] == stage['active_selection'],
                    'Original selected snapshot differs from strict native observations')
            player = m['native']['players'][0]
            m = {'settled_stage': stage['id'], 'tile_grid_sha256': grid, 'native_turn': stage['native']['turn'],
                 'research_target': player['research_target'], 'research_labs': player['research_accumulated']}
        result[name] = event | {'measurement': m}
    return result


def project_special(episodes, indexed, stages, snapshot):
    def event_for(suffix):
        event, = [e for k, e in episodes.items() if k.endswith(suffix)]
        return event

    def acknowledgment(actual, index):
        require(all(actual[k] == indexed[index][k] for k in ('index', 'action', 'point', 'native_year')),
                'Original journal acknowledgment differs')

    def notice(event, glyphs, bounds, frame, index, year):
        action = indexed[index]
        require((action['native_year'], action['action']) == (year, 'click'), 'Original notice action differs')
        checked_click_inside(action['point'], bounds)
        event['paint'] = [row(f'line-{i}', g['text'], g['bounds']) for i, g in enumerate(glyphs)]
        event['paint'].append(row('ok', 'OK', bounds))
        event['acknowledgment'] = action
        event['input'] = frame_match(indexed, frame, action['point'], year, index)

    award = event_for('award.native-and-unlock')
    title = event_for('title.measured-control')
    story = event_for('story.measured-control')
    attempt = event_for('physical-attempt')
    receipt = event_for('physical-receipt')
    combined = event_for('interlude-and-meditation-selection')
    selected = event_for('meditation-selected')
    cards = event_for('final-chooser.actual-cards')
    directed = event_for('final-chooser.actual-route')
    am, tm, sm, xm, rm, cm, dm = (e['measurement'] for e in (award, title, story, attempt, receipt, combined, directed))
    prior, current = [snapshot(y)['native']['players'][0] for y in (3587, 3588)]
    require(am['original_sources'][0]['sha256'] == stages[3587]['source']['checkpoint_sha256']
            and am['original_awarded_id'] == 58
            and 58 not in prior['owned_tech_ids'] and 58 in current['owned_tech_ids']
            and am['observed_labs'] == [336, 348] and am['observed_targets'] == [58, -1]
            and cm['actual_native_labs'] == [348, 0] and cm['actual_native_targets'] == [-1, 47]
            and cm['original_award']['sha256'] == award['source']['sha256'] == dm['award_receipt']['sha256']
            and cm['original_interlude_title']['sha256'] == title['source']['sha256']
            and cm['original_interlude_body']['sha256'] == story['source']['sha256']
            and cm['true_physical_story_transport']['sha256'] == receipt['source']['sha256']
                == dm['actual_separate_story_transport']['sha256']
            and selected['source']['sha256'] == cm['original_sources'][2]['sha256'],
            'Original award, story or choice sources differ')
    acknowledgment(cm['original_actual_award_ack'], 2538)
    acknowledgment(cm['actual_original_interlude_title_ack'], 2539)
    acknowledgment(cm['actual_original_chooser_input'], 2540)
    require(xm['prior_actual_primary_journal_index'] == 2539 and xm['physical_single_click'] is True
            and rm['transport_exit_code'] == 0
            and xm['original_point'] == rm['original_game_action'] == sm['original_next_story_point'] == [314, 326]
            and cm['external_original_story_action_not_a_primary_journal_row'] is True
            and cm['observed_native_same_from_story_to_chooser'] is True
            and sm['native_equal_across_title_and_stable_story'] is True
            and all(s['sha256'] == dm['chooser_world']['sha256'] for s in sm['native_story_worlds'])
            and tm['native_world']['sha256'] == dm['chooser_world']['sha256'],
            'Original story physical transport or native continuity differs')
    checked_click_inside(rm['original_game_action'], sm['actual_original_narrative_ink'])
    story['paint'] = [row('story-body', 'Measured story body', sm['actual_original_narrative_ink'])]
    story['physical_input'] = {
        'kind': 'physical-original-input-outside-primary-journal',
        'point': rm['original_game_action'], 'body_bounds': sm['actual_original_narrative_ink'],
        'original_primary_preceding_action': 2539, 'original_primary_following_action': 2540,
        'original_story_frame_sha256': sm['original_story_frames'][-1]['sha256'],
        'original_return_frame_sha256': dm['frame']['sha256'],
        'same_native_story_and_return_sha256': dm['chooser_world']['sha256'],
        'original_combined_route_sha256': combined['source']['sha256'],
        'original_story_measurement_sha256': story['source']['sha256'],
        'original_transport_sha256': receipt['source']['sha256'],
    }
    notice(award, [am['headline'], am['title'], *am['painted_unlocks']], am['original_ok_bounds'],
           am['original_sources'][2], 2538, 3588)
    notice(title, [tm[k] for k in ('original_title', 'original_book', 'actual_year_glyph', 'physical_ok_label')],
           tm['original_bound_ok'], tm['original_frame'], 2539, 3588)
    card_read = cards['measurement']
    require(dm['original_measurement']['sha256'] == cards['source']['sha256']
            and [c['native_id'] for c in dm['original_research_choices']] == [47, 76, 82]
            and [c['geometry'] for c in dm['original_research_choices']] == card_read['first_card_row']
            and dm['chooser_world']['sha256'] == card_read['checkpoint_sha256']
            and dm['frame']['sha256'] == card_read['frame_sha256'],
            'Original three-card chooser differs')
    cards['paint'] = [row('caption', card_read['caption']['painted_label'], card_read['caption']['bounds'])]
    for card in card_read['first_card_row']:
        name = f"card-{card['column']}"
        cards['paint'].append(row(name, ' '.join(x['painted_label'] for x in card['title_rows']), card['card_bounds']))
        cards['paint'].extend(row(f'{name}-label-{i}', g['painted_label'], g['bounds'])
                              for i, g in enumerate(card['title_rows']))
    checked_click_inside([190, 205], dm['selected_original_card']['geometry']['card_bounds'])
    cards['input'] = frame_match(indexed, dm['frame'], [190, 205], 3588, 2540)
    require(all(e['input'] is not None for e in (award, title, cards)), 'Original award, cover or chooser frame differs')

    auth = event_for('authorization.measured-control')
    complete = event_for('completion.measured-control')
    ap, cp = auth['measurement'], complete['measurement']
    for event, m, index, year, glyphs in (
            (auth, ap, 2544, 3589, ['original_title', 'observed_authorization_paint', 'observed_project_paint']),
            (complete, cp, 2555, 3590, ['original_title', 'observed_built_paint'])):
        require(m['year'] == year and m['native_pending_turn'] == year - 2101
                and m['original_sources'][0]['sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and m['native_project_id'] == 74 and m['original_notice_action']['index'] == index - 1
                and indexed[index - 1]['action'] == 'decision-required'
                and m['original_prior_and_pending_queues'][0] == snapshot(year - 1)['queues'][0]
                and indexed[index]['point'] == m['measured_next_point'],
                'Original Empath Guild phase or queue differs')
        notice(event, [m[k] for k in glyphs], m['original_ok_bounds'], m['original_sources'][2], index, year - 1)
        require(event['input'] is not None, 'Original Empath Guild pre-click frame differs')
    builder = cp['installed_site']['state']
    require(ap['original_prior_and_pending_queues'][1] == snapshot(3589)['queues'][0]
            and cp['actual_project_location_slots'] == [-1, 0]
            and (builder['runtime_id'], builder['owner'], builder['x'], builder['y'], builder['raw_minerals']) ==
                (0, 2, 1, 3, 19356)
            and (snapshot(3591)['queues'][0]['project'], snapshot(3591)['queues'][0]['minerals']) == (-66, 19398),
            'Original Empath Guild installed site or subsequent queue differs')
    complete['named_project_readback'] = {'original_catalogue_id': 74,
        'original_catalogue_label': 'The Empath Guild', 'installed_at': cp['installed_site'],
        'all_queued_sites': [builder]}

    strike = event_for('nessus-strike.measured-control')
    m = strike['measurement']
    require(m['previous_actually_observed_notice_year'] == 3511
            and m['year'] - m['previous_actually_observed_notice_year'] == m['elapsed_observed_notice_years'] == 78
            and m['original_pending_action']['index'] == 2547
            and indexed[2547]['action'] == 'decision-required', 'Original Nessus notice chronology differs')
    notice(strike, m['actual_notice_text'], m['original_ok_bounds'], m['original_sources'][0], 2548, 3589)

    orbital = [e for name, e in episodes.items() if '-orbital-build-' in name]
    require(Counter((e['year'], e['measurement']['project']) for e in orbital) ==
            {(3590, -65): 1, (3591, -66): 28}, 'Original orbital notice count differs')
    for event in orbital:
        r = event['measurement']
        year, slot = r['year'], r['native_slot']
        index = int(event['source_id'].split('-orbital-build-')[1].split('.')[0]) + 1
        require(r['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and r['actual_original_native_turn'] == stages[year - 1]['native']['turn']
                and r['native_pending_turn'] == stages[year]['native']['turn']
                and r['prior_queue'] == snapshot(year - 1)['queues'][slot]
                and (r['pending_queue']['owner'], r['pending_queue']['tile'], r['pending_queue']['project']) ==
                    (2, r['original_tile'], r['project'])
                and indexed[index - 1]['action'] == 'decision-required'
                and indexed[index]['point'] == r['next_measured_point'],
                'Original orbital receipt differs')
        notice(event, [r['original_title'], r['original_notice']], r['original_ok_bounds'],
               {'sha256': r['original_frame_sha256']}, index, year - 1)
    census = event_for('launch-notices-census')['measurement']
    require(census['later_original_asteroid_notice']['sha256'] == strike['source']['sha256']
            and len({tuple(e['measurement']['original_tile']) for e in orbital if e['year'] == 3591}) == 28,
            'Original Nessus series scope differs')


if __name__ == '__main__':
    main()
