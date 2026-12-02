"""Normalize the owner-typed original Crossfire T1210–T1220 continuation."""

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

TYPED_SHA = 'e2bf7bc5c5a61c708e3a9c69857d6dfc444bd5d93d62113dfae6f0fee17d73a7'
TYPED_BYTES = 4042563
PRIOR_SHA = '6452936e3589bd24029b043cf4ab8193f077edc26ef9fa04e9cb9904f8594ef0'
PRIOR_PATH = Path(__file__).with_name('recovered-campaign-observations') / 'citizen-gaian-my3311.json'
PRIOR_SEAL = '127f099a478cbcfa5b1d2614d77f843d9243f6b2f964d53b1873f09192314d14'
PRIOR_SAVE = '7b8877d1f582ff79efff1a4b96fb9ff366f9bfdd6636c0a7f28c49719c4718ff'
SAVE_SHA = '30cdd43038de98165f66c61a5f7f9717496747ac9e18fdc1ca23b3212f1e9209'
SAVE_RECEIPT_SHA = '985009c2c7eb5bad23a6de8a2bd4f626e96bb4de7c96811bf6266bc140ecd21f'
FINAL_SHA = 'dc5c04b26915779228cee854a555145e674bbf0d1d7eee6a7c54548952e46fb9'
EPOCH = 'recovery'
YEARS = tuple(range(3311, 3322))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': PRIOR_SEAL, 'same_recovery_runtime_epoch': True, 'sealed_sources': 398,
         'strict_settled_worlds': 11, 'ordinary_turns': 10, 'last_year': 3321, 'last_native_turn': 1221,
         'prior_files_unchanged': 127, 'qualified_path_canceled_action': 113, 'confirmed_original_action': 115,
         'save_sha256': SAVE_SHA, 'strict_world_sha256': FINAL_SHA}
SOURCE = {'archive_sha256': '5b14caffcfba710e98669c92ce9df1bf194fddd786d4b639d8c3434a5e834be5',
          'manifest_sha256': '654a81674c0dacd2072633266112479fee8f58fbd61a1b2b39d3a35aceefbf2d',
          'timeline_sha256': '6e9bf4524a758708fa24206eadd96be7bbeb29b9a76167de97266ef230d4706d'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(38, 116))
            and Counter(e['action'] for e in entries) ==
                {'click': 32, 'decision-required': 21, 'turn-complete': 10, 'settled': 10, 'key': 5},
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
                [(108, 'ctrl+s', 3321), (110, 'Home', 3321), (111, 'shift+End', 3321),
                 (112, 'ctrl+c', 3321), (114, 'ctrl+s', 3321)],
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


def project_measurements(entries, journal):
    actions = {a['index']: a for a in journal}
    result = []
    for year, pair in zip(YEARS[1:], zip(entries[::2], entries[1::2], strict=True), strict=True):
        market, riot = pair
        clock = year - 2100
        base = 39 + 7 * (year - YEARS[1])
        require((market['kind'], riot['kind'], market['native_pending'], riot['native_pending'],
                 market['original_pending_action'], riot['original_pending_action']) ==
                ('market', 'civil-disorder', clock, clock, base, base + 2)
                and all(actions[idx]['action'] == 'decision-required' for idx in (base, base + 2))
                and market['measured_ok_bounds'] == OK and market['next_original_point'] == [511, 432]
                and riot['controls'] == [[511, 452], [675, 482]]
                and riot['exact_paint_region'] == [175, 255, 843, 497], 'Original routine screen sequence differs')
        for record, keys in ((market, ('measured_paint', 'exact_calibration', 'world')),
                             (riot, ('before', 'before_world', 'selected_paint', 'selected_world',
                                     'focus_calibration', 'expected_offer_calibration'))):
            checked_ref(record['source'])
            for k in keys:
                digest_fields(record[k], ('sha256',))
        deadline = market['painted_deadline']
        require(deadline['text'] == f'BEFORE M.Y. {year + 19}, WE WILL BE FORCE TO CAPITULATE!',
                'Original measured Market deadline text differs')
        market_paint = [row('deadline', deadline['text'], deadline['bounds']), row('ok', 'OK', OK)]
        region = row('dialog-region', 'Measured Civil Disorder region', riot['exact_paint_region'])
        result.extend([
            market | {'id': f'{EPOCH}:MY{year}:market', 'epoch': EPOCH, 'year': year, 'paint': market_paint,
                      'input': frame_match(actions, market['measured_paint'], [511, 432], year, base + 1)},
            riot | {'id': f'{EPOCH}:MY{year}:civil-disorder', 'epoch': EPOCH, 'year': year,
                    'phases': [
                        {'id': 'offer', 'paint': [region],
                         'input': frame_match(actions, riot['before'], [511, 452], year, base + 3)},
                        {'id': 'proceed-focused', 'paint': [region],
                         'input': frame_match(actions, riot['selected_paint'], [675, 482], year, base + 4)},
                    ]},
        ])
    return result


def click_pair(pair, journal, paint, idx, point, target):
    action = journal[idx - 38]
    matched = pair['matched_rgb_regions']
    require((pair['actual_input_index'], pair['actual_point'], action['index'], action['point'],
             action['native_year'], action['action']) == (idx, point, idx, point, 3321, 'click')
            and checked_ref(pair['actual_frame']) == action['actual_frame']
            and checked_ref(pair['reference_frame']) != pair['actual_frame']
            and set(matched) == {'ok', 'ok-label', 'cancel', 'cancel-label'},
            'Original save-dialog source or actual input differs')
    digest_fields(matched, matched.keys())
    button, = [e for e in paint if e['id'] == target]
    checked_click_inside(point, button['bounds'])
    return {'epoch': EPOCH, 'index': idx, 'point': point, 'element': target,
            'reference_frame': pair['reference_frame'], 'actual_frame': pair['actual_frame'],
            'matched_rgb_regions': matched}


def project_save(probe, save, journal):
    require(probe['native_turn'] == 1221 and probe['typed_length'] == 48
            and probe['matches_full_selected_name'] is False
            and probe['original_file_list_stationary_before_confirm'] is True
            and probe['submitted_qualified_name'] is False
            and probe['actual_copy_receipt'] == {'before_copy_sequence': 2, 'after_copy_sequence': 2,
                                                'copied_text_exact': False},
            'Original qualified Save field or clipboard readback differs')
    guard = probe['ended_by_cancel_guard']
    require(all(guard[k] is True for k in ('full_world_equal', 'ordinary_map_return', 'original_prior_directory_byte_exact'))
            and guard['qualified_save_submitted'] is False
            and probe['cancel_original_point'] == [586, 512]
            and (probe['original_field_bounds'], probe['visible_glyphs']) ==
                ([362, 476, 662, 496], [366, 481, 658, 492]), 'Original qualified Save cancel guard differs')
    digest_fields(guard, ('before_inventories_sha256', 'canceled_frame_sha256'))
    digest_fields(probe, ('before_frame_sha256', 'observed_frame_sha256', 'observed_native_sha256',
                          'original_home_view_sha256', 'actual_copy_receipt_sha256'))
    probe_source = checked_ref(probe['source'])
    probe_paint = controls(probe['original_controls'])
    cancel = click_pair(probe['named_and_actual_cancel'], journal, probe_paint, 113, [586, 512], 'cancel')
    probe_paint.extend([row('filename-field', 'Qualified filename field', probe['original_field_bounds']),
                        row('visible-glyph-region', 'Visible partial filename glyphs', probe['visible_glyphs'])])

    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (1221, 3321, 1220, 333600, 115, 127) and save['sha256'] == SAVE_SHA
            and save['original_rendered_exact_filename'] == 'TRACE1220.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory',
            'Original fallback Save Game provenance differs')
    require(checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and save['original_confirmation_preflight_point'] == [437, 512]
            and (save['original_filename_bounds'], save['original_filename_glyph_bounds']) ==
                ([362, 476, 662, 496], [366, 482, 459, 491]),
            'Original fallback Save geometry or receipt differs')
    paint = controls(save['original_controls'])
    confirm = click_pair(save['named_and_actual_confirm'], journal, paint, 115, [437, 512], 'ok')
    require(confirm['reference_frame'] == checked_ref(save['original_named_frame']), 'Original named fallback frame differs')
    paint.extend([row('filename-field', 'Save filename field', save['original_filename_bounds']),
                  row('filename-glyphs', 'TRACE1220.SAV', save['original_filename_glyph_bounds'])])
    transports = save['transport_receipts_at_save_dialog']
    require([e['point'] for e in transports] == [[437, 512], [437, 512], [586, 512], [437, 512]]
            and all(checked_ref(e['source']) and e['messages'] == [512, 513, 514] for e in transports),
            'Original observed dialog transport receipt inventory differs')
    qualified = {'epoch': EPOCH, 'stage': 'recovery:MY3321', 'source': probe_source, 'paint': probe_paint,
                 'typed_length': 48, 'matches_full_selected_name': False, 'file_list_stationary_before_confirm': True,
                 'qualified_save_submitted': False, 'copy_action': 112, 'copy_readback': probe['actual_copy_receipt'],
                 'copy_receipt_sha256': probe['actual_copy_receipt_sha256'], 'cancel': cancel, 'return_guard': guard,
                 'source_digests': {k: probe[k] for k in ('before_frame_sha256', 'observed_frame_sha256',
                                                         'observed_native_sha256', 'original_home_view_sha256')}}
    return qualified, (save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3321',
                               'confirmation': confirm, 'paint': paint})


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['verified_bounds'], typed['source']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['original_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '4ddc598844186d1a1f55b399a2bc77fe003b4b0dd06ccb0749606e719f3a2d9d',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3311' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 37
            and prior['original_journal'][-1]['index'] == 37
            and typed['prior'] == {'archive_sha256': PRIOR_SEAL, 'actual_save_sha256': PRIOR_SAVE,
                                  'last_checkpoint': anchor['source_receipt']},
            'Original frozen T1210 save seam differs')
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
                    'Original overlapped MY3311 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and all(not e['acquired'] for e in changes.values()),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['original_ui_measurements'], journal)
    qualified, scheduled = project_save(typed['qualified_path_probe'], typed['scheduled_save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 37},
                             'prior_original_extraction': typed['prior']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'qualified_path_probe': qualified, 'save_game': scheduled}}
    validate(doc)
    return doc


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
    raw = [{k: v for k, v in e.items() if k not in ('id', 'epoch', 'year', 'paint', 'input', 'phases')}
           for e in measurements]
    require(project_measurements(raw, journal) == measurements, 'Original measurement links differ')
    probe, save = audit['qualified_path_probe'], audit['save_game']
    for section, receipt, target, idx in ((probe, probe['cancel'], 'cancel', 113),
                                           (save, save['confirmation'], 'ok', 115)):
        require(receipt['epoch'] == EPOCH and receipt['index'] == idx and receipt['element'] == target
                and receipt['actual_frame'] == journal[idx - 38]['actual_frame']
                and receipt['point'] == journal[idx - 38]['point'], 'Original Save input identity differs')
        button, = [e for e in section['paint'] if e['id'] == target]
        checked_click_inside(receipt['point'], button['bounds'])
        digest_fields(receipt['matched_rgb_regions'], ('ok', 'ok-label', 'cancel', 'cancel-label'))
    require(probe['qualified_save_submitted'] is False
            and probe['return_guard']['full_world_equal'] is True
            and probe['return_guard']['original_prior_directory_byte_exact'] is True
            and probe['copy_readback'] == {'before_copy_sequence': 2, 'after_copy_sequence': 2, 'copied_text_exact': False}
            and save['sha256'] == SAVE_SHA and save['receipt']['sha256'] == SAVE_RECEIPT_SHA
            and save['settled_stage'] == route[-1]['id'] and route[-1]['source']['checkpoint_sha256'] == FINAL_SHA,
            'Original qualified cancellation or fallback Save differs')


def serialize(typed_path, prior_path):
    typed = pinned_json(typed_path, TYPED_SHA, TYPED_BYTES)
    prior = pinned_json(prior_path, PRIOR_SHA)
    result = (json.dumps(project(typed, prior), ensure_ascii=True, separators=(',', ':'), sort_keys=True) + '\n').encode()
    require(len(result) < 24_000_000, 'Normalized original tranche exceeds 24 MB')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--typed', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    print(sha256(result).hexdigest())


if __name__ == '__main__':
    main()
