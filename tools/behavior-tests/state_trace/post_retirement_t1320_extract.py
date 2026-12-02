"""Normalize the owner-typed original Crossfire T1310–T1320 continuation."""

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

TYPED_SHA = '10f186347046b88281247d106e4e131830941641e3ca1a1d3896e1f9ae69403f'
TYPED_BYTES = 4110181
PRIOR_SHA = '4e83c9f076226265fb4b3aa7f5d54542ffc9a7b76e468083d1039cd1265591aa'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'ec885bb153440e938226fa145dae281a97ecd8632f467cf5db0e7c85ccfe4e2f'
SAVE_SHA = '3874326c4482407771c41948871dd61eafd2527ed4499849d6df8a655a7d6728'
SAVE_RECEIPT_SHA = '0f8d1a9cc9bda63134c4d77ea5e4b90db1a6693d8d00d0921faaef1820359cbd'
FINAL_SHA = '9c63541fa0ee6bce204c13759db69d1b3cbc1a73954cdc0f12f12f2f671085a1'
EPOCH = 'recovery'
YEARS = tuple(range(3411, 3422))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': 'c7647587b30771065277ac9de24dca3ad039dca20ff98e3f15ac22a7d858408c',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 943,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3421,
 'last_native_turn': 1321,
 'prior_files_unchanged': 137,
 'confirmed_original_action': 947,
 'save_sha256': '3874326c4482407771c41948871dd61eafd2527ed4499849d6df8a655a7d6728',
 'strict_world_sha256': '9c63541fa0ee6bce204c13759db69d1b3cbc1a73954cdc0f12f12f2f671085a1',
 'observed_node_availability': True,
 'recovered_cadence_saves': 12,
 'recovered_ordinary_turns': 114}
SOURCE = {'archive_sha': 'dc014ebc23ff728a09831f9b493b3b40e9fdb7cd3a01d41b524a3fade64af74f',
 'manifest_sha': 'dc696e52809bd427144e4e34dd7e0d5c64b39ea0d2b937a28b43b7e1e58a1c82',
 'timeline_sha': '336982be2a6e4def80260db66b1a9613d1a15d156dd26218c1092754f205b49d'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(875, 948))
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
                [(945, 'ctrl+s', 3421)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '4f1eb174e385b54873da2815a2ac0e316d5983d93de0756078ca03b4daa044e8',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3411' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 867
            and prior['original_journal'][-1]['index'] == 867
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1310 save seam differs')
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
                    'Original overlapped MY3411 world, frame or epoch differs')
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
    node_actions = typed['same_year_network_node_actions']
    episodes = project_events(events, node_actions, route, worlds)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 867},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_network_node_actions': node_actions, 'save_game': scheduled}}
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
            (1321, 3421, 1320, 333600, 947, 137)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1320.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 947, [437, 512])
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
                  row('filename-glyphs', 'TRACE1320.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3421', 'paint': paint}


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
    require(project_events(raw_events, audit['same_year_network_node_actions'], route, worlds) == episodes,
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3411.json')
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
    for offset, (stage, stock) in enumerate(zip(route, (1, 3, 5, 7, 9, 11, 13, 15, 1, 3, 5), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (41, 44 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74, stock, *science), 'Original settled Oak or Gaian science differs')
    hive = markets[-1]['measurement']
    require(hive['faction_energy']['player:2'] == 80134
            and hive['faction_market_native_fields']['player:2'] == {'stake': 1701, 'deadline_turn': 1340},
            'Original terminal Hive Market readback differs')


SPECIAL_PINS = {'campaign-my3411-recovered-capital-node-availability-and-exact-cancel': 'dc8d37b44035f87b7b3b93f67b8517450ee735547681b0ee661b8183d465a2f7',
 'campaign-my3421-recovered-q74-81-worlds-stock-rollover-audit': 'c85aa1c84f79afa4139d89249a85d8f32fa981dc43436b843c65cdf5b0140cd9'}


def project_events(raw, node_actions, route, worlds):
    require(raw.keys() == SPECIAL_PINS.keys(), 'Original special event inventory differs')
    episodes = []
    for name, pin in SPECIAL_PINS.items():
        event = raw[name]
        checked_ref(event['source'])
        canonical = json.dumps(event, sort_keys=True, separators=(',', ':')).encode()
        require(sha256(canonical).hexdigest() == pin, 'Original typed special event evidence differs')
        episodes.append(event | {'source_id': name, 'epoch': EPOCH})
    picker, rollover = episodes
    node = picker['measurement']
    anchor = route[0]
    capital = next(b for b in worlds[anchor['world']]['native']['bases']
                   if (b['owner'], b['x'], b['y']) == (1, 0, 38))
    require(node['native_turn'] == anchor['native']['turn'] == 1311
            and node['preexisting_settled_map']['sha256'] == anchor['source']['checkpoint_sha256']
            and node['capital']['slot'] == capital['runtime_id'] == 35
            and node['same_world_after_cancel'] is True
            and node['submitted_project'] is False and node['queue_changed'] is False
            and node['all_seven_worlds'][-1]['sha256'] == node['terminal_original_world_sha256']
            and node['option'] == {'id': 8, 'label': 'Network Node', 'details': ['-No Minerals-', 'Labs Bonus']}
            and node['focus_indices'] == [27, 13], 'Original picker or returned map differs')
    require([a['index'] for a in node_actions] == list(range(868, 875))
            and node_actions == [{k: v for k, v in a.items() if k != 'screen'}
                                 for a in node['actual_original_actions']],
            'Original separate picker journal differs')
    checked_click_inside(node_actions[4]['point'], node['controls']['card'])
    checked_click_inside(node_actions[5]['point'], node['controls']['cancel'])
    require(node_actions[6]['point'] == [649, 523], 'Original city close differs')
    picker.update(year=3411, separate_input_scope=True)
    picker['paint'] = [row(f'ink-{i}', glyph['label'], glyph['bounds'])
                       for i, glyph in enumerate(node['physical_ink'])]
    picker['paint'].extend(row(name, label, node['controls'][name])
                           for name, label in (('card', 'Network Node'), ('ok', 'Picker OK'),
                                               ('cancel', 'Picker Cancel')))

    audit = rollover['measurement']
    checkpoints = audit['checkpoints']
    require(audit['count'] == len(checkpoints) == 81
            and [r['observed_native_turn'] for r in checkpoints] == list(range(1241, 1322)),
            'Original Oak audit calendar differs')
    previous = None
    observed_rollovers = []
    for sample in checkpoints:
        queue = sample['observed_queue']
        require(queue == {'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 74,
                          'waiting': [], 'minerals': queue['minerals']}
                and sample['native_actor_counts_by_owner'] == {'1': 13, '2': 2035}
                and sample['observed_gaian_q74_actor_count'] == 0,
                'Original Oak audit queue or census differs')
        if previous is not None and (previous['observed_queue']['minerals'], queue['minerals']) == (15, 1):
            observed_rollovers.append({'native_turn': sample['observed_native_turn'],
                                       'source_before': previous['full_source'],
                                       'source_after': sample['full_source']})
        previous = sample
    require(len(observed_rollovers) == 10 and observed_rollovers == audit['observed_mineral_rollovers'],
            'Original Oak observed rollover list differs')
    for sample, stage in zip(checkpoints[-11:], route, strict=True):
        world = worlds[stage['world']]
        census = Counter(str(unit['owner']) for unit in world['native']['units'])
        require(sample['full_source']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['observed_queue'] == oak_queue(world)
                and sample['native_actor_counts_by_owner'] == dict(census)
                and all((a['owner'], a['prototype_id']) != (1, 74) for a in world['native']['units']),
                'Original Oak audit current strict map differs')
    rollover['year'] = 3421
    return episodes


if __name__ == '__main__':
    main()
