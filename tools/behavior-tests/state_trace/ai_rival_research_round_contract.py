"""Validate the original six-rival research round against settled native worlds."""

from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_first_research_targets_contract as first


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-rival-research-round.json'
DOCUMENT = DIRECTORY / 'ai-rival-research-round-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-pods.json'
PROFILE = 'ai-rival-research-round-v1'
CHECKPOINTS = ('year-2110', 'year-2111')
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
TECH_IDS = [0, 3, 4, 6]
TECH_NAMES = {'0': 'Biogenetics', '3': 'Applied Physics', '4': 'Social Psych', '6': 'Centauri Ecology'}
AWARDED = {4: 0, 5: 3, 7: 6}
NEXT_TARGET = 4
# Original contribution and requirement operands, ordered by the six watched owners.
LAB_CALLS = {2: (1, 9), 3: (2, 10), 4: (4, 10), 5: (1, 8), 6: (0, None), 7: (1, 8)}


def edge(kind, owner, research, **values):
    return dict(kind=kind, turn=10, owner=owner, **research, **values)


def research(world, player):
    value = world['research'][player]
    return {'labs': value['accumulated'], 'target': value['target_id'], 'owned': value['owned_tech_ids']}


def check_capital(worlds, owner):
    player = f'player:{owner}'
    identities = []
    for world in worlds:
        cities = [row for row in world['bases'] if row['owner'] == player]
        if len(cities) != 1:
            raise ProtocolError('Original rival research lost the single identifiable capital per faction')
        city, = cities
        if (city['native_slot'], [city['x'], city['y']]) != (owner - 1, first.CAPITALS[owner]):
            raise ProtocolError('Original rival research capital disagreed with native slot or location')
        identities.append(city['id'])
    if identities[0] != identities[1]:
        raise ProtocolError('Original rival research capital identity changed between settled worlds')
    return identities[0]


def award_edges(owner, credited, technology):
    if credited['target'] != technology or technology in credited['owned']:
        raise ProtocolError('Original rival research award departed from the target or owned-technology context')
    cleared = dict(credited, target=-1)
    awarded = dict(cleared, owned=sorted(credited['owned'] + [technology]))
    reset = dict(awarded, labs=0)
    if NEXT_TARGET in reset['owned']:
        raise ProtocolError('Original rival research chose an already owned next target')
    result = dict(reset, target=NEXT_TARGET)
    rows = [
        edge('advance-entry', owner, credited),
        edge('target-cleared', owner, cleared),
        edge('acquisition-entry', owner, cleared, arguments=[owner, technology, 0, 0]),
        edge('ownership-write', owner, awarded, technology=technology),
        edge('acquisition-return', owner, awarded),
        edge('advance-return', owner, awarded, result=technology),
        edge('labs-reset', owner, reset),
        edge('selection-entry', owner, reset),
        edge('chooser-entry', owner, reset, arguments=[owner, 0, -1, 0]),
        edge('chooser-return', owner, reset, result=NEXT_TARGET),
        edge('target-write', owner, result),
        edge('selection-return', owner, result, result=NEXT_TARGET),
    ]
    return rows, result


def normalize(worlds, events, names):
    before, after = worlds
    if (before['turn'], after['turn']) != (10, 11) or names != TECH_NAMES:
        raise ProtocolError('Original rival research changed its calendar scope or technology labels')
    for world in worlds:
        if set(world['research']) != OWNERS or {row['id'] for row in world['players']} != OWNERS:
            raise ProtocolError('Original rival research requires all seven settled factions')
    expected, summary = [], []
    for owner, (contribution, required) in LAB_CALLS.items():
        player = f'player:{owner}'
        capital = check_capital(worlds, owner)
        start, end = research(before, player), research(after, player)
        credited = dict(start, labs=start['labs'] + contribution)
        technology = AWARDED.get(owner)
        expected.append(edge('research-entry', owner, start, city_slot=owner - 1,
                             tile=first.CAPITALS[owner], contribution=contribution))
        if required is not None:
            if credited['target'] < 0 or (credited['labs'] >= required) != (technology is not None):
                raise ProtocolError('Original rival research threshold disagreed with the observed award boundary')
            expected.append(edge('threshold-test', owner, credited, required=required))
        elif contribution != 0 or credited['target'] != -1:
            raise ProtocolError('Original rival research changed the observed unset zero-contribution call')
        result = credited
        if technology is not None:
            rows, result = award_edges(owner, credited, technology)
            expected.extend(rows)
        expected.append(edge('research-return', owner, result))
        if end != result:
            raise ProtocolError('Original rival research events do not match the independent settled research state')
        summary.append(dict(owner=player, capital=capital, tile=first.CAPITALS[owner], before=start, after=result,
                            contribution=contribution, comparison_requirement=required, awarded_technology=technology))
    if expected != events:
        raise ProtocolError('Original rival research changed the native owner order, comparison, bitmap or chooser')
    return {'technology_labels': names, 'capital_calls': summary, 'events': events}
