"""Validate the bounded original TRACE1000 Repair Bay Workshop observation."""

from pathlib import Path
import re

from protocol import ProtocolError
from state_trace.t980_probability_rover_apply_contract import elements, validate_locations

CASES = Path(__file__).with_name('cases') / 't1000-repair-bay.json'
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
REGISTERED = {'slot': 72, 'name': 'Repair Fusion Transport', 'chassis': 3, 'weapon': 19, 'armor': 1, 'reactor': 2,
              'capacity': 4, 'cost': 4, 'abilities': 2097152, 'obsolete': 0, 'flags': 261, 'prototyped': True}
COMPONENTS = {'chassis': 'chassis_id', 'weapon': 'weapon_id', 'armor': 'armor_id',
              'reactor': 'reactor_id', 'abilities': 'ability_flags'}

ABILITY_LABELS = [
    'NO SPECIAL ABILITY',
    'DEEP RADAR: SEES 2 SPACES',
    'DEEP PRESSURE HULL: OPERATES UNDERWATER',
    'CARRIER DECK: MOBILE AIRBASE',
    'POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT',
    'REPAIR BAY: REPAIRS GROUND UNITS ON BOARD',
]
STAGES = ['MY3101', 'workshop-open', 'chassis-picker', 'foil-draft', 'equipment-picker', 'transport-draft',
          'ability-picker', *(f'ability-focus-{i}' for i in range(1, 6)),
          'repair-bay-draft', 'repair-bay-applied', 'workshop-closed']


def require(condition, message):
    if not condition:
        raise ProtocolError(f'Original TRACE1000 {message}')


def choices(point):
    return [item for item in point['locations']['elements'] if item['role'] == 'option']


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, 3101), 'loaded replay scope differs')
    for key in ('selector', 'summary'):
        validate_locations(load[key], output['size'])
    require(elements(load['selector'])['filename']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == 'MISSION YEAR 3101', 'loaded filename or date differs')
    points = {}
    for point in output['trace']:
        validate_locations(point, output['size'])
        require(point['id'] not in points, 'duplicate measured point')
        points[point['id']] = point
    require(list(points) == STAGES, 'same-year measured stage list differs')
    base = points['MY3101']
    require(base['native_counts'] == {'factions': 7, 'cities': 40, 'actors': 633, 'tiles': 1600} and
            fixture['award']['technology_id'] in base['research'][0]['owned_tech_ids'] and
            base['registry_count'] == 183 and base['gaian_registry_slots'] == [64, 65, 66, 67, 68, 69, 70, 71, 127],
            'source world, registry, or award differs')
    for point in points.values():
        stable = ('native_counts', 'capital', 'city', 'nearby_actors', 'faction_credits', 'headquarters', 'market_slots',
                  'research', 'facility_maintenance', 'gaian_cities', 'faction_counts')
        require(point['native_turn'] == 1001 and all(point[k] == base[k] for k in stable) and
                set(point['faction_credits']) == set(point['market_slots']) == ROSTER and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                re.fullmatch(r'[0-9a-f]{64}', point['world_sha256']), 'checkpoint lacks the guarded all-faction world')
    transport, picker, repair, applied, closed = (points[k] for k in ('transport-draft', 'ability-picker', 'repair-bay-draft',
                                                                    'repair-bay-applied', 'workshop-closed'))
    before, after = transport['workshop_draft'], repair['workshop_draft']
    require((before['chassis_id'], before['weapon_id'], before['ability_flags']) == (3, 19, 0) and
            after == {**before, 'ability_flags': 1 << 21} and repair['preview_name'] == 'REPAIR FUSION TRANSPORT' and
            transport['preview_name'] == 'FUSION TRANSPORT' and transport['quotes'] ==
            {'material': 24, 'material_red': False, 'prototype_complete_paint': True} and
            repair['quotes'] == applied['quotes'] == {'material': 32, 'material_red': False, 'prototype_complete_paint': True},
            'real ability selection did not change only the draft ability')
    roster = choices(picker)
    labels = [r['label'] for r in roster]
    geometry = elements(picker)
    require(labels == ABILITY_LABELS and [r['row'] for r in roster if r['selected']] == [0] and
            geometry['option-1-cost']['label'] == 'COST: 0 (SEA)' and
            all(geometry[f'option-{i}-cost']['label'] == 'COST: 1' for i in range(2, 6)) and
            [item['bounds'] for item in roster] == [[211, 327+19*i, 811, 343+19*i] for i in range(6)] and
            geometry['ok']['bounds'] == [211, 453, 508, 473] and geometry['cancel']['bounds'] == [514, 453, 811, 473],
            'original eligible ability rows, controls, or starting focus differ')
    target, = [r for r in roster if r['label'].startswith('REPAIR BAY:')]
    focused = points[f"ability-focus-{target['row']}"]
    for i in range(1, target['row'] + 1):
        stage = points[f'ability-focus-{i}']
        require([r['label'] for r in choices(stage)] == labels and
                [r['row'] for r in choices(stage) if r['selected']] == [i] and stage['workshop_draft'] == before and
                elements(stage)[f'option-{i}-focus']['bounds'] == roster[i]['bounds'],
                'original focus changed the underlying draft or real option list')
    require(focused['pointer_input']['control'] == 'ok' and repair['pointer_input']['control'] == 'apply' and
            applied['pointer_input']['control'] == 'done' and closed['modal'] == 0 and
            elements(repair)['apply']['enabled'] is True and elements(applied)['apply']['enabled'] is False, 'original control lifecycle differs')
    delta = applied['registry_delta']
    require(delta == {'added': [REGISTERED], 'removed': [], 'changed': []} and applied['registry_count'] == 184,
            'Apply did not preserve the pre-existing design registry')
    inserted, = delta['added']
    require(inserted['slot'] == before['slot'] and all(inserted[k] == after[v] for k, v in COMPONENTS.items()) and
            closed['world_sha256'] != base['world_sha256'] and
            output['end'] == 'repair-bay-added-and-workshop-closed', 'registered Repair Bay design or final world differs')
