"""Verify a replayed original Believer elimination, including its world boundary."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-believer-elimination-replay.json'
TILE = [14, 24]


def native_focus(state, year, fixture):
    world = shared.comparable_world(state)
    shared.validate_world(world, year, fixture)
    native = world['native']
    gaian, believer = native['players'][0], native['players'][5]
    shared.require(believer['faction_filename'] == 'BELIEVE', 'Original faction slot 6 no longer holds the Believers')
    bases = [row for row in native['bases'] if row['owner'] == 6]
    city, = (row for row in native['bases'] if [row['x'], row['y']] == TILE)
    queue = shared.slots(world['queues'], 'base_slot')[city['runtime_id']]
    survivors = [row for row in native['units'] if row['owner'] == 6]
    garrison = [row for row in native['units'] if [row['x'], row['y']] == TILE]
    return {
        'native_turn': native['turn'], 'modal': world['diplomacy']['modal'],
        'gaian_research': {'target_id': gaian['research_target'], 'accumulated': gaian['research_accumulated'],
                           'adaptive_doctrine_owned': 80 in gaian['owned_tech_ids']},
        'believers': {'owner_slot': 6, 'alive': believer['alive'], 'base_count': len(bases),
                      'unit_count': len(survivors)},
        'city': {'native_slot': city['runtime_id'], 'owner_slot': city['owner'], 'tile_xy': TILE,
                 'population': city['population'], 'workers': city['workers'], 'specialists': city['specialists'],
                 'project': queue['project'], 'minerals': queue['minerals'], 'waiting': queue['waiting']},
        'garrison': [dict(native_slot=row['runtime_id'], owner_slot=row['owner'], tile_xy=TILE,
                          prototype_name=row['prototype_name']) for row in garrison],
    }


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original Believer elimination viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original Believer elimination replay did not use a freshly initialized original')
    trace = output['trace']
    require([point['id'] for point in trace if point['pending_toward'] is None] ==
            [f'MY{year}' for year in fixture['years']], 'Original Believer elimination replay is incomplete')
    for point in trace:
        require(point['city']['native_slot'] == 10 and point['city']['tile_xy'] == TILE,
                'Original observed base identity moved')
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
