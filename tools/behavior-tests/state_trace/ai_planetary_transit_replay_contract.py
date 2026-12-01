"""Verify native project slots, queue and original paused notices in the MY2501 replay."""

from pathlib import Path

from state_trace import ai_project_chain_replay_contract as chain


CASES = Path(__file__).with_name('cases') / 'ai-planetary-transit-replay.json'
TRANSIT_INDEX = 7
PROJECTS = {-77: 'The Planetary Transit System', 467: 'Chaos Artillery'}


def validate(output, fixture):
    require = chain.shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original Transit System viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original Transit System replay must open the sealed save through fresh Load')
    stage_clocks = (
        *((f'MY{y}', y - 2100, None) for y in range(2501, 2508)),
        ('transit-nearing', 407, 2508), ('MY2508', 408, None),
        ('transit-completed', 408, 2509), ('MY2509', 409, None),
        ('perihelion', 410, 2510), ('MY2510', 410, None),
    )
    trace = output['trace']
    require(len(trace) == len(stage_clocks), 'Original Transit System stage count differs')
    for i, (point, (identity, turn, pending)) in enumerate(zip(trace, stage_clocks, strict=True)):
        require((point['id'], point['native_turn'], point['pending_toward'], point['modal']) ==
                (identity, turn, pending, int(pending is not None)), 'Original project and notice clock differs')
        city = point['city']
        project = -77 if i <= 9 else 467
        require({key: city[key] for key in chain.HQ} == chain.HQ and city['waiting'] == [] and
                (city['project'], city['project_name']) == (project, PROJECTS[project]),
                'Original headquarters owner, tile or project differs')
        require(point['project_locations'] == {'weather': 6, 'merchant': 6, 'transit': -1 if i < 9 else 6},
                'Original project assignment differs at the paused stage')
        elements = {row['id']: row for row in point['locations']['elements']}
        if pending is None:
            require(elements['mission-year']['label'] == f'MISSION YEAR {turn + 2100}', 'Original settled HUD date differs')
        else:
            require(elements['ok']['label'] == 'OK' and elements['caption']['role'] == 'text', 'Original notice is incomplete')
    require(trace[7]['city']['minerals'] == trace[8]['city']['minerals'] == 322 and
            trace[9]['city']['minerals'] == trace[10]['city']['minerals'] == 7,
            'Original Transit System progress or completion mineral stock differs')
    return output
