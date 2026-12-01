"""Validate the bounded original TRACE820 secret project authorization."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-hive-living-refinery-replay.json'
ROUTE = ('MY2921', 'authorization', 'first-map', 'MY2922')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2921),
            'Original TRACE820 load or viewport differs')
    trace = output['trace']
    require(output['end'] == 'authorization' and [point['id'] for point in trace] == list(ROUTE),
            'Original TRACE820 first authorization route differs')
    require([(point['native_turn'], point['modal']) for point in trace] == [(821, 0), (821, 1), (822, 0), (822, 0)],
            'Original TRACE820 native clock or modal differs')
    focus, project = fixture['city'], fixture['project']
    location = trace[0]['registry_locations']
    require(len(location) == 64 and location[project['registry_index']] == -1,
            'Original Living Refinery project is already assigned')
    for point, queue, stock in zip(trace, (179, -93, -93, -93), (81, 102, 146, 146), strict=True):
        require(point['city'] == {**focus, 'project': queue, 'minerals': stock, 'waiting': []},
                'Original Proletarian Knot production or identity differs')
        require(point['registry_locations'] == location and
                point['project'] == {**project, 'location_slot': -1, 'assignment': None},
                'Original TRACE820 registry or Living Refinery assignment differs')
        require(point['site'] == trace[0]['site'] and point['site']['tile_xy'] == focus['tile_xy'] and
                len(point['site_units']) == 7 and all(
                    (actor['owner_slot'], actor['tile_xy']) == (focus['owner_slot'], focus['tile_xy'])
                    for actor in point['site_units']), 'Original TRACE820 watched site differs')
        require([row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                [row['owner_slot'] for row in point['research'] if row['is_human']] == [1] and
                set(point['faction_credits']) == {f'player:{owner}' for owner in range(1, 8)},
                'Original TRACE820 faction scope differs')
    require(trace[0]['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                      'toward_native_turn': 822} and
            trace[1]['acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 432]},
            'Original TRACE820 actual turn or acknowledgment differs')
    require(trace[1]['uninterrupted_authorization'] == {'native_turn': 821, 'location_slot': -1, 'queues': [
        {'base_slot': focus['native_slot'], 'owner': focus['owner_slot'], 'tile': focus['tile_xy'],
         'project': -93, 'waiting': [], 'minerals': 102}]}, 'Original TRACE820 sealed direct authorization differs')
    return output
