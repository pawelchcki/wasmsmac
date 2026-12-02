"""Normalize the owner-typed original Crossfire T1290–T1300 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import normalized_world, oak_queue
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

TYPED_SHA = '615ac7112fa44bf21c826a6809c16f49783615e3e40c1cb16924d615645e9cfd'
TYPED_BYTES = 4082526
PRIOR_SHA = '44dde9e3148fd926a4d6b6c2e7855f4cd766b5444294ed3a50a74344a18cf1d5'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '8f18de1ccceab9854c585e9a51ee8dc6eb1ceba341778796d5c25489c44b0968'
SAVE_SHA = 'ef3893050712f09771f4bd95ca4ba34bc2a4654c2449baa42c3a5a9f9dc57593'
SAVE_RECEIPT_SHA = '5e1d1e54827995dcc3c316d6569d05c27efc60dd4b9522d3d96d015c24f8b14f'
FINAL_SHA = '6cdb8596874be1a9d06122735f2d20e0e9825c8c4a9713ccd4b2f0cc3575c6c0'
EPOCH = 'recovery'
YEARS = tuple(range(3391, 3402))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'cb2dd05891ec890558e00697776e8d869b81b2095e75daa96d5d76fbc3bd19f0',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 832,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3401,
 'last_native_turn': 1301,
 'prior_files_unchanged': 135,
 'confirmed_original_action': 779,
 'save_sha256': 'ef3893050712f09771f4bd95ca4ba34bc2a4654c2449baa42c3a5a9f9dc57593',
 'strict_world_sha256': '6cdb8596874be1a9d06122735f2d20e0e9825c8c4a9713ccd4b2f0cc3575c6c0',
 'hive_project_input': 707,
 'observed_hive_new_project_id': 84,
 'observed_hive_project_installed': True,
 'observed_hive_project_city_tile': [1, 3],
 'recovered_cadence_saves': 10,
 'recovered_ordinary_turns': 94}
SOURCE = {'archive_sha': 'fc67bc24201584ee29a490ce6c4e6d58dfcfb6a30dfe8446fac563513e44cd48',
 'manifest_sha': '004cfdc8c7fefbac6242ce58eb2447a169534d3937c685129bd7cc3fc8fbce43',
 'timeline_sha': '561a393f6103ba7d43067ae79789249037968b58427146d6e0ec4daba1eca990'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(705, 780))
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
                [(777, 'ctrl+s', 3401)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '9f511e3dd124cfc2a4813c92bac285fe05751cf0a6e2db5493f5fe10d662b5fe',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3391' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 704
            and prior['original_journal'][-1]['index'] == 704
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1290 save seam differs')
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
                    'Original overlapped MY3391 world, frame or epoch differs')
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
    events = typed['special_events']
    authorization = next(e for e in prior['audit']['episodes'] if e['source_id'] == AUTHORIZATION)
    require(events[AUTHORIZATION] == {k: authorization[k] for k in ('measurement', 'source')}
            and authorization['input']['index'] == 695
            and prior['route'][-2]['source']['checkpoint_sha256']
                == authorization['measurement']['source_previous_settled_sha256'],
            'Frozen original authorization differs')
    episodes = project_events(events, journal, route, worlds)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 704},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'save_game': scheduled}}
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
            (1301, 3401, 1300, 333600, 779, 135)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1300.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 779, [437, 512])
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
                  row('filename-glyphs', 'TRACE1300.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3401', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds) == episodes,
            'Original special event projection differs')
    check_progress(route, worlds, market)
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3391.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    stored = args.out.read_bytes()
    require(stored == result, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


def check_progress(route, worlds, markets):
    for offset, (stage, stock) in enumerate(zip(route, (9, 11, 13, 15, 1, 3, 5, 7, 9, 11, 13), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (41, 11 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 122182
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1320},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3391-recovered-hive-longevity-vaccine-authorized.measured-control': 'df2554d71567ac7fd4234fad589de9c7e90b3b5e19ebf46c4fd1f0eae7b06d35',
 'campaign-my3392-recovered-hive-longevity-vaccine-completed.measured-control': '719e5075a865a2f5a14953b2cd893f764beb751556a82ee900e8d3f5575b4bcc',
 'campaign-my3392-recovered-hive-longevity-vaccine-completed.native-secret-project': '749b66752a9852180ac39a3c35e902181ec0e7d64498a5c1d5652fdffef1326d',
 'campaign-my3392-recovered-hive-longevity-vaccine-authorization-through-settled': 'af8cfee975db5dd7b68720cb9cfc58e71963253e47e7097e37dc6ee4c2ec7883',
 'my3392.native-secret-project': 'cd964a7c43b0007bd7ca913879f3d0a13c35c6ba1c1dd25a201abcc8c24b0fbb'}
AUTHORIZATION = 'campaign-my3391-recovered-hive-longevity-vaccine-authorized.measured-control'


def project_events(raw, journal, route, worlds):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original project source inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed project evidence differs')
        episodes.append(event | {'source_id': name, 'epoch': EPOCH})
    authorization, completion, native, chronology, strict = episodes
    authorization.update(year=3391, historical=True, prior_archive_sha256=PRIOR_SHA)
    for event in episodes[1:]:
        event['year'] = 3392

    auth, modal, pending, sequence, settled = (e['measurement'] for e in episodes)
    prior_registry, completed_registry = modal['registries']
    require(prior_registry['project_location_slot'] == auth['original_installed_registry'] == -1
            and completed_registry == pending
            and pending['project_location_slot'] == settled['project_location_slot'] == 0
            and prior_registry['project_city_queues'] == [auth['authorized_queue']]
            and sequence['settled_native'] == settled
            and sequence['settled_registry']['sha256'] == strict['source']['sha256']
            and sequence['completion_geometry']['sha256'] == completion['source']['sha256']
            and sequence['authorization_geometry']['sha256'] == authorization['source']['sha256'],
            'Original project location or phase receipt differs')
    for stage, readback in zip(route[:2], (prior_registry, settled), strict=True):
        world = worlds[stage['world']]
        require(readback['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and readback['frame_sha256'] == stage['source']['frame_sha256']
                and readback['native_turn'] == stage['native']['turn']
                and readback['project_city_queues'] == [world['queues'][0]],
                'Original strict project phase differs')
    prior_queue, pending_queue, settled_queue = [
        readback['project_city_queues'][0] for readback in (prior_registry, pending, settled)
    ]
    require([(q['project'], q['minerals']) for q in (prior_queue, pending_queue, settled_queue)] ==
            [(-84, 11262), (-84, 11142), (131, 11142)]
            and all((q['base_slot'], q['owner'], q['tile']) == (0, 2, [1, 3])
                    for q in (prior_queue, pending_queue, settled_queue)),
            'Original project queue observations differ')

    actions = {a['index']: a for a in journal}
    for actual in sequence['original_actions'][1:]:
        journal_row = actions[actual['index']]
        require(all(journal_row[key] == value for key, value in actual.items()
                    if key not in ('screen', 'detail')), 'Original completion chronology differs')
    completion['acknowledgment'] = actions[707]
    completion['paint'] = [row(f'notice-line-{i}', glyph['text'], glyph['bounds'])
                           for i, glyph in enumerate(modal['painted_lines'])]
    completion['paint'].extend([row('ok', 'OK', modal['original_ok_bounds']),
                                row('ok-label', 'OK', modal['original_ok_label']['bounds'])])
    completion['input'] = frame_match(actions, {'sha256': pending['frame_sha256']},
                                      modal['next_measured_original_input'], 3391, 707)
    require(actions[707]['point'] == modal['next_measured_original_input']
            and actions[707]['native_year'] == 3391, 'Original completion acknowledgment differs')

    strict_world = worlds[route[1]['world']]
    base, = [b for b in strict_world['native']['bases']
             if (b['owner'], b['x'], b['y']) == (2, 1, 3)]
    strict['named_project_readback'] = {
        'original_catalogue_id': 84, 'original_catalogue_label': settled['native_name'],
        'installed_at': {'name': auth['original_builder_name'], 'state': base},
        'all_queued_sites': [b for b in strict_world['native']['bases'] if b['project_id'] == -84],
    }
    final = worlds[route[-1]['world']]['queues'][0]
    require((final['owner'], final['tile'], final['project'], final['minerals']) ==
            (2, [1, 3], 162, 11582), 'Original terminal Hive queue differs')
    return episodes


if __name__ == '__main__':
    main()
