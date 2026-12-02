"""Normalize the owner-typed original Crossfire T1320–T1330 continuation."""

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

TYPED_SHA = '0b4253e386c65d40accc9446adc15bbeed22c96cc6c34cf151e9a84b7356fb8d'
TYPED_BYTES = 4203728
PRIOR_SHA = 'a7ce03e86fe8efb4fd3e5830bc21e458b2867cc656f2489430378a41024101dd'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = '3874326c4482407771c41948871dd61eafd2527ed4499849d6df8a655a7d6728'
SAVE_SHA = 'a0d7a95ce5c63c5d77cd932462536c29767d9c4476719e90b6f410835b797a6c'
SAVE_RECEIPT_SHA = 'f5532892010b8cf7330f72debf77976188b848be1c23158f6c95551a6782f262'
FINAL_SHA = '9575a723f2054aa039518a99157e5a445775eca95dac2437ddd6a1a421e40d99'
EPOCH = 'recovery'
YEARS = tuple(range(3421, 3432))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'dc014ebc23ff728a09831f9b493b3b40e9fdb7cd3a01d41b524a3fade64af74f',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 1004,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3431,
 'last_native_turn': 1331,
 'prior_files_unchanged': 138,
 'confirmed_original_action': 1030,
 'save_sha256': 'a0d7a95ce5c63c5d77cd932462536c29767d9c4476719e90b6f410835b797a6c',
 'strict_world_sha256': '9575a723f2054aa039518a99157e5a445775eca95dac2437ddd6a1a421e40d99',
 'severe_hail_original_ack': 1007,
 'observed_lost_solar_collectors': 2,
 'recovered_cadence_saves': 13,
 'recovered_ordinary_turns': 124}
SOURCE = {'archive_sha': '7136fd19a420bef67acdd33d3835262a73ac67581c2d62f6a1418c061a5b7d4f',
 'manifest_sha': '9c0be97fd3cae81b0a5fc9aff39c6d070a5da88860803ef7d53802785b09f407',
 'timeline_sha': 'a97a1e3188a16e4f74662e35cfffe55e67d2505647a0bd440119e1963dbf2f1b'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(948, 1031))
            and Counter(e['action'] for e in entries) ==
                {'click': 36, 'decision-required': 26, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(1028, 'ctrl+s', 3431)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            'e3680bff3695ad997ba0323931fdc4f8e7889a023f37340446b8cfed51b20150',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3421' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 947
            and prior['original_journal'][-1]['index'] == 947
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1320 save seam differs')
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
                    'Original overlapped MY3421 world, frame or epoch differs')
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
    episodes = project_events(events, journal, route, worlds, notices)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 947},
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
            (1331, 3431, 1330, 333600, 1030, 138)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1330.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 1030, [437, 512])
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
                  row('filename-glyphs', 'TRACE1330.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3431', 'paint': paint}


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
    require(project_events(raw_events, journal, route, worlds, measurements) == episodes,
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3421.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (5, 7, 9, 11, 13, 15, 1, 3, 5, 7, 9), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (41, 154 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 104825
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1350},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3429-recovered-socialism-tunnels-severe-hail.measured-control': '30d0c92f68deccf48b6cd80d831790d480c2c14605c6a24086d9f0a96e2af165',
 'campaign-my3429-recovered-socialism-tunnels-severe-hail.original-city': '7b2bf657dea374fb0859139147722e337a1b7b0de337b151cfc7bc20e9794860',
 'campaign-my3430-recovered-oak-nutrient-resource-depletion.measured-control': 'c71743fb8a9a6dff8d919d29d681bb4034209bd9105329dc54690fb79197396b',
 'campaign-my3430-recovered-dated-hail-and-oak-nutrients-settled': 'f12cc277657702396cf68b6aa40a81615358ae867d41a5113825a59c39eb09f7',
 'campaign-my3427-recovered-orbital-build-0984.measured-control': '1fe23e13d16fc3a226829aef15e5d5a44b1f0210dd614eda262a75eece9d52fb',
 'campaign-my3428-recovered-orbital-build-0993.measured-control': '47c34252f1b27c52ed8bd931f3a35678140bd6a6df658961858d71125b5650ad',
 'campaign-my3429-recovered-orbital-build-1002.measured-control': '0751ef9b8a15842756497939ff70c2f2578dc36bd264479088a766d8a2a76077'}


def project_events(raw, journal, route, worlds, notices):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        m = event['measurement'].copy()
        if 'all_changed_tile_items_or_flags' in m:
            m['all_changed_tile_count'] = len(m.pop('all_changed_tile_items_or_flags'))
        body = {'source': event['source'], 'measurement': m}
        canonical = json.dumps(body, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(body | {'source_id': name, 'epoch': EPOCH})
    hail, city, nutrient, paired, *orbitals = episodes
    hm, cm, nm, pm = (e['measurement'] for e in episodes[:4])
    stages = {s['year']: s for s in route}
    actions = {a['index']: a for a in journal}

    def checkpoint(year):
        return stages[year]['source']['checkpoint_sha256']

    def market_world(year):
        return next(e['measurement']['world']['sha256'] for e in notices
                    if e['id'] == f'{EPOCH}:MY{year}:market')

    require(hm['original_location'] == cm['identified']
            and [cm['identified']['base'][k] for k in ('runtime_id', 'owner', 'x', 'y')] == [18, 2, 5, 3]
            and hm['source_original_city']['sha256'] == city['source']['sha256']
            and [r['sha256'] for r in hm['sampled_worlds']] ==
                [checkpoint(3428), orbitals[-1]['measurement']['pending_snapshot_sha256'],
                 market_world(3429), cm['source_sha256']]
            and hm['sampled_world_solar_totals'] == [7, 7, 7, 5],
            'Original hail source, site or Solar census differs')
    require([r['tile'] for r in hm['lost_solar']] == [[3, 3], [4, 2]]
            and len({tuple(tile) for tile in hm['verified_original_city_radius']}) == 21,
            'Original hail sites or calibrated radius differ')
    for loss, settled in zip(hm['lost_solar'], pm['solar_site_rows'], strict=True):
        rows = loss['rows']
        require(loss['tile'] == settled['tile'] and loss['tile'] in hm['verified_original_city_radius']
                and all(tile[1:3] == loss['tile'] for tile in rows)
                and rows[:3] == [rows[0]] * 3 and rows[0][:9] == rows[-1][:9]
                and rows[0][10:] == rows[-1][10:]
                and rows[0][9] ^ rows[-1][9] == loss['hailing_item_xor'] == 64
                and rows[0][9] & 64 and not rows[-1][9] & 64
                and settled['settled_rows'] == [rows[-1]] * 2,
                'Original scoped Solar loss or settled persistence differs')
    change, = nm['related_geographic_region_changes']
    item = pm['oak_resource_items']
    require(change['tile'] == item['tile'] == [4, 38]
            and [r[9] for r in change['phases']] == [item['before']] * 2 + [item['at_notice']]
            and item['at_notice'] == item['after']
            and item['before'] ^ item['at_notice'] == item['cleared_mask'] == 1024
            and change['pending_delta'] == {'items_xor': 1024, 'flags_xor': 0}
            and [r['sha256'] for r in nm['worlds'][:2]] == [checkpoint(3429), market_world(3430)]
            and [r['sha256'] for r in pm['strict_source_worlds']] == [checkpoint(3429), checkpoint(3430)]
            and pm['hive_hail']['sha256'] == hail['source']['sha256']
            and pm['nutrient_notice']['sha256'] == nutrient['source']['sha256'],
            'Original Oak nutrient item or paired source differs')
    for event, year, lines, bounds, glyph, measured_frame, index in (
        (hail, 3429, hm['original_painted_notice_lines'], hm['original_ok_bounds'],
         hm['original_ok_label'], hm['notice_frame'], 1007),
        (nutrient, 3430, [nm['title'], nm['notice']], nm['ok_bounds'],
         nm['ok_label'], nm['source_frames'][0], 1016),
    ):
        action = actions[index]
        require((action['native_year'], action['point']) == (year, [511, 432])
                and actions[index - 1]['action'] == 'decision-required',
                'Original geography acknowledgment differs')
        checked_click_inside(action['point'], bounds)
        event.update(year=year, acknowledgment=action)
        event['paint'] = [row(f'notice-line-{i}', element['text'], element['bounds'])
                          for i, element in enumerate(lines)]
        event['paint'].extend([row('ok', 'OK', bounds), row('ok-label', glyph['text'], glyph['bounds'])])
        event['input'] = frame_match(actions, measured_frame, action['point'], year, index)
    for recorded, index in zip(pm['original_acknowledgements'], (1007, 1016), strict=True):
        require(all(recorded[k] == actions[index][k] for k in ('index', 'action', 'point', 'native_year')),
                'Original paired acknowledgments differ')
    city['year'], paired['year'] = 3429, 3430

    for event, index in zip(orbitals, (985, 994, 1003), strict=True):
        m = event['measurement']
        year = m['year']
        earlier = worlds[stages[year - 1]['world']]
        require(m['previous_sha256'] == checkpoint(year - 1) and m['prior_queue'] == earlier['queues'][8]
                and m['pending_queue']['tile'] == m['original_tile'] == [1, 53],
                'Original orbital notice queue or source differs')
        event['year'] = year
        event['paint'] = [row(key, m[key]['text'], m[key]['bounds'])
                          for key in ('original_title', 'original_notice')]
        event['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
        event['input'] = frame_match(actions, {'sha256': m['original_frame_sha256']},
                                     m['next_measured_point'], year - 1, index)
        require(event['input'] is not None, 'Original orbital pre-click frame differs')
    return episodes


if __name__ == '__main__':
    main()
