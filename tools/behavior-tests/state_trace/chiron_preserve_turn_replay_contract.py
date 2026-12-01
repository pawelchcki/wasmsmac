"""Project and validate the original TRACE640 one-turn relocation comparison."""

from collections import Counter
from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'chiron-preserve-turn-replay.json'
NAME = 'Chiron Preserve'
ORIGIN = [5, 29]
UNINTERRUPTED_DESTINATION = [39, 37]


def project(world):
    native = world['native']
    queues = shared.slots(world['queues'], 'base_slot')
    bases = [dict(native_slot=base['runtime_id'], owner_slot=1, tile_xy=[base['x'], base['y']],
                  population=base['population'], workers=base['workers'], specialists=base['specialists'],
                  specialist_codes=base['doctor_codes'], project=queues[base['runtime_id']]['project'],
                  waiting=queues[base['runtime_id']]['waiting'], minerals=queues[base['runtime_id']]['minerals'],
                  nutrients=base['raw_nutrients']) for base in native['bases'] if base['owner'] == 1]
    units = [dict(native_slot=unit['runtime_id'], owner_slot=1, design_id=unit['prototype_id'],
                  tile_xy=[unit['x'], unit['y']], order=unit['order_code'], damage=unit['damage'],
                  movement_spent=unit['movement_spent']) for unit in native['units'] if unit['owner'] == 1]
    return {'native_turn': native['turn'], 'modal': world['all_faction_diplomacy']['modal'],
            'selection': world['active_selection'],
            'factions': [{'native_slot': row['id'], 'alive': row['alive'], 'is_human': row['is_human']}
                         for row in native['players']], 'gaian_cities': bases, 'gaian_units': units}


def types(units):
    return Counter(unit['design_id'] for unit in units)


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late replay viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original TRACE640 replay needs a fresh Load')
    points = output['trace']
    require([point['id'] for point in points] == ['loaded', 'settled'], 'Original TRACE640 checkpoints differ')
    loaded, settled = points
    require(loaded['input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click']} and
            settled['submitted_clicks'] == 1 and settled['acknowledgments'] == 0,
            'Original TRACE640 replay must submit exactly one normal turn without additional commands')
    for phase, year in zip(points, fixture['years'], strict=True):
        replay, uninterrupted = phase['replay'], phase['uninterrupted']
        for state in (replay, uninterrupted):
            require(state['native_turn'] == year - 2100 and state['modal'] == 0 and
                    [faction['native_slot'] for faction in state['factions']] == list(range(1, 8)) and
                    [faction['native_slot'] for faction in state['factions'] if faction['is_human']] == [1],
                    'Original TRACE640 state needs the declared date, complete roster and settled map')
        bases, units = replay['gaian_cities'], replay['gaian_units']
        require(len(bases) == 1 and (bases[0]['native_slot'], bases[0]['owner_slot'], bases[0]['tile_xy']) ==
                (45, 1, ORIGIN) and phase['native_city_name'] == NAME and
                all(unit['tile_xy'] == ORIGIN for unit in units) and types(units) == {0: 2, 1: 1, 65: 5},
                'Fresh original TRACE640 replay must retain the observed city and eight actors at the origin')
    require(loaded['replay'] == loaded['uninterrupted'], 'Original TRACE640 Gaian start does not match the sealed world')
    primary = settled['uninterrupted']
    require(not primary['gaian_cities'] and types(primary['gaian_units']) == {0: 3, 1: 1, 65: 5} and
            all(unit['tile_xy'] == UNINTERRUPTED_DESTINATION for unit in primary['gaian_units']),
            'Original uninterrupted boundary lacks the observed relocation contrast')
    return output
