"""Normalize the owner-typed original Crossfire T1220–T1230 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, normalized_world, pinned_json, position,
)

TYPED_SHA = '99e53b9e02cec05923d205c91b8bc2e8b76ac85ccb2dabff8c9970d059df7515'
TYPED_BYTES = 4065277
PRIOR_SHA = 'c6cef2c0fe57e23bbbe45cbf20e40d03eaa964a3f60de20e48be76e743b96c63'
HISTORICAL_SHA = '6452936e3589bd24029b043cf4ab8193f077edc26ef9fa04e9cb9904f8594ef0'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '30cdd43038de98165f66c61a5f7f9717496747ac9e18fdc1ca23b3212f1e9209'
SAVE_SHA = '64e1b4d491d2f484219e41b7259cba9c66fea5ee78305f37944ea03349eb0475'
SAVE_RECEIPT_SHA = 'd00cdc6e793187e91818e3df8605da001a905afa9edd8a46a1dd6f743a716ff8'
FINAL_SHA = 'b1687bc166eb125f573eb40c4ff33d2965dd7e7e2f84e1cac4f2c1480b67654b'
EPOCH = 'recovery'
YEARS = tuple(range(3321, 3332))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': '5b14caffcfba710e98669c92ce9df1bf194fddd786d4b639d8c3434a5e834be5',
         'same_recovery_runtime_epoch': True, 'sealed_sources': 448, 'strict_settled_worlds': 11,
         'ordinary_turns': 10, 'last_year': 3331, 'last_native_turn': 1231, 'prior_files_unchanged': 128,
         'confirmed_original_action': 196, 'save_sha256': SAVE_SHA, 'strict_world_sha256': FINAL_SHA,
         'hercules_receded': 3330}
SOURCE = {'archive_sha': '4d1c7c8d365e561e88b7d3ef05cb370cf69e1b5401679ad0097cfdcb6580b284',
          'manifest_sha': 'f98f486448c6e29b6608925e4111a0f061d0017acc405ccc40f53363f80205b7',
          'timeline_sha': '12c59e45b66b54e33bbca55d9178005904b8faa42db862e8fd7ceac8bc3044bb'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(116, 197))
            and Counter(e['action'] for e in entries) ==
                {'click': 35, 'decision-required': 25, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(194, 'ctrl+s', 3331)],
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


def project(typed, prior, historical):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            'cb5a1bbf176905a34f4a9652906e38779fed395f7cac91f3704faa68db4801c9',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3321' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 115
            and prior['original_journal'][-1]['index'] == 115
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha256']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha256']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha256']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1220 save seam differs')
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
            require(stage == anchor and prior['worlds'][anchor['world']] == world,
                    'Original overlapped MY3321 world, frame or epoch differs')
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
    reserve = reserve_comparison(market)
    hercules = project_hercules(typed['special_events'], journal, historical)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA,
                                                                     'historical_archive_sha256': HISTORICAL_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 115},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'reserve_comparison': reserve,
                     'hercules': hercules, 'save_game': scheduled}}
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
                      'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year in (3328, 3329)), mid + 1)},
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


def reserve_comparison(market):
    first, second = [next(e for e in market if e['measurement']['year'] == y) for y in (3323, 3324)]
    values = [e['measurement']['faction_energy']['player:2'] for e in (first, second)]
    fields = [e['measurement']['faction_market_native_fields']['player:2'] for e in (first, second)]
    require(values == [490220, 122825] and fields == [{'stake': 1701, 'deadline_turn': 1242},
                                                      {'stake': 1701, 'deadline_turn': 1243}],
            'Original Hive settled reserve comparison differs')
    return {'stages': [first['stage'], second['stage']], 'sources': [first['source'], second['source']],
            'hive_reserve': values, 'market_fields': fields, 'arithmetic_quarter': values[0] // 4,
            'difference_from_arithmetic_quarter': values[1] - values[0] // 4}


def project_hercules(events, journal, historical):
    identity = 'campaign-my3330-recovered-hercules-receded.measured-control'
    require(set(events) == {identity}, 'Original special notice inventory differs')
    event = events[identity]
    data = event['measurement']
    checked_ref(event['source'])
    digest_fields(data, ('current_frame_sha256', 'world_sha256', 'previous_frame_sha256'))
    require((data['actual_pending_year'], data['observed_native_turn'], data['paired_earlier_observed_notice_year'],
             data['previous_notice_year'], data['type']) == (3330, 1230, 3310, 3250, 'original receded announcement only')
            and data['observed_control'] == OK and data['original_ack'] == [511, 432],
            'Original receded Hercules chronology or control differs')
    earlier, = [e for e in historical['audit']['recovery_notices'] if e['id'] == 'hercules']
    require(earlier['actual_pending_year'] == 3310 and earlier['observed_native_turn'] == 1210
            and earlier['type'] == 'original announcement forecast only', 'Frozen earlier Hercules forecast differs')
    paint = [row(f'line-{i}', p['text'], p['bounds']) for i, p in enumerate(data['actual_rendered_notice_lines'])]
    paint.append(row('ok', 'OK', OK))
    matches = [a for a in journal if a.get('actual_frame', {}).get('sha256') == data['current_frame_sha256']]
    require(len(matches) <= 1, 'Original Hercules frame matches multiple inputs')
    current = event | {'epoch': EPOCH, 'id': identity, 'paint': paint}
    if matches:
        action = matches[0]
        require(action['point'] == [511, 432] and action['native_year'] == 3330, 'Original Hercules input differs')
        current['input'] = {'epoch': EPOCH, 'index': action['index'], 'before_frame': action['actual_frame']}
    return {'current': current, 'forecast': {'archive_sha256': HISTORICAL_SHA, 'observation': earlier},
            'elapsed_mission_years': data['actual_pending_year'] - earlier['actual_pending_year']}


def project_save(save, journal):
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (1231, 3331, 1230, 333600, 196, 128)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1230.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 196, [437, 512])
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
                  row('filename-glyphs', 'TRACE1230.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3331', 'paint': paint}


def validate(doc):
    route, worlds, journal, audit = (doc[k] for k in ('route', 'worlds', 'original_journal', 'audit'))
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA,
                                                                     'historical_archive_sha256': HISTORICAL_SHA}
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
    raw = [{k: e[k] for k in ('source', 'measurement')} for e in measurements]
    require(project_measurements(raw[::2], raw[1::2], journal) == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds) == market and route_copy == route
            and reserve_comparison(market) == audit['reserve_comparison'], 'Original reserve or Market witness differs')
    special = audit['hercules']
    event = special['current']
    raw_event = {event['id']: {k: event[k] for k in ('source', 'measurement')}}
    require(project_hercules(raw_event, journal, {'audit': {'recovery_notices': [special['forecast']['observation']]}}) == special,
            'Original Hercules chronology differs')
    save = audit['save_game']
    body = {k: v for k, v in save.items() if k not in ('epoch', 'settled_stage', 'paint')}
    require(project_save(body, journal) == save and save['settled_stage'] == route[-1]['id']
            and route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original normalized Save Game differs')


def serialize(typed_path, prior_path, historical_path):
    typed = pinned_json(typed_path, TYPED_SHA, TYPED_BYTES)
    prior = pinned_json(prior_path, PRIOR_SHA)
    historical = pinned_json(historical_path, HISTORICAL_SHA)
    result = (json.dumps(project(typed, prior, historical), ensure_ascii=True,
                         separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(result) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3321.json')
    parser.add_argument('--historical-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3311.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive, args.historical_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    print(sha256(result).hexdigest())


if __name__ == '__main__':
    main()
