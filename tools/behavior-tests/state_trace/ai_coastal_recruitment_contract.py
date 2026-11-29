"""Validate five original coastal recruitment and first-action sequences."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_pirate_naval_contract as naval
from state_trace import ai_pirate_seaport_rover_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-coastal-recruitment.json'
DOCUMENT = SOURCE.parent / 'ai-coastal-recruitment-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-pirate-seaport-rover.json'
PROFILE = 'ai-coastal-recruitment-v1'
PHASES = ('before-recruitment', 'after-recruitment')
CAPITALS = {2: [4, 68], 3: [11, 29], 4: [8, 10], 5: [13, 41], 6: [10, 20]}
PROJECTS = {2: 2, 3: 2, 4: 256, 5: 2, 6: 2}
MINERALS = {2: (11, 12, 9, 3), 3: (12, 13, 10, 3), 4: (19, 20, 20, 0), 5: (11, 12, 11, 1), 6: (12, 13, 10, 3)}
DESIGN = {'slot': 256, 'name': 'Synthmetal Sentinels', 'chassis': 0, 'weapon': 0, 'armor': 1, 'reactor': 1,
          'capacity': 0, 'cost': 2, 'abilities': 0, 'obsolete': 0, 'flags': 5, 'prototyped': True}
CAMERA = [0, 13, 53, 2, 40, 0, 0, 96, 48, 48, 24]
PAINT = {'mission-year': [789, 729, 889, 738], 'turn-complete': [839, 579, 957, 589],
         'gaia-city': [488, 324, 569, 335], 'gaia-governor': [479, 334, 575, 349]}


def check_input(fixture):
    case, = read_json(prior.CASES)['cases']
    expected = dict(case['input']['fixture'], profile=PROFILE, ordinary_continuation_turns=4)
    if fixture != expected:
        raise ProtocolError('Original coastal recruitment changed the accepted campaign inputs')


def event(kind, turn, owner, count, **fields):
    return dict(kind='recruit-' + kind, turn=turn, active=owner, unit_count=count, base_count=8, **fields)


def city_event(kind, turn, owner, count, project, minerals, **fields):
    return event(kind, turn, owner, count, city_slot=owner - 1, tile=CAPITALS[owner],
                 population=1 if turn == 2 else 3, project=project, minerals=minerals, **fields)


def selection(turn, owner, count, project, minerals, selected, stock_after):
    args = (turn, owner, count, project, minerals)
    return [city_event('selection-entry', *args), city_event('selection-return', *args, selected=selected),
            city_event('queue-entry', *args, selected=selected),
            city_event('queue-return', turn, owner, count, selected, stock_after)]


def defender(owner, order, spent):
    x, y = CAPITALS[owner]
    return dict(slot=owner + 9, x=x, y=y, owner=owner, damage=0, order=order,
                prototype_id=PROJECTS[owner], morale=1, home=owner - 1, spent=spent)


def recruitment(owner):
    opening, collected, cost, left = MINERALS[owner]
    project, slot = PROJECTS[owner], owner + 9
    compare = (8, owner, slot, project, collected)
    arrived = (8, owner, slot + 1)
    sequence = [city_event('production-entry', 8, owner, slot, project, opening)]
    sequence.extend(selection(*compare, project, collected))
    sequence.extend([city_event('mineral-compare', *compare, required=cost),
                     city_event('mineral-debit', *compare, required=cost),
                     city_event('allocation-entry', 8, owner, slot, project, left,
                                requested_design=project, requested_tile=CAPITALS[owner]),
                     city_event('allocation-return', *arrived, project, left, actor=defender(owner, 0, 0))])
    sequence.extend(selection(*arrived, project, left, 0, left))
    sequence.extend([city_event('production-return', *arrived, 0, left, result=0),
                     event('enemy-turn', *arrived, faction=owner),
                     event('action-entry', *arrived, actor=defender(owner, 0 if owner == 4 else 24, 0)),
                     event('action-return', *arrived, actor=defender(owner, 2, 3), result=1)])
    return sequence


def check_events(events):
    expected = selection(2, 4, 7, 0, 7, 256, 6) + selection(2, 4, 7, 256, 8, 256, 8)
    expected.append(event('enemy-turn', 8, 0, 10, faction=0))
    for owner in CAPITALS:
        expected.extend(recruitment(owner))
    expected.extend([event('enemy-turn', 8, 7, 16, faction=7), event('enemy-turn', 9, 0, 16, faction=0)])
    if events != expected:
        raise ProtocolError('Original coastal recruiting changed the verified original queue, allocation or first action')


def check_world(state, turn):
    roster = {f'player:{slot}': faction for slot, faction in naval.FACTIONS.items()}
    if (state['turn'] != turn or state['map'] != {'width': 40, 'height': 80}
            or {row['id']: row['faction'] for row in state['players']} != roster
            or any({row['owner'] for row in state[key]} != set(roster) for key in ('units', 'bases'))
            or any(set(state[key]) != set(roster) for key in ('research', 'treasuries'))
            or set(state['diplomacy']['relationships']) != set(roster)
            or len(state['bases']) != 8 or len(state['units']) != (11 if turn == 8 else 16)
            or state['terrain']['tile_count'] != 1600 or state['morgan_design'] != DESIGN):
        raise ProtocolError('Original coastal recruiting lost the full original faction, actor or design census')
    for key in ('units', 'bases'):
        located = state['native_entity_locations'][key]
        if {row['id']: [row['x'], row['y']] for row in state[key]} != {name: item['tile'] for name, item in located.items()}:
            raise ProtocolError('Original coastal recruiting lost original native entity tiles')
    queues = state['recruitment_projects']
    if set(queues) != {f"base-slot:{row['native_slot']}" for row in state['bases']}:
        raise ProtocolError('Original coastal recruitment missed a city queue')
    for city in state['bases']:
        queue = queues[f"base-slot:{city['native_slot']}"]
        if (queue['project'], queue['minerals'], queue['tile']) != (city['project']['id'], city['resources']['minerals'],
                                                                    [city['x'], city['y']]):
            raise ProtocolError('Original coastal recruitment independently read different city queue fields')
    for owner, tile in CAPITALS.items():
        city = state['bases'][owner - 1]
        wanted = (PROJECTS[owner], MINERALS[owner][0]) if turn == 8 else (0, MINERALS[owner][-1])
        if (city['native_slot'], city['owner'], [city['x'], city['y']], city['population'], city['project']['id'],
                city['resources']['minerals']) != (owner - 1, f'player:{owner}', tile, 3, *wanted):
            raise ProtocolError('Original coastal recruitment city did not retain its known queue or resources')
        placement = state['recruitment_tiles'][f'player:{owner}']
        altitude, contour = (4, 84) if owner == 5 else (3, 66)
        if (placement[1:3], placement[3] >> 5, placement[4], placement[9] & 3) != (
                tile, altitude, contour, 1 if turn == 8 else 3):
            raise ProtocolError('Original coastal recruitment changed the measured land capital occupancy')
        if turn == 9:
            unit = state['units'][owner + 9]
            if (unit['native_slot'], unit['owner'], unit['prototype_id'], [unit['x'], unit['y']], unit['home_native_slot'],
                    unit['order_code'], unit['damage'], unit['movement_spent_thirds']) != (
                    owner + 9, f'player:{owner}', PROJECTS[owner], tile, owner - 1, 2, 0, 3):
                raise ProtocolError('Original coastal recruitment changed the independently settled new defender')
    native, paint = (state['presentation'][key] for key in ('native', 'paint'))
    labels = {'mission-year': f'MISSION YEAR {2100 + turn}', 'turn-complete': 'TURN COMPLETE',
              'gaia-city': "GAIA'S LANDING", 'gaia-governor': '(GOV: COLONY POD)'}
    if (native != {'camera': CAMERA, 'hud_mode': 0, 'modal_state': 0, 'battle_rectangles': {}}
            or (paint['space'], paint['size']) != ('viewport-pixels-top-left', [1024, 768])
            or {key: item['label'] for key, item in paint['elements'].items()} != labels
            or {key: item['bounds'] for key, item in paint['elements'].items()} != PAINT):
        raise ProtocolError('Original coastal recruitment map and measured HUD did not settle')


def normalize(points, fixture, events):
    check_input(fixture)
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original coastal recruitment omitted a calendar checkpoint')
    for turn, point in enumerate(points, start=8):
        check_world(point['state'], turn)
    check_events(events)
    births = [{'owner': f'player:{owner}', 'design': PROJECTS[owner], 'home_slot': owner - 1,
               'actor_slot': owner + 9, 'tile': CAPITALS[owner], 'required_minerals': MINERALS[owner][2],
               'first_action_entry_order': 0 if owner == 4 else 24, 'first_action_return_order': 2,
               'first_action_spent': 3, 'first_action_result': 1} for owner in CAPITALS]
    return {'rival_births': births, 'morgan_initial_project': {'before': 0, 'selected': 256, 'minerals': [7, 6]},
            'position_writes': 0, 'events': events}
