"""Normalize the owner-typed original Crossfire T1240–T1250 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.my3341_dual_workshop_extract import DESIGN, validate as validate_workshop
from state_trace.post_retirement_t980_extract import validate_workers
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, locations, pinned_json, position,
)

TYPED_SHA = '30bd13f5ac42dd5b95442765aee9bf5df5f558a2d86e3f1d242f6dba9b457c95'
TYPED_BYTES = 4438639
PRIOR_SHA = '1c4570edf6430efb1f7583cd3b2261e3237bd3ebe0b1ec985f4957fda9a0173b'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'df7960799c1bcaa64ba5b1913cbe6599f731d58e37e29009e55eae8f3a09f857'
SAVE_SHA = '746300de3ed76e12358e6403cbb7c37d77eaa5e5f6f82dcbe4ede1ca4ded75ff'
SAVE_RECEIPT_SHA = '77c8e0cb5338d9fcaef7692f9fcfcc5f4bb9f22aae0824dc99820d659f173a0f'
FINAL_SHA = '885d3c128f6f1d191222b359e32e9cf8589cb552a049b1f97b524e4bac2ed83d'
WORKSHOP_SHA = 'fc885a45bad633337602fef0996494833b1c809c6c9b73c696de3203f8fa2c7c'
EPOCH = 'recovery'
YEARS = tuple(range(3341, 3352))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'confirmed_original_action': 374,
 'exact_prior_seal': '4a94b61624f518dcf90bfc81467038b99995b78bad343d5c2babb31c21063420',
 'last_native_turn': 1251,
 'last_year': 3351,
 'oak_first_dual_rollover': 3347,
 'ordinary_turns': 10,
 'prior_files_unchanged': 130,
 'same_recovery_runtime_epoch': True,
 'save_sha256': '746300de3ed76e12358e6403cbb7c37d77eaa5e5f6f82dcbe4ede1ca4ded75ff',
 'sealed_sources': 624,
 'strict_settled_worlds': 11,
 'strict_world_sha256': '885d3c128f6f1d191222b359e32e9cf8589cb552a049b1f97b524e4bac2ed83d'}
SOURCE = {'archive_sha': '3f583e60fcc54ae30115a526ad61ebe69f5cf789ad6aca36acefcd2e88499398',
 'manifest_sha': 'b7561e0989a98d43f8ac512b6529c784fa0aed542a31a0f9c87633e91ce3389a',
 'timeline_sha': '5e6f7868fcf3ec091ae061af535872155dd57652314e3de5c70fbb6af2642539'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(302, 375))
            and Counter(e['action'] for e in entries) ==
                {'click': 31, 'decision-required': 21, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(372, 'ctrl+s', 3351)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def digest_fields(record, fields):
    require(all(SHA256.fullmatch(record[k]) for k in fields), 'Invalid original source digest')


def frame_match(actions, pin, point, year, expected):
    digest_fields(pin, ('sha256',))
    action = actions.get(expected)
    if action is None or action.get('actual_frame', {}).get('sha256') != pin['sha256']:
        return None
    require(action['action'] == 'click' and action['native_year'] == year and action['point'] == point,
            'Original matching frame has inconsistent click metadata')
    return {'epoch': EPOCH, 'index': action['index'], 'before_frame': action['actual_frame']}


def normalized_world(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: 13, 2: 2035}
            and len(registry) == len(w['prototype_registry']) == (185 if native['turn'] == 1241 else 186)
            and [r for r in w['prototype_registry'] if r['slot'] == 74] == ([] if native['turn'] == 1241 else [DESIGN])
            and all(a['prototype_id'] in registry for a in native['units'])
            and len(w['queues']) == 37 and set(w['diplomacy']['relationships']) == {f'player:{i}' for i in range(1, 8)}
            and w['native_world_tile_count'] == 1600 and SHA256.fullmatch(w['native_world_tiles_typed_sha256']),
            'Original settled native roster, registry or terrain provenance differs')
    for base, queue in zip(native['bases'], w['queues'], strict=True):
        require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
                (base['runtime_id'], base['owner'], [base['x'], base['y']], base['project_id'], base['raw_minerals'])
                and isinstance(queue['waiting'], list), 'Original native queue differs')
    return {'native': native, 'queues': w['queues'], 'prototype_registry': w['prototype_registry'],
            'relationships': w['diplomacy']['relationships'], 'entity_locations': locations(native),
            'tile_grid_sha256': w['native_world_tiles_typed_sha256']}


def project(typed, prior, workshop):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '010df676477a12e4934c118858ff355d2708533302be3466c95943199f635184',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3341' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 277
            and prior['original_journal'][-1]['index'] == 277
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1240 save seam differs')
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
        world = normalized_world(w)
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
                    'Original overlapped MY3341 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and all(not e['acquired'] for e in changes.values()),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    extension = check_workshop_seam(typed['same_year_workshop_extension'], workshop, anchor, worlds, journal, prior)
    rollover = project_rollover(typed['special_events'], journal, route, worlds, notices)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA,
                                                                     'workshop_archive_sha256': WORKSHOP_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 277},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'same_year_workshop_extension': extension, 'oak_rollover': rollover, 'save_game': scheduled}}
    validate(doc)
    return doc


def project_measurements(markets, riots, journal):
    actions = {a['index']: a for a in journal}
    result = []
    for year, market, riot in zip(YEARS[1:], markets, riots, strict=True):
        m, r = market['measurement'], riot['measurement']
        mid, rid = m['original_pending_action'], r['original_pending_action']
        require(m['native_pending'] == r['native_pending'] == year - 2100 and mid < rid
                and all(actions[idx]['action'] == 'decision-required' for idx in (mid, rid))
                and m['measured_ok_bounds'] == OK and m['next_original_point'] == [511, 432]
                and r['controls'] == [[511, 452], [675, 482]]
                and r['exact_paint_region'] == [175, 255, 843, 497], 'Original notice scope differs')
        for receipt, keys in ((market, ('measured_paint', 'exact_calibration', 'world')),
                              (riot, ('before', 'before_world', 'selected_paint', 'selected_world',
                                      'focus_calibration', 'expected_offer_calibration'))):
            checked_ref(receipt['source'])
            for k in keys:
                digest_fields(receipt['measurement'][k], ('sha256',))
        glyph = m['painted_deadline']
        paint = [row('deadline', glyph['text'], glyph['bounds']), row('ok', 'OK', OK)]
        region = row('dialog-region', 'Measured Civil Disorder region', r['exact_paint_region'])
        result.extend([
            market | {'id': f'{EPOCH}:MY{year}:market', 'epoch': EPOCH, 'year': year, 'paint': paint,
                      'input': frame_match(actions, m['measured_paint'], [511, 432], year, mid + 1)},
            riot | {'id': f'{EPOCH}:MY{year}:civil-disorder', 'epoch': EPOCH, 'year': year, 'phases': [
                {'id': 'offer', 'paint': [region], 'input': frame_match(actions, r['before'], [511, 452], year, rid + 1)},
                {'id': 'proceed-focused', 'paint': [region],
                 'input': frame_match(actions, r['selected_paint'], [675, 482], year, rid + 2)},
            ]},
        ])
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
            (1251, 3351, 1250, 333600, 374, 130)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1250.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 374, [437, 512])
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
                  row('filename-glyphs', 'TRACE1250.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3351', 'paint': paint}


def validate(doc):
    route, worlds, journal, audit = (doc[k] for k in ('route', 'worlds', 'original_journal', 'audit'))
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA,
                                                                     'workshop_archive_sha256': WORKSHOP_SHA}
            and audit['source'] == SOURCE and audit['source_verification'] == PROOF
            and [s['id'] for s in route] == [f'{EPOCH}:MY{y}' for y in YEARS]
            and {s['world'] for s in route} | {audit['same_year_workshop_extension']['post_queue_stage']['world']} == worlds.keys(), 'Original normalized continuation scope differs')
    for year, stage in zip(YEARS, route, strict=True):
        world = worlds[stage['world']]
        native = world['native']
        require(stage['epoch'] == EPOCH and stage['year'] == year
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and normalized_world({'native': native, 'queues': world['queues'],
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
    raw = [{k: e[k] for k in ('source', 'measurement')} for e in measurements]
    require(project_measurements(raw[::2], raw[1::2], journal) == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds) == market and route_copy == route,
            'Original Market witness differs')
    extension = audit['same_year_workshop_extension']
    post = extension['post_queue_stage']
    require(extension['archive_sha256'] == WORKSHOP_SHA
            and extension['original_post_queue_state'] == post['source_receipt']
            and extension['after_save_last_original_ordinal'] == 301
            and extension['first_follow_on_turn_action'] == journal[0]['index'] == 302
            and post['world'] != route[0]['world'] and post['year'] == route[0]['year'] == 3341
            and world_hash(worlds[post['world']]) == post['world']
            and oak_queue(worlds[post['world']])['project'] == 74,
            'Original normalized same-year extension seam differs')
    rollover = audit['oak_rollover']
    raw_event = {rollover['source_id']: {k: rollover[k] for k in ('source', 'measurement')}}
    require(project_rollover(raw_event, journal, route, worlds, measurements) == rollover,
            'Original normalized Oak rollover differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original normalized Save Game differs')


def serialize(typed_path, prior_path, workshop_path):
    typed = pinned_json(typed_path, TYPED_SHA, TYPED_BYTES)
    prior = pinned_json(prior_path, PRIOR_SHA)
    workshop = pinned_json(workshop_path, WORKSHOP_SHA)
    result = (json.dumps(project(typed, prior, workshop), ensure_ascii=True,
                         separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(result) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3341.json')
    parser.add_argument('--workshop-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3341-dual-workshop-and-oak.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive, args.workshop_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    print(sha256(result).hexdigest())


def oak_queue(world):
    queue, = [q for q in world['queues'] if q['owner'] == 1 and q['tile'] == [4, 38]]
    require(queue['base_slot'] == 36 and queue['waiting'] == [], 'Original Oak slot or waiting queue differs')
    return queue


def check_workshop_seam(ext, workshop, anchor, worlds, journal, prior):
    validate_workshop(workshop)
    pre, post = workshop['route']
    world = workshop['worlds'][post['world']]
    historical_inputs = workshop['original_inputs']
    previous_save = prior['audit']['save_game']
    require(pre == anchor
            and workshop['audit']['prior'] == {'milestone_save_sha256': previous_save['sha256'],
                                                'receipt_sha256': previous_save['receipt']['sha256'],
                                                'checkpoint_sha256': anchor['source']['checkpoint_sha256']}
            and ext['already_frozen_normalized_sha256'] == WORKSHOP_SHA
            and checked_ref(ext['original_post_queue_state']) == post['source_receipt']
            and all(ext[k] == world[k] for k in ('native', 'queues', 'prototype_registry'))
            and post['epoch'] == EPOCH and post['native']['turn'] == 1241
            and [e['index'] for e in historical_inputs] == list(range(278, 302))
            and all(e['epoch'] == EPOCH and e['native_year'] == 3341 for e in historical_inputs)
            and ext['after_save_last_original_ordinal'] == historical_inputs[-1]['index'] == 301
            and ext['first_follow_on_turn_action'] == 302
            and journal[0] == {'index': 302, 'year': 3341, 'point': [890, 584],
                               'action': 'turn-complete', 'epoch': EPOCH}
            and (oak_queue(world)['project'], oak_queue(world)['minerals']) == (74, 5)
            and (oak_queue(workshop['worlds'][pre['world']])['project'],
                 oak_queue(workshop['worlds'][pre['world']])['minerals']) == (72, 5),
            'Original same-year open, post-queue world or first ordinary input differs')
    worlds[post['world']] = world
    return {'archive_sha256': WORKSHOP_SHA, 'strict_pre_workshop_stage': pre['id'],
            'post_queue_stage': post, 'original_post_queue_state': ext['original_post_queue_state'],
            'historical_input_range': [278, 301], 'after_save_last_original_ordinal': 301,
            'first_follow_on_turn_action': 302}


ROLLOVER = 'campaign-my3347-recovered-dual-oak-first-mineral-rollover'
OAK_STOCKS = (5, 7, 9, 11, 13, 15, 1, 3, 5, 7, 9)


def project_rollover(raw, journal, route, worlds, notices):
    require(set(raw) == {ROLLOVER}, 'Original Oak rollover inventory differs')
    receipt = raw[ROLLOVER]
    checked_ref(receipt['source'])
    data = receipt['measurement']
    phases = data['actual_stages']
    require(len(phases) == 5 and data['queue_stayed_at_design74'] is True
            and data['whole_roster_observed_each_stage'] is True
            and data['observed_gaian_authored_actor_present'] is False
            and data['observed_mineral_change'] == 14, 'Original Oak rollover scope differs')
    for stage, stock in zip(route, OAK_STOCKS, strict=True):
        world = worlds[stage['world']]
        queue = oak_queue(world)
        require((queue['project'], queue['minerals']) == (72 if stage['year'] == 3341 else 74, stock)
                and all((a['owner'], a['prototype_id']) != (1, 74) for a in world['native']['units']),
                'Original strict Gaian design census or Oak stock differs')

    market, riot = [e for e in notices if e['year'] == 3347]
    m, r = market['measurement'], riot['measurement']
    previous = route[5]
    settled = route[6]
    refs = [
        ({'name': 'my3346.private.json', 'sha256': previous['source']['checkpoint_sha256']},
         {'name': 'my3346-map.png', 'sha256': previous['source']['frame_sha256']}, 1246, 0, 15),
        (m['world'], m['measured_paint'], 1246, 1, 15),
        (r['before_world'], r['before'], 1247, 1, 15),
        (r['selected_world'], r['selected_paint'], 1247, 1, 15),
        ({'name': 'my3347.private.json', 'sha256': settled['source']['checkpoint_sha256']},
         {'name': 'my3347-map.png', 'sha256': settled['source']['frame_sha256']}, 1247, 0, 1),
    ]
    for phase, (checkpoint, frame, clock, modal, stock) in zip(phases, refs, strict=True):
        require((phase['checkpoint'], phase['sha256'], phase['stage_frame'], phase['frame_sha256'],
                 phase['observed_native_turn'], phase['observed_modal']) ==
                (checkpoint['name'], checkpoint['sha256'], frame['name'], frame['sha256'], clock, modal)
                and phase['observed_city'] == {'base_slot': 36, 'owner': 1, 'tile': [4, 38],
                                               'project': 74, 'waiting': [], 'minerals': stock}
                and phase['all_native_actor_count'] == 2048 and phase['gaian_slot74_actor_count'] == 0,
                'Original Oak rollover world, frame, clock or census differs')
    actions = {a['index']: a for a in journal}
    click, settle = actions[342], actions[343]
    raw_click = data['last_original_input']
    require(all(raw_click[k] == click[k] for k in ('index', 'action', 'point', 'native_year'))
            and click['point'] == [675, 482] and raw_click['screen'] == 'action-0342'
            and click['actual_frame']['sha256'] == phases[3]['frame_sha256']
            and {k: v for k, v in settle.items() if k != 'epoch'} == data['subsequent_settlement']
            and r['controls'][1] == click['point'], 'Original rollover action-to-settlement differs')
    last = worlds[route[-1]['world']]['native']['players'][0]
    hive = route[-1]['market_witness']
    require((last['research_target'], last['research_accumulated']) == (79, 198)
            and hive['faction_energy']['player:2'] == 63569
            and hive['faction_market_native_fields']['player:2'] == {'deadline_turn': 1270, 'stake': 1701},
            'Original final research or market endpoint differs')
    return receipt | {'source_id': ROLLOVER, 'epoch': EPOCH,
                      'input': {'epoch': EPOCH, 'index': 342, 'before_frame': click['actual_frame']},
                      'settled_stage': settled['id']}


if __name__ == '__main__':
    main()
