"""Validate the original Hive Scout's wholly uncommitted healthy-target sequence."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_hive_needlejet_loss_contract as air


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-hive-scout-healthy-target.json'
DOCUMENT = SOURCE.parent / 'ai-hive-scout-healthy-target-contract.md'
INJURED_CASES = SOURCE.parent / 'cases/ai-rival-attack.json'
INJURED_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-rival-attack.json'
PROFILE = 'ai-hive-scout-healthy-target-v1'
PHASES = ('human-held', 'prepared', 'resolved')
HIVE_TILE, GAIAN_TILE = [1, 5], [2, 6]
ROSTER = air.prior.ROSTER


def check_input(fixture):
    case, = read_json(INJURED_CASES)['cases']
    expected = dict(case['input']['fixture'], profile=PROFILE, defender_damage=0)
    if fixture != expected:
        raise ProtocolError('Original healthy-target comparison changed a declared input beyond damage')


def event(kind, turn=1, active=2, **fields):
    return dict(kind=kind, turn=turn, active=active, unit_count=7, base_count=7, **fields)


def scout(slot, owner, tile, order):
    return dict(slot=slot, x=tile[0], y=tile[1], owner=owner, damage=0, order=order, prototype_id=2, morale=1)


def check_events(events):
    hive = scout(1, 2, HIVE_TILE, 0)
    gaian = scout(0, 1, GAIAN_TILE, 2)
    armed = dict(hive, order=24)
    calculation = event('scout-compute-entry', attacker=armed, defender=gaian, combat_type=0)
    returns = event('scout-compute-return', offense=224, defense=224, combat_type=0)
    one = [event('scout-action-entry', actor=dict(hive, spent=0)),
           event('scout-battle-entry', attacker=dict(armed, spent=0), defender=gaian,
                 target=GAIAN_TILE, offset=2, table_offset=0, option=0),
           calculation, returns, calculation, returns,
           event('scout-battle-return', attacker=dict(armed, spent=0), defender=gaian, option=0, result=7),
           event('scout-action-return', actor=dict(hive, spent=0), result=0)]
    expected = [event('enemy-turn', faction=2)] + one * 17
    expected.extend([event('scout-dispatch-spent-write', actor=dict(hive, spent=3)),
                     *(event('enemy-turn', active=slot, faction=slot) for slot in range(3, 8)),
                     event('enemy-turn', turn=2, active=0, faction=0)])
    if events != expected:
        raise ProtocolError('Original healthy Scout changed its action, battle evaluation, combat operands or late spent write')


def check_world(state, turn, baseline):
    tiles = air.expansion.recover_terrain(baseline, state['world_tiles'])
    if (state['turn'] != turn or len(state['bases']) != 7 or len(state['units']) != 7
            or {row['id'] for row in state['players']} != ROSTER
            or any({row['owner'] for row in state[key]} != ROSTER for key in ('units', 'bases'))
            or any(set(state[key]) != ROSTER for key in ('research', 'treasuries'))
            or set(state['diplomacy']['relationships']) != ROSTER
            or state['diplomacy']['modal'] or state['diplomacy']['session']):
        raise ProtocolError('Original healthy Scout lost its settled seven-faction world')
    index = {(row[1], row[2]): row for row in tiles}
    for kind in ('units', 'bases'):
        expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': index[row['x'], row['y']][6]}
                    for row in state[kind]}
        if expected != state['native_entity_locations'][kind]:
            raise ProtocolError('Original healthy Scout changed its native entity locations')
    native, paint = (state['presentation'][key] for key in ('native', 'paint'))
    if (native != {'battle_rectangles': {}, 'camera': air.CAMERA, 'hud_mode': 0, 'modal_state': 0}
            or paint['space'] != 'viewport-pixels-top-left' or paint['size'] != [1024, 768]
            or {key: item['bounds'] for key, item in paint['elements'].items()} != air.PAINT
            or paint['elements']['mission-year']['label'] != f'MISSION YEAR {2100 + turn}'):
        raise ProtocolError('Original healthy Scout changed the measured settled map surface')
    return tiles


def check_prepared_tiles(baseline, current):
    expected = deepcopy(baseline)
    index = {(tile[1], tile[2]): tile for tile in expected}
    for tile in ((19, 67), (1, 3)):
        row = index[tile]
        if row[9] & 3 != 3:
            raise ProtocolError('Original healthy Scout fixture had a different original base occupancy')
        row[9] &= ~2
    for owner, tile in ((1, GAIAN_TILE), (2, HIVE_TILE)):
        row = index[tuple(tile)]
        if (row[3] >> 5, row[6], row[7], row[8], row[9] & 3) != (3, 4, 2, 0, 0):
            raise ProtocolError('Original healthy Scout fixture did not use the exact Hive-visible vacant land')
        row[8] = owner
        row[9] |= 2
    if expected != current:
        raise ProtocolError('Original healthy Scout fixture changed an unrelated native map field')


def check_injured_prefix(points, older):
    held, ready = (point['state'] for point in points[:2])
    base = older[0]['state']
    expected = deepcopy(older[1]['state'])
    expected['units'][0]['damage'] = 0
    if {key: held[key] for key in base} != base or {key: ready[key] for key in expected} != expected:
        raise ProtocolError('Original healthy Scout changed the frozen injured-control input world')
    attack = older[-1]['state']['ai_attack']['round_events']
    options = [(row['option'], row['target']) for row in attack if row['kind'] == 'battle-fight']
    if options != [(0, GAIAN_TILE), (1, GAIAN_TILE)]:
        raise ProtocolError('Original healthy Scout comparison lost the observed injured-control attack')


def normalize(points, fixture, events, injured):
    check_input(fixture)
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original healthy Scout did not preserve the declared calendar and setup checkpoints')
    check_injured_prefix(points, injured)
    before, prepared, after = (point['state'] for point in points)
    baseline = before['world_tiles']['tiles']
    grids = [check_world(state, turn, baseline) for state, turn in zip((before, prepared, after), (1, 1, 2), strict=True)]
    check_prepared_tiles(*grids[:2])
    actors = after['units'][:2]
    actual = [(row['owner'], row['native_slot'], [row['x'], row['y']], row['damage'], row['native_morale'],
               row['order_code'], row['movement_spent_thirds']) for row in actors]
    if (after['encounter'] != prepared['encounter']
            or actual != [('player:1', 0, GAIAN_TILE, 0, 1, 2, 0), ('player:2', 1, HIVE_TILE, 0, 1, 0, 3)]):
        raise ProtocolError('Original healthy Scout resolved to a different encounter or allowed damage or movement')
    check_events(events)
    return {'target_tile': GAIAN_TILE, 'hive_tile': HIVE_TILE, 'action_pairs': 17, 'battle_evaluations': 17,
            'paired_computations': 34, 'computed_offense': 224, 'computed_defense': 224, 'evaluation_return': 7,
            'committed_attacks': 0, 'position_writes_outside_evaluations': 0, 'dispatch_movement_spent_thirds': 3,
            'events': events}
