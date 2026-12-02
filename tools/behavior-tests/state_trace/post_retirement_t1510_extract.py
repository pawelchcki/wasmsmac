"""Normalize the owner-typed original Crossfire T1500–T1510 continuation."""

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


PRIOR_SHA = 'cd2979f83d454dcb6316db166976e4096bbff6ba2fda88bc81d6311f0e47523a'
ACTOR_COUNTS = (2048,) * 11
OAK_STOCKS = tuple(range(4, 15))
YEARS = tuple(range(3601, 3612))
CONFIG = {'typed_sha': '94bb8a9740018ae8bdce69ca03cade5450b98afdd0aee1d02bc46994e85ad1f9',
 'typed_bytes': 4133412,
 'source': {'archive_sha': '6edac5e9c44579c9ae3e0afdfb0d519033d0308d99e53906723addc35d167b8a',
            'manifest_sha': '942e36aaed707099e2ebaedb8ba660b4ca33931e6d3d5cf4824de85f4bc1168e',
            'timeline_sha': '2e721b13bc3195dc939bee91a4740ccab4930adade8bf64c54d1c2765976aab1'},
 'proof': {'exact_prior_seal': 'ec8661bf6361f9719cc0a33d116c391f95cc0d3d68a91cb9aba9149941662b01',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 2182,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3611,
           'last_native_turn': 1511,
           'prior_files_unchanged': 156,
           'confirmed_original_action': 2853,
           'save_sha256': '3fa291d1b5bfa89bd688fe378ada95875edc255d706f54b7f2f69e600ac20d29',
           'strict_world_sha256': 'aeb96afc65604d9460936cfe012770984e9d4d088a0829fa163d84a5260097ca',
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
           'recovered_cadence_saves': 31,
           'recovered_ordinary_turns': 304,
           'verified_original_satellite_cells': 35,
           'verified_original_satellite_actions': [2775, 2776, 2777, 2778],
           'capital_crops_ack': 2846},
 'prior_save': '8d5986979d5ad8d667054970e81fb5bb637237c63086987f409d982b9edd3e77',
 'journal': (2775, 2853),
 'journal_sha': '957063c9bc68c7093adcd5917574aa1231da994b84953de44249974f7c287581',
 'receipt_sha': 'dc82c98894c4d943615d250fb6c61bcecdde56f79f43274be9e644d555396c33',
 'reserve': 69598,
 'deadline': 1530,
 'special_sha': '1f08765f978d1cd1726d376bb7b0443912aa46c16ac5933295a26644fdbe4da2',
 'frames_sha': '7c6e8cf64c286c8a1ce0c8a5101baf535752c0f7fc8c3af3230ca0f6a1147d23'}


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 36, 'decision-required': 22, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
    frames = typed['satellite_input_frames']
    episodes = project_events(omit_masks(typed['special_events']), journal, route, worlds, frames)
    haze = next(e for e in prior['audit']['episodes'] if e['source_id'].endswith('capital-severe-haze-notice-and-native-city'))
    history = next(e for k, e in typed['special_events'].items() if k.endswith('capital-haze-expiry-and-bumper-crops'))
    require(history['measurement']['haze_notice']['sha256'] == haze['source']['sha256'],
            'Frozen original Haze notice differs')
    chain = project_market_chain(notices, market, journal)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'satellite_input_frames': frames, 'market_notice_chain': chain, 'save_game': scheduled}}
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
            (1511, 3611, 1510, 333600, 2853, 156)
            and save['sha256'] == proof['save_sha256'] and save['original_rendered_exact_filename'] == 'TRACE1510.SAV'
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
                  row('filename-glyphs', 'TRACE1510.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3611', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds, audit['satellite_input_frames']) == episodes,
            'Original special event projection differs')
    require(project_market_chain(measurements, market, journal) == audit['market_notice_chain'],
            'Original Market notice chain differs')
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
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: ACTOR_COUNTS[native['turn'] - 1501] - 14}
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


def project_events(raw, journal, route, worlds, frames):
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
                and (player['research_target'], player['research_accumulated']) == (47, 156 + 12 * offset),
                'Original strict city queues, prototype or science differ')

    project_special(episodes, indexed, stages, snapshot, frames)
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


def project_market_chain(notices, market, journal):
    indexed = {a['index']: a for a in journal}
    result = []
    markets = [e for e in notices if e['id'].endswith(':market')]
    for notice, before, after in zip(markets, market[:-1], market[1:], strict=True):
        year = notice['year']
        m = notice['measurement']
        native = m['native_market_before_ack']
        pre, post = before['measurement'], after['measurement']
        action = indexed[m['original_pending_action'] + 1]
        deadline = year - 2081
        require((pre['year'], post['year'], native['observed_raw_native_turn']) == (year - 1, year, year - 2101)
                and native['source_captured_world'] == m['world']
                and native['captured_before_original_notice_ack'] is True
                and (action['native_year'], action['point']) == (year, [511, 432])
                and native['all_faction_reserves'] == post['faction_energy']
                and native['observed_market_fields'] == post['faction_market_native_fields']
                and pre['faction_market_native_fields']['player:2'] == {'stake': 2508, 'deadline_turn': deadline - 1}
                and post['faction_market_native_fields']['player:2'] == {'stake': 2508, 'deadline_turn': deadline}
                and pre['faction_energy']['player:1'] == post['faction_energy']['player:1'] == 0
                and f'M.Y. {deadline + 2100}' in m['painted_deadline']['text'],
                'Original Market native prior, pending or following readback differs')
        result.append({'year': year, 'notice': notice['id'], 'acknowledgment': action,
                       'notice_source': notice['source'], 'prior_stage': before['stage'],
                       'following_stage': after['stage'], 'prior_source': before['source'],
                       'following_source': after['source']})
    return result


def omit_masks(value):
    if isinstance(value, dict):
        return {k: omit_masks(v) for k, v in value.items() if k != 'mask'}
    if isinstance(value, list):
        return [omit_masks(v) for v in value]
    return value


def project_special(episodes, indexed, stages, snapshot, frames):
    def event_for(suffix):
        event, = [e for k, e in episodes.items() if k.endswith(suffix)]
        return event

    def match_record(actual, action):
        return all(actual[k] == action[k] for k in ('index', 'action', 'point', 'native_year'))

    survey = event_for('satellite-summary-and-exact-return')
    verified = event_for('digit-verified-report')
    ocr = event_for('satellite-report.measured-report')
    m, v, raw = (e['measurement'] for e in (survey, verified, ocr))
    require(sha256(json.dumps(frames, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            == CONFIG['frames_sha'], 'Original satellite input frame proof differs')
    checked_ref(frames['source'])
    points = [[60, 539], [27, 375], [260, 231], [636, 520]]
    menu_events = [event_for(f'-satellite-{phase}.measured-control') for phase in ('map', 'main-menu', 'hq-menu')]
    require(indexed[2779]['action'] == 'turn-complete' and indexed[2779]['year'] == 3601
            and m['same_original_world_after_return'] is True
            and m['original_before_world']['sha256'] == stages[3601]['source']['checkpoint_sha256']
            and m['original_counter_measurement']['sha256'] == verified['source']['sha256']
            and v['preliminary_whole_cell_ocr_with_known_failures']['sha256'] == ocr['source']['sha256']
            and m['original_report_frame'] == v['original_frame'] == raw['original_frame']
            and [r['sha256'] for r in m['original_exact_menu_measurements']] ==
                [e['source']['sha256'] for e in menu_events],
            'Original satellite return, report or menu provenance differs')
    survey['frame_transitions'] = []
    for i, index in enumerate(range(2775, 2779)):
        point, recorded = points[i], m['original_actual_actions'][i]
        action = indexed[index]
        before, after = frames['frames'][2 * i:2 * i + 2]
        require(match_record(recorded, action) and action['point'] == point
                and action['native_year'] == 3601
                and [before['name'], after['name']] == [f'action-{index}-before.png', f'action-{index}-after.png']
                and action['actual_frame'] == {k: before[k] for k in ('bytes', 'sha256')},
                'Original Satellite Summary action frame differs')
        event = (menu_events + [verified])[i]
        me = event['measurement']
        measure_frame = {'sha256': me['original_frame_sha256']} if i < 3 else v['original_frame']
        position(me['next_actual_original_input'] if i < 3 else v['next_measured_original_input'])
        event['input'] = frame_match(indexed, measure_frame, point, 3601, index)
        event['acknowledgment'] = action
        survey['frame_transitions'].append({'action': action, 'before': before, 'after': after})
        if i < 3:
            label = me['actual_label']
            event['paint'] = [row('label', label['text'], label['bounds'])]
    require(frames['frames'][5]['sha256'] == v['original_frame']['sha256'],
            'Original observed Satellite Summary entry differs')

    gaia = ['1', '0', '0', '0/0', '0']
    hive = ['57', '62', '57', '37/37', '35']
    inactive = ['0', '0', '0', '0/0', '0']
    expected = [gaia, hive] + [inactive] * 5
    require([r['owner'] for r in v['rows']] == list(range(1, 8))
            and [[c['painted_value'] for c in r['cells']] for r in v['rows']]
                == m['current_direct_painted_counter_rows'] == expected,
            'Original verified counter readings differ')
    verified['paint'] = [row('title', v['original_title']['text'], v['original_title']['bounds'])]
    verified['paint'].extend(row(c['role'], c['glyph']['text'], c['painted_bounds'])
                             for c in v['measure_control_bounds'])
    for measured, preliminary in zip(v['rows'], raw['rows'], strict=True):
        require(measured['owner'] == preliminary['owner'], 'Original report row identity differs')
        for i, (cell, old) in enumerate(zip(measured['cells'], preliminary['cells'], strict=True)):
            require(all(cell[k] == old[k] for k in ('column', 'bounds', 'original_color')),
                    'Original report cell geometry differs')
            name = f"counter-{measured['owner']}-{i}"
            verified['paint'].append(row(name, cell['painted_value'], cell['bounds']))
            digits = cell['verified_numerals']
            if digits:
                require(''.join(digit['character'] for digit in digits) == cell['painted_value'],
                        'Original isolated numeral sequence differs from the measured counter')
            verified['paint'].extend(row(f'{name}-digit-{j}', digit['character'], digit['bounds'])
                                     for j, digit in enumerate(digits))
    checked_click_inside(points[-1], next(c['painted_bounds'] for c in v['measure_control_bounds']
                                         if c['role'] == 'close'))
    before = event_for('my3601.native-secret-project')
    after = event_for('return-map.native-secret-project')
    anchor = snapshot(3601)
    for event, world_sha in ((before, m['original_before_world']['sha256']),
                             (after, m['original_return_map']['sha256'])):
        readback = event['measurement']
        require(readback['checkpoint_sha256'] == world_sha
                and (readback['project_id'], readback['project_location_slot']) == (74, 0)
                and readback['project_city_queues'] == [anchor['queues'][0]]
                and (anchor['queues'][0]['tile'], anchor['queues'][0]['project'], anchor['queues'][0]['minerals'])
                    == ([1, 3], 162, 20228),
                'Original Empath Guild map readback differs')
    require(m['measured_gaian_queues'] == anchor['queues'][35:37]
            and m['native_actor_counts_from_exact_return'] == {'1': 14, '2': 2034},
            'Original report return city queues or census differs')

    crops = event_for('capital-bumper-crops-notice.measured-control')
    closure = event_for('capital-haze-expiry-and-bumper-crops')['measurement']
    c = crops['measurement']
    samples = closure['original_settlements']
    require(closure['following_crops_notice']['sha256'] == crops['source']['sha256']
            and closure['last_settled_nonzero_haze_original_year'] == 3609
            and closure['first_following_settled_zero_original_year'] == 3610
            and [r['year'] for r in samples] == list(range(3599, 3612)),
            'Original Haze expiry or crop notice series differs')
    for sample in samples:
        year = sample['year']
        counter = 0 if year == 3599 else (10 if year == 3611 else 3610 - year)
        energy = 2 if 3600 <= year <= 3609 else 3
        require(sample['global_stored_dust_word'] == 0
                and sample['native_turn'] == year - 2100
                and (year < 3601 or sample['world']['sha256'] == stages[year]['source']['checkpoint_sha256']),
                'Original strict city climate source differs')
        expected_cities = [(35, [0, 38], counter, [53 if year == 3611 else 40, 2, energy]),
                           (36, [4, 38], 0, [31, 2, 2])]
        require([(b['slot'], b['tile'], b['raw_city_byte_292'], b['stored_intakes']) for b in sample['cities']]
                == expected_cities, 'Original strict city intake or climate byte differs')
    pending = c['twice_exact_pending_original_native']
    require(pending['stored_global_dust_word'] == 0 and c['native_turn'] == 1511
            and [(r['slot'], r['tile'], r['raw_290_to_299'][2], r['stored_intakes']) for r in pending['cities']]
                == [(35, [0, 38], 10, [40, 2, 3]), (36, [4, 38], 0, [31, 2, 2])],
            'Original pending crop city readback differs')
    action = indexed[2846]
    require(indexed[2845]['action'] == 'decision-required'
            and c['original_notice_action']['index'] == 2845
            and match_record(closure['actual_crops_ack'], action)
            and action['point'] == c['measured_next_point'] == [511, 432],
            'Original crop acknowledgment differs')
    checked_click_inside(action['point'], c['original_ok_bounds'])
    crops['paint'] = [row(f'line-{i}', g['text'], g['bounds'])
                       for i, g in enumerate([c['original_title'], *c['observed_ocr_lines']])]
    crops['paint'].append(row('ok', c['original_ok_label'], c['original_ok_bounds']))
    crops['acknowledgment'] = action
    crops['input'] = frame_match(indexed, c['original_frame'], action['point'], 3611, 2846)


if __name__ == '__main__':
    main()
