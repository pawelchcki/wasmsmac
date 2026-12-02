"""Normalize the owner-typed original Crossfire T1330–T1340 continuation."""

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

TYPED_SHA = '9ad3cf155673a8fa0e4d415b230ab2f50f8ffed8cb3170e77c3855bcf6542ef3'
TYPED_BYTES = 4115411
PRIOR_SHA = '024644754d127408ad2da38e85b426363efee9f4fbb8cd0ed71aa2e0614a5d70'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'a0d7a95ce5c63c5d77cd932462536c29767d9c4476719e90b6f410835b797a6c'
SAVE_SHA = 'd8db90e4e1ae455c581610e0f55531cf15dbf7bdaea69ad3f1cdb5c5473cdb5e'
SAVE_RECEIPT_SHA = '511b50c9db7bb6a6b8fa7a15e4270c80ed22f44dcb519d2b8ce0b7706559caca'
FINAL_SHA = '75ea4861a09fd1c8b473c8b6d157aa421d683f21c97c3bb83c5eb0e316a1c887'
EPOCH = 'recovery'
YEARS = tuple(range(3431, 3442))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': '7136fd19a420bef67acdd33d3835262a73ac67581c2d62f6a1418c061a5b7d4f',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1125,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3441,
 'last_native_turn': 1341,
 'prior_files_unchanged': 139,
 'confirmed_original_action': 1120,
 'save_sha256': 'd8db90e4e1ae455c581610e0f55531cf15dbf7bdaea69ad3f1cdb5c5473cdb5e',
 'strict_world_sha256': '75ea4861a09fd1c8b473c8b6d157aa421d683f21c97c3bb83c5eb0e316a1c887',
 'original_research_selection': 1078,
 'measured_project_completions': [1100, 1109],
 'measured_boom_ack': 1113,
 'recovered_cadence_saves': 14,
 'recovered_ordinary_turns': 134}
SOURCE = {'archive_sha': '1c82796b14c67e8231da21f18dc5a4912b6ae12eb0dc6d9d14764651048490f1',
 'manifest_sha': '4268fcd211802365c4e17251ebb228dd9470b57ed1f7926beb4f2906db2731e2',
 'timeline_sha': '5a86a7de734f8568c2a3d36d0e68b7d68ab77dbc5ed124af4d861c9050ed6cfc'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1035, 1121))
            and Counter(e['action'] for e in entries) ==
                {'click': 38, 'decision-required': 27, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(1118, 'ctrl+s', 3441)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '7ae9d88d779c600f8aa3d8df77f1dc0edf531fbcebe96b14d92d832cf83ba339',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3431' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1030
            and prior['original_journal'][-1]['index'] == 1030
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1330 save seam differs')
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
                    'Original overlapped MY3431 world, frame or epoch differs')
        else:
            changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                       'target_before': o['research_target'], 'target_after': n['research_target']}
                       for o, n in zip(previous, players, strict=True)}
            require(w['research_changes'] == changes and [(k, e['acquired']) for k, e in changes.items() if e['acquired']] == ([('1', [41])] if year == 3437 else []),
                    'Original observed research transition differs')
        previous = players
    require(route[-1]['source']['checkpoint_sha256'] == FINAL_SHA, 'Original last strict settlement digest differs')
    notices = project_measurements(typed['market_notice_measurements'], typed['riot_notice_measurements'], journal)
    market = project_market(typed['settled_market_native'], route, worlds)
    require(route[0] == anchor, 'Original overlapped Market witness differs')
    events = typed['special_events']
    satellite_actions = typed['same_year_satellite_actions']
    episodes = project_events(events, journal, route, worlds, satellite_actions)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1030},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_satellite_actions': satellite_actions, 'save_game': scheduled}}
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year == 3439), mid + 1)})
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
            (1341, 3441, 1340, 333600, 1120, 139)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1340.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1120, [437, 512])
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
                  row('filename-glyphs', 'TRACE1340.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3441', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds, audit['same_year_satellite_actions']) == episodes,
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3431.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (9, 11, 13, 15, 1, 3, 5, 7, 9, 11, 10), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (41, 264 + 11 * offset) if offset < 6 else (33, 6 + 11 * (offset - 6))
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 127534
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1360},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3431-recovered-satellite-report-and-exact-return': '5c3ebf1efc92675f2e4c3e4f89cd4dd86bd92762f5c4d70eb36a97b62c85de86',
 'campaign-my3431-recovered-satellite-summary.measured-report': '9690eed5cfbcf451f3eb970e80d974aa586def13987bc544467b56d8248404fb',
 'campaign-my3437-recovered-mind-machine-interface-award.elements': '6bcb55da9e404bfe9479197548ad90da2783b12b23d98e438accf87f2a89642b',
 'campaign-my3437-recovered-mind-machine-interface-award.native-and-unlock': '315dfbfe2c4123bb2e44b2b45443d83116181f47ddf6cbe601c92b4d56bdd8d4',
 'campaign-my3437-recovered-post-mind-machine-interface-surface.elements': '21852f5d9ada652dd19802669349b9f9b7f602776be401092e62f1b563c8da88',
 'campaign-my3437-recovered-post-mind-machine-interface-surface.actual-route': 'e92c5201579f7fa626cf187d9c699b642ead99aefe520bbc44b707ba6f122ff9',
 'campaign-my3437-recovered-digital-sentience-chosen.receipt': '149ba63122091a6926c4514a6caca1c333d1b152283ff87e1aa5bcb572ad100e',
 'campaign-my3439-recovered-hive-cloudbase-academy-authorized.measured-control': '7fae5c01e363df1980d5fbae0a71a71880cb8c3ff566d8f8489227e32005d4a7',
 'campaign-my3439-recovered-hive-cyborg-factory-authorized.measured-control': '8802c6227672b514604a3634726c6324e1b0f4749b34ac304048cc961de643d2',
 'campaign-my3440-recovered-hive-cloudbase-academy-completed.measured-control': 'c280a49b1d6e68aadd61d6978de28c91a877d4b899bfa65d9fa28e8e9345b555',
 'campaign-my3441-recovered-hive-cyborg-factory-completed.measured-control': 'b3d55a611d777e64b124fec12c24e3a7a969e063c06d5d8d66268e00c1b4f92f',
 'campaign-my3441-recovered-oak-industrial-boom.measured-control': 'd53860383d30e33e8c0ca01065fdcd24cda9cde11a424b41273d77ae61ae0c8c',
 'campaign-my3441-recovered-hive-two-project-authorizations-completions-and-settlement': 'dd854a0c728559d24341334aca08d9a5989406e55cdf5da752eaa51269fa86ee'}


def project_events(raw, journal, route, worlds, satellite_actions):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        m = event['measurement'].copy()
        if 'rows' in m:
            m['rows'] = [r | {'cells': [{k: c[k] for k in ('column', 'painted_value', 'bounds',
                                                          'original_color', 'original_ocr', 'ocr_detail')}
                                        for c in r['cells']]} for r in m['rows']]
        if 'observed_gaian_native_cities' in m:
            m['observed_gaian_native_cities'] = [
                {k: v for k, v in city.items() if k != 'raw_native_row_hex'}
                for city in m['observed_gaian_native_cities']
            ]
        body = {'source': event['source'], 'measurement': m}
        canonical = json.dumps(body, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(body | {'source_id': name, 'epoch': EPOCH})
    navigation, report, panel, award, chooser, directed, selected, *tail = episodes
    projects, boom, closure = tail[:4], tail[4], tail[5]
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}

    def world(year):
        return worlds[stages[year]['world']]

    nav, survey = navigation['measurement'], report['measurement']
    require(satellite_actions == [
                {k: v for k, v in a.items() if k != 'screen'} for a in nav['original_actual_actions']]
            and [a['index'] for a in satellite_actions] == list(range(1031, 1035))
            and nav['same_world_after_return'] is True
            and nav['full_worlds'][-1]['sha256'] == nav['terminal_original_world_sha256']
            and nav['all_original_faction_counters']['sha256'] == report['source']['sha256']
            and nav['native_turn'] == survey['native_turn'] == route[0]['native']['turn']
            and [r['owner'] for r in survey['rows']] == list(range(1, 8))
            and all(len(r['cells']) == 5 for r in survey['rows'])
            and [c['painted_value'] for c in survey['rows'][1]['cells']] == nav['original_painted_hive_values'],
            'Original Satellite Summary readback or exact return differs')
    navigation.update(year=3431, separate_input_scope=True)
    report['year'] = 3431
    title = survey['original_title']
    report['paint'] = [row('title', title['text'], title['bounds'])]
    report['paint'].extend(row(control['role'], control['glyph']['text'], control['painted_bounds'])
                           for control in survey['controls'])
    report['paint'].extend(row(f"counter-{r['owner']}-{i}", c['painted_value'], c['bounds'])
                           for r in survey['rows'] for i, c in enumerate(r['cells']))

    pm, am, cm, dm, sm = (e['measurement'] for e in (panel, award, chooser, directed, selected))
    for event in (panel, award, chooser, directed, selected):
        event['year'] = 3437
    prior, current = [world(y)['native']['players'][0] for y in (3436, 3437)]
    require(am['prior_world']['sha256'] == stages[3436]['source']['checkpoint_sha256']
            and (prior['research_target'], prior['research_accumulated']) == (41, 319)
            and 41 not in prior['owned_tech_ids'] and 41 in current['owned_tech_ids']
            and (current['research_target'], current['research_accumulated']) == (33, 6)
            and sm['native_targets'] == [-1, 33] and sm['native_labs'] == [324, 6]
            and am['measured_original_award']['sha256'] == panel['source']['sha256']
            and dm['measured_chooser']['sha256'] == chooser['source']['sha256']
            and dm['exact_original_world']['sha256'] == am['award_world']['sha256']
            and sm['actual_original_award']['sha256'] == award['source']['sha256']
            and sm['actual_original_chooser']['sha256'] == directed['source']['sha256']
            and sorted(dm['original_offer_native_ids'].values()) == [21, 33, 58, 76]
            and dm['selected_card'] in cm['cards'], 'Original research samples or chooser sources differ')
    panel['paint'] = [row(k, pm[k]['painted_label'], pm[k]['bounds']) for k in ('headline', 'title', 'ok')]
    panel['paint'].append(row('ok-control', 'OK', pm['ok']['control_bounds']))
    panel['paint'].extend(row(f'{section}-{i}', glyph['text'], glyph['bounds'])
                          for section, glyphs in sorted(am['measured_unlock_sections'].items())
                          for i, glyph in enumerate(glyphs))
    chooser['paint'] = [row('caption', cm['caption']['painted_label'], cm['caption']['bounds'])]
    for card in cm['cards']:
        label = card['title']
        column = card['column']
        chooser['paint'].extend([row(f'card-{column}', label['painted_label'], card['card_bounds']),
                                 row(f'card-title-{column}', label['painted_label'], label['bounds'])])
    panel['input'] = frame_match(actions, {'sha256': pm['frame_sha256']}, [512, 658], 3437, 1077)
    chooser['input'] = frame_match(actions, {'sha256': cm['frame_sha256']}, dm['input'], 3437, 1078)
    checked_click_inside(dm['input'], dm['selected_card']['card_bounds'])
    require(panel['input'] is not None and chooser['input'] is not None, 'Original research pre-click frame differs')

    paired = closure['measurement']
    for event, ref, ack, index in zip(projects, paired['measured_events'], paired['actual_acknowledgements'],
                                      (1089, 1091, 1100, 1109), strict=True):
        m = event['measurement']
        year = m['actual_notice_year']
        require(ref['sha256'] == event['source']['sha256']
                and m['pending_native_turn'] == year - 2101
                and all(ack[k] == actions[index][k] for k in ('index', 'action', 'point', 'native_year'))
                and actions[index - 1]['action'] == 'decision-required',
                'Original project chronology or source differs')
        lines = m['original_painted_lines'] if 'original_painted_lines' in m else [
            m['original_title'], *m['original_notice_lines']]
        project_notice(event, year, lines)
        event['input'] = frame_match(actions, m['original_sources'][0],
                                     m['next_measured_original_input'], year - 1, index)
        require(event['input'] is not None, 'Original project pre-click frame differs')
    closure['year'] = 3441
    terminal = stages[3441]
    require([(r['project_id'], r['project_location_slot']) for r in paired['settled_after_both']]
            == [(105, 0), (87, 1)], 'Original installed project sites differ')
    for r in paired['settled_after_both']:
        require(r['checkpoint_sha256'] == terminal['source']['checkpoint_sha256']
                and r['frame_sha256'] == terminal['source']['frame_sha256']
                and r['project_city_queues'] == [world(3441)['queues'][r['project_location_slot']]],
                'Original paired strict project readback differs')

    m = boom['measurement']
    project_notice(boom, 3441, [m['original_title'], *[line['ocr'] for line in m['painted_lines']]])
    require(actions[1113]['point'] == m['next_measured_original_input'] == [511, 432]
            and actions[1113]['native_year'] == 3441
            and m['original_sources'][-1]['sha256'] == stages[3440]['source']['checkpoint_sha256'],
            'Original Industrial Boom acknowledgment or prior source differs')
    boom['acknowledgment'] = actions[1113]
    boom['input'] = frame_match(actions, m['original_sources'][0], actions[1113]['point'], 3441, 1113)
    boom['settled_stage'] = terminal['id']
    boom['settled_native_cities'] = [
        b for b in world(3441)['native']['bases'] if b['owner'] == 1
    ]
    return episodes


def project_notice(event, year, lines):
    event['year'] = year
    event['paint'] = [row(f'notice-line-{i}', glyph['text'], glyph['bounds']) for i, glyph in enumerate(lines)]
    event['paint'].append(row('ok', 'OK', event['measurement']['original_ok_bounds']))


if __name__ == '__main__':
    main()
