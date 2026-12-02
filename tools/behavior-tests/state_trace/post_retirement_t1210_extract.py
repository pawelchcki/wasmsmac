"""Normalize the owner-typed original Crossfire T1200–T1210 process scopes."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, row
from state_trace.post_retirement_t980_extract import validate_workers

TYPED_SHA = 'f82ced167e76322c76c5499d1ef8602569ebb2acea87e398bed04bcf15f30d8f'
TYPED_BYTES = 4403581
PRIOR_SHA = '4b87553c570a6d6d7dca0dcff86ee67af15f8d037827b780eb197d0791e7d90c'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3301.json'
SAVE_SHA = '7b8877d1f582ff79efff1a4b96fb9ff366f9bfdd6636c0a7f28c49719c4718ff'
AUTOSAVE_SHA = '67551a8040af95ddbad0ea7d1ea8723aa285c8e42373d8f87115abdffd56370c'
LOAD_SHA = ('e208ce992d9b89701253171d39489db7f1cbd4ed2f73c6b043602d213c15c038',
            '3f7ea8b857cf996e18dd17263062e4d2240eb29521649d10b2f8de7da1e97279')
SAVE_RECEIPT_SHA = '2f00bedba1d643507cc334c023ddde21d460471c573d2f52ce8547768f5d6698'
SAVE_TRANSPORT_SHA = 'c1e43237cda1057209e4a328033b5452e5a396bbcc51e751b0d1e3ced78d55c1'
EPOCHS = {'first': range(3301, 3308), 'recovery': range(3307, 3312)}
VIEWS = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
         'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
DIPLOMACY = ('modal', 'commlink', 'session', 'peer_slot')
ROSTER = {1: 13, 2: 2035}
JOURNAL_FIELDS = {'turn-complete': {'year', 'point'}, 'decision-required': set(),
                  'click': {'native_year', 'point', 'before_frame'}, 'settled': {'year', 'completed'},
                  'recovery-load-boundary': {'native_year'}, 'key': {'native_year', 'key'}}
QUANTUM = ('original-quantum-machinery-award', 'original-post-quantum-machinery-research-route',
           'original-neural-grafting-chosen')


def pinned_json(path, digest, size=None):
    raw = path.read_bytes()
    require((size is None or len(raw) == size) and sha256(raw).hexdigest() == digest,
            'Original typed source digest or length differs')
    return json.loads(raw)


def checked_ref(value):
    require(set(value) == {'bytes', 'sha256'} and type(value['bytes']) is int
            and value['bytes'] > 0 and SHA256.fullmatch(value['sha256']), 'Invalid typed source reference')
    return value


def controls(elements):
    require(len({e['id'] for e in elements}) == len(elements), 'Duplicate original painted element')
    return [row(e['id'], e['label'], e['bounds']) |
            {k: e[k] for k in ('role', 'measurement', 'parent') if k in e} for e in elements]


def position(point, width=1024, height=768):
    require(len(point) == 2 and all(type(v) is int for v in point)
            and 0 <= point[0] < width and 0 <= point[1] < height, 'Invalid original viewport point')


def checked_click_inside(point, bounds):
    position(point)
    require(bounds[0] <= point[0] < bounds[2] and bounds[1] <= point[1] < bounds[3],
            'Original click misses measured control')


def locations(native):
    result = {}
    for domain in ('bases', 'units'):
        rows = native[domain]
        require(len({r['runtime_id'] for r in rows}) == len(rows)
                and all(native_tile(r['x'], r['y']) and r['owner'] in range(8) for r in rows),
                'Invalid original native location or duplicate slot')
        result[domain] = [{'native_slot': r['runtime_id'], 'owner': r['owner'], 'tile': [r['x'], r['y']]} for r in rows]
    return result


def normalized_world(w):
    native = w['native']
    validate_workers(native)
    registry = {r['slot'] for r in w['prototype_registry']}
    require(native['map'] == {'width': 40, 'height': 80}
            and [r['id'] for r in native['players']] == list(range(1, 8))
            and [r['id'] for r in native['players'] if r['is_human']] == [1]
            and [r['id'] for r in native['players'] if r['alive']] == [1, 2]
            and len(native['bases']) == 37 and Counter(a['owner'] for a in native['units']) == ROSTER
            and len(registry) == len(w['prototype_registry']) == 185
            and all(a['prototype_id'] in registry for a in native['units'])
            and len(w['queues']) == 37 and set(w['diplomacy']['relationships']) == {f'player:{i}' for i in range(1, 8)}
            and w['native_world_tile_count'] == 1600 and SHA256.fullmatch(w['native_world_tiles_typed_sha256']),
            'Original settled native roster, registry or terrain provenance differs')
    for base, queue in zip(native['bases'], w['queues'], strict=True):
        require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
                (base['runtime_id'], base['owner'], [base['x'], base['y']], base['project_id'], base['raw_minerals'])
                and isinstance(queue['waiting'], list), 'Original native queue differs')
    return {'native': native, 'queues': w['queues'], 'prototype_registry': w['prototype_registry'],
            'relationships': w['diplomacy']['relationships'], 'entity_locations': locations(native),
            'tile_grid_sha256': w['native_world_tiles_typed_sha256']}


def check_seam(first, recovery, evidence):
    keys = ('native', 'queues', 'prototype_registry', 'active_selection',
            'native_world_tile_count', 'native_world_tiles_typed_sha256')
    a, b = first['diplomacy'], recovery['diplomacy']
    require(first['year'] == recovery['year'] == 3307 and all(first[k] == recovery[k] for k in keys)
            and [a[k] for k in DIPLOMACY] == [0, 0, 0, 2]
            and [b[k] for k in DIPLOMACY] == [0, 0, 0, 0]
            and a == b | {'peer_slot': 2}
            and evidence['worlds_equal_except_inactive_peer_slot'] == [2, 0],
            'MY3307 original reread differs beyond the inactive peer slot')
    loads = []
    for scope, digest in zip(('validation_load', 'continuing_load'), LOAD_SHA, strict=True):
        load = evidence[scope]
        for field in ('receipt', 'pre_restart_primary', 'original_stock_autosave', 'original_runtime_input',
                      'recovered_checkpoint', 'original_load_selector', 'original_load_summary'):
            checked_ref(load[field])
        require(load['receipt']['sha256'] == digest
                and (load['year'], load['native_turn'], load['completed_turns'], load['recovery_fresh_native_turn']) ==
                    (3307, 1207, 1206, 1)
                and load['original_load_summary_year'] == 'MISSION YEAR 3307'
                and load['pre_restart_primary'] == first['source'] and load['recovered_checkpoint'] == recovery['source']
                and load['original_stock_autosave'] == load['original_runtime_input'] ==
                    {'bytes': 333600, 'sha256': AUTOSAVE_SHA}
                and load['exact_native_fields'] == dict.fromkeys(('turn', 'map', 'players', 'units', 'bases'), True)
                and load['exact_extended_fields'] == dict.fromkeys(
                    ('native', 'queues', 'prototype_registry', 'world_tiles', 'entity_locations', 'active_selection'), True)
                    | {'all_faction_diplomacy': False}
                and load['exact_diplomacy_fields'] == dict.fromkeys(('modal', 'commlink', 'session', 'relationships'), True)
                    | {'peer_slot': False}, 'Original Load receipt or equality scope differs')
        selector = controls(load['original_load_controls'])
        summary = controls(load['original_summary_controls'])
        require(selector[0]['bounds'] == [364, 502, 510, 522] and summary[0]['bounds'] == [206, 459, 508, 479],
                'Original load selector or summary control differs')
        loads.append(load | {'scope': scope, 'epoch': 'recovery' if scope == 'continuing_load' else 'validation-only'})
    require(loads[0]['original_load_summary'] != loads[1]['original_load_summary'],
            'Distinct Load Game summary receipts collapsed')
    return {'left': 'first:MY3307', 'right': 'recovery:MY3307', 'inactive_peer_slot': [2, 0], 'loads': loads}


def checked_journal(record, epoch):
    require(record['epoch'] == epoch, 'Original journal epoch differs')
    checked_ref(record['source'])
    rows = record['journal']
    expected = range(5534, 5581) if epoch == 'first' else range(38)
    require([r['index'] for r in rows] == list(expected), 'Original journal ordinals differ')
    for entry in rows:
        kind = entry['action']
        require(set(entry) == JOURNAL_FIELDS[kind] | {'index', 'action'}, 'Unexpected typed journal fields')
        if 'point' in entry:
            position(entry['point'])
        if kind == 'click':
            checked_ref(entry['before_frame'])
    years = list(EPOCHS[epoch])
    require([r['year'] for r in rows if r['action'] == 'turn-complete'] == years[:-1]
            and all(r['point'] == [890, 584] for r in rows if r['action'] == 'turn-complete')
            and [(r['year'], r['completed']) for r in rows if r['action'] == 'settled'] ==
                [(year, year - 2101) for year in years[1:]], 'Original ordinary turn calendar differs')
    if epoch == 'recovery':
        require(rows[0] == {'index': 0, 'action': 'recovery-load-boundary', 'native_year': 3307},
                'Continuing epoch Load boundary differs')
    return [r | {'epoch': epoch} for r in rows]


def checked_save(save, final, journal):
    action = journal[-1]
    require((save['native_turn'], save['year'], save['completed_turns'], save['byte_count'],
             save['actual_original_confirm_action_index'], save['number_of_preexisting_native_saves']) ==
            (1211, 3311, 1210, 333600, 37, 126)
            and save['sha256'] == SAVE_SHA and save['original_rendered_exact_filename'] == 'TRACE1210.SAV'
            and save['all_preexisting_native_saves_byte_exact'] is True
            and save['actual_destination_scope'] == 'former-original-runtime-save-directory'
            and (action['epoch'], action['index'], action['native_year'], action['point']) ==
                ('recovery', 37, 3311, [437, 512]) and final['native_turn'] == 1211,
            'Original continuing-epoch Save Game provenance differs')
    require(checked_ref(save['receipt'])['sha256'] == SAVE_RECEIPT_SHA
            and checked_ref(save['save_transport'])['sha256'] == SAVE_TRANSPORT_SHA,
            'Original Save Game or transport receipt differs')
    named = checked_ref(save['original_named_frame'])
    require(named != action['before_frame'] and save['original_confirmation_preflight_point'] == action['point'],
            'Original named and actual Save Game sources differ')
    paint = controls(save['original_controls'])
    button, = [e for e in paint if e['id'] == 'ok']
    require(button['bounds'] == [364, 502, 510, 522], 'Original named Save Game OK differs')
    checked_click_inside(action['point'], button['bounds'])
    return save | {'epoch': 'recovery', 'settled_stage': 'recovery:MY3311', 'actual_before_frame': action['before_frame']}


def project_events(typed, journals, world_by_epoch):
    first = typed['first_epoch']['quantum_research']
    require(set(first) == set(QUANTUM), 'Original Quantum phase inventory differs')
    epoch = 'first'
    indexed = {a['index']: a for a in journals[epoch]}
    trace = []
    for identity, target, labs, modal, idx in zip(QUANTUM, (-1, -1, 52), (297, 297, 6), (1, 1, 0),
                                                   (5569, 5570, None), strict=True):
        phase = first[identity]
        player = phase['gaia']
        for field in ('source', 'frame'):
            checked_ref(phase[field])
        require((phase['native_turn'], phase['base_count'], phase['unit_count'], phase['diplomacy']['modal'],
                 player['research_target'], player['research_accumulated']) == (1206, 37, 2048, modal, target, labs)
                and player['id'] == 1 and 69 in player['owned_tech_ids'],
                'Original Quantum award, chooser or selection differs')
        event = phase | {'epoch': epoch, 'year': 3306, 'id': identity}
        if idx is not None:
            action = indexed[idx]
            require(action['before_frame'] == phase['frame'] and action['native_year'] == 3306
                    and action['point'] == ([512, 658] if idx == 5569 else [510, 196]),
                    'Original Quantum pre-click source differs')
            event['input'] = {'epoch': epoch, 'index': idx}
        trace.append(event)
    prior = world_by_epoch[('first', 3305)]['native']['players'][0]
    selected = world_by_epoch[('first', 3306)]['native']['players'][0]
    require(69 not in prior['owned_tech_ids'] and selected == trace[-1]['gaia'],
            'Original settled Quantum acquisition or selection differs')

    recovery = typed['recovery_epoch']
    nessus = recovery['nessus']
    require((nessus['year'], nessus['native_pending_turn'], nessus['actual_original_native_turn'],
             nessus['original_city_name'], nessus['original_tile'], nessus['native_slot'], nessus['project']) ==
            (3308, 1208, 1207, 'Morgan Collections', [1, 53], 8, -66)
            and nessus['previous_sha256'] == world_by_epoch[('recovery', 3307)]['source']['sha256']
            and nessus['original_notice']['text'] == 'MORGAN COLLECTIONS (HIVE) BUILDS NESSUS MINING STATION.',
            'Original Nessus source clocks or builder differs')
    queues = world_by_epoch[('recovery', 3307)]['queues']
    require(nessus['prior_queue'] in queues and nessus['pending_queue'] == nessus['prior_queue'] | {'minerals': 21355}
            and nessus['prior_queue']['minerals'] == 21015, 'Original Nessus queue stages differ')
    hercules = recovery['hercules']
    require((hercules['actual_pending_year'], hercules['observed_native_turn'], hercules['previous_notice_year']) ==
            (3310, 1210, 3230) and hercules['type'] == 'original announcement forecast only'
            and len(hercules['actual_rendered_notice_lines']) == 4,
            'Original Hercules announcement differs')

    notices = []
    for identity, data, glyphs, bounds, point, current_frame, pending in (
        ('nessus', nessus, [nessus['original_title'], nessus['original_notice']], nessus['original_ok_bounds'],
         nessus['next_measured_point'], nessus['original_frame_sha256'], nessus['pending_snapshot_sha256']),
        ('hercules', hercules, hercules['actual_rendered_notice_lines'], hercules['observed_control'],
         hercules['original_ack'], hercules['current_frame_sha256'], hercules['world_sha256']),
    ):
        require(SHA256.fullmatch(current_frame) and SHA256.fullmatch(pending)
                and bounds == [182, 422, 840, 442] and point == [511, 432], 'Original notice source or control differs')
        checked_ref(data['source'])
        checked_click_inside(point, bounds)
        paint = [row(f'line-{i}', p['text'], p['bounds']) for i, p in enumerate(glyphs)]
        paint.append(row('ok', 'OK', bounds))
        event = data | {'id': identity, 'epoch': 'recovery',
                        'source': data['source'], 'paint': paint}
        matches = [a for a in journals['recovery'] if a.get('before_frame', {}).get('sha256') == current_frame
                   and a.get('point') == point]
        require(len(matches) <= 1, 'Multiple original actions for the same notice frame')
        if matches:
            event['input'] = {'epoch': 'recovery', 'index': matches[0]['index']}
        notices.append(event)
    return {'quantum_research': trace, 'recovery_notices': notices}


def project(typed, prior):
    require(typed['version'] == 1, 'Original typed source version differs')
    proof = typed['source_verification']
    require(proof == {'worlds': [7, 5], 'distinct_years': 11, 'ordinary_turns': [6, 4], 'sealed_sources': [203, 199],
                      'last_year': 3311, 'last_native_turn': 1211, 'prior_files_unchanged': 126,
                      'confirmed_original_action': 37, 'save_sha256': SAVE_SHA, 'autosave_sha256': AUTOSAVE_SHA,
                      'separate_epoch_peer_slot': [2, 0]}, 'Original typed scope proof differs')
    for inventory in typed['sealed_inventory'].values():
        require(all(SHA256.fullmatch(d) for d in inventory.values()), 'Invalid original inventory provenance')
    route, worlds, observed, journals, journal_sources = [], {}, {}, {}, {}
    previous = None
    acquisitions = []
    for epoch, calendar in EPOCHS.items():
        group = typed[f'{epoch}_epoch']
        journals[epoch] = checked_journal(group['actions'], epoch)
        journal_sources[epoch] = checked_ref(group['actions']['source'])
        for year, w in zip(calendar, group['worlds'], strict=True):
            require((w['epoch'], w['year'], w['native_turn'], w['completed_turns'], w['native']['turn']) ==
                    (epoch, year, year - 2100, year - 2101, year - 2100), 'Original settled calendar differs')
            require(w['hud']['size'] == VIEWS['viewport_size'] and w['hud']['space'] == VIEWS['paint']
                    and [w['diplomacy'][k] for k in DIPLOMACY] == [0, 0, 0, 0 if (epoch, year) == ('recovery', 3307) else 2],
                    'Original settled viewport or diplomacy scope differs')
            observed[(epoch, year)] = w
            projected = normalized_world(w)
            digest = world_hash(projected)
            worlds.setdefault(digest, projected)
            source, frame = checked_ref(w['source']), checked_ref(w['frame'])
            stage = {'id': f'{epoch}:MY{year}', 'epoch': epoch, 'year': year, 'world': digest,
                     'source': {'checkpoint_sha256': source['sha256'], 'frame_sha256': frame['sha256']},
                     'source_receipt': source, 'frame_receipt': frame,
                     'native': {'turn': w['native_turn'], 'modal': 0, 'base_count': 37, 'unit_count': 2048},
                     'paint': controls(w['hud']['elements']), 'native_diplomacy': {k: w['diplomacy'][k] for k in DIPLOMACY},
                     'active_selection': w['active_selection'], 'research_changes': w['research_changes']}
            route.append(stage)
            if (epoch, year) == ('recovery', 3307):
                require(w['research_changes'] == {}, 'Original recovered seam has no new research transition')
            elif previous is not None:
                changes = {str(n['id']): {'acquired': sorted(set(n['owned_tech_ids']) - set(o['owned_tech_ids'])),
                                           'target_before': o['research_target'], 'target_after': n['research_target']}
                           for o, n in zip(previous, w['native']['players'], strict=True)}
                require(w['research_changes'] == changes, 'Original research transition differs')
                acquisitions.extend((epoch, year, p, tech) for p, change in changes.items() for tech in change['acquired'])
            previous = w['native']['players']
    require(acquisitions == [('first', 3306, '1', 69)], 'Original acquired technology scope differs')
    frozen, = [s for s in prior['route'] if s['id'] == 'MY3301']
    start = worlds[route[0]['world']]
    old = prior['worlds'][frozen['world']]
    require(all(old[k] == start[k] for k in ('native', 'queues', 'prototype_registry', 'relationships', 'tile_grid_sha256'))
            and all(frozen['source'][k] == v for k, v in route[0]['source'].items()),
            'Original frozen T1200 overlap differs')
    seam = check_seam(observed[('first', 3307)], observed[('recovery', 3307)], typed['authenticated_overlap'])
    save = checked_save(typed['scheduled_save'], observed[('recovery', 3311)], journals['recovery'])
    events = project_events(typed, journals, observed)
    journal = [action for actions in journals.values() for action in actions]
    doc = {'version': 1, 'mode': 'original campaign with authenticated restart',
           'coordinates': VIEWS, 'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': route, 'worlds': worlds, 'original_journal': journal,
           'original_inputs': [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')],
           'audit': {'seam': seam, 'save_game': save, 'journal_sources': journal_sources,
                     'sealed_inventory': typed['sealed_inventory'], 'source_verification': proof, **events}}
    validate(doc)
    return doc


def validate(doc):
    route, worlds, audit = doc['route'], doc['worlds'], doc['audit']
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'original campaign with authenticated restart'
            and [s['id'] for s in route] == [f'{e}:MY{y}' for e, years in EPOCHS.items() for y in years]
            and {s['world'] for s in route} == worlds.keys(), 'Original normalized process scope differs')
    for identity, world in worlds.items():
        require(world_hash(world) == identity and world['entity_locations'] == locations(world['native']),
                'Original normalized actor location or world digest differs')
    for stage in route:
        world = worlds[stage['world']]
        native = world['native']
        require(stage['id'] == f"{stage['epoch']}:MY{stage['year']}"
                and stage['native'] == {'turn': stage['year'] - 2100, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
                and native['turn'] == stage['native']['turn']
                and stage['source'] == {'checkpoint_sha256': checked_ref(stage['source_receipt'])['sha256'],
                                        'frame_sha256': checked_ref(stage['frame_receipt'])['sha256']}
                and controls(stage['paint']) == stage['paint']
                and normalized_world({'native': native, 'queues': world['queues'],
                                      'prototype_registry': world['prototype_registry'],
                                      'diplomacy': {'relationships': world['relationships']},
                                      'native_world_tile_count': 1600,
                                      'native_world_tiles_typed_sha256': world['tile_grid_sha256']}) == world,
                'Original normalized settled world differs')
    require(route[6]['world'] == route[7]['world']
            and [route[i]['native_diplomacy']['peer_slot'] for i in (6, 7)] == [2, 0]
            and route[6]['source']['checkpoint_sha256'] != route[7]['source']['checkpoint_sha256']
            and [r['receipt']['sha256'] for r in audit['seam']['loads']] == list(LOAD_SHA),
            'Original normalized process seam differs')
    journal = doc['original_journal']
    require(len(journal) == 85 and len({(a['epoch'], a['index']) for a in journal}) == 85
            and len(doc['original_inputs']) == 48
            and doc['original_inputs'] == [a for a in journal if a['action'] in ('click', 'turn-complete', 'key')]
            and (journal[-1]['epoch'], journal[-1]['index'], journal[-1]['point']) == ('recovery', 37, [437, 512])
            and audit['save_game']['actual_before_frame'] == journal[-1]['before_frame']
            and audit['save_game']['sha256'] == SAVE_SHA, 'Original normalized journal or save differs')
    for epoch in EPOCHS:
        entries = [a for a in journal if a['epoch'] == epoch]
        stripped = [{k: v for k, v in e.items() if k != 'epoch'} for e in entries]
        require(checked_journal({'epoch': epoch, 'source': audit['journal_sources'][epoch], 'journal': stripped},
                                epoch) == entries, 'Original normalized epoch journal differs')
    require(doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA}
            and [e['id'] for e in audit['quantum_research']] == list(QUANTUM)
            and [e['id'] for e in audit['recovery_notices']] == ['nessus', 'hercules'],
            'Original archive provenance or event inventory differs')
    for event in audit['quantum_research'] + audit['recovery_notices']:
        if action_ref := event.get('input'):
            action, = [a for a in journal if (a['epoch'], a['index']) == (action_ref['epoch'], action_ref['index'])]
            frame_sha = (event.get('frame', {}).get('sha256') or event.get('original_frame_sha256')
                         or event.get('current_frame_sha256'))
            require(event['epoch'] == action['epoch'] and action['before_frame']['sha256'] == frame_sha,
                    'Original event input crosses an epoch or uses a different frame')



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
