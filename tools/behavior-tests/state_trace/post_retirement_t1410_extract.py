"""Normalize the owner-typed original Crossfire T1400–T1410 continuation."""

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

TYPED_SHA = '6b8912ec12a870fdb27de6ee0f508f1306f4efb2072c95ff6e6fe5b5a64d240a'
TYPED_BYTES = 4500423
PRIOR_SHA = '14f0a42e5105b0b4bd27d2e9c11dd542972a9f870af9eebe30b4916170afc8fe'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'a67ef6ef8eb211041770cfb1d5db60be89a0242e306290b1ad62f49ed18c8710'
SAVE_SHA = 'e4e1798ed4c5f7b502e765d4ccd8c3d1fddb76a67d4e558b6120d9eae70b9163'
SAVE_RECEIPT_SHA = '5542b6e0500a48dcc61173e20eb1d45ace199ec9213315e563d1d7e7505e6f2e'
FINAL_SHA = '4538ed390f8872649b4c101f0959e7157368c3dd4c7a16b41a4f0dba16b5890d'
EPOCH = 'recovery'
YEARS = tuple(range(3501, 3512))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': '3a3d54c368ba1073c064255859279fbc072c234af5795a944812eba15b98f69c',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1604,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3511,
 'last_native_turn': 1411,
 'prior_files_unchanged': 146,
 'confirmed_original_action': 1834,
 'save_sha256': 'e4e1798ed4c5f7b502e765d4ccd8c3d1fddb76a67d4e558b6120d9eae70b9163',
 'strict_world_sha256': '4538ed390f8872649b4c101f0959e7157368c3dd4c7a16b41a4f0dba16b5890d',
 'original_actor_counts': [2039,
                           2047,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048],
 'original_gravship_registration': 1750,
 'original_capital_queue_confirm': 1758,
 'original_scout_confirmed_home': 36,
 'recovered_cadence_saves': 21,
 'recovered_ordinary_turns': 204}
SOURCE = {'archive_sha': '7655149fa67093f840ef8e8782837b4a802510f27f897f369e6cadacc66816e2',
 'manifest_sha': '7eeb570141dae762ee6b3719d7bd2c2d044fc70aeea44ab322f78c770118c512',
 'timeline_sha': '6e5e0b1cb8a693e2d7c0a0e7ba787998d4ee59d8f9a1802f1df7013105a0f320'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1760, 1835))
            and Counter(e['action'] for e in entries) ==
                {'click': 32, 'decision-required': 22, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(1832, 'ctrl+s', 3511)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '9a56c02c3ac35ded3954739e5641d7de8ce47d4669c846fface0de9749e11327',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3501' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1737
            and prior['original_journal'][-1]['index'] == 1737
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333132, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1400 save seam differs')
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
                    'Original overlapped MY3501 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == [],
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    bridge = typed['same_year_gravship_extension']
    scout = next(e for e in prior['audit']['episodes'] if e['source_id'].endswith('baseline-and-exact-cancel'))
    award = next(e for e in prior['audit']['episodes'] if e['source_id'].endswith('award.native-and-unlock'))
    registration = next(e['measurement'] for name, e in typed['special_events'].items()
                        if name.endswith('registered-gravship-and-capital-queue'))
    require(registration['source_prior_graviton_context']['sha256'] == scout['source']['sha256']
            and registration['empty_chassis_card'] == scout['measurement']['vacant_chassis_card']
            and registration['original_award']['sha256'] == award['source']['sha256']
            and registration['original_protected_save']['sha256'] == prior['audit']['save_game']['receipt']['sha256']
            and prior['audit']['design74_observation']['actor'] in worlds[route[0]['world']]['native']['units'],
            'Frozen original Workshop, award or Scout context differs')
    episodes = project_events(typed['special_events'], journal, route, worlds, bridge)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1737},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_gravship_extension': bridge, 'save_game': scheduled}}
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
            (1411, 3511, 1410, 333600, 1834, 146)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1410.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1834, [437, 512])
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
                  row('filename-glyphs', 'TRACE1410.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3511', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds, audit['same_year_gravship_extension']) == episodes,
            'Original special event projection differs')
    check_progress(route, worlds)
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == 326438
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 1762, 'deadline_turn': 1430},
            'Original terminal Hive Market readback differs')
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3501.json')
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
    for offset, (stage, stock) in enumerate(zip(route, tuple(range(11)), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (23, 50 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')

ACTOR_COUNTS = (2039, 2047, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048)
SPECIAL_SHA = 'f10dbc802d412f4f18d57d40c1875c466e0beab59aee73ad70aab4adb8e48d62'


def normalized_snapshot(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    turn = native['turn']
    gaia = 14
    total = ACTOR_COUNTS[turn - 1401]
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: gaia, 2: total - gaia}
            and len(registry) == len(w['prototype_registry']) == (186 if turn == 1401 else 187)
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


def project_events(raw, journal, route, worlds, bridge):
    canonical = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    require(len(raw) == 5 and sha256(canonical).hexdigest() == SPECIAL_SHA, 'Original special event evidence differs')
    episodes = [raw[name] | {'source_id': name, 'epoch': EPOCH, 'year': int(name[11:15])} for name in sorted(raw)]
    for event in episodes:
        checked_ref(event['source'])
    history, home, registration, calendar, nessus = episodes
    hm, sm, gm, cm, nm = (event['measurement'] for event in episodes)
    anchor = worlds[route[0]['world']]
    actions = bridge['actions']
    require(actions == [{k: v for k, v in a.items() if k != 'screen'} for a in gm['actual_original_actions']]
            and [a['index'] for a in actions] == list(range(1738, 1760))
            and (bridge['after_save_last_original_ordinal'], bridge['first_follow_on_turn_action']) == (1759, 1760)
            and journal[0]['index'] == 1760
            and gm['original_live_first_checkpoint']['sha256'] == route[0]['source']['checkpoint_sha256']
            and bridge['original_post_queue_state'] == gm['actual_native_post_queue_map'],
            'Original post-Save Workshop or ordinary seam differs')
    require([a['point'] for a in actions[17:21]] == [[876, 98], [876, 98], [647, 123], [562, 515]]
            and actions[12]['point'] == [295, 499], 'Original picker or Apply inputs differ')

    initial, struts, gravship = (gm[k] for k in ('initial_matched_draft', 'actual_rover_with_struts_draft',
                                                 'actual_gravship_draft'))
    require(struts == initial | {'ability_flags': 1024}
            and gravship == initial | {'chassis_id': 7}
            and gm['empty_chassis_card']['painted_bounds'] == gm['after_chassis_card']['painted_bounds']
                == [459, 266, 564, 357]
            and gm['empty_chassis_card']['label'] is None
            and gm['after_chassis_card']['label'] == 'SRAVSHIP'
            and gm['same_original_faction_actor_tile_world'] is True
            and gm['oak_exactly_unchanged'] is True, 'Original Gravship draft or named world scope differs')
    registration['separate_input_scope'] = True
    card = gm['after_chassis_card']
    strut = gm['actual_antigrav_focus']
    registration['paint'] = [row('gravship-card', 'Gravship', card['painted_bounds']),
                             row('gravship-card-ocr', card['label'], card['label_ink']),
                             row('antigrav-struts', strut['label'], strut['bounds'])]

    old_capital, new_capital = gm['capital_before_after']
    bases = anchor['native']['bases'].copy()
    bases[35] = bases[35] | {'project_id': 75}
    queues = anchor['queues'].copy()
    queues[35] = new_capital
    require(old_capital == anchor['queues'][35]
            and new_capital == old_capital | {'project': 75}
            and (new_capital['owner'], new_capital['tile'], new_capital['minerals']) == (1, [0, 38], 0)
            and bridge['native'] == anchor['native'] | {'bases': bases} and bridge['queues'] == queues,
            'Original post-queue bridge changed another native field')
    design, = [r for r in bridge['prototype_registry'] if r['slot'] == 75]
    require([r for r in bridge['prototype_registry'] if r['slot'] != 75] == anchor['prototype_registry']
            and len(bridge['prototype_registry']) == 187
            and tuple(design[k] for k in ('name', 'chassis', 'weapon', 'armor', 'reactor', 'abilities', 'cost')) ==
                ('Quantum Skybase', 7, 9, 1, 3, 0, 6)
            and design['prototyped'] is False,
            'Original design registration or unchanged prior registry differs')

    receipts = hm['exact_original_after_registration_sources']
    require(len(receipts) == 161
            and [r['year'] for r in receipts] == list(range(3341, 3502))
            and all(not r['original_gaian_design74_actors'] for r in receipts[:-1])
            and receipts[-1]['original_gaian_design74_actors'] == [sm['initial_observed_actor']]
            and hm['source_first_birth_and_read_home_sha256'] == home['source']['sha256']
            and sm['direct_read_home_slots'] == [36, 36]
            and sm['initial_observed_actor'] in anchor['native']['units']
            and sm['queue_history'][-1] == oak_queue(anchor), 'Original first sampled Scout or home receipts differ')

    require(cm['source_workshop_queue']['sha256'] == registration['source']['sha256'],
            'Original production calendar bridge receipt differs')
    for offset, (sample, stage) in enumerate(zip(cm['member_calendar'], route, strict=True)):
        world = worlds[stage['world']]
        native = world['native']
        consistent = bridge if offset == 0 else world
        actors = [a for a in native['units'] if a['owner'] == 1 and a['prototype_id'] in (74, 75)]
        player = native['players'][0]
        require((sample['year'], sample['native_turn'], sample['ordinary_pre_action_checkpoint']['sha256']) ==
                (stage['year'], stage['native']['turn'], stage['source']['checkpoint_sha256'])
                and sample['source']['sha256'] ==
                    (bridge['original_post_queue_state']['sha256'] if offset == 0 else stage['source']['checkpoint_sha256'])
                and sample['capital_queue'] == consistent['queues'][35] == new_capital
                and sample['oak_queue'] == oak_queue(world)
                and sample['original_gravship_registry_record'] == design
                and design in consistent['prototype_registry']
                and sample['gaian_scout_and_skybase_actors'] == actors
                and all(a['prototype_id'] != 75 for a in actors)
                and sample['total'] == len(native['units'])
                and sample['gaian_research'] == {'target': player['research_target'], 'labs': player['research_accumulated']},
                'Original strict calendar, queue, registry or actor observation differs')

    indexed = {a['index']: a for a in journal}
    ack = indexed[1827]
    require(nm['original_pending_action']['index'] == 1826 and indexed[1826]['action'] == 'decision-required'
            and (ack['native_year'], ack['point']) == (3511, nm['next_actual_original_input'])
            and nm['original_sources'][-1]['sha256'] == route[-2]['source']['checkpoint_sha256'],
            'Original second Nessus notice chronology differs')
    nessus['paint'] = [row(f'line-{i}', glyph['text'], glyph['bounds'])
                       for i, glyph in enumerate(nm['actual_notice_text'])]
    nessus['paint'].append(row('ok', 'OK', nm['original_ok_bounds']))
    nessus['acknowledgment'] = ack
    nessus['input'] = frame_match(indexed, nm['original_sources'][0], ack['point'], 3511, 1827)
    return episodes


if __name__ == '__main__':
    main()
