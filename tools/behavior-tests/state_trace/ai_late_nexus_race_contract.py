"""Integrity checks for the original MY2691–MY2698 Command Nexus race."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-nexus-race.json'
PROJECT_INDEX = 1
PROJECT_ID = -71
MORGAN_INDUSTRIES = (37, 53)
NEW_JERUSALEM = (9, 13)
RIVALS = ((7, MORGAN_INDUSTRIES), (2, NEW_JERUSALEM))


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late Command Nexus viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2691,
            'Original Command Nexus replay needs a fresh Load')
    trace = output['trace']
    settled = [point for point in trace if point['modal'] == 0]
    require([point['native_turn'] + 2100 for point in settled] == fixture['years'],
            'Original Command Nexus replay skipped or repeated a settled year')
    for point in trace:
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original Command Nexus replay is missing a faction')
        require([(row['owner_slot'], tuple(row['tile_xy'])) for row in point['rivals']] == list(RIVALS),
                'Original Command Nexus replay lost one of its original cities')
        require(point['project']['index'] == PROJECT_INDEX and point['project']['name'] == 'The Command Nexus',
                'Original Command Nexus project ID differs')
    return output
