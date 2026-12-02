"""Normalize the owner-typed original Crossfire T1230–T1240 continuation."""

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

TYPED_SHA = 'df8026adff0efc7c44ee8328a62df2140d5d146e4d1b2ea3e85477d3f0b6517b'
TYPED_BYTES = 4079535
PRIOR_SHA = '0e7cd2a576fc58f872d7793184f5bcd9fe204e24ce2d5154252664a9269d69f1'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '64e1b4d491d2f484219e41b7259cba9c66fea5ee78305f37944ea03349eb0475'
SAVE_SHA = 'df7960799c1bcaa64ba5b1913cbe6599f731d58e37e29009e55eae8f3a09f857'
SAVE_RECEIPT_SHA = '662d69af3e8ca389717489149911d72994f5566b7dfeaca944f6256255703d7a'
FINAL_SHA = '22c0c85bc5c1cdf99a1aaf0d1cb68cd38468fa951876a66ea316ffedec271030'
EPOCH = 'recovery'
YEARS = tuple(range(3331, 3342))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'confirmed_original_action': 277,
 'exact_prior_seal': '4d1c7c8d365e561e88b7d3ef05cb370cf69e1b5401679ad0097cfdcb6580b284',
 'field_modulation_selection': 213,
 'hive_neural_amplifier_completion': 3336,
 'last_native_turn': 1241,
 'last_year': 3341,
 'ordinary_turns': 10,
 'prior_files_unchanged': 129,
 'same_recovery_runtime_epoch': True,
 'save_sha256': 'df7960799c1bcaa64ba5b1913cbe6599f731d58e37e29009e55eae8f3a09f857',
 'sealed_sources': 517,
 'strict_settled_worlds': 11,
 'strict_world_sha256': '22c0c85bc5c1cdf99a1aaf0d1cb68cd38468fa951876a66ea316ffedec271030'}
SOURCE = {'archive_sha': '4a94b61624f518dcf90bfc81467038b99995b78bad343d5c2babb31c21063420',
 'manifest_sha': 'f5489f9c6656c829c911fa139d23ac077011771e52faa3fcddb385c2bc6adac2',
 'timeline_sha': '55e805c67803dd3f827cb0fbf1555eafef63868f579704fbe5f7013c98fdca33'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(197, 278))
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
                [(275, 'ctrl+s', 3341)],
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


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '4120055b45ee724fc74aee37bab17d62c7992d89f2e10eb859ea73b27ac714df',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3331' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 196
            and prior['original_journal'][-1]['index'] == 196
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1230 save seam differs')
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
                    'Original overlapped MY3331 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [52])] if year == 3333 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    events = project_special(typed['special_events'], journal, route, worlds)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 196},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': events, 'save_game': scheduled}}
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
                      'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year in (3335,)), mid + 1)},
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
            (1241, 3341, 1240, 333600, 277, 129)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1240.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 277, [437, 512])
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
                  row('filename-glyphs', 'TRACE1240.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3341', 'paint': paint}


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
    episodes = audit['episodes']
    raw_events = {e['source_id']: {k: e[k] for k in ('source', 'measurement')} for e in episodes}
    require(project_special(raw_events, journal, route, worlds) == episodes, 'Original special event provenance differs')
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3331.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    print(sha256(result).hexdigest())


EVENT_IDS = (
    'campaign-my3333-recovered-neural-grafting-award-native-and-unlock',
    'campaign-my3333-recovered-neural-grafting-award.elements',
    'campaign-my3333-recovered-neural-grafting-chooser.actual-cards',
    'campaign-my3333-recovered-neural-grafting-chooser.actual-route',
    'campaign-my3333-recovered-field-modulation-chosen.receipt',
    'campaign-my3335-recovered-hive-neural-amplifier-authorized.measured-control',
    'campaign-my3336-recovered-hive-neural-amplifier-completed.measured-control',
)


def project_special(raw, journal, route, worlds):
    require(set(raw) == set(EVENT_IDS), 'Original special event inventory differs')
    episodes = [{'source_id': name, 'epoch': EPOCH, **raw[name]} for name in EVENT_IDS]
    for event in episodes:
        checked_ref(event['source'])
    award, panel, cards, directed, choice, authorized, completed = [e['measurement'] for e in episodes]
    stages = {s['year']: s for s in route}
    actions = {a['index']: a for a in journal}

    def world(year):
        return worlds[stages[year]['world']]

    previous = world(3332)['native']['players'][0]
    settled = world(3333)['native']['players'][0]
    require((award['year'], award['native_turn'], award['faction_slot'], award['acquired_native_id'],
             award['actual_labs_before'], award['award_native_labs'], award['post_award_target']) ==
            (3333, 1233, 1, 52, 292, 303, -1)
            and previous['research_target'] == 52 and previous['research_accumulated'] == 292
            and 52 not in previous['owned_tech_ids'] and 52 in settled['owned_tech_ids']
            and award['source_prior_sha256'] == stages[3332]['source']['checkpoint_sha256']
            and award['source_measured_dialog_sha256'] == episodes[1]['source']['sha256']
            and award['source_award_world_sha256'] == cards['checkpoint_sha256']
            and award['alleged_unlock_is_painted_award_text'] is True
            and [r['painted_label'] for r in award['original_unlock_lines'][-2:]] ==
                ['UNITS CAN BE DESIGNED WITH TWO SPECIAL', 'ABILITIES.'], 'Original Neural Grafting award differs')
    require(panel['size'] == cards['viewport'] == VIEWS['viewport_size']
            and panel['space'] == VIEWS['paint'] and panel['title']['painted_label'] == 'NEURAL GRAFTING'
            and panel['ok']['control_bounds'] == [252, 649, 772, 669]
            and award['next_measured_original_input'] == [512, 658], 'Original award geometry differs')

    def label(identity, p):
        return row(identity, p['painted_label'], p['bounds'])

    episodes[1]['paint'] = [label('headline', panel['headline']), label('title', panel['title']),
                            label('ok-label', panel['ok']), row('ok', 'OK', panel['ok']['control_bounds'])]
    episodes[1]['paint'] += [label(f'unlock-{i}', p) for i, p in enumerate(award['original_unlock_lines'])]
    first_two = cards['first_card_row']
    require([(r['column'], r['title_rows'][0]['painted_label']) for r in first_two] ==
            [(0, 'CENTAURI EMPATHY'), (1, 'FIELD MODULATION')]
            and all(len(r['title_rows']) == 1 for r in first_two)
            and directed['labeled_original_options'] == {'CENTAURI EMPATHY': 58, 'FIELD MODULATION': 79}
            and directed['source_visible_options_sha256'] == episodes[2]['source']['sha256']
            and directed['source_frame_sha256'] == cards['frame_sha256']
            and directed['source_chooser_world_sha256'] == cards['checkpoint_sha256']
            and directed['chosen_original_label'] == 'FIELD MODULATION'
            and directed['chosen_original_control_bounds'] == first_two[1]['card_bounds'] == [513, 143, 849, 651]
            and directed['next_actual_point'] == [681, 182]
            and directed['original_award_owned_id'] == 52, 'Original directed chooser differs')
    episodes[2]['paint'] = [label('caption', cards['caption'])]
    for i, card in enumerate(first_two):
        title = card['title_rows'][0]
        episodes[2]['paint'] += [row(f'card-{i}', title['painted_label'], card['card_bounds']), label(f'title-{i}', title)]
    observed_action = choice['actual_original_action']
    typed_click = actions[213]
    require(all(observed_action[k] == typed_click[k] for k in ('index', 'action', 'point', 'native_year'))
            and (observed_action['index'], observed_action['point']) == (213, [681, 182])
            and (choice['native_turn'], choice['original_native_target_before'], choice['original_native_target_after'],
                 choice['actual_labs_after_choice'], choice['original_painted_target']) == (1233, -1, 79, 0, 'FIELD MODULATION')
            and choice['actual_original_chooser_sha256'] == cards['checkpoint_sha256']
            and choice['original_route_sha256'] == episodes[3]['source']['sha256']
            and choice['unchanged_all_six_other_faction_rows'] is True
            and choice['unchanged_world_actor_locations_and_queue_registry'] is True
            and (settled['research_target'], settled['research_accumulated']) == (79, 0)
            and 79 not in settled['owned_tech_ids'], 'Original Field Modulation selection differs')
    for index, event, pin, point, bounds in (
            (211, episodes[1], panel['frame_sha256'], [512, 658], panel['ok']['control_bounds']),
            (213, episodes[2], cards['frame_sha256'], [681, 182], first_two[1]['card_bounds'])):
        checked_click_inside(point, bounds)
        event['input'] = frame_match(actions, {'sha256': pin}, point, 3333, index)

    def hive_queue(year):
        queue, = [q for q in world(year)['queues'] if q['owner'] == 2 and q['tile'] == [1, 3]]
        require(queue['base_slot'] == 0, 'Original project builder slot differs')
        return queue

    require((authorized['notice_year'], authorized['original_pending_native_turn'],
             authorized['original_installed_registry'], authorized['original_project_id']) == (3335, 1234, -1, 79)
            and authorized['original_builder_name'] == 'The Hive'
            and authorized['source_previous_settled_sha256'] == stages[3334]['source']['checkpoint_sha256']
            and authorized['previous_queue'] == hive_queue(3334)
            and authorized['authorized_queue'] == hive_queue(3335)
            and (completed['actual_notice_year'], completed['pending_native_turn'], completed['faction_slot'],
                 completed['project_id'], completed['before_installed_location_slot'],
                 completed['completion_installed_location_slot']) == (3336, 1235, 2, 79, -1, 0)
            and completed['original_builder'] == 'The Hive' and completed['installed_placement'] == [1, 3]
            and completed['original_queues_before_after'] ==
                [hive_queue(3335), hive_queue(3335) | {'minerals': 9062}]
            and (hive_queue(3336)['project'], hive_queue(3336)['minerals']) == (162, 9062),
            'Original Hive Neural Amplifier boundary differs')
    episodes[6]['first_settled'] = {'stage': stages[3336]['id'], 'source': stages[3336]['source_receipt'],
                                    'queue': hive_queue(3336)}
    for event, idx, frame, bounds, point, glyphs, clock in (
        (episodes[5], 224, authorized['source_original_frame_sha256'], authorized['original_ok_bounds'],
         authorized['next_measured_original_input'], authorized['rendered_notice_lines'], 3334),
        (episodes[6], 233, completed['original_visible_notice_sha256'], completed['original_ok_bounds'],
         completed['next_actual_original_input'], completed['original_glyph_lines'], 3335),
    ):
        checked_click_inside(point, bounds)
        event['paint'] = [row(f'line-{i}', r['text'], r['bounds']) for i, r in enumerate(glyphs)]
        event['paint'].append(row('ok', 'OK', bounds))
        event['input'] = frame_match(actions, {'sha256': frame}, point, clock, idx)
    return episodes


if __name__ == '__main__':
    main()
