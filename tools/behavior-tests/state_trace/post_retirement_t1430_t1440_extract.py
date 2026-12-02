"""Normalize the owner-typed original Crossfire T1420–T1440 continuation."""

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

P350_SHA = '947fd41047fec3fcaaa39db6589ab008eaa9f446e4cbeccce173c2e08969a52f'
T1430_ARCHIVE_SHA = '06a3014132a0518a68c9841bfc04dcb9b8fee2897af9edce27a87453f59c2bd0'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


WINDOWS = {1430: {'typed_sha': '4746e98764827acfa0f6fe93f236bbb863339b4244c10a82dd259f470fe2ae77',
        'typed_bytes': 4690661,
        'source': {'archive_sha': '9e79d3836bf8e355efd8292fd5edd6cab5fe10b0df256bc186d1a22420d2a7ce',
                   'manifest_sha': '3d515f588001c997f0786daf442d34ddac2e0785c5d4152404d3f4e7c30f4055',
                   'timeline_sha': '166667cc3b135c2d1b57dd06ecb0b834c5fc0828681f50c904167d5aefa254a5'},
        'proof': {'exact_prior_seal': 'db74bca3fa0ae1403c7a5a02dbf242235e556fda20da195c6dd247ec915b2abb',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 1705,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3531,
                  'last_native_turn': 1431,
                  'prior_files_unchanged': 148,
                  'confirmed_original_action': 2108,
                  'save_sha256': '6aa2ee588e3b12beb4d3ff2c858c11ade5c22f50b9220226f66bab5fcbebeb16',
                  'strict_world_sha256': '096969f0785ca01548ebba10524e91d0b453e60b0025119838cafbdea37ad9bd',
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
                  'recovered_cadence_saves': 23,
                  'recovered_ordinary_turns': 224},
        'prior_save': '15df6abb21535966be0b2d7115aa76ae24baba41097e7caef299141c2aa1d8e8',
        'journal': (2033, 2108),
        'journal_sha': 'b06abe8400a10718883f61072eab385621182b10365b9b7ec520ec95deb235bf',
        'receipt_sha': 'ea92e0b86a0a7ee53be8c3c6204c8a9bc1e566ad88364ff791ce3523859bc16b',
        'reserve': 388373,
        'deadline': 1450,
        'special_sha': 'd39a8095107e7256f47887b7a09850dc94644f176aff650b3def0fb7298093be'},
 1440: {'typed_sha': 'c3e128475147e405a978522e9528767d73e678e0b0422a551efe682abbb32080',
        'typed_bytes': 4095186,
        'source': {'archive_sha': 'b2e39468bf4303fb83a2a687ed03d88db7046817a1f26a35ddbc9528d9027803',
                   'manifest_sha': '02f0fd3759f4550946b25d891d6eb65266ad9fb83af61bf7493006cd156f51c0',
                   'timeline_sha': '773f9430042894308bedc8befe33b028c56810dbe656656ac863ffbfcd062d08'},
        'proof': {'exact_prior_seal': '9e79d3836bf8e355efd8292fd5edd6cab5fe10b0df256bc186d1a22420d2a7ce',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 1740,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3541,
                  'last_native_turn': 1441,
                  'prior_files_unchanged': 149,
                  'confirmed_original_action': 2183,
                  'save_sha256': '9dd501a3b7952a590dff5453c80867c9a95af54638ec51d109bdbc9143843108',
                  'strict_world_sha256': '4fc0d3e63a77459d3c3751a9754eaf604a508dbc805a093600dbc9afbc28da81',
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
                  'recovered_cadence_saves': 24,
                  'recovered_ordinary_turns': 234},
        'prior_save': '6aa2ee588e3b12beb4d3ff2c858c11ade5c22f50b9220226f66bab5fcbebeb16',
        'journal': (2109, 2183),
        'journal_sha': 'd7f885f39e80521357d6cc0fb83eff13875cd5dbae84da393e9404241a89a918',
        'receipt_sha': 'b396fde7f6206e2079f194788e9a3bf042439f1a918f35d843b3091ebc0db83e',
        'reserve': 415582,
        'deadline': 1460,
        'special_sha': '0b1cc81ad64ecb0c1feb5db68507de5e1bef36ddc3c304f9578b2ef39d4e968f'}}


def window_years(turn):
    return tuple(range(turn + 2091, turn + 2102))


def prior_hash(turn):
    return P350_SHA if turn == 1430 else T1430_ARCHIVE_SHA


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': (33 if last == 2108 else 32), 'decision-required': 22, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [23])] if year == 3528 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    events = compact_events(typed['special_events'], route, worlds, turn)
    episodes = project_events(events, journal, route, worlds, turn)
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
    require(project_events(raw_events, journal, route, worlds, turn) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 1762, 'deadline_turn': config['deadline']},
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


def compact_events(events, route, worlds, turn):
    if turn != 1430:
        return events
    name = 'campaign-my3528-recovered-sentient-econometrics-selected'
    raw = events[name]
    selected = raw['measurement']
    stage = next(s for s in route if s['year'] == 3528)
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


def project_events(raw, journal, route, worlds, turn):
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
                    ([4, 38], 75, turn - 1410 + offset)
                and sample['original_slot75_registry'] == [r for r in world['prototype_registry'] if r['slot'] == 75]
                and sample['observed_gaian_scout_and_skybase'] == scouts
                and (scout['prototype_id'], scout['x'], scout['y']) == (74, 4, 38)
                and sample['actor_count_by_player'] == [14, 2034, 0, 0, 0, 0, 0]
                and sample['total'] == 2048, 'Original production calendar or actor scope differs')
        player = native['players'][0]
        if turn == 1440:
            science = (75, 39 + 11 * offset)
        elif offset < 7:
            science = (23, 270 + 11 * offset)
        else:
            science = (75, 6 + 11 * (offset - 7))
        require((player['research_target'], player['research_accumulated']) == science,
                'Original settled Gaian research differs')

    if turn == 1430:
        award = event_for('award.native-and-unlock')
        cards = event_for('surface.actual-cards')
        selected = event_for('econometrics-selected')
        directed = event_for('surface.actual-route')['measurement']
        readback = event_for('award-and-econometrics-selection')['measurement']
        am, cm = award['measurement'], cards['measurement']
        require(am['original_sources'][0]['sha256'] == stages[3527]['source']['checkpoint_sha256']
                and am['observed_labs'] == [336, 341] and am['observed_targets'] == [23, -1]
                and am['original_awarded_id'] == 23
                and 23 not in snapshot(3527)['native']['players'][0]['owned_tech_ids']
                and 23 in snapshot(3528)['native']['players'][0]['owned_tech_ids']
                and directed['original_measurement']['sha256'] == cards['source']['sha256']
                and directed['award_receipt']['sha256'] == award['source']['sha256']
                and directed['chooser_world']['sha256'] == cm['checkpoint_sha256']
                    == am['original_sources'][1]['sha256']
                and [r['native_id'] for r in directed['original_research_choices']] == [58, 75, 76]
                and [r['geometry'] for r in directed['original_research_choices']] == cm['first_card_row']
                and readback['actual_native_labs'] == [341, 6] and readback['actual_native_targets'] == [-1, 75]
                and selected['source']['sha256'] == readback['original_sources'][2]['sha256']
                and selected['measurement']['tile_grid_sha256'] == snapshot(3528)['tile_grid_sha256'],
                'Original Applied Gravitonics award or Sentient Econometrics selection differs')
        city = readback['visible_game_city_boundary']
        require(city['queue_before'] == oak_queue(snapshot(3527))
                and city['queue_after'] == oak_queue(snapshot(3528)),
                'Original adjacent Oak stock readings differ')
        for evidence, index in ((readback['original_actual_award_ack'], 2082),
                                (readback['actual_original_chooser_input'], 2083)):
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
        checked_click_inside([510, 205], directed['selected_original_card']['geometry']['card_bounds'])
        award['input'] = frame_match(indexed, am['original_sources'][2], [512, 658], 3528, 2082)
        cards['input'] = frame_match(indexed, directed['frame'], [510, 205], 3528, 2083)
        require(award['input'] is not None and cards['input'] is not None, 'Original research frame differs')
    else:
        notice = event_for('sunspot-disruption-repeat.measured-control')
        m = notice['measurement']
        native = m['observed_native_reserve_and_market']
        require(m['original_actual_pending_action']['index'] == 2154
                and indexed[2154]['action'] == 'decision-required'
                and (indexed[2155]['native_year'], indexed[2155]['point']) == (3538, [511, 432])
                and m['original_sources'][-1]['sha256'] == stages[3537]['source']['checkpoint_sha256']
                and m['native_turn'] == native['observed_raw_native_turn'] == 1438
                and native['source_captured_world']['sha256'] == m['original_sources'][1]['sha256']
                and m['observed_native_diplomacy_context'] == {'modal': 1, 'commlink': 0, 'session': 0, 'peer_slot': 2}
                and [native['all_faction_reserves'][f'player:{i}'] for i in (1, 2)] == [0, 407222],
                'Original Sunspot native readback or acknowledgment differs')
        notice['paint'] = [row(f'line-{i}', g['text'], g['bounds']) for i, g in enumerate(m['observed_paint'])]
        notice['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
        checked_click_inside(indexed[2155]['point'], m['original_ok_bounds'])
        notice['acknowledgment'] = indexed[2155]
        notice['input'] = frame_match(indexed, m['original_sources'][0], m['next_measured_input'], 3538, 2155)
    return list(episodes.values())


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
