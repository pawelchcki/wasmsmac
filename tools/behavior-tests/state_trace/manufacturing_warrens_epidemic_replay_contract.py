"""Validate the bounded original TRACE760 game notice and city census."""

from copy import deepcopy
from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'manufacturing-warrens-epidemic-replay.json'
ROUTE = (*(f'MY{y}' for y in range(2861, 2870)), 'epidemic-notice', 'after-epidemic', 'MY2870', 'MY2871')
VARIED_POPULATION = frozenset(('after-epidemic', 'MY2870', 'MY2871'))
WORKERS_NEST_SLOT = 40


def repeated_scope(observed):
    output = deepcopy(observed)
    for point in output['trace']:
        if point['id'] in VARIED_POPULATION:
            del cities(point)[WORKERS_NEST_SLOT]['population']
            comparison = point['uninterrupted_city_comparison']
            comparison['different_population_slots'] = [
                row for row in comparison['different_population_slots'] if row['native_slot'] != WORKERS_NEST_SLOT
            ]
        if point['id'] == 'MY2871':
            del point['faction_credits']['player:2']
            del point['factions'][1]['research_accumulated']
    return output


def cities(point):
    return {row['native_slot']: row for row in point['cities']}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2861),
            'Original TRACE760 load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original TRACE760 city checkpoint lifecycle differs')
    points = {point['id']: point for point in trace}
    baseline = {row['native_slot']: (row['name'], row['owner_slot'], row['tile_xy'])
                for row in trace[0]['cities']}
    focus = fixture['origin_city']
    for point in trace:
        clock = int(point['id'][2:]) - 2100 if point['id'].startswith('MY') else 770
        require((point['native_turn'], point['modal']) == (clock, int(point['id'] == 'epidemic-notice')),
                'Original TRACE760 native clock or modal differs')
        credits = {f'player:{slot}' for slot in range(1, 8)}
        if point['id'] == 'MY2871':
            credits.remove('player:2')
        require([row['native_slot'] for row in point['factions']] == list(range(1, 8)) and
                [row['native_slot'] for row in point['factions'] if row['is_human']] == [1] and
                set(point['faction_credits']) == credits and
                ('research_accumulated' in point['factions'][1]) == (point['id'] != 'MY2871'),
                'Original TRACE760 faction scope differs')
        roster = cities(point)
        require(len(roster) == len(point['cities']) == 46 and
                {slot: (row['name'], row['owner_slot'], row['tile_xy']) for slot, row in roster.items()} == baseline,
                'Original TRACE760 has missing or moved city sites')
        with_population = {slot for slot, row in roster.items() if 'population' in row}
        expected_population = roster.keys() - ({WORKERS_NEST_SLOT} if point['id'] in VARIED_POPULATION else set())
        require(with_population == expected_population, 'Original TRACE760 repeated population scope differs')
        require(point['origin'] == roster[focus['native_slot']] and
                all(point['origin'][key] == value for key, value in focus.items()),
                'Original Manufacturing Warrens identity differs')
    for year in fixture['years'][:-1]:
        point = points[f'MY{year}']
        require(point['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                       'toward_native_turn': year - 2099},
                'Original TRACE760 lacks the measured Turn Complete input')
    before, notice, after, settled = (points[key] for key in ('MY2869', 'epidemic-notice', 'after-epidemic', 'MY2870'))
    require(notice['painted_radius_squares'] == 3 and
            notice['acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 432]} and
            notice['camera']['target_tile_xy'] == focus['tile_xy'],
            'Original TRACE760 epidemic radius, camera or acknowledgment differs')
    require([point['origin']['population'] for point in (before, notice, after, settled)] == [6, 3, 3, 3],
            'Original Manufacturing Warrens population differs')
    require(after['cities'] == settled['cities'], 'Original TRACE760 first map differs from settled census')
    return output
