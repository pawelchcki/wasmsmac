"""Normalize the owner-typed original Crossfire T1340–T1350 continuation."""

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

TYPED_SHA = '6b5b6003c361e3f7666d1716b7a8fe46685a5cbd3c36d323fa5bf1d656cb6815'
TYPED_BYTES = 4102979
PRIOR_SHA = '4eea22bbbed9a4a4d8c01967a3b936485e6149d4c696c2baa4e7a28f7f9f824b'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'd8db90e4e1ae455c581610e0f55531cf15dbf7bdaea69ad3f1cdb5c5473cdb5e'
SAVE_SHA = 'e14daa1e2b6e4ae04704f3a3e52ff02da585d2264ddbf5c72c1dd1fac837f614'
SAVE_RECEIPT_SHA = '94036c02b38d71004c679de102de4d0a6ce1c7583dec6dccdb718acb681656d2'
FINAL_SHA = '1e257478b7ef3eed607157cd10a8aa8c009bcc2ab04890e00605e603d5ed5e2b'
EPOCH = 'recovery'
YEARS = tuple(range(3441, 3452))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': '1c82796b14c67e8231da21f18dc5a4912b6ae12eb0dc6d9d14764651048490f1',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1179,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3451,
 'last_native_turn': 1351,
 'prior_files_unchanged': 140,
 'confirmed_original_action': 1208,
 'save_sha256': 'e14daa1e2b6e4ae04704f3a3e52ff02da585d2264ddbf5c72c1dd1fac837f614',
 'strict_world_sha256': '1e257478b7ef3eed607157cd10a8aa8c009bcc2ab04890e00605e603d5ed5e2b',
 'measured_boom_clear_year': 3451,
 'separate_original_workshop_inputs': 9,
 'original_fungus_ack': 1174,
 'recovered_cadence_saves': 15,
 'recovered_ordinary_turns': 144}
SOURCE = {'archive_sha': '2d2e08772190a1c0d26bb7c899ebb2777cb072da22df644fa9f3ec9aebc81b36',
 'manifest_sha': 'c687d363a0f10b11e71c510eb3d45b9866cf0bf6366d01ab0a94511099842b7f',
 'timeline_sha': '2fe2f796ef8ea81812b5a14f14807667b3c6e4998516f356c41638f218bafb8c'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1130, 1209))
            and Counter(e['action'] for e in entries) ==
                {'click': 34, 'decision-required': 24, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(1206, 'ctrl+s', 3451)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '5cfb334fa201fd8535e07be55508f23583c1643f2c68ff68c12ee47b63bfc6b7',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3441' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1120
            and prior['original_journal'][-1]['index'] == 1120
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1340 save seam differs')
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
                    'Original overlapped MY3441 world, frame or epoch differs')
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
    workshop_actions = typed['same_year_workshop_actions']
    prior_boom = next(e for e in prior['audit']['episodes']
                      if e['source_id'] == 'campaign-my3441-recovered-oak-industrial-boom.measured-control')
    require(prior_boom['source']['sha256'] == BOOM_RECEIPT
            and prior_boom['acknowledgment']['index'] == 1113, 'Frozen original boom source differs')
    episodes = project_events(events, journal, route, worlds, workshop_actions)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1120},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_workshop_actions': workshop_actions, 'save_game': scheduled}}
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year in (3448, 3451)), mid + 1)})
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
            (1351, 3451, 1350, 333600, 1208, 140)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1350.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1208, [437, 512])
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
                  row('filename-glyphs', 'TRACE1350.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3451', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds, audit['same_year_workshop_actions']) == episodes,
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3441.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (10,) * 10 + (12,), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (33, 50 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 153360
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1370},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3441-recovered-mmi-drop-pods-copter-and-exact-cancel': '1da392bb0cdc8023d3bb1839b61c6118f66b6bdce047a489bb3640944b77d0bf',
 'campaign-my3447-recovered-book-of-planet-interlude-title.measured-control': 'a2630eeabbc42ec91e85b3db711ee6618dc034650e2314c4a848bfa667ab022a',
 'campaign-my3447-recovered-book-of-planet-interlude-story.measurement-and-input': '36ab7233ed9d5cf6b8295987ba99c55bddc83680141f13ca7c813f6ab15d1295',
 'campaign-my3447-recovered-book-of-planet-interlude-full-story-and-exact-return': 'fa51912bade2e5e2b2a82844df7a11be237c256a1b31054f625b6ac1cacabe8f',
 'campaign-my3447-recovered-book-of-planet-interlude-physical-click-transport': '661886cb73ab23402b8852589bd42943444e9e3fb5063ff7e0ee0ac60c9d0818',
 'campaign-my3447-recovered-oak-fungus-destroys-farm.measured-control': '9756ffb7ce0938ece41fdfbf9fc5e44debbaff3665eb9e5d909760827f5fb9be',
 'campaign-my3451-recovered-original-industrial-boom-native-calendar': 'aff3df2ef0ab7aec5e27c205ae444dd0a34e098c82eac76d11439a0415110822'}
BOOM_RECEIPT = 'd73adbc3b0cf6a4928b0d01675f9bd40578f31a4a30c38667e4eaa5bfcb39a49'


def project_events(raw, journal, route, worlds, workshop_actions):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(event | {'source_id': name, 'epoch': EPOCH})
    workshop, title, story, interlude, transport, fungus, boom = episodes
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}

    m = workshop['measurement']
    require(workshop_actions == [{k: v for k, v in a.items() if k != 'screen'} for a in m['original_actions']]
            and [a['index'] for a in workshop_actions] == list(range(1121, 1130))
            and m['original_before_world']['sha256'] == route[0]['source']['checkpoint_sha256']
            and m['original_after_cancel_world']['sha256'] == m['terminal_original_world_sha256']
            and m['same_world_after_cancel'] is True and not (m['applied'] or m['queued'])
            and [s['ability_flags'] for s in m['native_draft_samples']] == [0, 16, 0]
            and m['native_draft_samples'][-1]['chassis_id'] == 6
            and len(m['current_visible_copter_choices']) == 9
            and [[q['value'] for q in sample['quotes']] for sample in m['exact_painted_quotes']]
                == [[48, 48], [72, 72], [48, 48]], 'Original draft, quotes or same-year return differs')
    workshop.update(year=3441, separate_input_scope=True)
    choice, copter = m['measured_original_drop_pods_choice'], m['measured_original_copter_card']
    workshop['paint'] = [row('drop-pods', choice['label'], choice['bounds']),
                         row('copter', copter['label'], copter['painted_bounds'])]
    workshop['paint'].extend(row(f"{sample['stage']}-{q['role']}", str(q['value']), q['painted_bounds'])
                             for sample in m['exact_painted_quotes'] for q in sample['quotes'])

    tm, sm, im, xm, fm = (e['measurement'] for e in (title, story, interlude, transport, fungus))
    for event in (title, story, interlude, transport, fungus):
        event['year'] = 3447
    title['paint'] = [row(f'title-{i}', glyph['text'], glyph['bounds'])
                      for i, glyph in enumerate(tm['title_glyphs'])]
    title['paint'].append(row('ok', 'OK', tm['original_ok_bounds']))
    title['input'] = frame_match(actions, tm['source_original_frame'], [511, 492], 3447, 1172)
    require(title['input'] is not None
            and all(sm['predecessor_title_acked'][k] == actions[1172][k]
                    for k in ('index', 'action', 'point', 'native_year'))
            and im['original_title']['sha256'] == title['source']['sha256']
            and im['story']['sha256'] == story['source']['sha256']
            and im['direct_physical_transport'][-1]['sha256'] == transport['source']['sha256']
            and im['external_original_story_click_is_not_a_generated_primary_journal_entry'] is True
            and xm['transport_exit_code'] == 0
            and xm['original_game_action'] == sm['next_genuine_physical_gameplay_click'] == [314, 326]
            and tm['original_full_world']['sha256'] == sm['original_full_world']['sha256']
                == im['before_after_story_worlds'][0]['sha256']
            and sm['title_story_wait_native_world_same'] is True
            and im['only_changed_observed_world_field'] == 'all_faction_diplomacy.modal 1→0',
            'Original story transport or native readback differs')
    story['paint'] = [row('story-body', 'Measured story body', sm['verified_story_body_bounds']),
                      row('opening-words', sm['only_measured_opening_words']['text'],
                          sm['only_measured_opening_words']['bounds'])]
    transport['separate_input_scope'] = True

    tiles = fm['native_tile_rows']
    old, new = tiles[0][9], tiles[-1][9]
    require(fm['observed_terrain_tile'] == [5, 33] and fm['in_recorded_work_radius'] is False
            and all(t[1:3] == [5, 33] for t in tiles)
            and tiles == [tiles[0]] * 3 + [tiles[-1]] * 3
            and old & 32768 and not new & 32768 and not old & 32 and new & 32
            and old ^ new == 32768 | 32
            and fm['all_faction_worlds'][0]['sha256'] == stages[3446]['source']['checkpoint_sha256']
            and fm['all_faction_worlds'][4] == im['before_after_story_worlds'][1],
            'Original farm and fungus tile or phase source differs')
    fungus['paint'] = [row(k, fm[k]['text'], fm[k]['bounds']) for k in ('painted_title', 'painted_warning')]
    fungus['paint'].append(row('ok', 'OK', fm['original_ok_bounds']))
    fungus['input'] = frame_match(actions, fm['original_notice_render'], [511, 432], 3447, 1174)
    require(fungus['input'] is not None, 'Original fungus warning pre-click frame differs')

    m = boom['measurement']
    require(m['painted_announcement']['sha256'] == BOOM_RECEIPT
            and m['actual_notice_ack']['index'] == 1113
            and m['first_observed_post_notice_zero_raw_byte_292'] == 3451
            and m['first_observed_post_notice_match_to_pre_notice_mineral_intake'] == 3451,
            'Original prior boom or expiry audit differs')
    boom['year'] = 3451
    for sample, stage in zip(m['settled_city_samples'][1:], route, strict=True):
        year = stage['year']
        oak = sample['nearby_oak']
        q = oak_queue(worlds[stage['world']])
        require((sample['year'], sample['native_turn'], sample['world']['sha256']) ==
                (year, stage['native']['turn'], stage['source']['checkpoint_sha256'])
                and (oak['row_byte_292'], oak['stored_intakes'][1]) == (3451 - year, 12 if year < 3451 else 2)
                and (oak['tile'], oak['native_project'], oak['stored_minerals']) ==
                    (q['tile'], q['project'], q['minerals'])
                and sample['gaian_q74_actors'] == 0, 'Original boom calendar or settled queue differs')
    return episodes


if __name__ == '__main__':
    main()
