"""Validate original Pirates Foil and Scout actions after the offshore delivery."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_pirate_boarded_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-pirate-delivery-return.json'
DOCUMENT = SOURCE.parent / 'ai-pirate-delivery-return-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-pirate-boarded.json'
PREFIX_CASE = 'pirates-original-boarded-offshore'
PROFILE = 'ai-pirate-delivery-return-v1'
PHASES = ('settled', 'foil-returned', 'scout-advanced')
PORT, SECOND = (prior.SITES[name] for name in ('port', 'second-port'))
WATER, LAND = prior.WATER, prior.LAND
MID, FINAL = [3, 71], [4, 70]
SCOUT, SHIP = prior.SCOUT, prior.SHIP
ROUTE_TILES = {'release-water': WATER, 'landing-land': LAND, 'scout-next': MID, 'scout-final': FINAL,
               'safe-haven': PORT, 'port-svensgaard': SECOND}
WRITES = [[-1, 74], [-1, -1], [-3, -1], [-3, -3], [-1, -3], [-1, -1], [2, -1], WATER,
          [-1, 74], [-1, -1], [-2, -1], [-2, -2], [-1, -2], [-1, -1], [2, -1], PORT]


def prefix_case():
    return next(case for case in read_json(prior.CASES)['cases'] if case['id'] == PREFIX_CASE)


def check_input(fixture):
    expected = dict(prefix_case()['input']['fixture'], profile=PROFILE, ordinary_continuation_turns=2)
    if fixture != expected:
        raise ProtocolError('Original Pirates return added an input beyond two ordinary turns after the frozen delivery')


def event(turn, count, kind, active=7, **fields):
    return dict(kind=kind, turn=turn, active=active, unit_count=count, base_count=8, **fields)


def edge(turn, count, slot, scout, ship, result=None):
    fields = {} if result is None else {'result': result}
    return event(turn, count, 'unit-action-entry' if result is None else 'unit-action-return',
                 slot=slot, actors=[scout, ship], **fields)


def faction(turn, count, slot):
    return event(turn, count, 'enemy-turn', active=slot, faction=slot)


def check_flight(events):
    scout, foil = prior.scout, prior.foil
    landed = scout(LAND, 24, 0, [2, 70])
    scouted = scout(MID, 24, 3, [2, 70])
    sailing = foil(WATER, 24, 0, SECOND)
    arrived = foil(PORT, 0, 9, PORT)
    hold = foil(PORT, 24, 9, PORT)
    first = [faction(5, 9, slot) for slot in range(2, 8)] + [edge(5, 9, SHIP, landed, sailing)]
    first.extend(event(5, 9, 'foil-position-write', active_vehicle=SHIP, actors=[landed, foil(tile, 24, 3, PORT)])
                 for tile in WRITES)
    first += [edge(5, 9, SHIP, landed, arrived, 0), edge(5, 9, SCOUT, landed, arrived),
              edge(5, 9, SCOUT, scouted, arrived, 0), edge(5, 9, SHIP, scouted, arrived),
              edge(5, 9, SHIP, scouted, hold, 1), faction(6, 9, 0)]
    awaited = scout(MID, 24, 0, [2, 70])
    stopped = scout(MID, 0, 0, [2, 70])
    reselected = scout(MID, 24, 0, FINAL)
    ended = scout(FINAL, 0, 3, FINAL)
    second = [faction(6, 9, slot) for slot in range(2, 7)] + [faction(6, 10, 7)]
    second += [edge(6, 10, SHIP, awaited, foil(PORT, 24, 0, WATER)), edge(6, 10, SHIP, awaited, arrived, 1),
               edge(6, 10, SCOUT, awaited, arrived), edge(6, 10, SCOUT, stopped, arrived, 0),
               edge(6, 10, SCOUT, stopped, arrived),
               event(6, 10, 'scout-order-word-write', active_vehicle=SCOUT, actors=[reselected, arrived]),
               edge(6, 10, SCOUT, ended, arrived, 0), edge(6, 10, SHIP, ended, arrived),
               edge(6, 10, SHIP, ended, hold, 1), faction(7, 10, 0)]
    if events[:len(first)] != first or events[len(first):] != second:
        raise ProtocolError('Original Pirates continuation changed its action edges, retarget, movement or faction order')
    return {'foil_return': {'entry': 6, 'first_retarget_sample': 7, 'arrival_write': 22, 'return': 23,
                            'from': WATER, 'to': PORT},
            'scout_steps': [{'return': 25, 'tile': MID}, {'return': 41, 'tile': FINAL}],
            'foil_later_held': {'entry': 35, 'return': 36, 'tile': PORT}}


def check_world(state, turn):
    factions = {f'player:{slot}': name for slot, name in prior.prior.naval.FACTIONS.items()}
    if (state['turn'] != turn or len(state['bases']) != 8 or len(state['units']) != (10 if turn == 7 else 9)
            or {p['id']: p['faction'] for p in state['players']} != factions
            or any(set(state[key]) != set(factions) for key in ('research', 'treasuries'))
            or set(state['diplomacy']['relationships']) != set(factions)
            or any({row['owner'] for row in state[key]} != set(factions) for key in ('units', 'bases'))
            or state['naval_designs']['3'] != prior.prior.DESIGN or state['terrain']['tile_count'] != 1600):
        raise ProtocolError('Original Pirates continuation lost part of the seven-faction census')
    prior.prior.check_presentation(state)
    for kind in ('bases', 'units'):
        locations = state['native_entity_locations'][kind]
        if ({row['id']: [row['x'], row['y']] for row in state[kind]} !=
                {identity: location['tile'] for identity, location in locations.items()}
                or any(not 0 <= location['visibility_mask'] <= 255 for location in locations.values())):
            raise ProtocolError('Original Pirates continuation lost original actor locations or visibility')
    expected = {5: (LAND, 24, [2, 70], WATER, SECOND), 6: (MID, 24, [2, 70], PORT, PORT),
                7: (FINAL, 0, FINAL, PORT, PORT)}
    land, order, words, water, destination = expected[turn]
    actual = [prior.scout(land, order, 3, words), prior.foil(water, 24, 9, destination)]
    if state['transport_pair']['actors'] != actual:
        raise ProtocolError('Original Pirates continuation changed the original Scout or Foil settled state')
    for actor in actual:
        unit = state['units'][actor['slot']]
        if (unit['native_slot'], unit['owner'], unit['prototype_id'], [unit['x'], unit['y']], unit['home_native_slot'],
                unit['order_code'], unit['movement_spent_thirds'], unit['damage']) != (
                actor['slot'], 'player:7', actor['design'], actor['tile'], 6, actor['order'], actor['spent'], actor['damage']):
            raise ProtocolError('Original Pirates continuation pair differs from the independent unit census')
    tiles = state['route_tiles']
    occupied = {tuple(land), tuple(water)} | ({tuple(SECOND)} if turn == 7 else set())
    for label, tile in ROUTE_TILES.items():
        row = tiles[label]
        band, contour = (2, 50) if tile in (WATER, PORT, SECOND) else (3, 66)
        flags = (1 if tile in (PORT, SECOND) else 0) + (2 if tuple(tile) in occupied else 0)
        if (row[1:3], row[3] >> 5, row[4], row[9] & 3) != (tile, band, contour, flags):
            raise ProtocolError('Original Pirates delivery return changed named terrain or settled occupancy')
    if turn != 7:
        return
    rover, town = state['units'][9], state['bases'][7]
    if (rover['owner'], rover['native_slot'], rover['prototype_id'], rover['prototype'], [rover['x'], rover['y']],
            rover['home_native_slot'], rover['home_base'], town['name'], town['project'], town['resources']['minerals']) != (
            'player:7', 9, 448, 'scout-rover', SECOND, 7, town['id'], 'Port Svensgaard',
            {'id': 450, 'name': 'sea-colony-pod'}, 2):
        raise ProtocolError('Original Pirates MY2107 new Rover or settled city queue changed')


def normalize(points, fixture, events, prefix):
    check_input(fixture)
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original Pirates return lost a settled calendar checkpoint')
    before = points[0]['state']
    stable = {key: value for key, value in prefix.items() if key != 'pirate_boarded_trace'}
    if {key: before[key] for key in stable} != stable:
        raise ProtocolError('Original Pirates return changed the exact frozen delivery checkpoint')
    for turn, point in enumerate(points, start=5):
        check_world(point['state'], turn)
    return dict(check_flight(events), scout_slot=SCOUT, foil_slot=SHIP, owner='player:7',
                scout_reboarded_observed_foil=False, events=events)
