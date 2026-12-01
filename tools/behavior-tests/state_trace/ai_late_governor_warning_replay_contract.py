"""Verify native election, Spartan transfer and original retirement warning checkpoints."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-governor-warning-replay.json'
TILE = [32, 28]


def native_focus(state, year, fixture):
    world = shared.comparable_world(state)
    shared.validate_world(world, year, fixture)
    native = world['native']
    gaian, spartans = native['players'][0], native['players'][4]
    shared.require(spartans['faction_filename'] == 'SPARTANS', 'Original faction slot 5 no longer holds the Spartans')
    city, = (row for row in native['bases'] if [row['x'], row['y']] == TILE)
    queue = shared.slots(world['queues'], 'base_slot')[city['runtime_id']]
    return {
        'native_turn': native['turn'], 'modal': world['diplomacy']['modal'],
        'gaian_research': {'target_id': gaian['research_target'], 'accumulated': gaian['research_accumulated'],
                           'initiative_owned': 35 in gaian['owned_tech_ids']},
        'spartans': {'owner_slot': 5, 'alive': spartans['alive'],
                     'base_count': sum(row['owner'] == 5 for row in native['bases']),
                     'unit_count': sum(row['owner'] == 5 for row in native['units'])},
        'city': {'native_slot': city['runtime_id'], 'owner_slot': city['owner'], 'tile_xy': TILE,
                 'population': city['population'], 'project': queue['project'], 'minerals': queue['minerals'],
                 'waiting': queue['waiting']},
    }


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late replay viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original late replay did not use a freshly initialized original')
    trace = output['trace']
    require([point['id'] for point in trace if point['pending_toward'] is None] ==
            [f'MY{year}' for year in fixture['years']], 'Original late replay settled years differ')
    for point in trace:
        require(point['city']['native_slot'] == 19 and point['city']['tile_xy'] == TILE, 'Original watched city moved')
        if point['pending_toward'] is None:
            require(point['modal'] == 0 and point['id'] == f'MY{2100 + point["native_turn"]}', 'Original settled year differs')
        else:
            require(point['modal'] in (1, 2), 'Original observed modal did not pause the game')
            control, = (item for item in point['locations']['elements'] if item['id'] == point['acknowledgment']['control'])
            x, y = point['acknowledgment']['click_viewport_point']
            left, top, right, bottom = control['bounds']
            require(left < x < right and top < y < bottom, 'Original acknowledgment misses its measured control')
    return output
