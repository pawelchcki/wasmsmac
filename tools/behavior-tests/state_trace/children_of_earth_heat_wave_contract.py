"""Validate the bounded original TRACE710 Heat Wave continuation."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared
from state_trace import third_solar_flares_replay_contract as solar


CASES = Path(__file__).with_name('cases') / 'children-of-earth-heat-wave.json'
ROUTE = ('deployed', 'held', 'MY2812', 'MY2813', 'MY2814', 'MY2815', 'heat-wave-notice', 'heat-wave-after-ack', 'MY2816')


def cities(point):
    return {row['native_slot']: row for row in point['city_intakes']}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2811),
            'Original TRACE710 Heat Wave load or viewport differs')
    trace = output['trace']
    require([point['id'] for point in trace] == list(ROUTE), 'Original Heat Wave lifecycle differs')
    require([(point['native_turn'], point['modal']) for point in trace] ==
            [(711, 0), (711, 0), (712, 0), (713, 0), (714, 0), (715, 0), (716, 1), (716, 0), (716, 0)],
            'Original Heat Wave native clock or modal order differs')
    sites = solar.city_sites(trace[0]['city_intakes'])
    for point in trace:
        require(point['flare_word'] == 0 and [f['native_slot'] for f in point['factions']] == list(range(1, 8)),
                'Original Heat Wave flare readback or faction scope differs')
        require(len(point['city_intakes']) == 47 and solar.city_sites(point['city_intakes']) == sites and
                point['stored_energy_by_faction'] == solar.energy_totals(point['city_intakes']),
                'Original Heat Wave city intake does not account for all rows')
        actor = point['speeder']
        require((actor['design_id'], actor['owner_slot'], actor['home_base_slot'], actor['tile_xy']) == (64, 1, 46, [6, 38]),
                'Original TRACE710 deployed actor does not remain on the watched tile')
    require(trace[0]['hold_input'] == {'key': 'h', 'actor': 94} and trace[1]['speeder']['order'] == 2,
            'Original TRACE710 must hold the real selected Speeder before the first turn')
    for point in trace[1:6]:
        require(point['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                        'toward_native_turn': point['native_turn'] + 1},
                'Original TRACE710 lacks the measured Turn Complete')
    require(trace[6]['acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 432]},
            'Original Heat Wave notice lacks the measured acknowledgment')
    return output
