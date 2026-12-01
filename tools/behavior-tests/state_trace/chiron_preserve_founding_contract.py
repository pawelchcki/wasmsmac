"""Integrity checks for the original MY2737 Chiron Preserve founding."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'chiron-preserve-founding.json'
TILE = [5, 29]
NAME = 'Chiron Preserve'


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late founding viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2737,
            'Original late founding replay needs a fresh Load')
    trace = output['trace']
    require(trace[-4]['id'] == 'naming' and [point['id'] for point in trace[-3:]] == ['founded-notice', 'city-open', 'map-return'],
            'Original founding checkpoints differ')
    for point in trace:
        require(point['native_turn'] == 637 and
                [slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original founding year or faction roster differs')
        require(all(unit['tile_xy'] == TILE for unit in point['gaian_units']),
                'Original founding roster moved off the observed tile')
    name, notice, opened, returned = trace[-4:]
    require([point['modal'] for point in (name, notice, opened, returned)] == [1, 1, 0, 0],
            'Original naming, notice or return lifecycle differs')
    require(name['selected'] is not None and
            (name['selected']['owner_slot'], name['selected']['design_id'], name['selected']['tile_xy']) == (1, 0, TILE),
            'Original founding input lacks the selected Colony Pod')
    require(all(point['city'] is None for point in trace[:-3]), 'Original city appeared before naming confirmation')
    for point in (notice, opened, returned):
        city = point['city']
        require((city['owner_slot'], city['tile_xy'], city['name'], city['population'], city['workers'],
                 city['doctor_codes'], city['project']) == (1, TILE, NAME, 5, 3, [1, 1], 65),
                'Original founding city identity or native startup resources differ')
    return output
