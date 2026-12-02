"""Normalize the owner-typed original Crossfire T1360–T1370 continuation."""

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

TYPED_SHA = '1a5f367e6119aca533cc5df4d1a6a08336b268311714bb69a8814fc6c21efe99'
TYPED_BYTES = 4091893
PRIOR_SHA = '1aa748d524e949dec71be5168bc4bc975c9d98d41918dd6b2ee39026042c696c'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '203ac20eb9f91a4b4dab5df8500d7540145e8a1defe6728fd96f1ac1128f4e4b'
SAVE_SHA = 'e2a5b295491bf87b74f5d2d04b1ade6d9ce062406bd217646cd35b0e6bded862'
SAVE_RECEIPT_SHA = 'f8c814930ff42f960a60c1fb4449b966c2622b4a547710cf1bcbfc884dddd132'
FINAL_SHA = '68d5ed8d6c748cb9ac131489c3a601112c693e26b03427cac9c83cdd5954c05c'
EPOCH = 'recovery'
YEARS = tuple(range(3461, 3472))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'f81e9d5e7a308796ea2db1a22ed22cc0a8a7adac4650c1187894f0a2b3901eb2',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1263,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3471,
 'last_native_turn': 1371,
 'prior_files_unchanged': 142,
 'confirmed_original_action': 1370,
 'save_sha256': 'e2a5b295491bf87b74f5d2d04b1ade6d9ce062406bd217646cd35b0e6bded862',
 'strict_world_sha256': '68d5ed8d6c748cb9ac131489c3a601112c693e26b03427cac9c83cdd5954c05c',
 'original_hq_market_action': 1288,
 'original_network_backbone_authorization': 1329,
 'recovered_cadence_saves': 17,
 'recovered_ordinary_turns': 164}
SOURCE = {'archive_sha': '18d74bc312826265803cc3d7f3f07c7d244e419cde22a2296f96fac5385b09d6',
 'manifest_sha': '27c0942680a7e3a560b95043479c2ac1905a22049b5ab4a970143252e865c280',
 'timeline_sha': '7a9cf3ffca7209196cba8a20e894fd9d9dcca5dee7b99cf491d9fbf39f625538'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1289, 1371))
            and Counter(e['action'] for e in entries) ==
                {'click': 36, 'decision-required': 25, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(1368, 'ctrl+s', 3471)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '2e2ac6a094fe0814eff306e27dfe09fa5b32aedfef9127442f95b16aebb9aa28',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3461' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1285
            and prior['original_journal'][-1]['index'] == 1285
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1360 save seam differs')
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
                    'Original overlapped MY3461 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [33])] if year == 3466 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    market_actions = typed['same_year_market_command_actions']
    episodes = project_events(typed['special_events'], journal, route, worlds, market, market_actions)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1285},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_market_command_actions': market_actions, 'save_game': scheduled}}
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
            (1371, 3471, 1370, 333600, 1370, 142)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1370.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1370, [437, 512])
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
                  row('filename-glyphs', 'TRACE1370.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3471', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds, market, audit['same_year_market_command_actions']) == episodes,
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3461.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (0, 2, 4, 6, 8, 10, 12, 14, 0, 2, 4), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (33, 270 + 11 * offset) if offset < 5 else (21, 11 * (offset - 5))
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:1'] == 0
            and hive['faction_market_native_fields']['player:1'] == {'stake': 0, 'deadline_turn': 0}
            and hive['faction_energy']['player:2'] == 207122
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1390},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3461-recovered-zero-reserve-market-command-and-exact-return': '0082af7d2fe5886d89195eda7b736093d9d6b7c46c360784928a77b4df6e80f6',
 'campaign-my3461-recovered-zero-reserve-market-hq-menu.measured-control': 'fe7e4fd82085fca6b85680b8d9c7a050e04a42736b14c1d54adbaa37cb886858',
 'campaign-my3461-recovered-zero-reserve-market-main-menu.measured-control': '87b99b4a0a236f7e20bf8ee79f0a207171880b720f7ae3bc71d3de794db924cf',
 'campaign-my3466-recovered-digital-sentience-award.native-and-unlock': 'db03de1ab30323a9b370ea0181dca3bd33ded861e7c7e06fcb59ba109a96b5d8',
 'campaign-my3466-recovered-graviton-theory-chosen.receipt': '10311642654b817bb7c0e212b465ed9287e6c925d47bf108a694ef46c2b68e94',
 'campaign-my3466-recovered-post-digital-sentience-surface.actual-cards': 'c6c789ed0797b3e5ceabdad7d1e4b8f45334d5f23feb278cb4cab5cabe8697fe',
 'campaign-my3466-recovered-post-digital-sentience-surface.actual-route': 'd6ba583d5547291245112e6972ad1bdbcad83b0d9171a00591ac54109b3b3f70',
 'campaign-my3467-recovered-hive-network-backbone-authorized.measured-control': '18e6047210c0ae6bcef219dadd6660edc731d26e2470102a6e0e7328c283c52c',
 'campaign-my3468-recovered-hive-network-backbone-authorization-through-settled': '19b87f9d6ab69369714fb6f4405f6f8e56ffbd95d5366b2a782bc4b139f738ca',
 'campaign-my3468-recovered-hive-network-backbone-completed.measured-control': '4017b1f3c79a32d83fa7afcb45a92f49d03849bcba9293a7564837c8a6bea488',
 'campaign-my3470-recovered-hercules-perihelion.measured-control': '980c698461f9b7a6a61ad7fa8cdf6d80e6c4d8a333237b53685b5d6900026e13'}


def project_events(raw, journal, route, worlds, market, market_actions):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(event | {'source_id': name, 'epoch': EPOCH})
    command, hq, menu, award, chosen, cards, directed, authorized, closure, completed, hercules = episodes
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}

    def world(year):
        return worlds[stages[year]['world']]

    def match_record(actual, index):
        return all(actual[k] == actions[index][k] for k in ('index', 'action', 'point', 'native_year'))

    m = command['measurement']
    first = market[0]['measurement']
    require(market_actions == [{k: v for k, v in a.items() if k != 'screen'}
                               for a in m['original_actual_actions']]
            and [a['index'] for a in market_actions] == [1286, 1287, 1288]
            and m['original_before_world']['sha256'] == stages[3461]['source']['checkpoint_sha256']
            and m['exact_native_pre_market']['sha256'] == market[0]['source']['sha256']
            and m['original_market_control']['sha256'] == hq['source']['sha256']
            and m['original_observed_reserves'] == first['faction_energy']
            and m['original_observed_market_words'] == first['faction_market_native_fields']
            and first['faction_energy']['player:1'] == 0
            and m['same_world_after_return'] is True and m['original_quote_or_notice_observed'] is False
            and m['native_modal_before_and_after'] == [0, 0]
            and m['original_worlds'][0]['sha256'] == m['original_worlds'][-1]['sha256']
                == m['terminal_original_world_sha256'], 'Original zero-reserve Market scope differs')
    command.update(year=3461, separate_input_scope=True)
    turn = m['returned_map_original_turn_complete']
    command['paint'] = [row('turn-complete-label', turn['text'], turn['bounds'])]
    for event, action in ((menu, market_actions[1]), (hq, market_actions[2])):
        control = event['measurement']
        require(control['next_point'] == action['point'], 'Original named Market menu point differs')
        checked_click_inside(action['point'], control['box'])
        glyph = control['painted_control']
        event.update(year=3461, separate_input_scope=True)
        event['paint'] = [row('menu-row', glyph['text'], control['box']),
                          row('menu-label', glyph['text'], glyph['bounds'])]

    am, cm, dm, sm = (e['measurement'] for e in (award, cards, directed, chosen))
    for event in (award, cards, directed, chosen):
        event['year'] = 3466
    prior, current = [world(y)['native']['players'][0] for y in (3465, 3466)]
    require(am['original_sources'][0]['sha256'] == stages[3465]['source']['checkpoint_sha256']
            and (prior['research_target'], prior['research_accumulated']) == (33, 314)
            and 33 not in prior['owned_tech_ids'] and 33 in current['owned_tech_ids']
            and (current['research_target'], current['research_accumulated']) == (21, 0)
            and 21 not in current['owned_tech_ids'] and sm['chosen_tech_owned'] is False
            and am['observed_labs'] == [314, 325] and am['observed_targets'] == [33, -1]
            and sm['native_labs'] == [325, 0] and sm['native_targets'] == [-1, 21]
            and dm['measured_chooser']['sha256'] == cards['source']['sha256']
            and dm['exact_original_world']['sha256'] == cm['checkpoint_sha256']
                == am['original_sources'][1]['sha256']
            and dm['frame']['sha256'] == cm['frame_sha256']
            and sm['original_award']['sha256'] == award['source']['sha256']
            and sm['original_chooser']['sha256'] == directed['source']['sha256']
            and dm['original_offer_native_ids'] == {'GRAVITON THEORY': 21, 'SENTIENT ECONOMETRICS': 75}
            and dm['selected_card'] in cm['first_card_row']
            and all(match_record(a, i) for a, i in zip(sm['original_actions'], (1324, 1325), strict=True)),
            'Original Digital Sentience award or Graviton Theory choice differs')
    award['paint'] = [row(key, am[key]['text'], am[key]['bounds']) for key in ('header', 'title')]
    award['paint'].extend(row(f'unlock-{i}', glyph['text'], glyph['bounds'])
                          for i, glyph in enumerate(am['painted_unlocks']))
    award['paint'].append(row('ok', 'OK', am['original_ok_bounds']))
    cards['paint'] = [row('caption', cm['caption']['painted_label'], cm['caption']['bounds'])]
    for card in cm['first_card_row']:
        column = card['column']
        labels = card['title_rows']
        cards['paint'].append(row(f'card-{column}', ' '.join(x['painted_label'] for x in labels),
                                  card['card_bounds']))
        cards['paint'].extend(row(f'card-{column}-label-{i}', glyph['painted_label'], glyph['bounds'])
                              for i, glyph in enumerate(labels))
    checked_click_inside(dm['input'], dm['selected_card']['card_bounds'])
    award['input'] = frame_match(actions, am['original_sources'][2], [512, 658], 3466, 1324)
    cards['input'] = frame_match(actions, {'sha256': cm['frame_sha256']}, dm['input'], 3466, 1325)
    require(award['input'] is not None and cards['input'] is not None, 'Original research pre-click frame differs')

    pair = closure['measurement']
    for event, ack, index in zip((authorized, completed), pair['original_acknowledgements'],
                                 (1329, 1338), strict=True):
        m = event['measurement']
        year = m['actual_notice_year']
        require(m['project'] == 91 and m['pending_native_turn'] == year - 2101
                and match_record(ack, index) and actions[index - 1]['action'] == 'decision-required',
                'Original Network Backbone acknowledgment differs')
        lines = (m['original_painted_lines'] if 'original_painted_lines' in m
                 else [m['original_title'], *m['original_notice_lines']])
        event['year'] = year
        event['paint'] = [row(f'notice-line-{i}', line['text'], line['bounds']) for i, line in enumerate(lines)]
        event['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
        event['acknowledgment'] = actions[index]
        event['input'] = frame_match(actions, m['original_sources'][0],
                                     m['next_measured_original_input'], year - 1, index)
    auth, finished = (e['measurement'] for e in (authorized, completed))
    old, new = finished['registries']
    require(pair['original_authorization']['sha256'] == authorized['source']['sha256']
            and pair['original_completion']['sha256'] == completed['source']['sha256']
            and old['checkpoint_sha256'] == stages[3467]['source']['checkpoint_sha256']
            and [r['project_location_slot'] for r in (old, new)] == [-1, 0]
            and auth['native_project_queue_samples'] ==
                [world(3466)['queues'][0], world(3467)['queues'][0]]
            and old['project_city_queues'] == [world(3467)['queues'][0]]
            and pair['original_settled_placements'] == [-1, 0, 0]
            and pair['project_placement'] == [1, 3]
            and pair['final_queue'] == world(3468)['queues'][0]
            and [r['sha256'] for r in pair['source_strict_worlds']] ==
                [stages[y]['source']['checkpoint_sha256'] for y in (3466, 3467, 3468)],
            'Original Network Backbone queue or installed site differs')
    closure['year'] = 3468

    m = hercules['measurement']
    hercules['year'] = 3470
    hercules['paint'] = [row(f'notice-line-{i}', line['text'], line['bounds'])
                         for i, line in enumerate(m['actual_rendered_notice_lines'])]
    hercules['paint'].append(row('ok', 'OK', m['observed_control']))
    hercules['input'] = frame_match(actions, {'sha256': m['current_frame_sha256']}, m['original_ack'], 3470, 1356)
    return episodes


if __name__ == '__main__':
    main()
