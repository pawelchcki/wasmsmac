"""Validate the original Peacekeeper Formers route and subsequent Road and Forest work."""

from itertools import groupby
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as census


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-peacekeeper-relocation.json'
DOCUMENT = DIRECTORY / 'ai-peacekeeper-relocation-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
PROFILE = 'ai-peacekeeper-relocation-v1'
FIRST, LAST = 22, 28
CHECKPOINTS = tuple(f'year-{2100 + turn}' for turn in range(FIRST, LAST + 1))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')
OWNER, DESIGN = 'player:7', 1
SENSOR_TILE, FOREST_TILE = (14, 56), (16, 60)
ROAD = {'id': 5, 'name': 'Road', 'item_bit': 4}
FOREST = {'id': 4, 'name': 'Forest', 'item_bit': 0x200000}
DEFINITIONS = {'road': ROAD, 'forest': FOREST}
ORDER = 8
SLOTS = (9, 9, 9, 9, 9, 5, 4)
WORK = (0, 0, 0, 2, 4, 6, 0)
SPENT = (3, 5, 3, 3, 3, 3, 3)
COUNTS = (12, 12, 12, 12, 12, 8, 7)
MOVEMENT_PHASES = (
    'unit-action-entry', 'enemy-move-return', 'unit-action-return',
    'unit-action-entry', 'unit-action-return', 'unit-action-entry', 'unit-action-return',
)
WORK_PHASES = ('unit-action-entry', 'enemy-move-return', 'terraform-entry', 'terraform-return', 'unit-action-return')


def settled(worlds):
    if [world['turn'] for world in worlds] != list(range(FIRST, LAST + 1)):
        raise ProtocolError('Original Formers relocation changed its observed calendar')
    baseline = worlds[0]['terrain']['tiles']
    result = []
    for index, world in enumerate(worlds):
        if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
                or len(world['bases']) != 7 or {base['owner'] for base in world['bases']} != OWNERS
                or len(world['units']) != COUNTS[index]):
            raise ProtocolError('Original Formers relocation lost complete faction and actor coverage')
        units = [row for row in world['units'] if (row['owner'], row['prototype_id']) == (OWNER, DESIGN)]
        if len(units) != 1:
            raise ProtocolError('Original Formers relocation lost its unique actor in the settled inventory')
        actor = units[0]
        tile = SENSOR_TILE if index == 0 else FOREST_TILE
        order = ORDER if WORK[index] else 0
        observed = (actor['native_slot'], actor['x'], actor['y'], actor['order_code'], actor['movement_spent_thirds'],
                    world['relocation_work']['counter'], actor['damage'], actor['home_native_slot'])
        if observed != (SLOTS[index], *tile, order, SPENT[index], WORK[index], 0, 1):
            raise ProtocolError('Original Formers changed its settled actor slot, tile, order or work progress')
        terrain = {tuple(row[1:3]): row for row in census.recover_terrain(baseline, world['terrain'])}
        if any(terrain[point][6:8] != [128, 7] for point in (SENSOR_TILE, FOREST_TILE)):
            raise ProtocolError('Original Formers changed the two native work tiles’ visibility or territory')
        if not terrain[SENSOR_TILE][9] & 0x80000000:
            raise ProtocolError('Original first Sensor Array disappeared during relocation')
        bits = terrain[FOREST_TILE][9]
        if (bool(bits & ROAD['item_bit']), bool(bits & FOREST['item_bit'])) != (index >= 2, index == 6):
            raise ProtocolError('Original work tile lost the observed Road or Forest completion boundary')
        result.append(dict(slot=actor['native_slot'], owner=7, design=DESIGN, tile=list(tile),
                           items=terrain[tile][9], order=order, work=WORK[index], spent=SPENT[index], damage=0, home=1))
    return result


def check_movement(rows, before, after):
    first_step = dict(before, tile=[14, 58], spent=1, order=24, items=0x00101006)
    second_step = dict(first_step, tile=[14, 60], spent=2, items=0x00101003)
    expected = [dict(before, spent=0, order=24)] * 2 + [first_step] * 2 + [second_step] * 2 + [after]
    if ([row['actor'] for row in rows] != expected
            or [row['result'] for row in rows if row['kind'] == 'unit-action-return'] != [0, 0, 0]):
        raise ProtocolError('Original Formers relocation changed its observed substeps or movement expenditure')


def check_work(turn, rows, before, after):
    entry, decided, work, done, finish = rows
    definition = ROAD if turn == 23 else FOREST
    order = definition['id'] + 4
    completed = turn in (23, 27)
    start = dict(before, slot=after['slot'], spent=0)
    expected_work = dict(start, order=order)
    if (entry['actor'] != dict(start, order=before['order'] or 24) or decided['actor'] != expected_work
            or work['actor'] != expected_work or done['actor'] != after or finish['actor'] != after
            or (work.get('action'), work.get('mode'), done.get('action'), done.get('result'), finish.get('result'))
            != (definition['id'], 1, definition['id'], int(completed), 0)):
        raise ProtocolError('Original Formers work changed native operands, counter, result or settled actor')
    expected_items = before['items'] | definition['item_bit'] if completed else before['items']
    if after['items'] != expected_items:
        raise ProtocolError('Original Formers work changed unexpected terrain item bits')


def normalize(worlds, events, definitions):
    if definitions != DEFINITIONS:
        raise ProtocolError('Original Formers relocation changed the loaded Road or Forest definition')
    actors = settled(worlds)
    groups = [(turn, list(group)) for turn, group in groupby(events, key=lambda row: row['turn'])]
    if [turn for turn, _ in groups] != list(range(FIRST, LAST)):
        raise ProtocolError('Original Formers relocation missed an observed owner turn')
    for index, (turn, rows) in enumerate(groups):
        phases = MOVEMENT_PHASES if turn == FIRST else WORK_PHASES
        if (tuple(row['kind'] for row in rows) != phases or any(row['active'] != 7 for row in rows)):
            raise ProtocolError('Original Formers relocation changed its action or work call order')
        before, after = actors[index:index + 2]
        if turn == FIRST:
            check_movement(rows, before, after)
        else:
            check_work(turn, rows, before, after)
    return {'owner': OWNER, 'design': DESIGN, 'source_tile': list(SENSOR_TILE), 'work_tile': list(FOREST_TILE),
            'definitions': definitions, 'events': events}
