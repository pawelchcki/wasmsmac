"""Validate Port Svensgaard's original land Rover production and dispatch."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_pirate_delivery_return_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-pirate-seaport-rover.json'
DOCUMENT = SOURCE.parent / 'ai-pirate-seaport-rover-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-pirate-delivery-return.json'
NAVAL_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-pirate-naval.json'
PROFILE = 'ai-pirate-seaport-rover-v1'
PHASES = ('foil-returned', 'scout-advanced')
PORT = [37, 75]
TARGET = [39, 71]
ROVER, POD = 448, 450
DESIGNS = {'448': {'name': 'Scout Rover', 'components': [1, 0, 0, 1], 'chassis_speed': 2, 'domain': 0},
           '450': {'name': 'Sea Colony Pod', 'components': [3, 17, 0, 1], 'chassis_speed': 4, 'domain': 1}}


def check_input(fixture):
    case, = read_json(prior.CASES)['cases']
    if fixture != dict(case['input']['fixture'], profile=PROFILE):
        raise ProtocolError('Original port Rover requires the identical accepted offshore delivery fixture')


def event(kind, turn=6, unit_count=10, frozen_events_before=69, **fields):
    return dict(kind='rover-' + kind, turn=turn, active=7, unit_count=unit_count, base_count=8,
                frozen_events_before=frozen_events_before, **fields)


def city_event(kind, minerals, project, unit_count, turn=6, **fields):
    city = dict(city_slot=7, city_tile=PORT, population=1, minerals=minerals, project_id=project)
    return event(kind, turn, unit_count, **city, **fields)


def choice(minerals, project, selected, count, turn=6, stock_after=None, **fields):
    return [city_event('selection-entry', minerals, project, count, turn, **fields),
            city_event('selection-return', minerals, project, count, turn, selected=selected, **fields),
            city_event('queue-entry', minerals, project, count, turn, selected=selected, **fields),
            city_event('queue-return', minerals if stock_after is None else stock_after, selected, count, turn, **fields)]


def actor(words, spent=0):
    return {'slot': 9, 'x': PORT[0], 'y': PORT[1], 'owner': 7, 'damage': 0, 'order': 0, 'prototype_id': ROVER,
            'morale': 1, 'spent': spent, 'home': 7, 'order_words': words}


def production_sequence():
    sequence = [city_event('production-entry', 19, ROVER, 9)] + choice(22, ROVER, ROVER, 9)
    sequence.extend([city_event('mineral-compare', 22, ROVER, 9, required=20),
                     city_event('mineral-debit', 22, ROVER, 9, required=20),
                     city_event('allocation-entry', 2, ROVER, 9, requested_design=ROVER, requested_tile=PORT),
                     city_event('allocation-return', 2, ROVER, 10, actor=actor([-1, -1]))])
    return sequence + choice(2, ROVER, POD, 10) + [city_event('production-return', 2, POD, 10, result=0)]


def dispatch_sequence():
    sequence = []
    for index in range(17):
        sequence.append(event('action-entry', frozen_events_before=70, actor=actor(TARGET if index else [-1, -1])))
        sequence.append(event('action-return', frozen_events_before=70, actor=actor(TARGET), result=0))
    return sequence


def guard_worlds(points, prefix):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original port Rover lost a planned before or after checkpoint')
    for turn, (point, old) in enumerate(zip(points, prefix[-2:], strict=True), start=6):
        state = point['state']
        expected = {key: value for key, value in old['state'].items() if key != 'pirate_delivery_return'}
        if {key: state[key] for key in expected} != expected:
            raise ProtocolError('Original port Rover changed the matched all-player world')
        prior.check_world(state, turn)
        city = state['bases'][7]
        if (city['name'], city['population'], city['project']['id'], city['resources']['minerals']) != (
                'Port Svensgaard', 1, ROVER if turn == 6 else POD, 19 if turn == 6 else 2):
            raise ProtocolError('Original port Rover city project or mineral checkpoints changed')
        if state['rover_designs'] != DESIGNS:
            raise ProtocolError('Original port Rover lost original design identity or land/sea domain')
        site = state['rover_sites']['order-target']
        if (site[1:3], site[3] >> 5, site[4], site[5], site[9] & 3) != (TARGET, 2, 50, 65, 0):
            raise ProtocolError('Original port Rover target is not the measured unoccupied shelf')
    final = points[-1]['state']
    rover = final['units'][9]
    if (rover['owner'], rover['prototype_id'], [rover['x'], rover['y']], rover['home_native_slot'],
            rover['damage'], rover['order_code'], rover['movement_spent_thirds']) != ('player:7', ROVER, PORT, 7, 0, 0, 6):
        raise ProtocolError('Original port Rover did not settle with the expected identity and movement spent')


def normalize(points, fixture, events, prefix):
    check_input(fixture)
    guard_worlds(points, prefix)
    initial = choice(13, 2, ROVER, 8, turn=2, stock_after=10, frozen_events_before=0)
    spent_store = event('dispatch-spent-write', frozen_events_before=70, actor=actor(TARGET, spent=6))
    if events != initial + production_sequence() + dispatch_sequence() + [spent_store]:
        raise ProtocolError('Original port Rover changed a bounded selector, production, dispatch or spending edge')
    return {'owner': 'player:7', 'city_slot': 7, 'tile': PORT, 'rover_slot': 9, 'rover_design': ROVER,
            'initial_queue': {'turn': 2, 'from_project': 2, 'to_project': ROVER, 'minerals': [13, 10]},
            'production': {'turn': 6, 'comparison_minerals': 22, 'required_minerals': 20,
                           'minerals_at_allocation': 2, 'next_project': POD},
            'dispatch': {'action_pairs': 17, 'position_writes': 0, 'order_words': TARGET,
                         'last_return_spent': 0, 'dispatch_write_spent': 6},
            'events': events}
