"""Validate the measured second flight and original Hive Needlejet fuel loss."""

import json
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_hive_needlejet_contract as prior
from state_trace import ai_spartan_expansion_contract as expansion


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-hive-needlejet-loss.json'
DOCUMENT = SOURCE.parent / 'ai-hive-needlejet-loss-contract.md'
PRIOR_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-hive-needlejet.json'
PROFILE = 'ai-hive-needlejet-loss-v1'
PATH = [[8, 60], [7, 59], [6, 58], [5, 57], [4, 56], [3, 55],
        [2, 54], [1, 53], [1, 51], [1, 49], [1, 47]]
PAINT = {'mission-year': [789, 729, 889, 738], 'turn-complete': [839, 579, 957, 589],
         'gaia-city': [488, 331, 569, 342]}
CAMERA = [0, 19, 67, 8, 54, 0, 0, 96, 48, 48, 24]


def check_input(fixture):
    original, = json.loads(prior.CASES.read_text())['cases']
    expected = dict(original['input']['fixture'], profile=PROFILE, ordinary_continuation_turns=1)
    if fixture != expected:
        raise ProtocolError('Original Needlejet loss requires the exact earlier declared fixture and one ordinary turn')


def actor(tile, spent, damage=0):
    return dict(prior.air_actor(tile, spent, 24), work=1, home_native_slot=-1, damage=damage)


def check_event(event, kind, count=8, **fields):
    expected = dict(kind=kind, turn=2, active=2, unit_count=count, base_count=7, **fields)
    if event != expected:
        raise ProtocolError(f'Original Needlejet second flight changed its {kind} event')


def check_flight(events):
    if len(events) != 110:
        raise ProtocolError('Original Needlejet second flight has an incomplete native event sequence')
    check_event(events[0], 'late-enemy-turn', faction=2)
    cursor, flight = 1, []
    for index, (start, tile) in enumerate(zip(PATH[:-1], PATH[1:], strict=True)):
        check_event(events[cursor], 'late-air-action-entry', actor=actor(start, index * 3))
        spent = (index + 1) * 3
        arrived = actor(tile, spent)
        for event in events[cursor + 1:cursor + 8]:
            interim = event['actor']
            if min(interim['x'], interim['y']) >= 0 or dict(interim, x=tile[0], y=tile[1]) != arrived:
                raise ProtocolError('Original Needlejet position rewrite changed actor or produced an extra stable tile')
            check_event(event, 'late-air-position-write', actor=interim)
        check_event(events[cursor + 8], 'late-air-position-write', actor=arrived)
        flight.append({'event_index': cursor + 8, 'tile': tile, 'movement_spent_thirds': spent})
        cursor += 9
        if tile == PATH[-1]:
            check_event(events[cursor], 'late-air-fuel-compare', actor=arrived, compared_turns=2, chassis_turn_limit=2)
            check_event(events[cursor + 1], 'late-air-removal-entry', victim_slot=2,
                        aircraft=actor(tile, spent, damage=10), path='plane-crash')
            check_event(events[cursor + 2], 'late-air-removal-return', count=7, victim_slot=2, aircraft=None)
            cursor += 3
            check_event(events[cursor], 'late-air-action-return', count=7, actor=None, result=0)
        else:
            check_event(events[cursor], 'late-air-action-return', actor=arrived, result=0)
        cursor += 1
    turns = [(2, faction) for faction in range(3, 8)] + [(3, 0)]
    for event, (turn, faction) in zip(events[cursor:], turns, strict=True):
        if event != {'kind': 'late-enemy-turn', 'turn': turn, 'faction': faction, 'active': faction,
                     'unit_count': 7, 'base_count': 7}:
            raise ProtocolError('Original Needlejet second flight lost the settled opponent sequence after removal')
    return flight


def check_world(state, turn, baseline):
    tiles = expansion.recover_terrain(baseline, state['world_tiles'])
    if (state['turn'] != turn or state['design'] != prior.DESIGN
            or {row['id'] for row in state['players']} != prior.ROSTER
            or {row['owner'] for row in state['bases']} != prior.ROSTER
            or {row['owner'] for row in state['units']} != prior.ROSTER
            or set(state['research']) != prior.ROSTER or set(state['economy']['treasuries']) != prior.ROSTER
            or set(state['diplomacy']['relationships']) != prior.ROSTER
            or len(state['bases']) != 7 or len(state['units']) != (8 if turn == 2 else 7)):
        raise ProtocolError('Original Needlejet fuel loss lost part of the seven-faction world')
    positions = {(row[1], row[2]): row for row in tiles}
    for domain in ('units', 'bases'):
        expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': positions[row['x'], row['y']][6]}
                    for row in state[domain]}
        if state['native_entity_locations'][domain] != expected:
            raise ProtocolError('Original Needlejet fuel loss changed the native entity location or visibility projection')
    design_units = [row for row in state['units'] if (row['owner'], row['prototype_id']) == ('player:2', prior.DESIGN_SLOT)]
    if turn == 2:
        plane, = design_units
        if (plane['native_slot'], [plane['x'], plane['y']], plane['damage'], plane['movement_spent_thirds'],
                plane['order_code'], plane['home_native_slot']) != (2, PATH[0], 0, 30, 24, -1):
            raise ProtocolError('Original Needlejet fuel loss did not begin with the actual earlier flight actor')
    elif design_units or state['tracked_aircraft_work']:
        raise ProtocolError('Original Needlejet fuel loss left a surviving original aircraft')
    scout = state['units'][0]
    if (scout['native_slot'], scout['owner'], scout['prototype_id'], [scout['x'], scout['y']], scout['damage'],
            scout['order_code']) != (0, 'player:1', 2, prior.SITES['scout'], 0, 0 if turn == 2 else 2):
        raise ProtocolError('Original Needlejet fuel loss changed the held human Scout')
    diplomacy = state['diplomacy']
    if (diplomacy['modal'] or diplomacy['session']
            or any(diplomacy['relationships'][f'player:{a}']['status'][b] != 24 for a, b in ((1, 2), (2, 1)))):
        raise ProtocolError('Original Needlejet fuel loss changed the expected map or bilateral state')
    native, paint = (state['presentation'][key] for key in ('native', 'paint'))
    if (native != {'battle_rectangles': {}, 'camera': CAMERA, 'hud_mode': 0, 'modal_state': 0}
            or paint['size'] != [1024, 768] or paint['space'] != 'viewport-pixels-top-left'
            or {key: item['bounds'] for key, item in paint['elements'].items()} != PAINT
            or paint['elements']['mission-year']['label'] != f'MISSION YEAR {2100 + turn}'):
        raise ProtocolError('Original Needlejet fuel loss map/HUD painting changed at a settled checkpoint')


def normalize(points, fixture, events):
    check_input(fixture)
    if [point['id'] for point in points] != ['settled', 'after-loss']:
        raise ProtocolError('Original Needlejet fuel loss does not bracket the ordinary opponent round')
    before, after = (point['state'] for point in points)
    baseline = before['world_tiles']['tiles']
    check_world(before, 2, baseline)
    check_world(after, 3, baseline)
    slot = after['units'][2]
    if (slot['native_slot'], slot['owner'], slot['prototype_id'], [slot['x'], slot['y']]) != (2, 'player:3', 2, [15, 7]):
        raise ProtocolError('Original Needlejet fuel loss did not confirm the identity occupying the vacated native slot')
    return {'flight': check_flight(events), 'aircraft_slot': 2, 'aircraft_owner': 'player:2',
            'loss_tile': PATH[-1], 'loss_path': 'plane-crash', 'events': events}
