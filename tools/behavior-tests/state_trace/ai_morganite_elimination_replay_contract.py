"""Verify the initial Morganite alive-to-dead boundary after original Load."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-morganite-elimination-replay.json'
CITY_TILES = ((37, 53), (4, 76))


def actor_position(actor):
    return {'native_slot': actor['runtime_id'], 'owner_slot': actor['owner'],
            'tile_xy': [actor['x'], actor['y']], 'prototype_name': actor['prototype_name']}


def native_focus(state, year, fixture):
    world = shared.comparable_world(state)
    shared.validate_world(world, year, fixture)
    native = world['native']
    morgan = native['players'][3]
    shared.require(morgan['faction_filename'] == 'MORGAN', 'Original faction slot 4 no longer holds the Morganites')
    queues = shared.slots(world['queues'], 'base_slot')
    cities = []
    for tile in CITY_TILES:
        city, = (row for row in native['bases'] if (row['x'], row['y']) == tile)
        queue = queues[city['runtime_id']]
        cities.append({'native_slot': city['runtime_id'], 'owner_slot': city['owner'], 'tile_xy': list(tile),
                       'population': city['population'], 'project': queue['project'], 'minerals': queue['minerals'],
                       'waiting': queue['waiting']})
    bases = [row for row in native['bases'] if row['owner'] == 4]
    units = [actor_position(row) for row in native['units'] if row['owner'] == 4]
    return {
        'native_turn': native['turn'], 'modal': world['diplomacy']['modal'],
        'morganites': {'owner_slot': 4, 'alive': morgan['alive'], 'base_count': len(bases), 'unit_count': len(units)},
        'cities': cities, 'morganite_units': units,
        'last_city_garrison': [actor_position(row) for row in native['units'] if (row['x'], row['y']) == CITY_TILES[1]],
    }


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original Morganite elimination viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original Morganite replay did not use a freshly initialized original')
    trace = output['trace']
    require([point['id'] for point in trace if point['pending_toward'] is None] ==
            [f'MY{year}' for year in fixture['years']], 'Original Morganite replay settled years differ')
    for point in trace:
        require([(row['native_slot'], tuple(row['tile_xy'])) for row in point['cities']] == list(zip((3, 8), CITY_TILES)),
                'Original observed base identity moved')
        require(point['morganites']['unit_count'] == len(point['morganite_units']), 'Original Morganite unit count differs')
        if point['pending_toward'] is None:
            require(point['modal'] == 0 and point['id'] == f'MY{2100 + point["native_turn"]}', 'Original settled year differs')
        else:
            require(point['modal'] == 1, 'Original modal did not pause the game')
            control, = (element for element in point['locations']['elements']
                        if element['id'] == point['acknowledgment']['control'])
            x, y = point['acknowledgment']['click_viewport_point']
            left, top, right, bottom = control['bounds']
            require(left < x < right and top < y < bottom, 'Original acknowledgment misses its measured control')
    return output
