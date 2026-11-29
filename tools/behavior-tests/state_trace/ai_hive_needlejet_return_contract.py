"""Validate the original Hive Needlejet's adjacent-capital return and hold."""

from copy import deepcopy
import json
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_hive_needlejet_loss_contract as loss


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-hive-needlejet-return.json'
DOCUMENT = SOURCE.parent / 'ai-hive-needlejet-return-contract.md'
PROFILE = 'ai-hive-needlejet-return-v1'
FAR_FIRST = loss.PRIOR_RECORD
FAR_LOSS = SOURCE.parent / 'observations/smacx-gog-2.0-ai-hive-needlejet-loss.json'
NEAR = [1, 5]
CAPITAL = [1, 3]
DESIGN = loss.prior.DESIGN
PHASES = ('held', 'prepared', 'settled', 'capital-hold')
WRITES = [[-1, 5], [-1, -1], [-2, -1], [-2, -2], [-1, -2], [-1, -1], [1, -1], [1, 3],
          [-1, 3], [-1, -1], [1, -1], [1, 3]]
TILE_FIELDS = {'terrain', 'world_tiles', 'native_entity_locations'}


def check_input(fixture):
    original, = json.loads(loss.CASES.read_text())['cases']
    expected = dict(original['input']['fixture'], profile=PROFILE, aircraft_tile=NEAR)
    if fixture != expected:
        raise ProtocolError('Original Needlejet return changed an input beyond the declared initial aircraft tile')


def compare_setup(held, ready, baseline, current):
    expected = deepcopy(baseline)
    tiles = {tuple(row[1:3]): row for row in expected}
    for label in loss.prior.KNOWN_SITES:
        row = tiles[tuple(loss.prior.SITES[label])]
        if row[6] != 2:
            raise ProtocolError('Original Needlejet return has a different starting Gaian visibility map')
        row[6] = 6
    launch = tiles[tuple(NEAR)]
    if (launch[3] >> 5, launch[7], launch[9] & 3, launch[6]) != (3, 2, 0, 4):
        raise ProtocolError('Original Needlejet return must start on unoccupied Hive-visible land')
    launch[8] = (launch[8] & 0xf0) | 2
    launch[9] |= 2
    if current != expected:
        raise ProtocolError('Original Needlejet return initial placement changed another tile')
    actors = deepcopy(held['units'])
    actors[0]['visibility_mask'] = 4
    actors[2].update(x=NEAR[0], y=NEAR[1], prototype_id=128, prototype='gun-penetrator')
    if ready['units'] != actors:
        raise ProtocolError('Original Needlejet return initial placement changed another actor')


def stable_actors(state, remove_air=False):
    return [{key: value for key, value in row.items() if key not in ('id', 'native_slot')}
            for row in state['units'] if not remove_air or row['prototype_id'] != 128 or row['owner'] != 'player:2']


def compare_frozen(near, far_first, far_loss):
    for index, frozen in enumerate(far_first):
        current = near[index]
        before = {key: value for key, value in frozen['state'].items() if key not in ('terrain', 'units', 'needlejet_route')}
        if {key: current[key] for key in before} != before or (index == 0 and current['units'] != frozen['state']['units']):
            raise ProtocolError('Original Needlejet return changed the matched early far-launch world')
    for index, frozen in enumerate(far_loss, start=2):
        current = near[index]
        before = {key: value for key, value in frozen['state'].items()
                  if key not in TILE_FIELDS | {'units', 'tracked_aircraft_work', 'needlejet_loss'}}
        if ({key: current[key] for key in before} != before
                or stable_actors(current, remove_air=True) != stable_actors(frozen['state'], remove_air=True)):
            raise ProtocolError('Original Needlejet return changed a matched non-aircraft actor or faction state')


def check_world(state, turn, baseline, plane_details):
    tiles = loss.expansion.recover_terrain(baseline, state['world_tiles'])
    if (state['turn'] != turn or state['design'] != DESIGN or len(state['bases']) != 7 or len(state['units']) != 8
            or {row['id'] for row in state['players']} != loss.prior.ROSTER
            or any({row['owner'] for row in state[key]} != loss.prior.ROSTER for key in ('bases', 'units'))
            or set(state['research']) != loss.prior.ROSTER or set(state['economy']['treasuries']) != loss.prior.ROSTER
            or set(state['diplomacy']['relationships']) != loss.prior.ROSTER):
        raise ProtocolError('Original Needlejet return lost part of its complete all-faction world')
    positions = {(row[1], row[2]): row for row in tiles}
    for domain in ('units', 'bases'):
        picked = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': positions[row['x'], row['y']][6]}
                  for row in state[domain]}
        if state['native_entity_locations'][domain] != picked:
            raise ProtocolError('Original Needlejet return omitted a native entity location or visibility')
    plane = state['units'][2]
    target = (plane['native_slot'], plane['owner'], plane['prototype_id'], [plane['x'], plane['y']],
              plane['order_code'], plane['movement_spent_thirds'], plane['damage'], plane['home_native_slot'])
    if target != (2, 'player:2', *plane_details, 0, -1):
        raise ProtocolError('Original Needlejet return lost the verified aircraft identity or position')
    work = {} if plane_details[0] == 2 else {'unit-slot:2': 0}
    if work != state['tracked_aircraft_work']:
        raise ProtocolError('Original Needlejet return changed the measured native work counter')
    native, paint = (state['presentation'][key] for key in ('native', 'paint'))
    if (native != {'battle_rectangles': {}, 'camera': loss.CAMERA, 'hud_mode': 0, 'modal_state': 0}
            or paint['size'] != [1024, 768] or paint['space'] != 'viewport-pixels-top-left'
            or {key: item['bounds'] for key, item in paint['elements'].items()} != loss.PAINT
            or paint['elements']['mission-year']['label'] != f'MISSION YEAR {2100 + turn}'):
        raise ProtocolError('Original Needlejet return settled map geometry changed')
    return tiles


def aircraft(tile, spent, order):
    return dict(loss.prior.air_actor(tile, spent, order), work=0, home_native_slot=-1)


def check_event(event, kind, turn, active=2, **fields):
    if event != dict(kind=kind, turn=turn, active=active, unit_count=8, base_count=7, **fields):
        raise ProtocolError(f'Original Needlejet return changed its measured {kind} edge')


def evaluation(event, turn, dest, previous):
    attacker = {key: value for key, value in previous.items() if key not in ('spent', 'work', 'home_native_slot')}
    check_event(event, 'battle-fight', turn, attacker=attacker, target=dest, option=0, offset=0, table_offset=0)


def check_flight(events, far_first):
    if len(events) != 37:
        raise ProtocolError('Original Needlejet return omitted an original faction, flight or hold event')
    check_event(events[0], 'enemy-turn', 1, faction=2)
    ready = aircraft(NEAR, 0, 0)
    check_event(events[1], 'air-action-entry', 1, actor=ready)
    targets = [row['tile'] for row in far_first[-1]['state']['needlejet_route']['evaluated_targets']]
    for row, dest in zip(events[2:8], targets, strict=True):
        evaluation(row, 1, dest, ready)
    for index, (event, tile) in enumerate(zip(events[8:20], WRITES, strict=True)):
        check_event(event, 'air-position-write', 1, actor=aircraft(tile, 3 if index < 8 else 30, 24))
    check_event(events[20], 'air-action-return', 1, actor=aircraft(CAPITAL, 30, 0), result=0)
    check_event(events[27], 'enemy-turn', 2, faction=2)
    reset = aircraft(CAPITAL, 0, 0)
    check_event(events[28], 'air-action-entry', 2, actor=reset)
    evaluation(events[29], 2, loss.prior.SITES['scout'], reset)
    check_event(events[30], 'air-action-return', 2, actor=aircraft(CAPITAL, 30, 2), result=1)
    for turn, start in ((1, 21), (2, 31)):
        for faction, event in enumerate(events[start:start + 5], start=3):
            check_event(event, 'enemy-turn', turn, active=faction, faction=faction)
        check_event(events[start + 5], 'enemy-turn', turn + 1, active=0, faction=0)
    return {'tile': CAPITAL, 'arrival_event': 15, 'tile_rewrite_event': 19,
            'first_action_return': 20, 'next_action_entry': 28, 'next_action_return': 30}


def normalize(points, fixture, events, far_first, far_loss):
    check_input(fixture)
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original Needlejet return lost a planned map checkpoint')
    states = [point['state'] for point in points]
    baseline = states[0]['world_tiles']['tiles']
    snapshots = [(1, (2, CAPITAL, 0, 0)), (1, (128, NEAR, 0, 0)),
                 (2, (128, CAPITAL, 0, 30)), (3, (128, CAPITAL, 2, 30))]
    grids = [check_world(world, turn, baseline, details)
             for world, (turn, details) in zip(states, snapshots, strict=True)]
    compare_setup(states[0], states[1], grids[0], grids[1])
    compare_frozen(states, far_first, far_loss)
    return {'capital': check_flight(events, far_first), 'aircraft_owner': 'player:2', 'aircraft_slot': 2,
            'initial_tile': NEAR, 'observer_work_at_checkpoints': [0, 0, 0], 'events': events}
