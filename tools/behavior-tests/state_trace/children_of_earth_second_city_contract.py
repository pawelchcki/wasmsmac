"""Validate the original TRACE680 two-turn Colony Pod trip and founding."""

from collections import Counter
from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'children-of-earth-second-city.json'
ROUTE = ('loaded', 'located', 'children', 'recentered', 'context', 'stack', 'pod-highlight', 'pod-active',
         'first-east', 'ready-MY2782', 'second-east', 'ready-MY2783', 'naming', 'founded', 'new-city', 'map-return')


def pod_at(point, tile, spent, active):
    possible = [unit for unit in point['gaian_units'] if unit['design_id'] == 0 and unit['tile_xy'] == tile and
                (not active or unit['native_slot'] == point['selection']['selected_native_slot'])]
    shared.require(len(possible) == 1 and (possible[0]['home_base_slot'], possible[0]['movement_spent']) == (-1, spent) and
                   point['selection']['mode'] == int(active), 'Original route Pod position, selection or movement differs')
    return possible[0]


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2781),
            'Original TRACE680 load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original second-city checkpoint order differs')
    points = {p['id']: p for p in trace}
    for i, point in enumerate(trace):
        expected = 681 if i < 9 else 682 if i < 11 else 683
        require(point['native_turn'] == expected and [f['native_slot'] for f in point['factions']] == list(range(1, 8)),
                'Original second-city replay omits a turn or faction')
        require(point['route_tile_locations'] and [t['tile_xy'] for t in point['route_tile_locations']] == fixture['route_tiles'],
                'Original second-city route omits a native map tile')
        origin, *new = point['gaian_bases']
        require(all(origin[key] == value for key, value in fixture['origin_city'].items()),
                'Original Children of Earth identity or location differs')
        require(len(new) == int(i >= 13), 'Original second city appeared at an unexpected checkpoint')
        if new:
            require(all(new[0][key] == value for key, value in fixture['new_city'].items()) and
                    (new[0]['population'], new[0]['workers'], new[0]['project'], new[0]['minerals']) == (1, 1, 65, 0),
                    'Original new base identity, workforce or project differs')
    for route, tile, spent, active in (('pod-active', [0, 38], 0, True), ('first-east', [2, 38], 3, False),
                                      ('ready-MY2782', [2, 38], 0, True), ('second-east', [4, 38], 3, False),
                                      ('ready-MY2783', [4, 38], 0, True), ('naming', [4, 38], 0, True)):
        pod_at(points[route], tile, spent, active)
    before = Counter(unit['design_id'] for unit in points['naming']['gaian_units'])
    after = Counter(unit['design_id'] for unit in points['founded']['gaian_units'])
    require(before == {0: 2, 1: 1, 65: 5} and after == {0: 1, 1: 1, 65: 5},
            'Original founding did not consume one Colony Pod')
    return output
