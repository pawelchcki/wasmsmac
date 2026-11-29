"""Validate the original stock Peacekeeper's observed work order and tile change."""

from itertools import groupby
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_rival_former_contract as former


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-peacekeeper-sensor.json'
DOCUMENT = DIRECTORY / 'ai-peacekeeper-sensor-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
PROFILE = 'ai-peacekeeper-sensor-v1'
CHECKPOINTS = tuple(f'year-{year}' for year in range(2118, 2123))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
OWNER, SLOT = 7, 9
TILE = [14, 56]
ACTION, ORDER = 9, 13
ITEMS_BEFORE = 0x00100006
SENSOR = {'id': ACTION, 'name': 'Sensor Array', 'item_bit': 0x80000000}


def actor(world):
    if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
            or [row['id'] for row in world['players'] if row['is_human']] != ['player:1']):
        raise ProtocolError('Original Peacekeeper work lost its stock seven-faction world')
    matches = [row for row in world['units'] if row['native_slot'] == SLOT]
    if len(matches) != 1:
        raise ProtocolError('Original Peacekeeper work could not identify its settled Formers')
    unit, = matches
    if (unit['owner'], unit['prototype_id'], [unit['x'], unit['y']]) != ('player:7', 1, TILE):
        raise ProtocolError('Original Peacekeeper Formers changed its settled owner, design or native tile')
    return unit


def settled(world):
    unit = actor(world)
    tile = world['sensor_native']['target_tile_record']
    if tile[1:3] != TILE:
        raise ProtocolError('Original Peacekeeper work target changed its world coordinates')
    return dict(order=unit['order_code'], work=world['sensor_native']['former_work_counter'],
                spent=unit['movement_spent_thirds'], items=tile[9], home=unit['home_native_slot'])


def verify_event(row):
    kind = row.get('kind') if isinstance(row, dict) else None
    extras = former.EXTRAS.get(kind)
    if (extras is None or set(row) != former.CORE | extras
            or any(type(value) is not int for key, value in row.items() if key != 'kind')
            or (row['active'], row['owner'], row['slot'], row['design'], [row['x'], row['y']]) != (OWNER, OWNER, SLOT, 1, TILE)):
        raise ProtocolError('Original Peacekeeper work event escaped its actor or tile')


def expect_turn(turn, rows, start, end):
    assignment, completed = turn == 18, turn == 21
    sequence = list(former.ORDER)
    if assignment:
        sequence.insert(1, 'ai-assignment')
    if completed:
        sequence.insert(-2, 'work-order-clear')
    if [row['kind'] for row in rows] != sequence:
        raise ProtocolError('Original Peacekeeper assignment and work call sequence changed')
    by_kind = {row['kind']: row for row in rows}
    entry, result = by_kind['terraform-entry'], by_kind['terraform-return']
    work = (turn - 18) * 2
    prior_order = 0 if assignment else ORDER
    prior_home = {18: 5, 19: 2, 20: 1, 21: 1}[turn]
    home = 2 if assignment else 1
    if (start != dict(order=prior_order, work=work, spent=3, items=ITEMS_BEFORE, home=prior_home)
            or (entry['action'], entry['mode'], result['action'], result['result']) != (ACTION, 1, ACTION, int(completed))
            or any(row['home'] != home for row in rows)):
        raise ProtocolError('Original Peacekeeper work changed its settled stock, native call operands or home field')
    entered = (ORDER, work, 0, ITEMS_BEFORE)
    observed_entry = (24 if assignment else ORDER, work, 0, ITEMS_BEFORE)
    if (former.fields(by_kind['unit-action-entry']) != observed_entry
            or any(former.fields(by_kind[kind]) != entered for kind in ('enemy-move-return', 'terraform-entry', 'work-order-write'))
            or (assignment and former.fields(by_kind['ai-assignment']) != entered)):
        raise ProtocolError('Original Peacekeeper work missed its original order substitution or progress at entry')
    after_items = ITEMS_BEFORE | SENSOR['item_bit'] if completed else ITEMS_BEFORE
    after = (0 if completed else ORDER, 0 if completed else work + 2, 3, after_items)
    if (former.fields(result) != after or former.fields(by_kind['unit-action-return']) != after
            or end != dict(zip(('order', 'work', 'spent', 'items'), after), home=home)
            or (completed and former.fields(by_kind['work-order-clear']) != (0, 0, 3, ITEMS_BEFORE))):
        raise ProtocolError('Original Peacekeeper sensor return or settled tile effect changed')
    return {'native_turn': turn, 'start': start, 'end': end, 'completion_result': result['result']}


def normalize(worlds, events, definition):
    if [state['turn'] for state in worlds] != list(range(18, 23)) or definition != SENSOR:
        raise ProtocolError('Original Peacekeeper work changed its calendar scope or loaded action definition')
    if any((world['sensor_native']['target_tile_record'][6], world['sensor_native']['target_tile_record'][7]) != (128, OWNER) for world in worlds):
        raise ProtocolError('Original Peacekeeper work changed its target terrain visibility or territory')
    states = {world['turn']: settled(world) for world in worlds}
    for row in events:
        verify_event(row)
    groups = [(turn, list(group)) for turn, group in groupby(events, key=lambda row: row['turn'])]
    if [turn for turn, _ in groups] != list(range(18, 22)):
        raise ProtocolError('Original Peacekeeper work missed a tracked native turn')
    work = [expect_turn(turn, rows, states[turn], states[turn + 1]) for turn, rows in groups]
    return {'unit': actor(worlds[0])['id'], 'tile': TILE, 'action': definition, 'rounds': work, 'events': events}
