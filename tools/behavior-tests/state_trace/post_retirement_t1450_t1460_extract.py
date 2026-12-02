"""Normalize the owner-typed original Crossfire T1440–T1460 continuation."""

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

P352_SHA = '5326c8d845fee6ad7d14c95001a3afc4c067507a54092b415a4739ede695dd91'
T1450_ARCHIVE_SHA = '8307f157a8ac1c965497f29ab3962eff79a4e3ff18d5dac91bea3da4a05a8d82'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


WINDOWS = {1450: {'typed_sha': '7590144bf07a0a0a12f183f819b41770f2fb6a980228a13fa0614294eddba09e',
        'typed_bytes': 4101243,
        'source': {'archive_sha': 'f7f0bae43ec25aee25f1ac7b12ef839a40644c6f0de4372c11c6d30e7da1b976',
                   'manifest_sha': '0dce4a31a92b6344506a48b5bb27e124d82b6538ec690d21fbf48cd55306aab7',
                   'timeline_sha': '63060225afea00c60edc6fe78e3efa096e4c8977b9128f4beeaf0627ce5e8de2'},
        'proof': {'exact_prior_seal': 'b2e39468bf4303fb83a2a687ed03d88db7046817a1f26a35ddbc9528d9027803',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 1805,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3551,
                  'last_native_turn': 1451,
                  'prior_files_unchanged': 150,
                  'confirmed_original_action': 2262,
                  'save_sha256': 'b1f87466aefa714a8be4057dbb8140bf061d5df99405656d6d5bf165c6c46af7',
                  'strict_world_sha256': '8d69748639214dae223e162539b726349b6ff0c98ba7cb3422be451278ae3ba2',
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
                  'recovered_cadence_saves': 25,
                  'recovered_ordinary_turns': 244},
        'prior_save': '9dd501a3b7952a590dff5453c80867c9a95af54638ec51d109bdbc9143843108',
        'journal': (2184, 2262),
        'journal_sha': '321c0b23f0f65652da4c4aa5ceb0c209e957070a6f5d920bd5127de7981a0c9c',
        'receipt_sha': '1a115f4f193c944abaa3235050b51a14540bfc268694d627a4173316f64e9815',
        'reserve': 441154,
        'deadline': 1470,
        'special_sha': '6bf79ebae9cbacb6ad0dcc5f1a665efde2acd4af818add6d736a123a0103cc14'},
 1460: {'typed_sha': '00cc07719219e3e40ae449ae29300f773a139f68feed330f5c3a22cf6f4189ec',
        'typed_bytes': 4692803,
        'source': {'archive_sha': 'd9b4ff0b47f03487f11e3f0c9337402f8fb28918a3f5880c196472c441a99536',
                   'manifest_sha': '66ae305ff1d67a2266be08c39bdd99865dbe46ade47c5dcff78270c03e75ce7a',
                   'timeline_sha': '05fa9909bdd627042a1addaea0a35d2235adc95669732c8e62410e2207603eac'},
        'proof': {'exact_prior_seal': 'f7f0bae43ec25aee25f1ac7b12ef839a40644c6f0de4372c11c6d30e7da1b976',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 1860,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3561,
                  'last_native_turn': 1461,
                  'prior_files_unchanged': 151,
                  'confirmed_original_action': 2340,
                  'save_sha256': '4f1823a1405c98ed38b59436c78611fe09f4cdec39bbd7bced47e3d5a67dceb2',
                  'strict_world_sha256': '796885c286e54b92d5c3a3fb23fc9f22e753e4abd4aa2f884dcd86a1db0eb5fd',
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
                  'recovered_cadence_saves': 26,
                  'recovered_ordinary_turns': 254},
        'prior_save': 'b1f87466aefa714a8be4057dbb8140bf061d5df99405656d6d5bf165c6c46af7',
        'journal': (2263, 2340),
        'journal_sha': 'e8378557317f20d7f9363891fc28f8e479c7dcaab3e0fe6a970e5f7938d5203c',
        'receipt_sha': 'b0e6e4efa091ab42779e2a96178feaf1508c806789a4afa607e3d295716cf778',
        'reserve': 467842,
        'deadline': 1480,
        'special_sha': 'd56b8e0d7ddbd4bca3395ef2dde8210ffb68fcf487d3b46eff90a36da6aa0110'}}


def window_years(turn):
    return tuple(range(turn + 2091, turn + 2102))


def prior_hash(turn):
    return P352_SHA if turn == 1450 else T1450_ARCHIVE_SHA


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': 34, 'decision-required': (24 if last == 2262 else 23), 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [75])] if year == 3559 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    events = compact_events(typed['special_events'], route, worlds, turn)
    episodes = project_events(events, journal, route, worlds, turn, notices)
    transition = market_transition(notices, market) if turn == 1460 else None
    scheduled = project_save(typed['save'], journal, turn)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': config['typed_sha'], 'prior_archive_sha256': prior_hash(turn)},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': first - 1},
                             'prior_original_extraction': typed['previous_anchor']},
                      'source': config['source'], 'journal_source': typed['journal_source'], 'source_verification': config['proof'],
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'market_transition': transition, 'save_game': scheduled}}
    validate(doc, turn)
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
    require(project_events(raw_events, journal, route, worlds, turn, measurements) == episodes,
            'Original special event projection differs')
    require(audit['market_transition'] == (market_transition(measurements, market) if turn == 1460 else None),
            'Original Market transition projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 1762 if turn == 1450 else 2508, 'deadline_turn': config['deadline']},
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


STOCKS = {1450: (40, 41, 42, 43, 44, 45, 46, 47, 0, 1, 2),
          1460: tuple(range(2, 13))}


def compact_events(events, route, worlds, turn):
    if turn != 1460:
        return events
    name = 'campaign-my3559-recovered-centauri-empathy-selected'
    raw = events[name]
    selected = raw['measurement']
    stage = next(s for s in route if s['year'] == 3559)
    world = worlds[stage['world']]
    tile_rows = selected['world_tiles']['tiles']
    digest = sha256(json.dumps(selected['world_tiles'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    player = selected['native']['players'][0]
    require(len(tile_rows) == 1600 and digest == world['tile_grid_sha256']
            and all(selected[k] == world[k] for k in ('native', 'queues', 'prototype_registry'))
            and selected['all_faction_diplomacy']['relationships'] == world['relationships']
            and {k: selected['all_faction_diplomacy'][k] for k in DIPLOMACY} == stage['native_diplomacy']
            and selected['active_selection'] == stage['active_selection'],
            'Original selected research snapshot differs from strict native observations')
    return events | {name: {'source': checked_ref(raw['source']), 'measurement': {
        'settled_stage': stage['id'], 'tile_grid_sha256': digest, 'native_turn': selected['native']['turn'],
        'research_target': player['research_target'], 'research_labs': player['research_accumulated'],
    }}}


def project_events(raw, journal, route, worlds, turn, notices):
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
                    ([4, 38], 75, STOCKS[turn][offset])
                and sample['original_slot75_registry'] == [r for r in world['prototype_registry'] if r['slot'] == 75]
                and sample['observed_gaian_scout_and_skybase'] == scouts
                and (scout['prototype_id'], scout['x'], scout['y']) == (74, 4, 38)
                and sample['actor_count_by_player'] == [14, 2034, 0, 0, 0, 0, 0]
                and sample['total'] == 2048, 'Original production calendar or actor scope differs')
        player = native['players'][0]
        design, = sample['original_slot75_registry']
        prototyped = stage['year'] >= 3549
        require((design['flags'], design['prototyped']) == (5 if prototyped else 1, prototyped),
                'Original settled prototype readback differs')
        if turn == 1450:
            science = (75, 149 + 11 * offset)
        elif offset < 8:
            science = (75, 259 + 11 * offset)
        else:
            science = (58, 12 * (offset - 8))
        require((player['research_target'], player['research_accumulated']) == science,
                'Original settled Gaian research differs')

    if turn == 1460:
        award = event_for('award.native-and-unlock')
        cards = event_for('surface.actual-cards')
        selected = event_for('empathy-selected')
        directed = event_for('surface.actual-route')['measurement']
        readback = event_for('award-and-centauri-empathy-selection')['measurement']
        am, cm = award['measurement'], cards['measurement']
        require(am['original_sources'][0]['sha256'] == stages[3558]['source']['checkpoint_sha256']
                and am['observed_labs'] == [336, 347] and am['observed_targets'] == [75, -1]
                and am['original_awarded_id'] == 75
                and 75 not in snapshot(3558)['native']['players'][0]['owned_tech_ids']
                and 75 in snapshot(3559)['native']['players'][0]['owned_tech_ids']
                and directed['original_measurement']['sha256'] == cards['source']['sha256']
                and directed['award_receipt']['sha256'] == award['source']['sha256']
                and directed['chooser_world']['sha256'] == cm['checkpoint_sha256']
                    == am['original_sources'][1]['sha256']
                and [r['native_id'] for r in directed['original_research_choices']] == [58]
                and [r['geometry'] for r in directed['original_research_choices']] == cm['first_card_row']
                and readback['actual_native_labs'] == [347, 0] and readback['actual_native_targets'] == [-1, 58]
                and selected['source']['sha256'] == readback['original_sources'][2]['sha256']
                and selected['measurement']['tile_grid_sha256'] == snapshot(3559)['tile_grid_sha256'],
                'Original Sentient Econometrics award or Centauri Empathy selection differs')
        for evidence, index in ((readback['original_actual_award_ack'], 2321),
                                (readback['actual_original_chooser_input'], 2322)):
            require(all(evidence[k] == indexed[index][k] for k in ('index', 'action', 'point', 'native_year')),
                    'Original award or chooser action receipt differs')
        award['paint'] = [row(f'line-{i}', glyph['text'], glyph['bounds'])
                          for i, glyph in enumerate([am['headline'], am['title'], *am['painted_unlocks']])]
        award['paint'].append(row('ok', 'OK', am['original_ok_bounds']))
        cards['paint'] = [row('caption', cm['caption']['painted_label'], cm['caption']['bounds'])]
        for card in cm['first_card_row']:
            stem = f"card-{card['column']}"
            cards['paint'].append(row(stem, ' '.join(g['painted_label'] for g in card['title_rows']),
                                      card['card_bounds']))
            cards['paint'].extend(row(f'{stem}-label-{i}', g['painted_label'], g['bounds'])
                                  for i, g in enumerate(card['title_rows']))
        checked_click_inside([511, 190], directed['selected_original_card']['geometry']['card_bounds'])
        award['input'] = frame_match(indexed, am['original_sources'][2], [512, 658], 3559, 2321)
        cards['input'] = frame_match(indexed, directed['frame'], [511, 190], 3559, 2322)
        require(award['input'] is not None and cards['input'] is not None, 'Original research frame differs')
        notice = event_for('sunspot-restoration-repeat.measured-control')
        m = notice['measurement']
        native = m['observed_native_reserve_and_market']
        require(m['original_actual_pending_action']['index'] == 2287
                and indexed[2287]['action'] == 'decision-required'
                and (indexed[2288]['native_year'], indexed[2288]['point']) == (3555, [511, 432])
                and m['native_turn'] == native['observed_raw_native_turn'] == 1455
                and native['source_captured_world']['sha256'] == m['original_sources'][1]['sha256']
                and m['observed_native_diplomacy_context'] == {'modal': 1, 'commlink': 0, 'session': 0, 'peer_slot': 2}
                and m['year'] - m['observed_disruption_year'] == m['elapsed_observed_notice_years'] == 17,
                'Original Sunspot native readback or acknowledgment differs')
        notice['paint'] = [row(f'line-{i}', g['text'], g['bounds']) for i, g in enumerate(m['observed_paint'])]
        notice['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
        checked_click_inside(indexed[2288]['point'], m['original_ok_bounds'])
        notice['acknowledgment'] = indexed[2288]
        notice['input'] = frame_match(indexed, m['original_sources'][0], m['next_measured_input'], 3555, 2288)
    else:
        boundary = event_for('prototyped-no-observed-actor')['measurement']
        samples = boundary['actual_original_sources']
        market, riot = [e for e in notices if e['year'] == 3549]
        pending = market['measurement']
        disorder = riot['measurement']
        expected = (
            (stages[3548]['source']['checkpoint_sha256'], stages[3548]['source']['frame_sha256']),
            (pending['world']['sha256'], pending['measured_paint']['sha256']),
            (disorder['before_world']['sha256'], disorder['before']['sha256']),
            (disorder['selected_world']['sha256'], disorder['selected_paint']['sha256']),
            (stages[3549]['source']['checkpoint_sha256'], stages[3549]['source']['frame_sha256']),
        )
        require([r['sha256'] for r in boundary['actual_measured_controls']] ==
                    [e['source']['sha256'] for e in (market, riot)]
                and boundary['exact_sampled_oak_mineral_values'] == [47] * 4 + [0]
                and boundary['exact_sampled_prototype_flags'] == [1] * 4 + [5],
                'Original prototype boundary receipt differs')
        old, new = (next(r for r in snapshot(y)['prototype_registry'] if r['slot'] == 75) for y in (3548, 3549))
        require(new == old | {'flags': 5, 'prototyped': True}, 'Original prototype field transition differs')
        for sample, (world_sha, frame_sha), clock, modal, year in zip(
                samples, expected, (1448, 1448, 1449, 1449, 1449), (0, 1, 1, 1, 0),
                (3548, 3548, 3548, 3548, 3549), strict=True):
            world = snapshot(year)
            require((sample['original_snapshot']['sha256'], sample['original_frame']['sha256']) ==
                    (world_sha, frame_sha)
                    and (sample['native_turn'], sample['original_native_modal']) == (clock, modal)
                    and sample['original_gaian_queues'] == world['queues'][35:37]
                    and sample['prototype_registry_design'] == (old if year == 3548 else new)
                    and sample['owners_actual_actor_count'] == [14, 2034, 0, 0, 0, 0, 0]
                    and sample['observed_gaian_actors_design75'] == [],
                    'Original sampled prototype, queue or census phase differs')
        for evidence in boundary['actual_original_actions']:
            action = indexed[evidence['index']]
            require(all(action[k] == v for k, v in evidence.items() if k not in ('detail', 'screen')),
                    'Original prototype boundary journal differs')

        forecast = event_for('pending-2247.measured-control')
        m = forecast['measurement']
        require(m['actual_pending_year'] - m['previous_notice_year'] == m['elapsed_observed_approach_years'] == 80
                and m['observed_native_turn'] == 1450 and indexed[2247]['action'] == 'decision-required'
                and (indexed[2248]['native_year'], indexed[2248]['point']) == (3550, m['original_ack']),
                'Original Hercules forecast chronology differs')
        forecast['paint'] = [row(f'line-{i}', g['text'], g['bounds'])
                             for i, g in enumerate(m['actual_rendered_notice_lines'])]
        forecast['paint'].append(row('ok', 'OK', m['observed_control']))
        forecast['acknowledgment'] = indexed[2248]
        forecast['input'] = frame_match(indexed, {'sha256': m['current_frame_sha256']}, m['original_ack'], 3550, 2248)
    return list(episodes.values())


def market_transition(notices, market):
    pending = next(e for e in notices if e['id'] == 'recovery:MY3560:market')
    settled = [e for e in market if e['measurement']['year'] in (3559, 3560, 3561)]
    native = pending['measurement']['native_market_before_ack']
    before, during, after = [e['measurement'] for e in settled]
    require(native['observed_raw_native_turn'] == 1459
            and native['source_captured_world'] == pending['measurement']['world']
            and native['all_faction_reserves'] == during['faction_energy']
            and native['observed_market_fields'] == during['faction_market_native_fields']
            and [r['faction_energy']['player:2'] for r in (before, during, after)] == [463226, 464374, 467842]
            and [r['faction_market_native_fields']['player:2'] for r in (before, during, after)] ==
                [{'stake': 1762, 'deadline_turn': 1478}, {'stake': 2508, 'deadline_turn': 1479},
                 {'stake': 2508, 'deadline_turn': 1480}]
            and 'M.Y. 3579' in pending['measurement']['painted_deadline']['text'],
            'Original Market stake, date or reserve readback differs')
    return {'pending_notice': pending['id'], 'pending_source': pending['source'],
            'settled_stages': [e['stage'] for e in settled],
            'settled_sources': [e['source'] for e in settled]}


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
