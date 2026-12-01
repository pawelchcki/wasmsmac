"""Project the native cities and events of the fresh original TRACE640 replay."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'hive-datalinks-morgan-replay.json'
DATALINKS = {'native_project_id': -81, 'registry_index': 11, 'name': 'The Planetary Datalinks'}
CITY_TILES = {'The Hive': [1, 3], 'Morgan Industries': [37, 53], 'Chiron Preserve': [5, 29]}
STAGES = (
    ('MY2741', 641, None, -1), ('MY2742', 642, None, -1), ('MY2743', 643, None, -1),
    ('solar-flares', 644, 2744, -1), ('MY2744', 644, None, -1), ('MY2745', 645, None, -1),
    ('datalinks-built', 645, 2746, 0), ('MY2746', 646, None, 0),
)


def cities(world):
    queues = shared.slots(world['queues'], 'base_slot')
    by_tile = {(city['x'], city['y']): city for city in world['native']['bases']}
    selected = []
    for name, tile in CITY_TILES.items():
        city = by_tile.get(tuple(tile))
        if city is None:
            continue
        slot = city['runtime_id']
        queue = queues[slot]
        selected.append({'name': name, 'native_slot': slot, 'owner_slot': city['owner'], 'tile_xy': tile,
                         'population': city['population'], 'project': queue['project'], 'minerals': queue['minerals'],
                         'waiting': queue['waiting']})
    return selected


def units(world):
    return [{'native_slot': unit['runtime_id'], 'owner_slot': unit['owner'], 'tile_xy': [unit['x'], unit['y']],
             'design_id': unit['prototype_id'], 'name': unit['prototype_name']} for unit in world['native']['units']
            if [unit['x'], unit['y']] == CITY_TILES['Morgan Industries']]


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2741,
            'Fresh original TRACE640 replay or viewport differs')
    require(output['project'] == DATALINKS, 'Original Planetary Datalinks identity differs')
    trace = output['trace']
    maps = [point for point in trace if point['modal'] == 0]
    require([point['native_turn'] for point in maps] == [fixture['save']['native_turn'], *fixture['turn_targets']],
            'Original continuation lacks a settled world')
    for point, (identity, turn, pending, assignment) in zip(trace, STAGES, strict=True):
        require((point['id'], point['native_turn'], point['pending_toward'], point['modal'], point['project_location_slot']) ==
                (identity, turn, pending, int(pending is not None), assignment),
                'Original notice order, native clock or project assignment differs')
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)) and
                [slot['native_slot'] for slot in point['factions'] if slot['is_human']] == [1],
                'Original continuation does not account for all faction slots')
        require([city['name'] for city in point['cities']] == list(CITY_TILES) and
                all(city['tile_xy'] == CITY_TILES[city['name']] for city in point['cities']) and
                all(unit['tile_xy'] == CITY_TILES['Morgan Industries'] for unit in point['city_tile_units']),
                'Original rival city or actor coordinate differs')
        if pending is None and turn != fixture['turn_targets'][-1]:
            require(point['input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click']},
                    'Original continuation needs one measured input for each ordinary turn')
    earlier, completion, final = trace[-3:]
    require([(point['cities'][0]['native_slot'], point['cities'][0]['owner_slot'], point['cities'][0]['project'],
              point['cities'][0]['minerals']) for point in (earlier, completion, final)] ==
            [(0, 2, -81, 293), (0, 2, -81, 1), (0, 2, 151, 2)], 'Original Hive project progression differs')
    require([(point['cities'][1]['native_slot'], point['cities'][1]['owner_slot'], point['cities'][1]['population'],
              point['cities'][1]['project'], point['cities'][1]['minerals']) for point in (earlier, completion, final)] ==
            [(1, 7, 15, 449, 0), (1, 7, 15, 449, 0), (1, 7, 15, 449, 19)] and
            all(not point['city_tile_units'] for point in (earlier, completion, final)),
            'Fresh original Morgan Industries ownership or empty-tile observation differs')
    return output
