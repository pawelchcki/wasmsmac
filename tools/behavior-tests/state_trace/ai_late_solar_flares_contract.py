"""Integrity checks for the original MY2661–MY2668 Solar Flares window."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-solar-flares.json'


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late Solar Flares viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2661,
            'Original Solar Flares replay needs a fresh Load')
    trace = output['trace']
    settled = [point for point in trace if point['modal'] == 0]
    require([point['native_turn'] + 2100 for point in settled] == fixture['years'],
            'Original Solar Flares replay skipped or repeated a settled year')
    for point in trace:
        require(set(point['faction_credits']) == {f'player:{slot}' for slot in range(1, 8)},
                'Original Solar Flares treasury roster is incomplete')
        cities = point['city_intakes']
        require(len({city['native_slot'] for city in cities}) == len(cities) and
                bool(cities), 'Original Solar Flares city slots are incomplete or duplicated')
    return output
