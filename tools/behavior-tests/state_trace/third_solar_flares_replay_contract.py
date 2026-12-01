"""Validate the bounded original TRACE660 Solar Flares evidence."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'third-solar-flares-replay.json'


def energy_totals(cities):
    totals = [0] * 8
    for city in cities:
        totals[city['owner_slot']] += city['energy']
    return totals[1:]


def city_sites(cities):
    return {row['native_slot']: (row['owner_slot'], row['tile_xy']) for row in cities}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, fixture['years'][0]),
            'Original TRACE660 reload or viewport differs')
    trace = output['trace']
    require([point['native_turn'] + 2100 for point in trace] == fixture['years'], 'Original TRACE660 chronological scope differs')
    for point in trace:
        require(point['modal'] == 0 and point['selection'] == {'mode': 0, 'selected_native_slot': -1},
                'Original TRACE660 snapshots must show settled original maps')
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{slot}' for slot in range(1, 8)},
                'Original TRACE660 misses a faction or treasury')
        require(len(point['city_intakes']) == len(city_sites(point['city_intakes'])) == 46 and
                point['stored_energy_by_faction'] == energy_totals(point['city_intakes']),
                'Original TRACE660 stored energy does not reconcile with all native city slots')
        focus = fixture['focus']
        require(any(row['native_slot'] == focus['native_slot'] and (row['owner_slot'], row['tile_xy']) ==
                    (focus['owner_slot'], focus['tile_xy']) for row in point['city_intakes']),
                'Original TRACE660 does not locate Children of Earth')
        require(len({unit['native_slot'] for unit in point['units']}) == len(point['units']),
                'Original TRACE660 duplicates a native unit slot')
    for before, after in zip(trace[:-1], trace[1:], strict=True):
        require(before['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                         'toward_native_turn': after['native_turn']},
                'Original TRACE660 turn input differs from its measured control')
    return output
