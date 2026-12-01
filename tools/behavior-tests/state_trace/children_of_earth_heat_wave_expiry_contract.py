"""Validate the bounded original TRACE720 stored intake transition."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared
from state_trace import third_solar_flares_replay_contract as solar


CASES = Path(__file__).with_name('cases') / 'children-of-earth-heat-wave-expiry.json'
ROUTE = ('loaded', 'MY2822', 'MY2823', 'MY2824', 'MY2825',
         'applied-relativity-notice', 'research-chooser', 'after-choice', 'MY2826')


def cities(point):
    return {row['native_slot']: row for row in point['city_intakes']}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2821),
            'Original TRACE720 load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original TRACE720 checkpoint lifecycle differs')
    clocks = [(turn, 0) for turn in range(721, 726)] + [(726, 1), (726, 1), (726, 0), (726, 0)]
    require([(point['native_turn'], point['modal']) for point in trace] == clocks, 'Original TRACE720 native clocks differ')
    sites = solar.city_sites(trace[0]['city_intakes'])
    treasuries = {f'player:{slot}' for slot in range(1, 8)}
    for index, point in enumerate(trace):
        require(point['flare_word'] == 0 and [f['native_slot'] for f in point['factions']] == list(range(1, 8)) and
                set(point['faction_credits']) == treasuries,
                'Original TRACE720 flare word or faction scope differs')
        require(len(point['city_intakes']) == 47 and solar.city_sites(point['city_intakes']) == sites and
                point['stored_energy_by_faction'] == solar.energy_totals(point['city_intakes']),
                'Original TRACE720 city intake does not account for all rows')
        records = cities(point)
        for key, energy in (('children', 9 if index < 5 else 3), ('oak', 1)):
            city = fixture[key]
            record = records[city['native_slot']]
            require((record['owner_slot'], record['tile_xy'], record['energy']) == (city['owner_slot'], city['tile_xy'], energy),
                    f'Original TRACE720 observed {key} intake or location differs')
    for point in trace[:5]:
        require(point['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                       'toward_native_turn': point['native_turn'] + 1},
                'Original TRACE720 lacks the measured Turn Complete input')
    require(trace[5]['research_click'] == {'control': 'ok', 'click_viewport_point': [512, 658]} and
            trace[6]['research_click'] == {'control': 'card-0-3', 'click_viewport_point': [696, 275]},
            'Original TRACE720 research controls differ')
    require(trace[5]['gaian_research'] == trace[6]['gaian_research'] ==
            {'owns_applied_relativity': True, 'target_id': -1, 'accumulated': 87} and
            trace[7]['gaian_research'] == trace[8]['gaian_research'] ==
            {'owns_applied_relativity': True, 'target_id': 62, 'accumulated': 0},
            'Original TRACE720 research award or selected target differs')
    require(all(point['city_intakes'] == trace[5]['city_intakes'] for point in trace[6:]),
            'Original TRACE720 city intakes differ within sampled native turn 726')
    return output
