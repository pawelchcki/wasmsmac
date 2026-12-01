"""Validate the independently reloaded original Weather and Merchant project stages."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-project-chain-replay.json'
HQ = {'owner_slot': 7, 'native_slot': 6, 'tile_xy': [14, 60]}
PROJECTS = {'weather': {'id': -72, 'index': 2, 'name': 'The Weather Paradigm'},
            'merchant': {'id': -73, 'index': 3, 'name': 'The Merchant Exchange'}}
STAGES = (
    ('MY2471', 371, None, -72, 195, -1),
    ('weather-nearing', 371, 2472, -72, 210, -1),
    ('MY2472', 372, None, -72, 210, -1),
    ('weather-completed', 372, 2473, -72, 6, 6),
    ('merchant-authorized', 372, 2473, -73, 6, 6),
    ('MY2473', 373, None, -73, 6, 6),
    ('MY2474', 374, None, -73, 22, 6),
)


def native_focus(state, assignments, year, fixture):
    world = shared.comparable_world(state)
    shared.validate_world(world, year, fixture)
    city = shared.slots(world['native']['bases'], 'runtime_id')[HQ['native_slot']]
    queue = shared.slots(world['queues'], 'base_slot')[HQ['native_slot']]
    shared.require((city['owner'], [city['x'], city['y']]) == (HQ['owner_slot'], HQ['tile_xy']),
                   'Original headquarters slot, owner, or tile differs')
    installed = {key: assignments[project['index']] for key, project in PROJECTS.items()}
    return {'native_turn': world['native']['turn'], 'modal': world['diplomacy']['modal'],
            'city': {**HQ, 'project': queue['project'], 'minerals': queue['minerals'], 'waiting': queue['waiting']},
            'project_locations': installed}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original project replay viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original project replay must enter from a newly initialized game and Load')
    require(output['projects'] == PROJECTS, 'Original project labels or registry indices differ')
    require(len(output['trace']) == len(STAGES), 'Original project stages are incomplete')
    for checkpoint, (identity, turn, pending, project, minerals, weather) in zip(output['trace'], STAGES, strict=True):
        require((checkpoint['id'], checkpoint['native_turn'], checkpoint['pending_toward'], checkpoint['modal']) ==
                (identity, turn, pending, int(pending is not None)), 'Original project stage order or clock differs')
        require(checkpoint['city'] == {**HQ, 'project': project, 'minerals': minerals, 'waiting': []},
                'Original headquarters project or native stock differs')
        require(checkpoint['project_locations'] == {'weather': weather, 'merchant': -1},
                'Original project assignment differs at the captured clock')
        elements = {item['id']: item for item in checkpoint['locations']['elements']}
        if pending is None:
            require(elements['mission-year']['label'] == f'MISSION YEAR {2100 + turn}' and
                    elements['turn-complete-label']['label'] == 'TURN COMPLETE', 'Original settled HUD differs')
        else:
            require(elements['ok']['label'] == 'OK' and elements['ok']['role'] == 'button' and
                    elements['caption']['role'] == 'text' and elements['message']['role'] == 'text',
                    'Original paused project notice is incomplete')
    return output
