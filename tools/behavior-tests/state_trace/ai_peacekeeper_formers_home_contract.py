"""Validate the original Peacekeeper Formers home-field changes and actions."""

from pathlib import Path

from protocol import ProtocolError


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-peacekeeper-formers-home.json'
DOCUMENT = DIRECTORY / 'ai-peacekeeper-formers-home-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
FIRST = 15
PROFILE = 'ai-peacekeeper-formers-home-v1'
CHECKPOINTS = tuple(f'year-{year}' for year in range(2115, 2119))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')
OWNER = 'player:7'
ACTOR = 'unit-slot:9'
MASK = 32
PHASES = ('owner-upkeep', 'upkeep-callee-entry', 'city-word-before-write', 'home-write',
          'upkeep-callee-return', 'owner-dispatch', 'action-entry', 'action-return')
SETTLED_ACTORS = ((14, 58, 6, 24), (14, 58, 3, 0), (14, 56, 4, 0), (14, 56, 5, 0))


def check_worlds(worlds):
    if [world['turn'] for world in worlds] != list(range(15, 19)):
        raise ProtocolError('Original Formers home-field checkpoints changed calendar')
    actors = []
    for world, expected in zip(worlds, SETTLED_ACTORS, strict=True):
        if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
                or {base['owner'] for base in world['bases']} != OWNERS
                or {base['native_slot'] for base in world['bases']} != set(range(7))
                or len(world['bases']) != 7 or len({unit['id'] for unit in world['units']}) != 10
                or len(world['units']) != 10):
            raise ProtocolError('Original Formers home-field capture lost its complete seven-faction world')
        actor = next((row for row in world['units'] if row['id'] == ACTOR), None)
        x, y, home, order = expected
        bases = {base['native_slot']: base for base in world['bases']}
        if (actor is None or (actor['owner'], actor['native_slot'], actor['prototype_id']) != (OWNER, 9, 1)
                or (actor['x'], actor['y'], actor['home_native_slot'], actor['order_code']) != expected
                or actor['home_base'] != bases[home]['id']
                or (actor['movement_spent_thirds'], actor['damage']) != (3, 0)):
            raise ProtocolError('Original settled Formers changed identity, position, home or order')
        actors.append(dict(slot=9, owner=7, design=1, x=x, y=y, home=home, order=order, damage=0, spent=3, work=0))
    return actors


def check_round(turn, rows, before, after, bases):
    if ([row['kind'] for row in rows] != list(PHASES)
            or any((row['turn'], row['active']) != (turn, 7) for row in rows)):
        raise ProtocolError('Original Formers home write lost ordered upkeep, callee or action edges')
    upkeep, entered, word, stored, returned, dispatch, action, end = rows
    if (upkeep.get('faction'), dispatch.get('faction'), end.get('result')) != (7, 7, 0):
        raise ProtocolError('Original Formers upkeep or action changed owner or result')
    if stored.get('previous_home') != before['home']:
        raise ProtocolError('Original Formers native home store had a different prior home')
    selected = bases[after['home']]
    city = word['referenced_city']
    if (word.get('mask') != MASK or city != {
            'slot': selected['native_slot'], 'owner': int(selected['owner'].split(':')[-1]),
            'tile': [selected['x'], selected['y']], 'flags': city['flags'],
    } or stored['referenced_city'] != dict(city, flags=city['flags'] | MASK)):
        raise ProtocolError('Original Formers referenced city disagrees with native city-word operands')
    if (upkeep['actor'] != before or entered['actor'] != word['actor']
            or word['actor'] != dict(before, spent=0)
            or stored['actor'] != dict(word['actor'], home=after['home'])
            or returned['actor'] != dispatch['actor']
            or dispatch['actor'] != dict(before, home=after['home'], order=24, spent=0)
            or action['actor'] != dispatch['actor'] or end['actor'] != after):
        raise ProtocolError('Original Formers home store and action do not match independently settled actor fields')


def normalize(worlds, events):
    actors = check_worlds(worlds)
    if len(events) != len(PHASES) * (len(worlds) - 1):
        raise ProtocolError('Unexpected number of original Formers home-field events')
    for index, (before, after) in enumerate(zip(actors[:-1], actors[1:], strict=True)):
        start = index * len(PHASES)
        bases = {base['native_slot']: base for base in worlds[index + 1]['bases']}
        check_round(worlds[index]['turn'], events[start:start + len(PHASES)], before, after, bases)
    return {'owner': OWNER, 'actor': ACTOR, 'home_native_slots': [row['home'] for row in actors], 'events': events}
