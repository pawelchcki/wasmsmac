"""Validate the bounded original TRACE740 Hive Secret Project transition."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-hive-supercollider-replay.json'
ROUTE = ('loaded', 'MY2842', 'secrets-notice', 'after-secrets', 'MY2843',
         'supercollider-notice', 'after-supercollider', 'MY2844')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2841),
            'Original TRACE740 load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original TRACE740 checkpoint lifecycle differs')
    require([(point['native_turn'], point['modal']) for point in trace] ==
            [(741, 0), (742, 0), (742, 1), (743, 0), (743, 0), (743, 1), (744, 0), (744, 0)],
            'Original TRACE740 native clocks differ')
    focus, project = fixture['city'], fixture['project']
    registry_index = project['registry_index']
    initial = trace[0]['registry_locations']
    require(len(initial) == 64 and initial[registry_index] == -1, 'Original Supercollider is already assigned')
    final = list(initial)
    final[registry_index] = focus['native_slot']
    assignment = {key: focus[key] for key in ('native_slot', 'owner_slot', 'tile_xy')}
    treasuries = {f'player:{slot}' for slot in range(1, 8)}
    stocks = [170, 171, 192, 192, 192, 1, 1, 1]
    for index, (point, minerals) in enumerate(zip(trace, stocks, strict=True)):
        require([f['native_slot'] for f in point['factions']] == list(range(1, 8)) and
                set(point['faction_credits']) == treasuries, 'Original TRACE740 faction scope differs')
        queue = project['queue_id'] if index < 6 else 157
        require(point['city'] == {**focus, 'project': queue, 'minerals': minerals, 'waiting': []},
                'Original Proletarian Knot production or identity differs')
        registry = initial if index < 5 else final
        require(point['registry_locations'] == registry and
                point['project'] == {**project, 'location_slot': registry[registry_index],
                                     'assignment': None if index < 5 else assignment},
                'Original Supercollider installation or collateral assignment differs')
    for index in (0, 1, 4):
        point = trace[index]
        require(point['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                       'toward_native_turn': point['native_turn'] + 1},
                'Original TRACE740 lacks the measured Turn Complete input')
    require(trace[2]['acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 352]} and
            trace[5]['acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 452]},
            'Original Secrets or Supercollider notice lacks its measured acknowledgment')
    require(trace[2]['hive_research']['watched_owned_tech_ids'] == [83, 84] and
            trace[3]['hive_research'] == trace[4]['hive_research'] ==
            {'target_id': 86, 'accumulated': 249, 'watched_owned_tech_ids': [83, 84]},
            'Original TRACE740 fresh Hive research continuation differs')
    return output
