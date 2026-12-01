"""Integrity checks for the original MY2691–MY2692 dust-cloud abatement."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-dust-expiry.json'


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late dust expiry viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2691,
            'Original dust expiry replay needs a fresh Load')
    trace = output['trace']
    settled = [point for point in trace if point['modal'] == 0]
    require([point['native_turn'] + 2100 for point in settled] == fixture['years'],
            'Original dust expiry replay skipped or repeated a settled year')
    for point in trace:
        require(set(point['faction_credits']) == {f'player:{slot}' for slot in range(1, 8)},
                'Original dust expiry treasury roster is incomplete')
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original dust expiry replay is missing a faction')
        require(len(point['native_unit_counts']) == 8,
                'Original dust expiry actor census omitted a native owner slot')
        cities = point['city_intakes']
        require(len({record['native_slot'] for record in cities}) == len(cities) and bool(cities),
                'Original dust expiry city slots are incomplete or duplicated')
    return output
