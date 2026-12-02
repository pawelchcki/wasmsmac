"""Normalize the owner-typed original Crossfire T1300–T1310 continuation."""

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

TYPED_SHA = '9eb4761f9a83a29761fb4befb8708eff57265e931a816ad7e609b030ed704d69'
TYPED_BYTES = 4086266
PRIOR_SHA = 'de726ebb441f5eb9306b105f24de9c0121518ae755a2be8954df9fe745a002a6'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'ef3893050712f09771f4bd95ca4ba34bc2a4654c2449baa42c3a5a9f9dc57593'
PRIOR_SAVE_RECEIPT = '5e1d1e54827995dcc3c316d6569d05c27efc60dd4b9522d3d96d015c24f8b14f'
SAVE_SHA = 'ec885bb153440e938226fa145dae281a97ecd8632f467cf5db0e7c85ccfe4e2f'
SAVE_RECEIPT_SHA = 'e127dc00c714cb5af60148d3610876ea23d0e7512b38cffff7a79c1bf3b55a7b'
FINAL_SHA = '79a89c0cc32dacc80d4dc2e223bd3e67afa22829874f3dca3c1f28a47d770e9c'
EPOCH = 'recovery'
YEARS = tuple(range(3401, 3412))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'fc67bc24201584ee29a490ce6c4e6d58dfcfb6a30dfe8446fac563513e44cd48',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 919,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3411,
 'last_native_turn': 1311,
 'prior_files_unchanged': 136,
 'confirmed_original_action': 867,
 'save_sha256': 'ec885bb153440e938226fa145dae281a97ecd8632f467cf5db0e7c85ccfe4e2f',
 'strict_world_sha256': '79a89c0cc32dacc80d4dc2e223bd3e67afa22829874f3dca3c1f28a47d770e9c',
 'network_overload_original_ack': 837,
 'clean_reactor_same_year_inputs': 5,
 'recovered_cadence_saves': 11,
 'recovered_ordinary_turns': 104}
SOURCE = {'archive_sha': 'c7647587b30771065277ac9de24dca3ad039dca20ff98e3f15ac22a7d858408c',
 'manifest_sha': '001207b943dd1282b37e6c1de36f5ed9ec1958f6b7be7599dde1874bd963c467',
 'timeline_sha': 'f67297969a6283ecf8cc03300e50afedd68867e21a5b7d283f47f849303304a3'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(785, 868))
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
                [(865, 'ctrl+s', 3411)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '1ff18c865b5e3b7b6ff6bbc4b806db225a8776202b30ef984b3c78a355b32d5b',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3401' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 779
            and prior['original_journal'][-1]['index'] == 779
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1300 save seam differs')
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
                    'Original overlapped MY3401 world, frame or epoch differs')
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
    reserve = reserve_bracket(notices, market)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 779},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'reserve_bracket': reserve, 'save_game': scheduled}}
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
                                'input': frame_match(actions, m['measured_paint'], [511, 432], year - (year in (3406, 3407)), mid + 1)})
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
            (1311, 3411, 1310, 333600, 867, 136)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1310.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 867, [437, 512])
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
                  row('filename-glyphs', 'TRACE1310.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3411', 'paint': paint}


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
    require(reserve_bracket(measurements, market) == audit['reserve_bracket'],
            'Original reserve bracket differs')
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3401.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (13, 15, 1, 3, 5, 7, 9, 11, 13, 15, 1), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (41, 121 + 11 * offset if offset < 7 else 11 * (offset - 6))
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 53682
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1330},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3401-recovered-clean-reactor-draft-and-exact-cancel': '5c4059c91e61d9ad756c3fb04f8c380bb9014b4a0f8eaf4c56549467c06ebb76',
 'campaign-my3408-recovered-children-network-overload.measured-control': '5e7664910648c0f7286164856df3d87d41dae7f7a3438446904fc05504425651',
 'campaign-my3406-recovered-orbital-build-0814.measured-control': 'f2b728f0e1c8676f1749489cbc38fca366f32672433e86d1d1c09fba9e08705d',
 'campaign-my3407-recovered-orbital-build-0823.measured-control': '34beadb6b09e738cb72d5a84942398616753ca54e9954187cef30fb586b7bb2d',
 'campaign-my3408-recovered-orbital-build-0832.measured-control': '4880206c97b243939272d0bbb873fd790c8447d6f3767a8448459f0f5a97fdef',
 'campaign-my3410-recovered-hercules-receded.measured-control': '44ebc62edcb887c5b347164eaaf131649b1d0aa14bc2fb50b9958c71932190db'}


def project_events(raw, journal, route, worlds, notices):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        m = event['measurement'].copy()
        if 'facility_native_pending' in m:
            m['facility_native_pending'] = [
                {k: v for k, v in site.items() if k != 'raw_native_facility_bytes_hex'}
                for site in m['facility_native_pending']
            ]
        body = {'source': event['source'], 'measurement': m}
        canonical = json.dumps(body, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(body | {'source_id': name, 'epoch': EPOCH})
    workshop, overload, hydroponics, mining, power, receded = episodes
    actions = {a['index']: a for a in journal}
    stages = {s['year']: s for s in route}

    draft = workshop['measurement']
    workshop.update(year=3401, separate_input_scope=True)
    require([a['index'] for a in draft['original_actions']] == list(range(780, 785))
            and draft['original_actions'][-1]['point'] == [727, 525]
            and draft['same_world_after_cancel'] is True
            and draft['original_predecessor_world']['sha256'] == route[0]['source']['checkpoint_sha256']
            and draft['original_predecessor_save']['sha256'] == PRIOR_SAVE_RECEIPT,
            'Original same-year Workshop seam differs')
    workshop['paint'] = [
        row(f"{sample['stage']}-{kind}", str(quote['value']), quote['painted_bounds'])
        for sample in draft['paint_quotes'] for kind, quote in sample['original_quotes'].items()
    ]

    for event, index in zip((hydroponics, mining, power), (815, 824, 833), strict=True):
        m = event['measurement']
        year = m['year']
        earlier = stages[year - 1]
        world = worlds[earlier['world']]
        require(m['previous_sha256'] == earlier['source']['checkpoint_sha256']
                and m['prior_queue'] == world['queues'][8]
                and m['pending_queue']['tile'] == m['original_tile'] == [1, 53],
                'Original orbital notice queue or source differs')
        event['year'] = year
        event['paint'] = [row(key, m[key]['text'], m[key]['bounds'])
                          for key in ('original_title', 'original_notice')]
        event['paint'].append(row('ok', 'OK', m['original_ok_bounds']))
        event['input'] = frame_match(actions, {'sha256': m['original_frame_sha256']},
                                     m['next_measured_point'], year - 1, index)
        require(event['input'] is not None, 'Original orbital pre-click frame differs')

    m = overload['measurement']
    before, after = [worlds[stages[y]['world']]['native']['players'][0] for y in (3407, 3408)]
    market = next(e for e in notices if e['id'] == f'{EPOCH}:MY3408:market')
    samples = m['samples']
    require([(r['native_turn'], r['target'], r['labs']) for r in samples] ==
            [(1307, 41, 187)] * 3 + [(1308, 41, 0)]
            and (before['research_target'], before['research_accumulated']) == (41, 187)
            and (after['research_target'], after['research_accumulated']) == (41, 11)
            and [r['world']['sha256'] for r in samples[:3]] ==
                [stages[3407]['source']['checkpoint_sha256'], power['measurement']['pending_snapshot_sha256'],
                 market['measurement']['world']['sha256']]
            and [(r['owner'], r['native_slot'], r['tile'], r['network_node_facility_id'],
                  r['network_node_installed']) for r in m['facility_native_pending']] ==
                [(1, 35, [0, 38], 8, False), (1, 36, [4, 38], 8, False)]
            and (m['readback_at_notice']['runtime_id'], m['readback_at_notice']['x'],
                 m['readback_at_notice']['y']) == (35, 0, 38),
            'Original Network Overload science, city or facility readback differs')
    require(actions[836]['action'] == 'decision-required'
            and (actions[837]['point'], actions[837]['native_year']) == ([511, 352], 3408)
            and (actions[839]['point'], actions[840]['point']) == ([511, 452], [675, 482])
            and actions[841]['action'] == 'settled' and actions[841]['year'] == 3408,
            'Original overload and riot acknowledgment chronology differs')
    overload.update(year=3408, acknowledgment=actions[837], settled_stage=stages[3408]['id'])
    overload['paint'] = [row(f'notice-line-{i}', glyph['text'], glyph['bounds'])
                         for i, glyph in enumerate(m['original_title_and_body'])]
    overload['paint'].extend([row('ok', 'OK', m['original_ok_bounds']),
                              row('ok-label', 'OK', m['original_ok_label']['bounds'])])
    overload['input'] = frame_match(actions, m['source_original_frame'],
                                     m['next_measured_original_input'], 3408, 837)

    m = receded['measurement']
    receded['year'] = m['actual_pending_year']
    receded['paint'] = [row(f'notice-line-{i}', glyph['text'], glyph['bounds'])
                        for i, glyph in enumerate(m['actual_rendered_notice_lines'])]
    receded['paint'].append(row('ok', 'OK', m['observed_control']))
    receded['input'] = frame_match(actions, {'sha256': m['current_frame_sha256']}, m['original_ack'], 3410, 853)
    require(receded['input'] is not None
            and m['actual_pending_year'] - m['paired_earlier_observed_notice_year'] == m['elapsed_actual_notice_years'],
            'Original Hercules receipt or chronology differs')
    return episodes


def reserve_bracket(notices, market):
    pending = next(e for e in notices if e['id'] == f'{EPOCH}:MY3402:market')
    settled = next(e for e in market if e['measurement']['year'] == 3402)
    native = pending['measurement']['native_market_before_ack']
    after = settled['measurement']
    require((native['all_faction_reserves']['player:2'], after['faction_energy']['player:2']) == (124007, 31001)
            and native['observed_market_fields']['player:2'] ==
                after['faction_market_native_fields']['player:2'] == {'deadline_turn': 1321, 'stake': 1701},
            'Original MY3402 reserve observations differ')
    return {'pending_notice': pending['id'], 'pending_source': pending['source'],
            'settled_stage': settled['stage'], 'settled_source': settled['source']}


if __name__ == '__main__':
    main()
