"""Normalize the owner-typed original Crossfire T1410–T1420 continuation."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1250_extract import DESIGN, locations, oak_queue, validate_workers
from state_trace.post_retirement_t1260_extract import digest_fields, frame_match
from state_trace.post_retirement_t1210_extract import (
    DIPLOMACY, VIEWS, checked_click_inside, checked_ref, controls, pinned_json, position,
)

TYPED_SHA = 'fcbf21e00a502bc1ef2393b121665ef8b2a48e68e4dc5add3229ca1532cedb7f'
TYPED_BYTES = 4569366
PRIOR_SHA = '2130f35d9b305d77e1f031d12c42c6228effea14fed7f4090ae557ebf09be099'
ARCHIVES = Path(__file__).with_name('recovered-campaign-observations')
PRIOR_SAVE = 'e4e1798ed4c5f7b502e765d4ccd8c3d1fddb76a67d4e558b6120d9eae70b9163'
SAVE_SHA = '15df6abb21535966be0b2d7115aa76ae24baba41097e7caef299141c2aa1d8e8'
SAVE_RECEIPT_SHA = 'e325d08d1730d78ff0fdf0ba976b14a5412398c673688487de5fad0c9bc89dc5'
FINAL_SHA = '460b0dc08d3ec2fd53b68b4c620f394eebbec9160da916cfd226b5aa3394f976'
EPOCH = 'recovery'
YEARS = tuple(range(3511, 3522))
OK = [182, 422, 840, 442]
ORDINARY = {'click': {'point', 'native_year', 'actual_frame'}, 'turn-complete': {'point', 'year'},
            'settled': {'year', 'completed'}, 'decision-required': set(), 'key': {'native_year', 'key'}}
PROOF = {'exact_prior_seal': '7655149fa67093f840ef8e8782837b4a802510f27f897f369e6cadacc66816e2',
 'same_recovery_runtime_epoch': True,
 'sealed_sources': 2019,
 'strict_settled_worlds': 11,
 'ordinary_turns': 10,
 'last_year': 3521,
 'last_native_turn': 1421,
 'prior_files_unchanged': 147,
 'confirmed_original_action': 2032,
 'save_sha256': '15df6abb21535966be0b2d7115aa76ae24baba41097e7caef299141c2aa1d8e8',
 'strict_world_sha256': '460b0dc08d3ec2fd53b68b4c620f394eebbec9160da916cfd226b5aa3394f976',
 'original_actor_counts': [2048,
                           2002,
                           2002,
                           2002,
                           2033,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048,
                           2048],
 'original_oak_queue_confirm': 1840,
 'recovered_cadence_saves': 22,
 'recovered_ordinary_turns': 214}
SOURCE = {'archive_sha': 'db74bca3fa0ae1403c7a5a02dbf242235e556fda20da195c6dd247ec915b2abb',
 'manifest_sha': '7cb2eedf0bdad711ffc90acf85379c878d851e99dabb3a84361f1a1e5ee2dcd8',
 'timeline_sha': '8a982ac053695104d14002562173229a27d17a0bc021ae9b4a08a4ada20f57e2'}


def checked_journal(entries):
    require([e['index'] for e in entries] == list(range(1842, 2033))
            and Counter(e['action'] for e in entries) ==
                {'click': 90, 'decision-required': 80, 'turn-complete': 10, 'settled': 10, 'key': 1},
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
                [(2030, 'ctrl+s', 3521)],
            'Original ordinary or save-dialog chronology differs')
    return [entry | {'epoch': EPOCH} for entry in entries]


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['source_verification'], typed['sources']) ==
            (1, EPOCH, PROOF, SOURCE), 'Typed original continuation provenance differs')
    journal = checked_journal(typed['actual_journal'])
    require(checked_ref(typed['journal_source'])['sha256'] ==
            '37001a2770ebf219da4582250340a08438d29f47132898071051068b8b1c8876',
            'Original continuation journal source differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3511' and prior['audit']['save_game']['settled_stage'] == anchor['id']
            and prior['audit']['save_game']['sha256'] == PRIOR_SAVE
            and prior['audit']['save_game']['actual_original_confirm_action_index'] == 1834
            and prior['original_journal'][-1]['index'] == 1834
            and typed['previous_anchor']['archive']['sha256'] == prior['audit']['source']['archive_sha']
            and typed['previous_anchor']['manifest']['sha256'] == prior['audit']['source']['manifest_sha']
            and typed['previous_anchor']['timeline']['sha256'] == prior['audit']['source']['timeline_sha']
            and typed['previous_anchor']['exact_save'] == {'bytes': 333600, 'sha256': PRIOR_SAVE}
            and typed['previous_anchor']['exact_save_receipt'] == prior['audit']['save_game']['receipt'],
            'Original frozen T1410 save seam differs')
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
        world = normalized_snapshot(w)
        digest = world_hash(world)
        worlds.setdefault(digest, world)
        source, frame = checked_ref(w['source']), checked_ref(w['frame'])
        stage = {'id': f'{EPOCH}:MY{year}', 'epoch': EPOCH, 'year': year, 'world': digest,
                 'source': {'checkpoint_sha256': source['sha256'], 'frame_sha256': frame['sha256']},
                 'source_receipt': source, 'frame_receipt': frame,
                 'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': 37, 'unit_count': ACTOR_COUNTS[year - YEARS[0]]},
                 'paint': controls(w['hud']['elements']), 'native_diplomacy': {k: w['diplomacy'][k] for k in DIPLOMACY},
                 'active_selection': w['active_selection'], 'research_changes': w['research_changes']}
        route.append(stage)
        players = world['native']['players']
        if previous is None:
            require(stage == {k: v for k, v in anchor.items() if k != 'market_witness'}
                    and prior['worlds'][anchor['world']] == world,
                    'Original overlapped MY3511 world, frame or epoch differs')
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
    bridge = typed['same_year_oak_gravship_extension']
    strike = next(e for e in prior['audit']['episodes'] if e['source_id'].endswith('second-observed-nessus-strike.measured-control'))
    census = next(e['measurement'] for name, e in typed['special_events'].items() if name.endswith('launch-notices-census'))
    require(census['later_original_asteroid_notice']['sha256'] == strike['source']['sha256'],
            'Frozen original Nessus strike source differs')
    episodes = project_events(typed['special_events'], journal, route, worlds, bridge)
    scheduled = project_save(typed['save'], journal)
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': {'stage': anchor['id'], 'prior_save_action': {'epoch': EPOCH, 'index': 1834},
                             'prior_original_extraction': typed['previous_anchor']},
                     'source': SOURCE, 'journal_source': typed['journal_source'], 'source_verification': PROOF,
                     'ui_measurements': notices, 'settled_market': market, 'episodes': episodes, 'same_year_oak_gravship_extension': bridge, 'save_game': scheduled}}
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
            (1421, 3521, 1420, 333600, 2032, 147)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1420.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['recovery_and_primary_baseline_members_unchanged'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['original_transport'])['sha256'] == 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
            and (action['epoch'], action['index'], action['point']) == (EPOCH, 2032, [437, 512])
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
                  row('filename-glyphs', 'TRACE1420.SAV', save['original_filename_glyphs'])])
    return save | {'epoch': EPOCH, 'settled_stage': 'recovery:MY3521', 'paint': paint}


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
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': ACTOR_COUNTS[year - YEARS[0]]}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and normalized_snapshot({'native': native, 'queues': world['queues'],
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
    require(project_events(raw_events, journal, route, worlds, audit['same_year_oak_gravship_extension']) == episodes,
            'Original special event projection differs')
    check_progress(route, worlds)
    terminal = market[-1]['measurement']
    require(terminal['faction_energy']['player:2'] == 360046
            and terminal['faction_market_native_fields']['player:2'] == {'stake': 1762, 'deadline_turn': 1440},
            'Original terminal Hive Market readback differs')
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
    parser.add_argument('--prior-archive', type=Path, default=ARCHIVES / 'citizen-gaian-my3511.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = serialize(args.typed, args.prior_archive)
    with args.out.open('xb') as stream:
        stream.write(result)
    stored = args.out.read_bytes()
    require(stored == result, 'Stored normalized output differs')
    validate(json.loads(stored))
    print(sha256(stored).hexdigest())


def check_progress(route, worlds):
    for offset, (stage, stock) in enumerate(zip(route, tuple(range(10, 21)), strict=True)):
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        queue = oak_queue(world)
        science = (23, 160 + 11 * offset)
        require((queue['project'], queue['minerals'], gaia['research_target'], gaia['research_accumulated'])
                == (74 if offset == 0 else 75, stock, *science), 'Original settled Oak or Gaian science differs')

ACTOR_COUNTS = (2048, 2002, 2002, 2002, 2033, 2048, 2048, 2048, 2048, 2048, 2048)
SPECIAL_SHA = 'b379ec0de6673639323ddd33c61c408024a67d726cdf5d57926a32dca6ff2eca'


def normalized_snapshot(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    turn = native['turn']
    gaia = 14
    total = ACTOR_COUNTS[turn - 1411]
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == {1: gaia, 2: total - gaia}
            and len(registry) == len(w['prototype_registry']) == 187
            and [r for r in w['prototype_registry'] if r['slot'] == 74] == [DESIGN]
            and all(a['prototype_id'] in registry for a in native['units'])
            and len(w['queues']) == 37 and set(w['diplomacy']['relationships']) == {f'player:{i}' for i in range(1, 8)}
            and w['native_world_tile_count'] == 1600 and SHA256.fullmatch(w['native_world_tiles_typed_sha256']),
            'Original native roster, registry or terrain provenance differs')
    for base, queue in zip(native['bases'], w['queues'], strict=True):
        require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
                (base['runtime_id'], base['owner'], [base['x'], base['y']], base['project_id'], base['raw_minerals'])
                and isinstance(queue['waiting'], list), 'Original native queue differs')
    return {'native': native, 'queues': w['queues'], 'prototype_registry': w['prototype_registry'],
            'relationships': w['diplomacy']['relationships'], 'entity_locations': locations(native),
            'tile_grid_sha256': w['native_world_tiles_typed_sha256']}


def project_events(raw, journal, route, worlds, bridge):
    canonical = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    require(len(raw) == 67 and sha256(canonical).hexdigest() == SPECIAL_SHA, 'Original special event evidence differs')
    episodes = {name: raw[name] | {'source_id': name, 'epoch': EPOCH, 'year': int(name[11:15])}
                for name in sorted(raw)}
    for event in episodes.values():
        checked_ref(event['source'])
    stages = {s['year']: s for s in route}
    indexed = {a['index']: a for a in journal}

    def event_for(suffix):
        event, = [e for name, e in episodes.items() if name.endswith(suffix)]
        return event

    anchor = worlds[route[0]['world']]
    change = event_for('different-site-confirmed-and-returned')
    comparison = event_for('measured-comparison')
    picker = event_for('production-picker.native-picker')
    focus = event_for('skybase-focused.native-picker')
    m, offer, p, f = (event['measurement'] for event in (change, comparison, picker, focus))
    actions = bridge['actions']
    require(actions == [{k: v for k, v in a.items() if k != 'screen'} for a in m['original_actions']]
            and [a['index'] for a in actions] == list(range(1835, 1842))
            and (bridge['after_save_last_original_ordinal'], bridge['first_follow_on_turn_action']) == (1841, 1842)
            and journal[0]['index'] == 1842
            and m['original_pre_change_world']['sha256'] == route[0]['source']['checkpoint_sha256']
            and bridge['original_post_queue_state'] == m['settled_after_original_input'],
            'Original Oak same-year action or ordinary seam differs')
    before, after = m['actual_oak_queue_before_and_after']
    bases, queues = anchor['native']['bases'].copy(), anchor['queues'].copy()
    bases[36] = bases[36] | {'project_id': 75}
    queues[36] = after
    require(before == anchor['queues'][36]
            and (before['project'], before['minerals'], before['tile']) == (74, 10, [4, 38])
            and after == before | {'project': 75}
            and m['actual_original_capital_queue'] == queues[35]
            and bridge['native'] == anchor['native'] | {'bases': bases} and bridge['queues'] == queues
            and bridge['prototype_registry'] == anchor['prototype_registry']
            and m['same_original_non_queue_world'] is True, 'Original Oak queue bridge changed another field')
    require(m['original_offer_spatial_comparison']['sha256'] == comparison['source']['sha256']
            and [r['sha256'] for r in m['original_native_card_phases']] ==
                [picker['source']['sha256'], focus['source']['sha256']]
            and (p['selected_index'], f['selected_index'], p['authored_index']) == (2, 3, 3)
            and p['authored'] == f['authored'] == offer['oak_native_offer']
            and p['exact_original_design'] == f['exact_original_design']
            and p['exact_original_design'] in bridge['prototype_registry']
            and offer['oak_card'] == p['measured_controls']['card'] == [581, 69, 713, 174],
            'Original Oak picker and focus measurement differ')
    checked_click_inside(actions[4]['point'], p['measured_controls']['card'])
    checked_click_inside(actions[5]['point'], f['measured_controls']['ok'])
    require(actions[5]['point'] == [562, 515], 'Original Queue OK differs')
    change['separate_input_scope'] = True
    comparison['paint'] = [row('oak-card', 'Quantum Skybase', offer['oak_card'])]
    comparison['paint'].extend(row(k, offer[k]['text'], offer[k]['bounds'])
                               for k in ('raw_title_ocr', 'oak_original_eta', 'capital_prior_original_eta',
                                         'oak_original_net_mineral'))

    calendar = event_for('oak-gravship-ordinary-calendar')['measurement']
    require(calendar['original_oak_action']['sha256'] == change['source']['sha256'],
            'Original Oak ordinary calendar source differs')
    scout_slots = []
    for offset, (sample, stage) in enumerate(zip(calendar['samples'], route, strict=True)):
        world = worlds[stage['world']]
        native = world['native']
        current = bridge if offset == 0 else world
        scouts = [a for a in native['units'] if a['owner'] == 1 and a['prototype_id'] in (74, 75)]
        scout, = scouts
        scout_slots.append(scout['runtime_id'])
        require((sample['year'], sample['native_turn'], sample['ordinary_source']['sha256']) ==
                (stage['year'], stage['native']['turn'], stage['source']['checkpoint_sha256'])
                and sample['source']['sha256'] ==
                    (bridge['original_post_queue_state']['sha256'] if offset == 0 else stage['source']['checkpoint_sha256'])
                and sample['children_of_earth_original_tile_sample'] ==
                    {'queue': current['queues'][35], 'native_city': current['native']['bases'][35]}
                and sample['resplendent_oak_original_tile_sample'] ==
                    {'queue': current['queues'][36], 'native_city': current['native']['bases'][36]}
                and current['queues'][35] == queues[35]
                and current['queues'][36] == after | {'minerals': 10 + offset}
                and sample['original_slot75_registry'] == [p['exact_original_design']]
                and p['exact_original_design'] in current['prototype_registry']
                and sample['observed_gaian_scout_and_skybase'] == scouts
                and (scout['prototype_id'], scout['x'], scout['y']) == (74, 4, 38)
                and sample['total'] == len(native['units'])
                and sample['actor_count_by_player'] == [14, len(native['units']) - 14, 0, 0, 0, 0, 0],
                'Original strict city queues, Scout or actor census differs')
    home = event_for('original-scout-home-with-changed-slot')['measurement']
    require([scout_slots[0], scout_slots[-1]] == [home['older_observed_native_slot'], home['latest_observed_native_slot']]
            == [2038, 1984] and home['double_native_home'] == [36, 36]
            and home['original_actor'] == scouts[0]
            and home['original_source_checkpoint_sha256'] == route[-1]['source']['checkpoint_sha256']
            and home['older_actual_observation_sha256'] == change['source']['sha256'],
            'Original observed Scout slot and home phases differ')

    orbital = [e for k, e in episodes.items() if '-orbital-build-' in k]
    require(Counter(e['year'] for e in orbital) == {3512: 18, 3513: 35, 3514: 6},
            'Original Nessus notice year inventory differs')
    by_source = {}
    for event in orbital:
        r = event['measurement']
        year, slot = r['year'], r['native_slot']
        prior = stages[year - 1]
        index = int(event['source_id'].split('-orbital-build-')[1].split('.')[0]) + 1
        require(r['previous_sha256'] == prior['source']['checkpoint_sha256']
                and r['actual_original_native_turn'] == prior['native']['turn']
                and r['native_pending_turn'] == stages[year]['native']['turn']
                and r['prior_queue'] == worlds[prior['world']]['queues'][slot]
                and (r['pending_queue']['owner'], r['pending_queue']['base_slot'], r['pending_queue']['tile'],
                     r['pending_queue']['project']) == (2, slot, r['original_tile'], -66)
                and indexed[index - 1]['action'] == 'decision-required'
                and (indexed[index]['native_year'], indexed[index]['point']) == (year - 1, r['next_measured_point']),
                'Original Nessus queue, site or journal boundary differs')
        event['paint'] = [row(k, r[k]['text'], r[k]['bounds']) for k in ('original_title', 'original_notice')]
        event['paint'].append(row('ok', 'OK', r['original_ok_bounds']))
        event['acknowledgment'] = indexed[index]
        event['input'] = frame_match(indexed, {'sha256': r['original_frame_sha256']},
                                      indexed[index]['point'], year - 1, index)
        by_source[event['source']['sha256']] = event
    census = event_for('launch-notices-census')['measurement']
    linked = set()
    for year, entry in zip(YEARS[1:], census['native_checkpoints'], strict=True):
        stage = stages[year]
        units = worlds[stage['world']]['native']['units']
        require(entry['year'] == year
                and entry['original_settled_checkpoint']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['original_actor_count_by_faction'] == [14, len(units) - 14, 0, 0, 0, 0, 0]
                and entry['unique_hive_sites'] == len({tuple(n['tile']) for n in entry['observed_announcements']}),
                'Original Nessus annual census or settlement differs')
        for notice in entry['observed_announcements']:
            digest = notice['observed_source']['sha256']
            event = by_source[digest]
            r = event['measurement']
            require(digest not in linked and entry['year'] == r['year']
                    and notice['original_visual_notice'] == r['original_notice']
                    and (notice['actual_named_hive_city'], notice['native_slot'], notice['tile'], notice['pending'],
                         notice['native_label_queue'], notice['original_ack_point']) ==
                        (r['original_city_name'], r['native_slot'], r['original_tile'], r['native_pending_turn'],
                         r['project'], r['next_measured_point']), 'Original Nessus census notice differs')
            linked.add(digest)
    require(linked == by_source.keys(), 'Original Nessus census is incomplete')
    return list(episodes.values())


if __name__ == '__main__':
    main()
