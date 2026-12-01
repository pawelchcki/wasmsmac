"""Validate the verified original TRACE650 founding and Perimeter Defense replay."""

from collections import Counter
from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'children-of-earth-perimeter-defense.json'
ROUTE = ('loaded', 'activate', 'stack', 'pod-highlight', 'pod-active', 'name', 'founded', 'city',
         'production-picker', 'perimeter-highlight', 'perimeter-queued', 'hurry-quote', 'hurry-selected',
         'hurry-paid', 'preturn', 'completion', 'zoom-selected', 'facility-view', 'map-return', 'MY2753')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2751,
            'Original TRACE650 reload or viewport differs')
    trace = output['trace']
    require([p['id'] for p in trace] == list(ROUTE), 'Original Perimeter Defense checkpoint sequence differs')
    by_key = {p['id']: p for p in trace}
    for i, stage in enumerate(trace):
        expected = 651 if i < 15 else 652 if i < 19 else 653
        require(stage['native_turn'] == expected and [f['native_slot'] for f in stage['factions']] == list(range(1, 8)),
                'Original Perimeter Defense year or complete faction roster differs')
        if i >= 6:
            require(all(stage['city'][key] == value for key, value in fixture['city'].items()),
                    'Original Children of Earth base identity or tile differs')
    for key in ROUTE[:6]:
        require(by_key[key]['city'] is None and len(by_key[key]['gaian_units']) == 9,
                'Original pre-founding base or stack differs')
    pod = by_key['pod-active']
    require(pod['selection'] == {'mode': 1, 'selected_native_slot': 133} and
            any(u['native_slot'] == 133 and u['design_id'] == 0 and u['tile_xy'] == fixture['city']['tile_xy']
                for u in pod['gaian_units']), 'Original B input must follow the actual selected Pod')
    old_units = Counter(unit['design_id'] for unit in pod['gaian_units'])
    new_units = Counter(unit['design_id'] for unit in by_key['founded']['gaian_units'])
    require(old_units == {0: 3, 1: 1, 65: 5} and new_units == {0: 2, 1: 1, 65: 5},
            'Original founding did not consume one Colony Pod')
    definition = fixture['perimeter_defense']
    quote = by_key['hurry-selected']
    paid, complete, opened, next_year = (by_key[key] for key in ('hurry-paid', 'completion', 'facility-view', 'MY2753'))
    require(quote['quote'] == {'cost': definition['cost'], 'reserve': definition['reserve']} and
            (quote['credits'], quote['city']['project'], quote['city']['minerals']) == (365, -4, 0),
            'Original live full Hurry quote differs')
    require((paid['credits'], paid['city']['project'], paid['city']['minerals'], paid['city']['facilities']) ==
            (205, -4, 40, [1, 3, 6, 7]), 'Original full Hurry payment or mineral effect differs')
    require(complete['modal'] == 1 and complete['city']['project'] == -4 and complete['city']['minerals'] == 2,
            'Original completion notice timing or pending production differs')
    for stage in (complete, opened, next_year):
        require(stage['city']['facilities'] == [1, 3, 4, 6, 7], 'Original Perimeter Defense installation differs')
    require(opened['city']['project'] == next_year['city']['project'] == -69,
            'Original production after Perimeter Defense differs')
    return output
