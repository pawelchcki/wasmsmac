"""Verify native project slots and paused original notices in the MY2481 replay."""

from pathlib import Path

from state_trace import ai_project_chain_replay_contract as chain


CASES = Path(__file__).with_name('cases') / 'ai-merchant-exchange-replay.json'
PROJECTS = {-73: 'The Merchant Exchange', -77: 'The Planetary Transit System'}


def validate(output, fixture):
    require = chain.shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original Merchant Exchange viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original Merchant Exchange replay did not use a fresh Load')
    trace = output['trace']
    required_order = [*(f'MY{y}' for y in range(2481, 2487)), 'merchant-completed',
                      'research-breakthrough', 'research-choice', 'MY2487', 'MY2488']
    require([point['id'] for point in trace] == required_order, 'Original Merchant Exchange replay stages differ')
    for i, point in enumerate(trace):
        city = point['city']
        require({key: city[key] for key in chain.HQ} == chain.HQ and city['waiting'] == [],
                'Original headquarters owner, slot, tile or waiting queue differs')
        require(point['project_locations'] == {'weather': 6, 'merchant': -1 if i < 6 else 6},
                'Original Merchant Exchange early or late assignment differs')
        require([row['owner_slot'] for row in point['research']] == [1, 7], 'Original replay research seats differ')
        elements = {row['id']: row for row in point['locations']['elements']}
        if point['id'].startswith('MY'):
            year = int(point['id'][2:])
            require((point['native_turn'], point['pending_toward'], point['modal']) == (year - 2100, None, 0) and
                    elements['mission-year']['label'] == f'MISSION YEAR {year}', 'Original settled HUD and clock differ')
        else:
            require(point['pending_toward'] == 2487 and point['modal'] == 1, 'Original paused notice boundary differs')
    completed, = (point for point in trace if point['id'] == 'merchant-completed')
    require((completed['native_turn'], completed['city']['project'], completed['city']['minerals']) == (386, -73, 10),
            'Original Merchant Exchange completion readback differs')
    return output
