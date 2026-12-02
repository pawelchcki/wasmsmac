"""Normalize the owner-typed original Crossfire T1510–T1520 continuation."""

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


PRIOR_SHA = '71516e7a0aae212d4b7769a9c95481628de01d7132da156da9a8d8e430ef7d4a'
ACTOR_COUNTS = (2048,) * 11
OAK_STOCKS = tuple(range(14, 25))
YEARS = tuple(range(3611, 3622))
CONFIG = {'typed_sha': '4a09fa1f05ba0143784b5466b9215a21bab99f9527ff5288bf552f187aca2490',
 'typed_bytes': 4142669,
 'source': {'archive_sha': '10fd012889ef7d7237578c8894f44afe01e0e6f16716850fb5c4b27a4044549d',
            'manifest_sha': 'f775582866d2608594ed5f2275ef8d5f8459003249744c5bc3cb781eb11f0ccc',
            'timeline_sha': '42eec45f076a3c0b06e172e553691a0fffd5c65374b6627982dcf335297a9baf'},
 'proof': {'exact_prior_seal': '6edac5e9c44579c9ae3e0afdfb0d519033d0308d99e53906723addc35d167b8a',
           'same_recovery_runtime_epoch': True,
           'sealed_sources': 2279,
           'strict_settled_worlds': 11,
           'ordinary_turns': 10,
           'last_year': 3621,
           'last_native_turn': 1521,
           'prior_files_unchanged': 157,
           'confirmed_original_action': 2938,
           'save_sha256': '49e03aa01415430f1fe29c3870256862a2434d41dc65c85e29560a1a0e0d68de',
           'strict_world_sha256': 'f4085cf4aed435d6517f2eab6cf334f696d3987af1b84e7c6c4a32641af06740',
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
           'recovered_cadence_saves': 32,
           'recovered_ordinary_turns': 314,
           'all_market_notices': 10},
 'prior_save': '3fa291d1b5bfa89bd688fe378ada95875edc255d706f54b7f2f69e600ac20d29',
 'journal': (2854, 2938),
 'journal_sha': '79f7d224e4a5428f29c9048b1b32650839209514256f8a47af43f90c9b5fd106',
 'receipt_sha': '20c7a367ff8c9d7231bcfb124c44bb5c2a3506e195958f97b78ce1abe3f28386',
 'reserve': 90440,
 'deadline': 1540,
 'special_sha': '7c350a3d804040ac33a27a2cd57212466caf9949143a480dadb9b5dacd6d1b84'}


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 38, 'decision-required': 26, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [47])] if year == 3618 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    events = compact_events(typed['special_events'])
    episodes = project_events(events, journal, route, worlds)
    onset = next(e for e in prior['audit']['episodes'] if e['source_id'].endswith('capital-bumper-crops-notice.measured-control'))
    expiry = next(e for k, e in events.items() if k.endswith('capital-crops-settled-calendar'))
    require(expiry['measurement']['onset']['sha256'] == onset['source']['sha256'],
            'Frozen original crop onset differs')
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year in (3618, 3619)), mid + 1)})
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
            (1521, 3621, 1520, 333600, 2938, 157)
            and save['sha256'] == proof['save_sha256'] and save['original_rendered_exact_filename'] == 'TRACE1520.SAV'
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
                  row('filename-glyphs', 'TRACE1520.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3621', 'paint': paint}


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
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 2551, 'deadline_turn': config['deadline']},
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
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: ACTOR_COUNTS[native['turn'] - 1511] - 14}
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
                and (player['research_target'], player['research_accumulated']) == ((47, 276 + 12 * offset) if offset < 7 else (76, 12 * (offset - 7))),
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


def compact_events(events):
    result = {}
    for key, event in events.items():
        if key.endswith('physical-attempt'):
            m = event['measurement']
            event = event | {'measurement': {k: m[k] for k in ('timestamp', 'original_point',
                                                  'physical_single_click', 'prior_actual_primary_journal_index')}}
        result[key] = event
    return result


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
        stake = {3620: 2525, 3621: 2551}.get(year, 2508)
        require(claim['actual_original_year'] == year
                and (pre['year'], post['year'], native['observed_raw_native_turn']) == (year - 1, year, year - 2101)
                and native['source_captured_world'] == m['world']
                and actual['native_world']['sha256'] == m['world']['sha256']
                and actual['notice_geometry']['sha256'] == notice['source']['sha256']
                and actual['native_turn'] == native['observed_raw_native_turn']
                and native['captured_before_original_notice_ack'] is True
                and same_action(actual['original_control'], action)
                and (action['native_year'], action['point']) == (year - (year in (3618, 3619)), [511, 432])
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
        require(gaian == {3619: [0, 0, 10], 3620: [10, 10, 20], 3621: [20, 20, 30]}.get(year, [0, 0, 0]),
                'Original Gaian Market reserve bracket differs')
        result.append({'year': year, 'notice': notice['id'], 'acknowledgment': action,
                       'notice_source': notice['source'], 'prior_stage': before['stage'],
                       'following_stage': after['stage'], 'prior_source': before['source'],
                       'following_source': after['source'], 'gaian_reserves': gaian})
    return result


def project_special(episodes, indexed, stages, snapshot):
    def event_for(suffix):
        event, = [e for name, e in episodes.items() if name.endswith(suffix)]
        return event

    def paint(event, glyphs):
        event['paint'] = [row(f'line-{i}', g['text'], g['bounds']) for i, g in enumerate(glyphs)]

    def bind(event, frame, point, bounds, year, index):
        actual = indexed[index]
        require((actual['action'], actual['point'], actual['native_year']) == ('click', point, year),
                'Original measured acknowledgment differs')
        checked_click_inside(point, bounds)
        event['acknowledgment'] = actual
        event['input'] = frame_match(indexed, frame, point, year, index)

    combined = event_for('interlude-retroviral-selection')
    award = event_for('award.native-and-unlock')
    title = event_for('book-title.measured-control')
    story = event_for('book-story.measured-control')
    attempt = event_for('physical-attempt')
    receipt = event_for('physical-receipt')
    cards = event_for('final-chooser.actual-cards')
    choice = event_for('final-chooser.actual-route')
    cm, am, tm, sm, xm, rm, pm, dm = (
        e['measurement'] for e in (combined, award, title, story, attempt, receipt, cards, choice))
    previous, current = [snapshot(y)['native']['players'][0] for y in (3617, 3618)]
    require(am['original_awarded_id'] == 47 and am['observed_labs'] == [348, 360]
            and am['observed_targets'] == [47, -1]
            and am['original_sources'][0]['sha256'] == stages[3617]['source']['checkpoint_sha256']
            and 47 not in previous['owned_tech_ids'] and 47 in current['owned_tech_ids']
            and cm['actual_settled_original']['sha256'] == stages[3618]['source']['checkpoint_sha256']
            and cm['exact_selected_research'] == {'target': 76, 'labs': 0}
            and all(same_action(a, indexed[i]) for a, i in zip(cm['journal_actions'], range(2905, 2909), strict=True)),
            'Original award or selected native chronology differs')
    for key, event in (('award', award), ('title', title), ('stable_book_story', story),
                       ('separate_physical_attempt', attempt), ('actual_physical_transport', receipt),
                       ('actual_original_choices_and_selection', choice)):
        require(cm[key]['sha256'] == event['source']['sha256'], 'Original story route source differs')
    world_sha = dm['chooser_world']['sha256']
    require(len(cm['matching_full_original_worlds']) == 4
            and all(r['sha256'] == world_sha for r in cm['matching_full_original_worlds'])
            and am['original_sources'][1]['sha256'] == tm['original_full_native_state']['sha256'] == world_sha
            and all(r['sha256'] == world_sha for r in sm['native_and_frame_sources'][1::2])
            and xm['prior_actual_primary_journal_index'] == 2906
            and xm['physical_single_click'] is True and rm['transport_exit_code'] == 0
            and xm['original_point'] == rm['original_game_action'] == sm['actual_physical_story_attempt_point'] == [314, 326],
            'Original story click or full-native continuity differs')
    checked_click_inside(rm['original_game_action'], sm['original_story_ink_bounds'])
    story['paint'] = [row('story-body', 'Measured story body', sm['original_story_ink_bounds'])]
    story['physical_input'] = {
        'kind': 'physical-original-input-outside-primary-journal',
        'point': rm['original_game_action'], 'body_bounds': sm['original_story_ink_bounds'],
        'original_primary_preceding_action': 2906, 'original_primary_following_action': 2907,
        'original_story_frame_sha256': sm['native_and_frame_sources'][2]['sha256'],
        'original_return_frame_sha256': dm['frame']['sha256'],
        'same_native_story_and_return_sha256': world_sha,
        'original_transport_sha256': receipt['source']['sha256'],
    }
    paint(award, [am['headline'], am['title'], *am['painted_unlocks']])
    award['paint'].append(row('ok', 'OK', am['original_ok_bounds']))
    bind(award, am['original_sources'][2], [512, 658], am['original_ok_bounds'], 3618, 2905)
    paint(title, [tm[k] for k in ('title', 'book', 'date')])
    title['paint'].append(row('ok', 'OK', tm['ok']))
    bind(title, tm['original_frame'], [511, 492], tm['ok'], 3618, 2906)
    require([c['native_id'] for c in dm['original_research_choices']] == [76, 82]
            and [c['geometry'] for c in dm['original_research_choices']] == pm['first_card_row']
            and dm['original_measurement']['sha256'] == cards['source']['sha256']
            and pm['checkpoint_sha256'] == world_sha and pm['frame_sha256'] == dm['frame']['sha256'],
            'Original two-card chooser or frame differs')
    cards['paint'] = [row('caption', pm['caption']['painted_label'], pm['caption']['bounds'])]
    for card in pm['first_card_row']:
        stem = f"card-{card['column']}"
        cards['paint'].append(row(stem, ' '.join(g['painted_label'] for g in card['title_rows']), card['card_bounds']))
        cards['paint'].extend(row(f'{stem}-label-{i}', g['painted_label'], g['bounds'])
                              for i, g in enumerate(card['title_rows']))
    bind(cards, dm['frame'], [340, 190], dm['selected_original_card']['geometry']['card_bounds'], 3618, 2907)

    orbital = [e for name, e in episodes.items() if '-orbital-build-' in name]
    for event, year, index, project in zip(orbital, (3618, 3619), (2898, 2911), (-65, -67), strict=True):
        m = event['measurement']
        q = m['pending_queue']
        require(m['year'] == year and m['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and m['prior_queue'] == snapshot(year - 1)['queues'][8]
                and (m['actual_original_native_turn'], m['native_pending_turn']) == (year - 2101, year - 2100)
                and (q['owner'], q['base_slot'], q['tile'], q['project']) == (2, 8, [1, 53], project),
                'Original Morgan Collections orbital receipt differs')
        paint(event, [m['original_title'], m['original_notice']])
        event['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
        bind(event, {'sha256': m['original_frame_sha256']}, m['next_measured_point'],
             m['original_ok_bounds'], year - 1, index)

    auth = event_for('authorization.measured-control')
    complete = event_for('completion.measured-control')
    auth_native = event_for('authorization.native-secret-project')
    built_native = event_for('completion.native-secret-project')
    named = event_for('completion.named-project')
    closure = event_for('completion-and-installed')['measurement']
    ap, bp, ar, br, nr = (e['measurement'] for e in (auth, complete, auth_native, built_native, named))
    require(ap['original_prior_same_city_transmitter']['sha256'] == orbital[-1]['source']['sha256']
            and ap['original_native_queue_prior_settled_transmitter_pending_authorization'] ==
                [snapshot(3618)['queues'][8], orbital[-1]['measurement']['pending_queue'], snapshot(3619)['queues'][8]]
            and bp['prior_settled_and_pending_queues'] == [snapshot(3619)['queues'][8], br['project_city_queues'][0]]
            and (ar['project_location_slot'], br['project_location_slot']) == (-1, 8)
            and ar['project_city_queues'] == [snapshot(3619)['queues'][8]]
            and nr['checkpoint_sha256'] == br['checkpoint_sha256']
            and nr['frame_sha256'] == br['frame_sha256']
            and closure['authorization']['sha256'] == auth['source']['sha256']
            and closure['completion']['sha256'] == complete['source']['sha256']
            and all(same_action(a, indexed[i]) for a, i in zip(closure['actual_ack_actions'], (2911, 2913, 2922), strict=True)),
            'Original Xenoempathy authorization, installation or queue differs')
    for sample, year in zip(closure['original_settled_worlds'], range(3618, 3622), strict=True):
        require(sample['year'] == year and sample['world']['sha256'] == stages[year]['source']['checkpoint_sha256']
                and sample['direct_original_queue'] == snapshot(year)['queues'][8],
                'Original installed project strict queue differs')
    paint(auth, [ap['original_title'], *ap['original_body'], ap['original_ok']])
    paint(complete, [bp['original_title'], bp['original_notice_raw_ocr'], bp['original_ok']])
    for event, m, native, index, year in ((auth, ap, ar, 2913, 3618), (complete, bp, br, 2922, 3619)):
        event['paint'].append(row('ok', 'OK', m['original_control_bounds']))
        bind(event, {'sha256': native['frame_sha256']}, m['next_original_point'],
             m['original_control_bounds'], year, index)
    complete['named_project_readback'] = {k: nr[k] for k in (
        'original_catalogue_id', 'original_catalogue_label', 'installed_at', 'all_queued_sites')}

    expiry = event_for('capital-crops-settled-calendar')['measurement']
    require(expiry['first_later_sampled_zero'] == 3621, 'Original crop expiry year differs')
    for sample, year in zip(expiry['original_settlements'], range(3610, 3622), strict=True):
        require(sample['year'] == year and sample['native_turn'] == year - 2100
                and sample['global_stored_dust_word'] == 0, 'Original crop calendar differs')
        active = 3611 <= year <= 3620
        require([(c['slot'], c['tile'], c['raw_city_byte_292'], c['stored_intakes']) for c in sample['cities']]
                == [(35, [0, 38], 3621 - year if active else 0, [53 if active else 40, 2, 3]),
                    (36, [4, 38], 0, [31, 2, 2])], 'Original crop expiry native fields differ')
        if year >= 3611:
            world = snapshot(year)
            require(sample['world']['sha256'] == stages[year]['source']['checkpoint_sha256']
                    and [c['actual_native_queue'] for c in sample['cities']] == world['queues'][35:37],
                    'Original crop strict city sources differ')


if __name__ == '__main__':
    main()
