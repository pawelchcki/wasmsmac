"""Normalize the owner-typed original Crossfire T1460–T1480 continuation."""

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

P354_SHA = 'b94012bc10f3fb0cb419053fda5d4d8fef84fca7331ebf13974c0f3411fbac96'
T1470_ARCHIVE_SHA = 'e4d7be738405b454f1e757ed3241844ff394d698d3d4201b38a8f241c47360d5'
EPOCH = 'recovery'
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}


WINDOWS = {1470: {'typed_sha': '36b892c867ed620e02d46b42fb00b220d8ce0e0e8403ac3d9f7e8c37df677113',
        'typed_bytes': 4117206,
        'source': {'archive_sha': '8e7af8c766027f24639781f49db42e8873a55e1883b0e44e8b7905e8aac821c4',
                   'manifest_sha': '84053b32407b8143022b9bdd33d4ca352e6de1735c2251192b16e20ed13f13dd',
                   'timeline_sha': '35c49ae4ef06aaf65bbdad107778ec3d15b4506970afdbd71764027ed22e527d'},
        'proof': {'exact_prior_seal': 'd9b4ff0b47f03487f11e3f0c9337402f8fb28918a3f5880c196472c441a99536',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 1895,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3571,
                  'last_native_turn': 1471,
                  'prior_files_unchanged': 152,
                  'confirmed_original_action': 2415,
                  'save_sha256': 'a64dbcda97e9dd6ce0bf9a0485d8d9c2ac2fa653c9a3b8bef43f33a2d0f448a5',
                  'strict_world_sha256': 'db065ba410d027b92aca936eb840534bcf8a6127acc6226818624e5bcbd03415',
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
                  'recovered_cadence_saves': 27,
                  'recovered_ordinary_turns': 264},
        'prior_save': '4f1823a1405c98ed38b59436c78611fe09f4cdec39bbd7bced47e3d5a67dceb2',
        'journal': (2341, 2415),
        'journal_sha': 'c549a799390d2033d728e002fb87ec9fdad87fd8c1f38fdf733a12cf7174563b',
        'receipt_sha': '665abed38f43a69fefdd7cf317bbbf088616964257e4ad717648f77b2690b4f3',
        'reserve': 490032,
        'deadline': 1490,
        'special_sha': '9a1c68ca68cf34883cf695d06354950a352640888bc163d754daabe6601464e6'},
 1480: {'typed_sha': 'cfbb22308a3f881d48204e2e0c506e5962ff8b9e264e111deddffe77d3c1604d',
        'typed_bytes': 4116587,
        'source': {'archive_sha': 'f85e80332b86de1d8a81a290a5b2e5d6737454f73cede973bb5ff68c90da5bbc',
                   'manifest_sha': '060ddc2cd2e3fa1b8a05d1b8e0148a19e196ff1ccc819a42b16300e0976593d1',
                   'timeline_sha': '6cfa089b30745b7c3adac76cbc07ab372bf891b13cd6dd5909d7e511bfab9058'},
        'proof': {'exact_prior_seal': '8e7af8c766027f24639781f49db42e8873a55e1883b0e44e8b7905e8aac821c4',
                  'same_recovery_runtime_epoch': True,
                  'sealed_sources': 1933,
                  'strict_settled_worlds': 11,
                  'ordinary_turns': 10,
                  'last_year': 3581,
                  'last_native_turn': 1481,
                  'prior_files_unchanged': 153,
                  'confirmed_original_action': 2488,
                  'save_sha256': '54f3bd4533cb772262c57f32ad543a4cec2ff76d33f19f1fdc446d9404c5c4f3',
                  'strict_world_sha256': '5ea2429af261b6e91a8f637893c160b5b19a5c62e2aabfffddcbafa8f39d655d',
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
                  'recovered_cadence_saves': 28,
                  'recovered_ordinary_turns': 274},
        'prior_save': 'a64dbcda97e9dd6ce0bf9a0485d8d9c2ac2fa653c9a3b8bef43f33a2d0f448a5',
        'journal': (2416, 2488),
        'journal_sha': 'f99dbd20d293939cddc36e0c64e5655bd29e03ebec5bd7cff4f1894c719813dc',
        'receipt_sha': '09a2be0b3d5c08edd2cd875cd136cc9d130db3195f7a619f185961645a1a94f5',
        'reserve': 510577,
        'deadline': 1500,
        'special_sha': '86f78744f7c38879c059b9497dfe53918cc8b0d666ff3c4976f2ca16b786adef'}}


def window_years(turn):
    return tuple(range(turn + 2091, turn + 2102))


def prior_hash(turn):
    return P354_SHA if turn == 1470 else T1470_ARCHIVE_SHA


def checked_journal(entries, years, first, last):
    require([e['index'] for e in entries] == list(range(first, last + 1))
            and Counter(e['action'] for e in entries) ==
                {'click': (32 if last == 2415 else 31), 'decision-required': (22 if last == 2415 else 21), 'turn-complete': 10, 'settled': 10, 'key': 1},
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
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == [],
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == config['proof']['strict_world_sha256'], 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal, years)
    market = project_market(typed['settled_market_native'], route, worlds, years)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    episodes = project_events(typed['special_events'], journal, route, worlds, turn, notices, market)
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
    require(project_events(raw_events, journal, route, worlds, turn, measurements, market) == episodes,
            'Original special event projection differs')
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == config['reserve']
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 2508, 'deadline_turn': config['deadline']},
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
                    ([4, 38], 75, 12 + stage['year'] - 3561)
                and sample['original_slot75_registry'] == [r for r in world['prototype_registry'] if r['slot'] == 75]
                and sample['observed_gaian_scout_and_skybase'] == scouts
                and (scout['prototype_id'], scout['x'], scout['y']) == (74, 4, 38)
                and sample['actor_count_by_player'] == [14, 2034, 0, 0, 0, 0, 0]
                and sample['total'] == 2048, 'Original production calendar or actor scope differs')
        player = native['players'][0]
        design, = sample['original_slot75_registry']
        require((design['flags'], design['prototyped']) == (5, True),
                'Original settled prototype readback differs')
        require((player['research_target'], player['research_accumulated']) ==
                (58, 24 + 12 * (stage['year'] - 3561)), 'Original settled Gaian research differs')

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
                and original['native_reserves'] == native['all_faction_reserves'] == after['measurement']['faction_energy']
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

    if turn == 1470:
        recession = event_for('hercules-receded.measured-control')
        m = recession['measurement']
        require(m['actual_pending_year'] - m['paired_earlier_observed_notice_year'] == m['elapsed_actual_notice_years'] == 20
                and m['previous_notice_year'] == 3490 and m['observed_native_turn'] == 1470
                and indexed[2400]['action'] == 'decision-required'
                and (indexed[2401]['native_year'], indexed[2401]['point']) == (3570, m['original_ack']),
                'Original Hercules recession chronology differs')
        recession['paint'] = [row(f'line-{i}', g['text'], g['bounds'])
                              for i, g in enumerate(m['actual_rendered_notice_lines'])]
        recession['paint'].append(row('ok', 'OK', m['observed_control']))
        checked_click_inside(indexed[2401]['point'], m['observed_control'])
        recession['acknowledgment'] = indexed[2401]
        recession['input'] = frame_match(indexed, {'sha256': m['current_frame_sha256']}, m['original_ack'], 3570, 2401)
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
