"""Normalize the owner-typed original Crossfire T1530–T1550 continuation."""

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

PRIOR_ARCHIVE_SHA = '5140c2071c195a92796b231dbb8d00d35fc611f29b51cc947e8ed7335e3ed0ff'
T1540_ARCHIVE_SHA = '074a1c005a011b77926860655cb7181f744704139eb2064da80f96c8ef782ef5'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


WINDOWS = {1540: {'typed_sha': '0e5ebb905cb6ec8dc3be0fb5e80316fd02da41f9daf48fff6d6d2f116c1a780a',
        'typed_bytes': 4101137,
        'source': {'archive_sha': '881f9e8e46785027b0e9edf72edf7ff822105ca1b300e03aef885d5a4f4c5dd4',
                   'manifest_sha': 'e3e1aad59b581d2f1f6a851390e71b1a3faaf7b33f37da27c3ed0cb045893600',
                   'timeline_sha': 'd5a5dd1b5457bdc50a83c6a5373eb217e2722933069375b44cf7a5bcf69962b2'},
        'proof': {'exact_prior_seal': '877a79f2f2337c1ad628044931af814281b548f74319b52471c50665d8620906',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2313,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3641,
                  'last_native_turn': 1541,
                  'prior_files_unchanged': 159,
                  'confirmed_original_action': 3086,
                  'save_sha256': 'e40b9c37105314d281414b51464ecc0e7e51e92978022e43df72af2065e812c3',
                  'strict_world_sha256': 'e985ad351550a7fc6813f8daf90c3d3289342f349ae513f167d1c4b7d522fafe',
                  'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 34,
                  'recovered_ordinary_turns': 334,
                  'all_market_notices': 10},
        'prior_save': 'c5e349d0aa0e381379f7958ebb488d82ca7f191e1187edd4935261fd3f098b1d',
        'journal': (3014, 3086),
        'journal_sha': 'e467a7336c80902850c8fa8a107806a8a57696b56e95f1e6e8cbab69d8507363',
        'receipt_sha': '4382fc38f2d55e591666161fc327f23b6701c79ed11c3bd18655a30521b13cdd',
        'reserve': 124551,
        'stake': 2965,
        'deadline': 1560,
        'stocks': [34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44],
        'market_stakes': (2783, 2801, 2818, 2844, 2861, 2887, 2904, 2930, 2947, 2965),
        'special_sha': '1dd5121912fc42f1d23935084caf3d9f39faf321dad01a89cd44e5f2c8c84813'},
 1550: {'typed_sha': 'a21215c3ece041a4f8672c80794ccdda675d1ea3f33cd5b5a01b65274f903f0b',
        'typed_bytes': 5311660,
        'source': {'archive_sha': '332f3851185295be02d06063b420748939e9e4aeff0cab234ad5e40f0417dad1',
                   'manifest_sha': '6259c2cce98421ea5ae215bab919166dbe5c861fa40cc2644ea5d810ad3132a3',
                   'timeline_sha': '4f60454f318ba4225c7ab550879d998d5898fb41db5e449cc2babb805882c04e'},
        'proof': {'exact_prior_seal': '881f9e8e46785027b0e9edf72edf7ff822105ca1b300e03aef885d5a4f4c5dd4',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 2348,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3651,
                  'last_native_turn': 1551,
                  'prior_files_unchanged': 160,
                  'confirmed_original_action': 3151,
                  'save_sha256': '0be395e472c7c30a9b4064febc239ca9a609fb30360499d47ffceacbbff71d36',
                  'strict_world_sha256': '2d9215b9fc205f50633a9015355a7f6d5bd8107004e5657e08710f071534ab11',
                  'original_actor_counts': [2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048],
                  'recovered_cadence_saves': 35,
                  'recovered_ordinary_turns': 344,
                  'all_market_notices': 10},
        'prior_save': 'e40b9c37105314d281414b51464ecc0e7e51e92978022e43df72af2065e812c3',
        'journal': (3087, 3151),
        'journal_sha': '802eee5a2db6734abaef8a68b7d77e385f0fb78c4c53f0093f8482d949783179',
        'receipt_sha': 'a7ce9eccdd6f1f359f2b2867f02829fe5a329d108cc86a0ac192ab4f6ff7b624',
        'reserve': 45779,
        'stake': 3662,
        'deadline': 1570,
        'stocks': [44, 45, 46, 47, 47, 47, 0, 1, 2, 3, 4],
        'market_stakes': (2990, 3008, 3033, 2938, 2844, 3591, 3612, 3626, 3647, 3662),
        'special_sha': '15513fbbf2f26b7c908eceb670958bb3c0ff6ad8b895eae97bf677327747daa2'}}

def window_years(turn):
    return tuple(range(turn + 2091, turn + 2102))


def prior_hash(turn):
    return PRIOR_ARCHIVE_SHA if turn == 1540 else T1540_ARCHIVE_SHA


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': (31 if last == 3086 else 25), 'decision-required': (21 if last == 3086 else 19), 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [76])] if year == 3648 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    episodes = project_events(compact_pending_worlds(typed['special_events']), journal, route, worlds, turn, notices, market)
    scheduled = project_save(typed['save'], journal, turn)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': prior_hash(turn)},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
    validate(doc, turn)
    return doc


def project_measurements(markets, riots, journal, years):
    actions = {a['index']: a for a in journal}
    result = []
    riot_years = years[1:] if years[0] == 3631 else (3642, 3643)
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


def normalized_snapshot(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 14, 2: 2034}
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


def canonical_digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def compact_pending_worlds(events):
    paired = [k for k in events if k.endswith(('golden-age', 'golden-age-selected'))]
    if not paired:
        return events
    require(len(paired) == 2 and events[paired[0]] == events[paired[1]],
            'Original Golden Age focus world differs')
    result = events.copy()
    for key in paired:
        w = events[key]['measurement']
        native = w['native']
        require(native['turn'] == 1546 and len(native['units']) == 2048,
                'Original Golden Age pending world differs')
        result[key] = events[key] | {'measurement': {
            'typed_world_sha256': canonical_digest(w), 'native_turn': native['turn'],
            'gaian_cities': native['bases'][35:37], 'actor_count': len(native['units']),
        }}
    return result


def project_events(raw, journal, route, worlds, turn, notices, market):
    canonical = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    require(sha256(canonical).hexdigest() == WINDOWS[turn]['special_sha'], 'Original typed event evidence differs')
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
        expected_research = (76, 156 + 12 * (year - 3631)) if year < 3648 else (74, 12 * (year - 3648))
        require((cap['tile'], cap['project'], cap['minerals']) == ([0, 38], 75, 0)
                and (oak['tile'], oak['project'], oak['minerals']) == ([4, 38], 75, WINDOWS[turn]['stocks'][offset])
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
                and (action['native_year'], action['point']) == (year, [511, 432])
                and native['captured_before_original_notice_ack'] is True
                and original['native_market'] == native['observed_market_fields']
                    == after['measurement']['faction_market_native_fields']
                and original['native_reserves'] == native['all_faction_reserves']
                and all(original['native_reserves'][f'player:{i}'] == after['measurement']['faction_energy'][f'player:{i}']
                        for i in range(2, 8) if (year, i) != (3643, 2))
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

    if turn == 1550:
        comparison = event_for('epidemic-starvation-golden-age-settled')['measurement']['separate_my3643_market_samples']
        pending = markets_by_year[3643]
        strict = market[2]
        require(comparison['pending']['sha256'] == pending['source']['sha256']
                and comparison['settled']['sha256'] == strict['source']['sha256']
                and comparison['observed_hive_reserves'] ==
                    [pending['measurement']['native_market_before_ack']['all_faction_reserves']['player:2'],
                     strict['measurement']['faction_energy']['player:2']] == [128076, 32019]
                and 128076 // 4 == 32019
                and (market[0]['measurement']['faction_energy']['player:1'],
                     market[-1]['measurement']['faction_energy']['player:1']) == (230, 309),
                'Original reserve boundary differs')
        project_t1550_events(event_for, snapshot, stages, indexed, markets_by_year[3647])
    return list(episodes.values())


def project_t1550_events(event_for, snapshot, stages, indexed, reset_market):
    def paint_lines(lines):
        return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]

    def bind(event, index, frame, point, bounds=None):
        action = indexed[index]
        require((action['action'], action['point'], action['native_year']) ==
                ('click', point, event['year']), 'Original event action differs')
        if bounds is not None:
            checked_click_inside(point, bounds)
        event['acknowledgment'] = action
        event['input'] = frame_match(indexed, frame, point, event['year'], index)

    epidemic = event_for('epidemic-oak-notice.measured-control')
    m = epidemic['measurement']
    require((m['native_turn'], m['year'], m['original_notice_action']['index']) == (1544, 3644, 3104)
            and m['original_ok_bounds'] == OK and '7 SAUARES' in m['observed_ocr_lines'][1]['text'],
            'Original epidemic paint or clock differs')
    epidemic['paint'] = paint_lines([m['original_title'], *m['observed_ocr_lines']]) + [row('ok', 'OK', OK)]
    bind(epidemic, 3105, m['original_frame'], [511, 432], OK)

    closure = event_for('epidemic-starvation-golden-age-settled')['measurement']
    require([(r['kind'], r['year'], r['native_turn'], [b['population'] for b in r['gaian_cities']])
             for r in closure['actual_original_pending_worlds']] ==
            [('epidemic', 3644, 1544, [7, 7]), ('starvation_1', 3645, 1545, [8, 8]),
             ('starvation_2', 3646, 1546, [8, 7]), ('golden_age', 3646, 1546, [8, 6])]
            and closure['actual_original_pending_worlds'][0]['world'] == m['original_full_snapshot'],
            'Original pending population or source differs')
    for sample, year in zip(closure['actual_original_settlements'], range(3643, 3652), strict=True):
        world = snapshot(year)
        require(sample['year'] == year and sample['native_turn'] == year - 2100
                and sample['world']['sha256'] == stages[year]['source']['checkpoint_sha256']
                and sample['gaian_cities'] == world['native']['bases'][35:37]
                and sample['gaian_queues'] == world['queues'][35:37],
                'Original population and queue closure differs')
    require([b['population'] for b in snapshot(3643)['native']['bases'][35:37]] == [14, 14]
            and [b['population'] for b in snapshot(3644)['native']['bases'][35:37]] == [8, 8]
            and [a['index'] for a in closure['original_actual_actions']] ==
                [3105, 3111, 3112, 3118, 3119, 3121, 3122],
            'Original epidemic and follow-up chronology differs')

    first_offer = event_for('starvation-proceed.measured-control')
    first_focus = event_for('starvation-proceed-selected.measured-control')
    second = event_for('starvation-3117.measured-control')
    age = event_for('golden-age.measured-control')
    focus = event_for('golden-age-selected.measured-control')
    f, a = first_offer['measurement'], age['measurement']
    choice_bounds = f['measured_bounds']
    require(choice_bounds == a['original_measured_rectangles']
            and [e['text'] for e in f['choice_labels']] == ['ZOOM TO BASE CONTROL', 'PROCEED', 'OK'],
            'Original measured dialog choices differ')
    control_paint = [row(label.lower().replace(' ', '-'), label, bounds)
                     for label, bounds in zip(('ZOOM TO BASE CONTROL', 'PROCEED', 'OK'), choice_bounds, strict=True)]
    first_offer['paint'] = paint_lines(f['original_painted_notice_lines']) + control_paint
    age['paint'] = paint_lines([a['original_title'], *a['observed_ocr_lines']]) + control_paint
    first_focus['paint'] = focus['paint'] = [control_paint[-1]]
    bind(first_offer, 3111, f['evidence'][0], [511, 452], choice_bounds[1])
    bind(first_focus, 3112, first_focus['measurement']['selected'], [675, 482], choice_bounds[2])
    second['phases'] = []
    for key, ordinal, point in [('before', 3118, [511, 452]), ('selected_frame', 3119, [675, 482])]:
        phase = {'id': key, 'year': 3646,
                 'paint': [row('dialog-region', 'Measured starvation dialog region',
                               second['measurement']['exact_paint_region'])]}
        bind(phase, ordinal, second['measurement'][key], point)
        second['phases'].append(phase)
    bind(age, 3121, a['original_frame'], [511, 452], choice_bounds[1])
    bind(focus, 3122, focus['measurement']['source_paint'], [675, 482], choice_bounds[2])
    require(f['evidence'][1]['sha256'] == first_focus['measurement']['selected_world']['sha256']
            and second['measurement']['before_world']['sha256'] == second['measurement']['selected_world']['sha256']
            and a['original_full_snapshot']['sha256'] == focus['measurement']['source_native']['sha256']
            == event_for('golden-age')['source']['sha256'] == event_for('golden-age-selected')['source']['sha256'],
            'Original focus world receipts differ')

    reset = event_for('third-stock-reset-no-observed-actor')['measurement']
    require(reset['elapsed_mission_years_since_previous_observed_reset'] == 50,
            'Original reset comparison year differs')
    require([a['index'] for a in reset['actual_actions']] == [3124, 3125, 3126, 3127]
            and reset['measured_market_control']['sha256'] == reset_market['source']['sha256'],
            'Original reset input chronology differs')
    for sample, role, clock, stock in zip(reset['native_original_samples'],
            ('prior_settled', 'market_pending', 'next_settled'), (1546, 1546, 1547), (47, 47, 0), strict=True):
        require((sample['role'], sample['native_turn']) == (role, clock)
                and sample['observed_gaian_queues'][1]['minerals'] == stock
                and sample['observed_gaian_queues'][1]['project'] == 75
                and sample['observed_gaian_populations'] == [8, 6]
                and sample['observed_prototype']['flags'] == 5
                and sample['observed_gaian_actors_design75'] == []
                and sample['native_actors_per_faction'] == [14, 2034, 0, 0, 0, 0, 0],
                'Original reset boundary differs')
        if role == 'market_pending':
            require(sample['source']['sha256'] == reset_market['measurement']['world']['sha256']
                    and sample['source_frame']['sha256'] == reset_market['measurement']['measured_paint']['sha256'],
                    'Original reset pending sources differ')
        else:
            stage = stages[clock + 2100]
            world = snapshot(clock + 2100)
            require(sample['source']['sha256'] == stage['source']['checkpoint_sha256']
                    and sample['source_frame']['sha256'] == stage['source']['frame_sha256']
                    and sample['observed_gaian_queues'] == world['queues'][35:37]
                    and [sample['observed_prototype']] == [r for r in world['prototype_registry'] if r['slot'] == 75],
                    'Original reset settlement sources differ')

    award = event_for('award.native-and-unlock')
    h = award['measurement']
    cards = event_for('surface.actual-cards')['measurement']
    picker = event_for('surface.actual-route')
    c = picker['measurement']
    require((h['original_awarded_id'], h['observed_labs'], h['observed_targets']) == (76, [348, 360], [76, -1])
            and [e['native_id'] for e in c['original_research_choices']] == [74, 51]
            and [e['geometry'] for e in c['original_research_choices']] == cards['first_card_row']
            and c['selected_original_card'] == c['original_research_choices'][0] and c['selected_tech_id'] == 74
            and c['frame']['sha256'] == cards['frame_sha256']
            and h['original_sources'][0]['sha256'] == stages[3647]['source']['checkpoint_sha256']
            and c['chooser_world']['sha256'] == h['original_sources'][1]['sha256'] == cards['checkpoint_sha256'],
            'Original award clock or directed choices differ')
    award['paint'] = paint_lines([h['headline'], h['title'], *h['painted_unlocks']])
    award['paint'].append(row('ok', 'OK', h['original_ok_bounds']))
    picker['paint'] = [row(f"card-{e['native_id']}", e['original_label'], e['geometry']['card_bounds'])
                       for e in c['original_research_choices']]
    bind(award, 3132, h['original_sources'][2], [512, 658], h['original_ok_bounds'])
    bind(picker, 3133, c['frame'], [340, 190], picker['paint'][0]['bounds'])

    recession = event_for('hercules-receded.measured-control')
    r = recession['measurement']
    require((r['observed_native_turn'], r['actual_pending_year'], r['paired_earlier_observed_notice_year'],
             r['elapsed_actual_notice_years']) == (1550, 3650, 3630, 20)
            and r['observed_control'] == OK, 'Original Hercules recession chronology differs')
    recession['paint'] = paint_lines(r['actual_rendered_notice_lines']) + [row('ok', 'OK', OK)]
    bind(recession, 3143, {'sha256': r['current_frame_sha256']}, [511, 432], OK)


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
