"""Normalize the owner-typed MY3341 original Crossfire Workshop operation."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import row
from state_trace.post_retirement_t1210_extract import (
    VIEWS, checked_ref, controls, locations, pinned_json, position,
)

TYPED_SHA = '731d1a43e1aed260e3da993906ab9a60caddc2545c255f9f1800fa3de8df490d'
TYPED_BYTES = 1331661
PRIOR_SHA = '1c4570edf6430efb1f7583cd3b2261e3237bd3ebe0b1ec985f4957fda9a0173b'
PRIOR_PATH = Path(__file__).with_name('recovered-campaign-observations') / 'citizen-gaian-my3341.json'
SOURCE = {'archive_sha256': '34bc118b2f86ca044a156033145d1fa6bc9dee9b51082091a70ba67be2857d49',
          'manifest_sha256': '789441fa0bb741260f6f59877ee4218d42150e85819ee228bef2b51b9aba0cef',
          'timeline_sha256': '423f94b553425571193cb3b532565f094bfaec059ea4f90499339e605ec9c594',
          'source_count': 151}
EPOCH = 'recovery'
TURN = 1241
YEAR = 3341
DESIGN = {'slot': 74, 'name': 'Trained Scout Infantry', 'chassis': 0, 'weapon': 0, 'armor': 0,
          'reactor': 1, 'capacity': 0, 'cost': 2, 'abilities': 278528, 'obsolete': 0,
          'flags': 261, 'prototyped': True}
WORKSHOP_DESIGN = {'slot': 74, 'name': DESIGN['name'], 'chassis_id': 0, 'weapon_id': 0,
                   'armor_id': 0, 'reactor_id': 1, 'ability_flags': 278528, 'stored_cost': 2,
                   'obsolete_for_player': False, 'prototyped': True}
DRAFT_COMPONENTS = ('chassis_id', 'weapon_id', 'armor_id', 'reactor_id', 'ability_flags')
SAME_FIELDS = ['all_faction_diplomacy', 'world_tiles', 'entity_locations', 'active_selection']
PREFIX = 'campaign-my3341-recovered-dual-'
MEASURED_CONTROLS = {
    'chassis-picker.workshop': (280, 'cell-0-0'), 'infantry.workshop': (281, 'input-weapon-slot'),
    'weapon-picker.workshop': (282, 'cell-0-0'), 'hand-weapons.workshop': (283, 'input-armor'),
    'armor-picker.workshop': (284, 'cell-0-0'), 'no-armor.workshop': (285, 'input-reactor'),
    'reactor-picker.workshop': (286, 'cell-0-0'), 'fission-base.workshop': (287, 'input-ability-1'),
    'ability-one-picker.workshop': (288, 'option-10'), 'trance-focused.workshop': (289, 'ok'),
    'trance-draft.workshop': (290, 'input-ability-2'), 'ability-two-picker.workshop': (291, 'option-8'),
    'morale-focused.workshop': (292, 'ok'), 'confirmed-draft.workshop': (293, 'input-apply'),
    'applied.workshop': (294, 'input-done'), 'oak-production-picker.native-picker': (299, 'card'),
    'oak-production-focused.native-picker': (300, 'ok'),
}


def checked_inputs(entries):
    require([a['index'] for a in entries] == list(range(278, 302)), 'Original input ordinal scope differs')
    for action in entries:
        idx = action['index']
        require(action['native_year'] == YEAR, 'Original same-year input clock differs')
        if idx in (278, 295):
            require(set(action) == {'index', 'action', 'key', 'native_year'} and action['action'] == 'key'
                    and action['key'] == ('u' if idx == 278 else 'ctrl+b'), 'Original key-only route differs')
        else:
            require(set(action) == {'index', 'action', 'point', 'native_year', 'before_frame', 'after_frame', 'transport'}
                    and action['action'] == 'click', 'Original pointer receipt shape differs')
            position(action['point'])
            checked_ref(action['before_frame'])
            checked_ref(action['after_frame'])
            transport = action['transport']
            require(checked_ref(transport['source']) and transport['point'] == action['point']
                    and transport['messages'] == [512, 513, 514] and transport['acknowledged'] is True,
                    'Original pointer transport differs')
    return [a | {'epoch': EPOCH} for a in entries]


def inside(point, bounds):
    return bounds[0] <= point[0] < bounds[2] and bounds[1] <= point[1] < bounds[3]


def paint_stage(measurement):
    if 'measured_controls' in measurement:
        label = measurement['authored']['label']
        return [row(k, label if k.startswith('card') else k.upper(), value)
                for k, value in sorted(measurement['measured_controls'].items())]
    data = measurement['measured']
    result = controls(data.get('ability_cards_and_quote', [])) + controls(data.get('controls', []))
    if 'caption' in data:
        result.extend(controls([data['caption']]))
    for choice in data.get('choices', []):
        if choice['label'] is not None:
            result.append(row(choice['id'], choice['label'], choice['bounds']) | {'selected': choice['selected']})
    for cell in data.get('cells', []):
        if cell['label'] is not None:
            result.append(row(f"cell-{cell['row']}-{cell['column']}", cell['label'], cell['painted_bounds']))
    for name, measurement in sorted(data.get('verified_original_input_bounds', {}).items()):
        if bounds := measurement['painted_bounds']:
            result.append(row(f'input-{name}', name.replace('-', ' ').title(), bounds))
    require(len({e['id'] for e in result}) == len(result), 'Duplicate measured painted element')
    return result


def same_frame_link(stage, action, element):
    if action['before_frame']['sha256'] != stage['source']['frame_sha256']:
        return None
    target, = [e for e in stage['paint'] if e['id'] == element]
    require(inside(action['point'], target['bounds']), 'Original matched point misses measured geometry')
    return {'stage': stage['id'], 'element': element, 'epoch': EPOCH, 'index': action['index'],
            'before_frame': action['before_frame']}


def project_measurements(entries, inputs):
    require(len(entries) == 18 and len({e['stage'] for e in entries}) == 18, 'Original measured stage inventory differs')
    actions = {a['index']: a for a in inputs}
    stages, links = [], []
    for entry in entries:
        identity, m = entry['stage'], entry['measurement']
        require(identity.startswith(PREFIX) and m['native_turn'] == TURN, 'Original Workshop measurement scope differs')
        ref = checked_ref(entry['source'])
        if 'native_workshop' in m:
            require((m['year'], m['viewport_size'], m['space'], m['original_executable_sha256']) ==
                    (YEAR, VIEWS['viewport_size'], VIEWS['paint'], CAMPAIGN_PROVENANCE['executable_sha256']),
                    'Original Workshop viewport or executable differs')
            frame, checkpoint = m['original_measured_frame_sha256'], m['original_observed_world_sha256']
        else:
            frame, checkpoint = m['frame_sha256'], m['checkpoint_sha256']
        require(SHA256.fullmatch(frame) and SHA256.fullmatch(checkpoint), 'Original measured stage source differs')
        stage = {'id': identity, 'epoch': EPOCH, 'year': YEAR, 'native_turn': TURN,
                 'source': {'checkpoint_sha256': checkpoint, 'frame_sha256': frame,
                            'measurement_sha256': ref['sha256']}, 'receipt': ref,
                 'measurement': m, 'paint': paint_stage(m)}
        stages.append(stage)
        if control := MEASURED_CONTROLS.get(identity.removeprefix(PREFIX)):
            idx, element = control
            if link := same_frame_link(stage, actions[idx], element):
                links.append(link)
    return stages, sorted(links, key=lambda e: e['index'])


def check_changes(before, after, guard, observations):
    require(guard == SAME_FIELDS, 'Original attested comparison field scope differs')
    old_native, new_native = before['native'], after['native']
    base, = [r for r in old_native['bases'] if r['owner'] == 1 and (r['x'], r['y']) == (4, 38)]
    require(base['runtime_id'] == 36 and base['project_id'] == 72 and base['raw_minerals'] == 5,
            'Original Oak starting base differs')
    expected_bases = [base | {'project_id': 74} if r == base else r for r in old_native['bases']]
    require(new_native == old_native | {'bases': expected_bases} and old_native['turn'] == TURN
            and len(old_native['units']) == 2048 and len(old_native['bases']) == 37
            and [r['id'] for r in old_native['players']] == list(range(1, 8)),
            'Original actors, players or non-Oak native rows differ')
    old_queue = {'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 72, 'waiting': [], 'minerals': 5}
    new_queue = old_queue | {'project': 74}
    require(observations['queue_before'] == old_queue and observations['queue_after'] == new_queue
            and before['queues'].count(old_queue) == 1
            and after['queues'] == [new_queue if q == old_queue else q for q in before['queues']],
            'Original Oak queue or stock differs')
    old_designs, new_designs = before['prototype_registry'], after['prototype_registry']
    require(len(old_designs) == 185 and len(new_designs) == 186 and all(r['slot'] != 74 for r in old_designs)
            and [r for r in new_designs if r['slot'] == 74] == [DESIGN]
            and [r for r in new_designs if r['slot'] != 74] == old_designs,
            'Original registered design delta differs')


def check_workshop(observations, stages):
    m = {s['id'].removeprefix(PREFIX): s['measurement'] for s in stages}
    names = ('fission-base', 'trance-draft', 'confirmed-draft', 'applied')
    proof = [m[f'{name}.workshop'] for name in names]
    for phase, mask, price in zip(proof, (0, 262144, 278528, 278528), (8, 8, 16, 16), strict=True):
        draft = phase['native_workshop']['draft']
        require(tuple(draft[k] for k in DRAFT_COMPONENTS) == (0, 0, 0, 1, mask)
                and phase['measured']['original_render']['cost_minerals'] == price,
                'Original native draft or displayed quote differs')
    old = proof[2]['native_workshop']['designs']
    registered = proof[3]['native_workshop']['designs']
    require(len(old) == 185 and all(s['native_workshop']['designs'] == old for k, s in m.items()
                                   if k.endswith('.workshop') and k != 'applied.workshop')
            and len(registered) == 186
            and [e for e in registered if e['slot'] != 74] == old
            and [e for e in registered if e['slot'] == 74] == [WORKSHOP_DESIGN]
            and observations['recorded_design'] == WORKSHOP_DESIGN
            and observations['draft_price_sequence'] == [8, 8, 16, 16],
            'Original draft registry or Apply differs')
    for index, key in enumerate(('pre_apply_painted_ability_order', 'post_apply_painted_ability_order'), 2):
        cards = proof[index]['measured']['ability_cards_and_quote']
        order = [e['label'].removesuffix(':') for e in cards if e['id'] in ('ability-1-name', 'ability-2-name')]
        require(order == observations[key] ==
                (['HYPNOTIC TRANCE', 'HIGH MORALE'] if index == 2 else ['HIGH MORALE', 'HYPNOTIC TRANCE']),
                'Original painted ability card order differs')
    by_id = {s['id'].removeprefix(PREFIX): s for s in stages}
    for key, name, selected in (
        ('source_verified_picker', 'oak-production-picker.native-picker', 1),
        ('source_verified_focused', 'oak-production-focused.native-picker', 2),
    ):
        stage = by_id[name]
        ref, picker = observations[key], stage['measurement']
        require({k: ref[k] for k in ('bytes', 'sha256')} == stage['receipt']
                and (picker['city_slot'], picker['city_tile'], picker['owner'], picker['authored_index'],
                     picker['selected_index'], picker['authored_visible']) == (36, [4, 38], 1, 2, selected, True)
                and picker['authored'] == picker['native_options'][2]
                and picker['authored']['id'] == 74 and picker['authored']['label'] == DESIGN['name']
                and picker['authored']['details'] == ['6 turns', '1-1t-1']
                and observations['available_turns'] == '6 turns', 'Original Oak picker and focus differ')


def project(typed, prior):
    require((typed['version'], typed['epoch'], typed['year'], typed['native_turn'], typed['source']) ==
            (1, EPOCH, YEAR, TURN, SOURCE), 'Original same-year scope differs')
    obs = typed['observations']
    require((obs['year'], obs['native_turn'], obs['actor_birth_within_same_year_scope']) == (YEAR, TURN, False),
            'Original ending scope differs')
    anchor = prior['route'][-1]
    require(anchor['id'] == 'recovery:MY3341' and prior['audit']['save_game']['actual_original_confirm_action_index'] == 277
            and typed['prior'] == {'milestone_save_sha256': prior['audit']['save_game']['sha256'],
                                  'receipt_sha256': prior['audit']['save_game']['receipt']['sha256'],
                                  'checkpoint_sha256': anchor['source']['checkpoint_sha256']}
            and {k: obs['pre_workshop_settled_checkpoint'][k] for k in ('bytes', 'sha256')} == anchor['source_receipt']
            and {k: obs['prior_normal_save'][k] for k in ('bytes', 'sha256')} == prior['audit']['save_game']['receipt'],
            'Original T1240 milestone or complete opening checkpoint differs')
    award, = [e for e in prior['audit']['episodes'] if e['source_id'].endswith('award-native-and-unlock')]
    require({k: obs['research_award'][k] for k in ('bytes', 'sha256')} == award['source']
            and award['measurement']['acquired_native_id'] == 52, 'Original historical award receipt differs')

    steady = typed['steady']
    before, after = steady['state_before'], steady['state_after']
    initial = prior['worlds'][anchor['world']]
    require({k: initial[k] for k in before} == before and set(before) == set(after) ==
            {'native', 'queues', 'prototype_registry'}, 'Original complete typed before world differs')
    check_changes(before, after, steady['same_fields'], obs)
    require(initial['entity_locations'] == locations(after['native']), 'Original location rows differ')
    native_after = initial | after
    final_world = world_hash(native_after)
    frame = checked_ref(steady['closed_original_frame'])
    closed = obs['closed_post_queue_map']
    checked_ref({k: closed[k] for k in ('bytes', 'sha256')})
    final = {'id': 'recovery:MY3341:oak-return-map', 'epoch': EPOCH, 'year': YEAR,
             'native': {'turn': TURN, 'modal': 0, 'base_count': 37, 'unit_count': 2048},
             'native_diplomacy': anchor['native_diplomacy'], 'active_selection': anchor['active_selection'],
             'world': final_world, 'source': {'checkpoint_sha256': closed['sha256'], 'frame_sha256': frame['sha256']},
             'frame_receipt': frame, 'source_receipt': {k: closed[k] for k in ('bytes', 'sha256')}, 'paint': []}
    inputs = checked_inputs(typed['original_inputs'])
    stages, links = project_measurements(typed['measured_original_stages'], inputs)
    check_workshop(obs, stages)
    doc = {'version': 1, 'mode': 'one original same-year Workshop and city queue operation', 'coordinates': VIEWS,
           'provenance': CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA},
           'route': [anchor, final], 'worlds': {anchor['world']: initial, final_world: native_after},
           'original_inputs': inputs, 'input_control_links': links,
           'audit': {'source': SOURCE, 'prior': typed['prior'], 'observations': obs,
                     'measured_stages': stages, 'unchanged_fields_attested': SAME_FIELDS,
                     'historical_neural_grafting': {'archive_sha256': PRIOR_SHA, 'receipt': award},
                     'return_map_frame': frame, 'last_input_after_frame': inputs[-1]['after_frame']}}
    validate(doc)
    return doc


def validate(doc):
    before, after = doc['route']
    worlds, audit = doc['worlds'], doc['audit']
    require(doc['version'] == 1 and doc['coordinates'] == VIEWS
            and doc['mode'] == 'one original same-year Workshop and city queue operation'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'typed_sha256': TYPED_SHA, 'prior_archive_sha256': PRIOR_SHA}
            and audit['source'] == SOURCE
            and [before['id'], after['id']] == ['recovery:MY3341', 'recovery:MY3341:oak-return-map']
            and before['native'] == after['native'] and before['epoch'] == after['epoch'] == EPOCH
            and set(worlds) == {before['world'], after['world']}
            and all(world_hash(w) == digest for digest, w in worlds.items()), 'Original normalized route scope differs')
    a, b = worlds[before['world']], worlds[after['world']]
    check_changes(a, b, audit['unchanged_fields_attested'], audit['observations'])
    require(all(a[k] == b[k] for k in ('relationships', 'tile_grid_sha256', 'entity_locations'))
            and before['active_selection'] == after['active_selection']
            and before['native_diplomacy'] == after['native_diplomacy']
            and audit['return_map_frame'] == after['frame_receipt']
            and after['source']['checkpoint_sha256'] == audit['observations']['closed_post_queue_map']['sha256']
            and after['source']['frame_sha256'] == after['frame_receipt']['sha256'],
            'Original final comparison scope differs')
    inputs = doc['original_inputs']
    require(checked_inputs([{k: v for k, v in a.items() if k != 'epoch'} for a in inputs]) == inputs
            and audit['last_input_after_frame'] == inputs[-1]['after_frame'], 'Original normalized input sequence differs')
    stages = audit['measured_stages']
    raw = [{'stage': s['id'], 'source': s['receipt'], 'measurement': s['measurement']} for s in stages]
    require(project_measurements(raw, inputs) == (stages, doc['input_control_links']),
            'Original normalized stage geometry or input linkage differs')
    check_workshop(audit['observations'], stages)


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
