"""Normalize the owner-typed original Crossfire T1390–T1400 continuation."""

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

TYPED_SHA = '9055f663c0bbdc34208c9d7a95744cc5cf8e7119c60d312c27788003159d7260'
TYPED_BYTES = 4151599
PRIOR_SHA = '4c0fae3ef1551238bbd45f9921872ca31f201782652485e933c9804023310d56'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '0370817091b50a3fecebef34a8662c6803b1ab17265b38acbd3247ad13f587ab'
SAVE_SHA = 'a67ef6ef8eb211041770cfb1d5db60be89a0242e306290b1ad62f49ed18c8710'
SAVE_RECEIPT_SHA = '4ca4bc5bef099fff48aa6c2b71d6920d291abbdeb93f4148b205d06ad6d36f65'
FINAL_SHA = 'f1948f964abdc122bc4c53fe03fd5a0699e3a0210b886f982798b8b7683bf391'
EPOCH = 'recovery'
YEARS = tuple(range(3491, 3502))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'f90979326c2ede591adcbeb3e947d6dfc381e1420b3248065b8209ebf4b679f7',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1890,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3501,
 'last_native_turn': 1401,
 'prior_files_unchanged': 145,
 'confirmed_original_action': 1737,
 'save_sha256': 'a67ef6ef8eb211041770cfb1d5db60be89a0242e306290b1ad62f49ed18c8710',
 'strict_world_sha256': 'f1948f964abdc122bc4c53fe03fd5a0699e3a0210b886f982798b8b7683bf391',
 'original_actor_counts': [2048,
                           2047,
                           2048,
                           2048,
                           1925,
                           1925,
                           1925,
                           1952,
                           1986,
                           2004,
                           2039],
 'original_nessus_launch_notices': 20,
 'original_my3494_nessus_painted_total': 0,
 'original_my3495_hive_nessus_painted_count': 20,
 'original_graviton_choice_action': 1705,
 'first_observed_gaian_design74': {'year': 3501, 'tile': [4, 38], 'slot': 2038},
 'recovered_cadence_saves': 20,
 'recovered_ordinary_turns': 194}
SOURCE = {'archive_sha': '3a3d54c368ba1073c064255859279fbc072c234af5795a944812eba15b98f69c',
 'manifest_sha': '7a037875cf8d258f5f24c3af9b113f9afb67d055553dcf8dbee06aecc92d0914',
 'timeline_sha': '2b4d7a9355c4c0f19400c5840ea18c986c7376b38b0a2483c1a70245573f15a0'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1534, 1738))
            and Counter(e['action'] for e in entries) ==
                {'click': 101, 'decision-required': 82, 'turn-complete': 10, 'settled': 10, 'key': 1},
            'Original continuation journal inventory differs')
    for entry in entries:
        require(set(entry) == ORDINARY[entry['action']] | {'index', 'action'}, 'Unexpected typed action field')
        if 'point' in entry:
            position(entry['point'])
        if entry['action'] == 'click':
            checked_ref(entry['actual_frame'])
    require([(r['year'], r['point']) for r in entries if r['action'] == 'turn-complete'] ==
                [(year, [890, 584]) for year in YEARS[:-1]]
            and [(r['year'], r['completed']) for r in entries if r['action'] == 'settled'] ==
                [(year, year - 2101) for year in YEARS[1:]]
            and [(r['index'], r['key'], r['native_year']) for r in entries if r['action'] == 'key'] ==
                [(1735, 'ctrl+s', 3501)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            'c148b04eb0b7f48560cbef38d71e56c13deb06a942873d4e7cd0ae1428d91e42',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3491' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1527
            and prior['original_journal'][-1]['index'] == 1527
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1390 save seam differs')
    for ref in typed['previous_anchor'].values():
        checked_ref(ref)
    route, worlds = [], {}
    previous = None
    for year, w in zip(YEARS, typed['worlds'], strict=True):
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
                    'Original overlapped MY3491 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [21])] if year == 3497 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    workshop_actions = typed['same_year_pre_graviton_actions']
    episodes = project_events(typed['special_events'], journal, route, worlds, workshop_actions)
    design74 = project_design74(route, worlds)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1527},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_pre_graviton_actions': workshop_actions,
                                         'design74_observation': design74, 'save_game': scheduled}}
    validate(doc)
    return doc


def project_measurements(markets, riots, journal):
    actions = {a['index']: a for a in journal}
    result = []
    riot_years = YEARS[1:]
    riot_by_year = dict(zip(riot_years, riots, strict=True))
    for year, market in zip(YEARS[1:], markets, strict=True):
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year == 3495), mid + 1)})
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


def project_market(samples, route, worlds):
    result = []
    require(set(samples) == {str(y) for y in YEARS}, 'Original Market settlement inventory differs')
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
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (1401, 3501, 1400, 333132, 1737, 145)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1400.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1737, [437, 512])
            and save['original_actual_point'] == action['point']
            and checked_ref(save['actual_before_frame']) == action['actual_frame']
            and checked_ref(save['observed_named_frame']) == save['actual_before_frame'],
            'Original actual or named Save Game provenance differs')
    paint = controls(save['original_controls'])
    rgb = save['region_rgb_sha256']
    require(set(rgb) == {e['id'] for e in paint} == {'ok', 'ok-label', 'cancel', 'cancel-label'},
            'Original Save RGB region inventory differs')
    digest_fields(rgb, rgb.keys())
    button, = [e for e in paint if e['id'] == 'ok']
    checked_click_inside(action['point'], button['bounds'])
    paint.extend([row('filename-field', 'Save filename field', save['original_filename_field']),
                  row('filename-glyphs', 'TRACE1400.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3501', 'paint': paint}


def validate(doc):
    route, worlds, journal, audit = (doc[k] for k in ('route', 'worlds', 'original_journal', 'audit'))
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA}
            and audit['source'] == SOURCE and audit['source_verification'] == PROOF
            and [s['id'] for s in route] == [f'{EPOCH}:MY{y}' for y in YEARS]
            and {s['world'] for s in route} == worlds.keys(), 'Original normalized continuation scope differs')
    for year, stage in zip(YEARS, route, strict=True):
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
    require(checked_journal(stripped) == journal
            and doc['original_inputs'] == [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
            'Original normalized journal differs')
    measurements = audit['ui_measurements']
    def raw_notices(kind):
        return [{k: e[k] for k in ('source', 'measurement')} for e in measurements
                if e['id'].endswith(kind)]
    require(project_measurements(raw_notices(':market'), raw_notices(':civil-disorder'), journal)
            == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds) == market and route_copy == route,
            'Original Market witness differs')
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('measurement', 'source')} for e in episodes}
    require(project_events(raw_events, journal, route, worlds, audit['same_year_pre_graviton_actions']) == episodes,
            'Original special event projection differs')
    require(project_design74(route, worlds) == audit['design74_observation'], 'Original design-74 observation differs')
    check_progress(route, worlds)
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original normalized Save Game differs')


def serialize(typed_path, prior_path):
    typed = pinned_json(typed_path, TYPED_SHA, TYPED_BYTES)
    prior = pinned_json(prior_path, PRIOR_SHA)
    result = (json.dumps(project(typed, prior), ensure_ascii=True,
                         separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(result) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3491.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    stored = args.out.read_bytes()
    require(stored == result, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


def check_progress(route, worlds):
    for offset, (stage, stock) in enumerate(zip(route, (12, 14, 0, 2, 4, 6, 8, 10, 12, 14, 0), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (21, 275 + 11 * offset) if offset < 6 else (23, 6 + 11 * (offset - 6))
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')

ACTOR_COUNTS = (2048, 2047, 2048, 2048, 1925, 1925, 1925, 1952, 1986, 2004, 2039)
SPECIAL_SHA = '90a17e3c1cf3215a47c9ce50f3816313611bec4a4782cf0c9f114902a32ecf3d'


def normalized_snapshot(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    turn = native['turn']
    gaia = 14 if turn == 1401 else 13
    total = ACTOR_COUNTS[turn - 1391]
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: gaia, 2: total - gaia}
            and len(registry) == len(w['prototype_registry']) == 186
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


def project_design74(route, worlds):
    def actors(stage):
        return [a for a in worlds[stage['world']]['native']['units']
                if (a['owner'], a['prototype_id']) == (1, 74)]

    require(all(not actors(stage) for stage in route[:-1]), 'Earlier settled design-74 census differs')
    before, after = route[-2:]
    actor, = actors(after)
    require(tuple(actor[k] for k in ('runtime_id', 'x', 'y', 'order_code', 'movement_spent', 'damage')) ==
            (2038, 4, 38, 0, 0, 0), 'Original first sampled design-74 actor differs')
    return {'before_stage': before['id'], 'after_stage': after['id'],
            'before_queue': oak_queue(worlds[before['world']]), 'after_queue': oak_queue(worlds[after['world']]),
            'before_count': 0, 'after_count': 1, 'actor': actor}


def omit_glyph_masks(value):
    if isinstance(value, dict):
        return {key: omit_glyph_masks(item) for key, item in value.items() if key != 'mask'}
    if isinstance(value, list):
        return [omit_glyph_masks(item) for item in value]
    return value


def project_events(raw, journal, route, worlds, workshop_actions):
    raw = omit_glyph_masks(raw)
    canonical = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    require(len(raw) == 69 and sha256(canonical).hexdigest() == SPECIAL_SHA, 'Original special event evidence differs')
    events = {name: raw[name] | {'source_id': name, 'epoch': EPOCH} for name in sorted(raw)}
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}

    def event_for(suffix):
        event, = [e for name, e in events.items() if name.endswith(suffix)]
        return event

    def snapshot(year):
        return worlds[stages[year]['world']]

    def match_record(actual):
        return all(actual[k] == actions[actual['index']][k] for k in ('index', 'action', 'point', 'native_year'))

    def paint_lines(lines):
        return [row(f'line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]

    for event in events.values():
        checked_ref(event['source'])
        event['year'] = int(event['source_id'][11:15])

    workshop = event_for('baseline-and-exact-cancel')
    m = workshop['measurement']
    require(workshop_actions == [{k: v for k, v in a.items() if k != 'screen'} for a in m['original_actions']]
            and [a['index'] for a in workshop_actions] == list(range(1528, 1534))
            and m['original_before_world']['sha256'] == stages[3491]['source']['checkpoint_sha256']
            and m['original_end_world']['sha256'] == m['terminal_original_world_sha256']
            and m['same_world_after_cancel'] is True
            and m['human_technology_owned'] == snapshot(3491)['native']['players'][0]['owned_tech_ids']
            and 21 not in m['human_technology_owned'] and len(snapshot(3491)['prototype_registry']) == 186
            and m['vacant_chassis_card']['label'] is None, 'Original pre-Graviton Workshop scope differs')
    workshop['separate_input_scope'] = True
    workshop['paint'] = [row('vacant-chassis', 'Unlabelled chassis location',
                             m['vacant_chassis_card']['painted_bounds'])]

    strike = event_for('strike.measured-control')
    zero_audit = event_for('notice-and-same-year-satellite-verification')['measurement']
    m = strike['measurement']
    require(match_record(zero_audit['original_actual_notice_ack'])
            and zero_audit['original_actual_notice_ack']['index'] == 1552
            and m['earlier_strict_world']['sha256'] == stages[3493]['source']['checkpoint_sha256'],
            'Original Nessus strike source or acknowledgment differs')
    strike['paint'] = paint_lines(m['visual_lines']) + [row('ok', 'OK', m['original_ok_bounds'])]
    strike['acknowledgment'] = actions[1552]
    strike['input'] = frame_match(actions, m['original_notice_frame'], m['next_actual_original_input'], 3494, 1552)

    relaunch = event_for('relaunch-series-and-survey')['measurement']
    for suffix, readings, report_actions in (
        ('asteroid-satellite-report.measured-report', ['0'] * 7, zero_audit['original_actual_report_actions']),
        ('relaunch-satellite-report.measured-report', ['0', '20', *(['0'] * 5)], relaunch['actual_report_actions']),
    ):
        report = event_for(suffix)
        m = report['measurement']
        require([r['owner'] for r in m['rows']] == list(range(1, 8)) and all(len(r['cells']) == 5 for r in m['rows'])
                and [next(c['painted_value'] for c in r['cells'] if c['column'] == 'Nessus Mining Station')
                     for r in m['rows']] == readings and all(match_record(a) for a in report_actions),
                'Original painted report census or journal differs')
        report['paint'] = paint_lines([m['original_title']])
        report['paint'].extend(row(c['role'], c['glyph']['text'], c['painted_bounds']) for c in m['controls'])
        report['paint'].extend(row(f"counter-{r['owner']}-{i}", c['painted_value'], c['bounds'])
                               for r in m['rows'] for i, c in enumerate(r['cells']))
        report['input'] = frame_match(actions, m['original_frame'], m['next_measured_original_input'],
                                      m['year'], report_actions[-1]['index'])

    orbital_events = [e for name, e in events.items() if '-orbital-build-' in name]
    require(len(orbital_events) == 58, 'Original orbital notice inventory differs')
    by_source = {}
    for event in orbital_events:
        m = event['measurement']
        year, slot = m['year'], m['native_slot']
        index = int(event['source_id'].split('-orbital-build-')[1].split('.')[0]) + 1
        require(m['previous_sha256'] == stages[year - 1]['source']['checkpoint_sha256']
                and m['prior_queue'] == snapshot(year - 1)['queues'][slot]
                and (m['pending_queue']['base_slot'], m['pending_queue']['tile'], m['pending_queue']['project']) ==
                    (slot, m['original_tile'], m['project'])
                and actions[index - 1]['action'] == 'decision-required', 'Original orbital notice or queue differs')
        event['paint'] = paint_lines([m['original_title'], m['original_notice']]) + [
            row('ok', 'OK', m['original_ok_bounds'])]
        event['input'] = frame_match(actions, {'sha256': m['original_frame_sha256']},
                                     m['next_measured_point'], m['actual_original_native_turn'] + 2100, index)
        by_source[event['source']['sha256']] = event
    notices = relaunch['original_relaunch_notices']
    require(len(notices) == relaunch['counted_genuine_original_mining_notices'] == 20
            and len({tuple(n['tile']) for n in notices}) == len({n['original_action']['index'] for n in notices}) == 20
            and all(match_record(n['original_action']) and n['observed_queues'][-1]['project'] == -66 for n in notices)
            and relaunch['original_hive_mining_painted_counts'] == [0, 20]
            and relaunch['strict_after_relaunch_world']['sha256'] == stages[3495]['source']['checkpoint_sha256'],
            'Original Nessus rebuilding series differs')
    # The first notice is represented by its typed series row, with its own source receipt.
    for n in notices[1:]:
        event = by_source[n['source']['sha256']]
        require(event['measurement']['original_tile'] == n['tile']
                and event['measurement']['pending_queue'] == n['observed_queues'][-1]
                and event['input']['index'] == n['original_action']['index'],
                'Original Nessus series site/notice mismatch')

    award = event_for('award.native-and-unlock')
    cards = event_for('surface.actual-cards')
    selection = event_for('surface.actual-route')['measurement']
    chosen = event_for('award-and-applied-gravitonics-choice')['measurement']
    am, cm = award['measurement'], cards['measurement']
    prior, current = [snapshot(y)['native']['players'][0] for y in (3496, 3497)]
    require(am['original_sources'][0]['sha256'] == stages[3496]['source']['checkpoint_sha256']
            and (prior['research_target'], prior['research_accumulated']) == (21, 330)
            and 21 not in prior['owned_tech_ids'] and 21 in current['owned_tech_ids']
            and (current['research_target'], current['research_accumulated']) == (23, 6)
            and am['observed_labs'] == [330, 335] and am['observed_targets'] == [21, -1]
            and chosen['actual_native_labs'] == [335, 6] and chosen['actual_native_targets'] == [-1, 23]
            and [r['native_id'] for r in selection['original_research_choices']] == [23, 58, 76]
            and [r['geometry'] for r in selection['original_research_choices']] == cm['first_card_row']
            and match_record(chosen['original_actual_award_ack'])
            and match_record(chosen['actual_original_chooser_input']),
            'Original Graviton award or Applied Gravitonics selection differs')
    award['paint'] = paint_lines([am['headline'], am['title'], *am['painted_unlocks']])
    award['paint'].append(row('ok', 'OK', am['original_ok_bounds']))
    award['input'] = frame_match(actions, am['original_sources'][2], [512, 658], 3497, 1704)
    cards['paint'] = [row('caption', cm['caption']['painted_label'], cm['caption']['bounds'])]
    for card in cm['first_card_row']:
        name = f"card-{card['column']}"
        cards['paint'].append(row(name, ' '.join(x['painted_label'] for x in card['title_rows']), card['card_bounds']))
        cards['paint'].extend(row(f'{name}-label-{i}', g['painted_label'], g['bounds'])
                              for i, g in enumerate(card['title_rows']))
    checked_click_inside([190, 205], selection['selected_original_card']['geometry']['card_bounds'])
    cards['input'] = frame_match(actions, {'sha256': cm['frame_sha256']}, [190, 205], 3497, 1705)
    require(award['input'] is not None and cards['input'] is not None, 'Original research frame differs')

    census = event_for('nessus-and-original-actor-census')['measurement']
    for s, claim in zip(route, census['calendar'], strict=True):
        native = snapshot(s['year'])['native']
        owners = claim['owner_ids']
        require((claim['year'], claim['native_turn'], claim['original_checkpoint']['sha256']) ==
                (s['year'], s['native']['turn'], s['source']['checkpoint_sha256'])
                and owners == list(range(1, 8))
                and claim['actors'] == [sum(a['owner'] == owner for a in native['units']) for owner in owners]
                and claim['cities'] == [sum(b['owner'] == owner for b in native['bases']) for owner in owners]
                and claim['total_units'] == len(native['units']) and claim['total_bases'] == len(native['bases']),
                'Original independent census differs')
    return list(events.values())


if __name__ == '__main__':
    main()
