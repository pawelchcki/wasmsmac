"""Validate the original aircraft damage and capital repair sequence."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_hive_needlejet_return_contract as near
from state_trace import ai_spartan_expansion_contract as census
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-hive-needlejet-repair.json'
DOCUMENT = DIRECTORY / 'ai-hive-needlejet-repair-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-hive-needlejet-return.json'
PROFILE = 'ai-hive-needlejet-repair-v1'
CASE = 'gaian-original-hive-needlejet-capital-repair'
PHASES = ('healthy-arrival', 'declared-damage', 'first-stationary-round', 'partial-repair', 'complete-repair')
TURNS = (2, 2, 3, 4, 5)
DAMAGES = (0, 6, 6, 3, 0)
ORDERS = (0, 0, 2, 2, 2)
CAPITAL = [1, 3]
SLOT, DAMAGE = 2, 6
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
RESEARCH_TARGETS = {'player:3': (3, 32), 'player:5': (3, 1), 'player:7': (4, 3)}


def expected_input():
    frozen, = read_json(near.CASES)['cases']
    prior = frozen['input']
    fixture = dict(prior['fixture'], profile=PROFILE, declared_damage={'owner': 2, 'actor_slot': SLOT,
                                                                       'tile': CAPITAL, 'before': 0, 'after': DAMAGE})
    steps = ('snapshot-frozen-original-arrival', 'stage-and-read-verified-damage-byte') + ('hold-and-advance-original-turn',) * 3
    actions = prior['actions'][:3] + [dict(id=phase, kind=kind) for phase, kind in zip(PHASES, steps, strict=True)]
    points = [dict(id=phase, after_action=phase) for phase in PHASES]
    return dict(fixture=fixture, actions=actions, checkpoints=points)


def check_input(case_input):
    if case_input != expected_input():
        raise ProtocolError('Original aircraft repair fixture or turn sequence differs')


def aircraft(state):
    tracked = [row for row in state['units'] if (row['owner'], row['prototype_id']) == ('player:2', 128)]
    if len(tracked) != 1 or tracked[0]['native_slot'] != SLOT:
        raise ProtocolError('Original aircraft repair lost the tracked Hive aircraft')
    return tracked[0]


def check_locations(state, baseline):
    tiles = census.recover_terrain(baseline, state['world_tiles'])
    by_xy = {tuple(row[1:3]): row for row in tiles}
    for key in ('units', 'bases'):
        expected = {actor['id']: {'tile': [actor['x'], actor['y']], 'visibility_mask': by_xy[actor['x'], actor['y']][6]}
                    for actor in state[key]}
        if state['native_entity_locations'][key] != expected:
            raise ProtocolError('Original aircraft repair lost its native actor to terrain alignment')
    return tiles


def check_world(state, turn, damage, order, baseline):
    if (state['turn'] != turn or {row['id'] for row in state['players']} != ROSTER
            or set(state['research']) != ROSTER or set(state['diplomacy']['relationships']) != ROSTER
            or set(state['economy']['treasuries']) != ROSTER or len(state['units']) != (9 if turn == 5 else 8) or len(state['bases']) != 7):
        raise ProtocolError('Original aircraft repair missed part of the all-faction world')
    actor = aircraft(state)
    if (([actor['x'], actor['y']], actor['damage'], actor['order_code'], actor['home_native_slot'],
         actor['movement_spent_thirds']) != (CAPITAL, damage, order, -1, 30)
            or state['tracked_aircraft_work'] != {'unit-slot:2': 0}):
        raise ProtocolError('Original aircraft repair recorded a different resident airframe state')
    paint, native = state['presentation']['paint'], state['presentation']['native']
    wanted = {'mission-year': [789, 729, 890 if turn == 4 else 889, 738],
              'turn-complete': [839, 579, 957, 589], 'gaia-city': [488, 331, 569, 342]}
    if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
            or {key: row['bounds'] for key, row in paint['elements'].items()} != wanted
            or paint['elements']['mission-year']['label'] != f'MISSION YEAR {2100 + turn}'
            or native['camera'][:3] != [0, 19, 67] or native['modal_state'] != 0 or native['battle_rectangles']):
        raise ProtocolError('Original aircraft repair lost the measured Gaian map presentation')
    return check_locations(state, baseline)


def compare_frozen(arrival, damaged, held, archived, baseline):
    cold_tiles = archived[0]['state']['world_tiles']['tiles']
    past = {point['id']: point['state'] for point in archived}
    if (baseline != census.recover_terrain(cold_tiles, past['settled']['world_tiles'])
            or {key: value for key, value in arrival.items() if key != 'world_tiles'}
            != {key: value for key, value in past['settled'].items() if key != 'world_tiles'}):
        raise ProtocolError('Original aircraft repair lost its exact archived healthy arrival')
    compared = deepcopy(arrival)
    aircraft(compared)['damage'] = DAMAGE
    compared['world_tiles'] = census.terrain(baseline, baseline.copy())
    if damaged != compared:
        raise ProtocolError('Original aircraft damage write changed any separate measured field')
    healthy_control = {key: deepcopy(value) for key, value in past['capital-hold'].items() if key != 'needlejet_return'}
    aircraft(healthy_control)['damage'] = DAMAGE
    for faction, (before, after) in RESEARCH_TARGETS.items():
        if healthy_control['research'][faction]['target_id'] != before:
            raise ProtocolError('Original aircraft repair changed its frozen healthy research control')
        healthy_control['research'][faction]['target_id'] = after
    healthy_tiles = census.recover_terrain(cold_tiles, healthy_control['world_tiles'])
    healthy_control['world_tiles'] = census.terrain(baseline, healthy_tiles)
    if held != healthy_control:
        raise ProtocolError('Original aircraft repair matched healthy round changed an extra measured field')


def check_actions(events, archived):
    original_arrival = archived[-1]['state']['needlejet_return']['events']
    if len(events) != 57 or events[:27] != original_arrival[:27]:
        raise ProtocolError('Original aircraft repair changed its original first-flight native sequence')
    sought = ['air-damage-write', 'air-action-entry', 'air-action-return', 'battle-fight', 'air-position-write']
    seen = [row for row in events[27:] if row['kind'] in sought]
    plan = [(2, 'air-action-entry', 6, 0, 0), (2, 'air-action-return', 6, 2, 30),
            (3, 'air-damage-write', 3, 2, 0), (3, 'air-action-entry', 3, 2, 0), (3, 'air-action-return', 3, 2, 30),
            (4, 'air-damage-write', 0, 2, 0), (4, 'air-action-entry', 0, 2, 0),
            (4, 'battle-fight', 0, 2, None), (4, 'air-action-return', 0, 2, 30)]
    if len(seen) != len(plan):
        raise ProtocolError('Original aircraft repair scoped action sequence differs')
    for native, (turn, name, damage, order, spent) in zip(seen, plan, strict=True):
        actor = native['attacker'] if name == 'battle-fight' else native['actor']
        count = 9 if turn == 4 and name != 'air-damage-write' else 8
        if ((native['turn'], native['kind'], native['active'], native['unit_count'], native['base_count']) != (turn, name, 2, count, 7)
                or (actor['slot'], actor['owner'], actor['prototype_id'], actor['damage'], actor['order'], [actor['x'], actor['y']])
                != (SLOT, 2, 128, damage, order, CAPITAL)):
            raise ProtocolError('Original aircraft repair native event order, actor or capital changed')
        if name == 'battle-fight':
            if (native['target'], native['option']) != ([21, 67], 0):
                raise ProtocolError('Original aircraft repair resumed a different battle evaluation')
        elif (actor['spent'], actor['work'], actor['home_native_slot']) != (spent, 0, -1):
            raise ProtocolError('Original aircraft repair native allowance or home field differs')
        if name == 'air-action-return' and native['result'] != 1:
            raise ProtocolError('Original aircraft repair changed the resident action return')
    for native, year in zip((events[36], events[46]), (3, 4), strict=True):
        i = 36 if year == 3 else 46
        following = events[i + 1]
        if (native['kind'] != 'air-damage-write' or (following['turn'], following['kind'], following['faction'])
                != (year, 'enemy-turn', 2)):
            raise ProtocolError('Original aircraft damage write no longer precedes Hive dispatch')
    return seen


def normalize(points, events, archived):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original aircraft repair checkpoints differ from the declared turn boundaries')
    worlds = [point['state'] for point in points]
    baseline = worlds[0]['world_tiles']['tiles']
    for world, turn, damage, order in zip(worlds, TURNS, DAMAGES, ORDERS, strict=True):
        check_world(world, turn, damage, order, baseline)
    compare_frozen(*worlds[:3], archived, baseline)
    actions = check_actions(events, archived)
    return {'events': events, 'repair_stores': [row['actor']['damage'] for row in actions if row['kind'] == 'air-damage-write'],
            'settled_damage': [aircraft(world)['damage'] for world in worlds],
            'matched_healthy_research_targets': {faction: list(pair) for faction, pair in RESEARCH_TARGETS.items()}}
