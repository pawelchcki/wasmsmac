"""Validate the original stock Scout removals against settled actor identities."""

from pathlib import Path

from protocol import ProtocolError


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-stock-scout-removals.json'
DOCUMENT = DIRECTORY / 'ai-stock-scout-removals-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
PROFILE = 'ai-stock-scout-removals-v1'
CHECKPOINTS = tuple(f'year-{year}' for year in range(2126, 2129))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')


def compact(inventory, removed_slot):
    if not 0 <= removed_slot < len(inventory):
        raise ProtocolError('Original Scout removal referenced an absent vehicle index')
    remaining = inventory[:removed_slot] + inventory[removed_slot + 1:]
    return [dict(row, slot=slot) for slot, row in enumerate(remaining)]


def settled_actors(world):
    if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
            or len(world['bases']) != 7):
        raise ProtocolError('Original stock removals lost the complete seven-faction world')
    return {row['native_slot']: row for row in world['units']}


SCOUTS = {
    (26, 2): (1, [34, 2]), (26, 3): (1, [5, 7]), (26, 4): (1, [30, 52]),
    (26, 7): (3, [7, 59]), (27, 6): (2, [3, 13]),
}
DISPATCHES = [(26, owner) for owner in range(2, 8)] + [(27, owner) for owner in (0, 2, 3, 4, 5, 6, 7)]
KINDS = ('removal-gate', 'destroy-entry', 'remove-entry', 'remove-return', 'destroy-return')
ACTOR_FIELDS = {'slot', 'x', 'y', 'owner', 'damage', 'order', 'prototype_id', 'morale', 'home', 'spent'}


def check_actor(actor):
    if set(actor) != ACTOR_FIELDS or any(type(value) is not int for value in actor.values()):
        raise ProtocolError('Original Scout removal changed its native actor projection')


def check_frame(events, before, turn, owner, count):
    gate, opened, entry, returned, closed = events
    if ([(row['kind'], row['turn'], row['active'], row['unit_count'], row['base_count']) for row in events]
            != [(kind, turn, owner, size, 7) for kind, size in zip(KINDS, (count, count, count, count-1, count-1), strict=True)]):
        raise ProtocolError('Original stock Scout removed outside its own paired faction action')
    actor = entry['actor']
    for sample in [actor, *entry['inventory'], *returned['inventory']]:
        check_actor(sample)
    slot, xy = SCOUTS[turn, owner]
    if (actor['slot'], [actor['x'], actor['y']], actor['owner'], actor['prototype_id'], actor['home'],
            actor['spent'], actor['damage'], actor['order']) != (slot, xy, owner, 2, -1, 0, 0, 0):
        raise ProtocolError('Original stock removal lost the actual starting Scout or original tile')
    if (gate['actor'] != actor or gate['preceding_check_result'] != 0 or gate['unit_byte'] == 49
            or not 3 <= gate['altitude'] <= 7 or not 0 <= gate['visibility_mask'] <= 255
            or not 0 <= gate['territory_owner'] <= 255):
        raise ProtocolError('Original stock Scout removal changed its measured pre-destruction operands')
    if (opened['actor'] != actor or returned['removed_slot'] != slot or closed['removed_slot'] != slot
            or len(entry['inventory']) != count or entry['inventory'][slot] != actor
            or [row['slot'] for row in entry['inventory']] != list(range(count))
            or returned['inventory'] != compact(entry['inventory'], slot)):
        raise ProtocolError('Original stock Scout removal changed the paired original inventory compaction')
    settled = [row for row in before.values() if (row['owner'], row['prototype_id']) == (f'player:{owner}', 2)]
    if len(settled) != 1 or [settled[0]['x'], settled[0]['y']] != xy:
        raise ProtocolError('Original stock Scout removal could not be linked to its independently settled unit')
    return dict(native_turn=turn, owner=f'player:{owner}', tile=xy, slot_at_removal=slot,
                prior_settled_slot=settled[0]['native_slot'], count_before=count, count_after=count-1)


def normalize(worlds, events):
    if [world['turn'] for world in worlds] != [26, 27, 28]:
        raise ProtocolError('Original stock Scout removal changed its calendar scope')
    inventories = {world['turn']: settled_actors(world) for world in worlds}
    if [len(actors) for actors in inventories.values()] != [12, 8, 7]:
        raise ProtocolError('Original stock Scout removal changed the settled inventories')
    count, index, removals = 12, 0, []
    for turn, owner in DISPATCHES:
        if (turn, owner) in SCOUTS:
            frame = events[index:index+len(KINDS)]
            if len(frame) != len(KINDS):
                raise ProtocolError('Original stock Scout removal missed a native action or return')
            removals.append(check_frame(frame, inventories[turn], turn, owner, count))
            count -= 1
            index += len(KINDS)
        dispatch = dict(kind='faction-dispatch', turn=turn, active=owner, unit_count=count, base_count=7, faction=owner)
        if index >= len(events) or events[index] != dispatch:
            raise ProtocolError('Original stock Scout removal changed the observed faction dispatch sequence')
        index += 1
    if index != len(events):
        raise ProtocolError('Original stock Scout removal observed an unrecognized trailing call')
    for removed in removals:
        if any((row['owner'], row['prototype_id']) == (removed['owner'], 2)
               for row in inventories[removed['native_turn']+1].values()):
            raise ProtocolError('Original removed Scout remains in the settled inventory')
    return {'removals': removals, 'events': events, 'observed_battle_entries': 0}
