"""Normalize the owner-typed original Crossfire T1260–T1270 continuation."""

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

TYPED_SHA = 'e3eb47bd1d619a50b3d1082360ec183becbe9b20d64a9d6f7076f24eea5f26ab'
TYPED_BYTES = 4076370
PRIOR_SHA = '111190f1db2896d30f2da4353ec9a812b099137ce909fc7f48b5d85715e8ce38'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '4e5028d925b0fcb30a9ee40d6298b33aacb8bf9bb6b4d287d67d263ac2f1d5d7'
SAVE_SHA = '31750cdfaef13dc474cacddca3d0aca545a7778f0e243958d922561b797f0d61'
SAVE_RECEIPT_SHA = '60d00d993d6d02b3c6d3bdfa85e7a83ed6bffaf16185dd028c852e4732cab415'
FINAL_SHA = 'e09d3e8d07fd3f1af78ddc1cd6532e9d7aa1fbd179c3b086acd55dbbff7969c6'
EPOCH = 'recovery'
YEARS = tuple(range(3361, 3372))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'e4e8f440ca69e3c8d1ac49e721c85fb91d8c38a9e32d48b28c532dbe06b3e6cc',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 693,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3371,
 'last_native_turn': 1271,
 'prior_files_unchanged': 132,
 'confirmed_original_action': 540,
 'save_sha256': '31750cdfaef13dc474cacddca3d0aca545a7778f0e243958d922561b797f0d61',
 'strict_world_sha256': 'e09d3e8d07fd3f1af78ddc1cd6532e9d7aa1fbd179c3b086acd55dbbff7969c6',
 'same_year_armor_inputs': 10}
SOURCE = {'archive_sha': 'b4e38c36bd5d7a32961306fd0824784125ab08f222d0ec5dbb5acd5adf78881a',
 'manifest_sha': '263f7fb6d7b827c3a8533103f2564ddb76d15fbd9441f87d5745cfa9fdd66c87',
 'timeline_sha': '30d397d0ab6a9550c6ab23fd25504595b64137498d273cf1412860a1c42ca561'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(468, 541))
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
                [(538, 'ctrl+s', 3371)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '3e06627b50af9a8ed66d787d6dca8f66eb51914dd2ec0ac863c87f1149e27c8c',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3361' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 457
            and prior['original_journal'][-1]['index'] == 457
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1260 save seam differs')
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
                    'Original overlapped MY3361 world, frame or epoch differs')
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
    require(typed['special_events'] == {}, 'Unexpected ordinary special event')
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    armor = checked_armor(typed['same_year_armor_extension'], worlds[route[0]['world']])
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 457},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'same_year_armor_extension': armor, 'save_game': scheduled}}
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
            (1271, 3371, 1270, 333600, 540, 132)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1270.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 540, [437, 512])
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
                  row('filename-glyphs', 'TRACE1270.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3371', 'paint': paint}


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
    raw = [{k: e[k] for k in ('source', 'measurement')} for e in measurements]
    require(project_measurements(raw[::2], raw[1::2], journal) == measurements, 'Original measurement links differ')
    market = audit['settled_market']
    reconstructed = {str(e['measurement']['year']): {k: e[k] for k in ('source', 'measurement')} for e in market}
    # Revalidate witnesses without changing the caller's archive.
    route_copy = [s.copy() for s in route]
    require(project_market(reconstructed, route_copy, worlds) == market and route_copy == route,
            'Original Market witness differs')
    checked_armor(audit['same_year_armor_extension'], worlds[route[0]['world']])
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3361.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    stored = args.out.read_bytes()
    require(stored == result, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


ARMOR_TYPED_SHA = 'f67227f63f8c394ca14373a069d77f2844192f38e8896efce664756d502bca8d'


def checked_armor(extension, initial_world):
    """Keep the original same-year draft check outside the ordinary journal."""
    trace = extension['trace']
    measurement = trace['measurement']
    seal = extension['seal']
    actions = measurement['actual_original_actions']
    require(sha256(json.dumps(extension, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            == ARMOR_TYPED_SHA, 'Original typed Workshop evidence differs')
    require(extension['historical_input_range'] == [458, 467]
            and extension['first_follow_on_turn_action'] == 468
            and [a['index'] for a in actions] == list(range(458, 468))
            and all(a['native_year'] == 3361 for a in actions)
            and measurement['native_turn'] == initial_world['native']['turn'] == 1261
            and measurement['prior_fixed_save_sha256'] == PRIOR_SAVE
            and measurement['same_world_after_cancel'] is True
            and measurement['oak_queue_after'] == oak_queue(initial_world),
            'Original Workshop chronology or returned world proof differs')
    summary = seal['measurement']['summary']
    require(checked_ref(trace['source']) == {k: summary[k] for k in ('bytes', 'sha256')},
            'Original Workshop summary receipt differs')
    checked_ref(seal['source'])
    for action in actions:
        if action['action'] == 'click':
            position(action['point'])
    require(actions[-2]['point'] == [403, 405] and actions[-1]['point'] == measurement['original_cancel_point'],
            'Original Workshop selection or Cancel differs')
    checked_click_inside(actions[-1]['point'], measurement['original_cancel_bounds'])
    return extension


def check_progress(route, worlds, markets):
    for offset, (stage, stock) in enumerate(zip(route, (13, 15, 1, 3, 5, 7, 9, 11, 13, 15, 1), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, 50, 11 * offset), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 45133
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1290},
            'Original terminal Hive Market readback differs')


if __name__ == '__main__':
    main()
