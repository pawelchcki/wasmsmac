"""Validate the bounded original TRACE1030 Neutronium Armor route."""

from pathlib import Path

from protocol import ProtocolError
from state_trace.t1000_repair_bay_contract import elements, validate_locations

CASES = Path(__file__).with_name('cases') / 't1030-neutronium.json'
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
REGISTERED = {'slot': 72, 'name': 'Shard Rover', 'chassis': 1, 'weapon': 8, 'armor': 6, 'reactor': 2,
              'capacity': 0, 'cost': 18, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}
ARMOR = {'id': 6, 'name': 'Neutronium Armor', 'rating': 8}
STAGES = ['MY3131', 'workshop-open', 'armor-picker', 'armor-focused', 'neutronium-draft', 'neutronium-applied',
          'workshop-closed', 'oak-open-located', 'oak-open', 'oak-choose', 'oak-choose-home',
          'oak-design-focused', 'oak-design-queued']
OFFERED = ['NO ARMOR', 'SYNTHMETAL ARMOR', 'PLASMA STEEL ARMOR', 'SILKSTEEL ARMOR', 'PHOTON WALL',
           'PROBABILITY SHEATH', 'NEUTRONIUM ARMOR', 'PULSE 3 ARMOR']


def require(condition, note):
    if not condition:
        raise ProtocolError(f'Original TRACE1030 {note}')


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, 3131) and
            fixture['award']['native_turn'] == 1022, 'load or award provenance differs')
    for key in ('selector', 'summary'):
        validate_locations(load[key], output['size'])
    require(elements(load['selector'])['filename']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == 'MISSION YEAR 3131', 'original selector or year differs')
    points = {}
    for point in output['trace']:
        validate_locations(point, output['size'])
        require(point['id'] not in points, 'contains a duplicate checkpoint')
        points[point['id']] = point
    require(list(points) == STAGES, 'checkpoint sequence differs')
    base, queued = (points[k] for k in ('MY3131', 'oak-design-queued'))
    require(base['native_counts'] == {'actors': 1099, 'cities': 40, 'factions': 7, 'tiles': 1600} and
            fixture['award']['technology_id'] == 19 and 19 in base['research'][0]['owned_tech_ids'] and
            base['registry_count'] == 183, 'source scope or native award ownership differs')
    for point in points.values():
        stable = ('native_counts', 'capital', 'nearby_actors', 'faction_credits', 'headquarters', 'market_slots',
                  'research', 'facility_maintenance', 'faction_counts')
        require(point['native_turn'] == 1031 and all(point[k] == base[k] for k in stable) and
                set(point['faction_credits']) == set(point['market_slots']) == ROSTER and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)), 'changed the guarded native world')
        expected = [dict(row) for row in base['gaian_cities']]
        if point['id'] == 'oak-design-queued':
            oak, = [row for row in expected if row['native_slot'] == fixture['city']['native_slot']]
            require(oak['economy_total'] == 6, 'baseline stored economy differs')
            oak['economy_total'] = 5
        require(point['gaian_cities'] == expected, 'city energy/facility projection differs')
    opened, picker, focus, draft, applied = (points[k] for k in ('workshop-open', 'armor-picker', 'armor-focused',
                                                                 'neutronium-draft', 'neutronium-applied'))
    original_draft = opened['workshop_draft']
    require(original_draft['slot'] == 72 and original_draft['armor_id'] == 1 and
            picker['workshop_draft'] == focus['workshop_draft'] == original_draft and
            draft['workshop_draft'] == applied['workshop_draft'] == {**original_draft, 'armor_id': 6} and
            draft['draft_armor'] == applied['draft_armor'] == ARMOR, 'observed armor component did not change as specified')
    require(opened['quotes'] == {'material': 72, 'material_red': True, 'prototype': 72, 'prototype_complete_paint': False} and
            draft['quotes'] == applied['quotes'] == {'material': 144, 'material_red': True, 'prototype': 144,
                                                    'prototype_complete_paint': False}, 'original mineral or prototype quote differs')
    for point in (picker, focus):
        opts = [item for item in point['locations']['elements'] if item['role'] == 'option' and item['label']]
        plate = elements(point)['cell-1-1']
        require([item['label'] for item in opts] == OFFERED and point['eligible_armor'] == [6] and
                plate['bounds'] == [351, 266, 456, 357] and plate['native_definition'] == ARMOR and
                plate['highlighted'] == (point is focus) and not plate['selected'], 'original armor picker or focus differs')
    require(focus['pointer_input']['control'] == 'cell-1-1' and draft['pointer_input']['control'] == 'apply' and
            applied['pointer_input']['control'] == 'done' and elements(draft)['apply']['enabled'] is True and
            elements(applied)['apply']['enabled'] is False and
            applied['registry_delta'] == {'added': [REGISTERED], 'changed': [], 'removed': []},
            'Apply or Done failed to preserve the preceding registry')
    opening, home, focused = (points[k] for k in ('oak-choose', 'oak-choose-home', 'oak-design-focused'))
    require(opening['key_input'] == {'key': 'Home'} and opening['catalogue']['first_index'] == 5 and
            [stage['target_indices'] for stage in (opening, home, focused)] == [[0], [0], [0]] and
            focused['catalogue']['options'] == home['catalogue']['options'] == opening['catalogue']['options'] and
            focused['catalogue']['options'][0] == {'native_id': 72, 'label': 'Shard Rover', 'details': ['72 turns', '13-8-2*2']} and
            elements(focused)['option-0']['bounds'] == [176, 69, 308, 174] and
            elements(focused)['option-0-focus']['bounds'] == [177, 70, 307, 173] and
            focused['pointer_input']['control'] == 'ok', 'actual original production card, focus or confirmation differs')
    before = points['oak-open']['city']
    require((before['project'], queued['city']['project'], queued['city']['waiting'], queued['city']['minerals']) == (-69, 72, [], 1) and
            {k: v for k, v in queued['city'].items() if k not in ('project', 'project_name')} ==
            {k: v for k, v in before.items() if k not in ('project', 'project_name')} and
            elements(queued)['active-design']['label'] == 'SHARD ROVER' and
            queued['production_boundary'] == {'card_estimate': '72 turns', 'city_minerals': 1,
                                               'city_mineral_surplus': 2, 'faction_credits': 0} and
            output['end'] == 'original-design-queued', 'active city project, stock, or bounded completion differs')
