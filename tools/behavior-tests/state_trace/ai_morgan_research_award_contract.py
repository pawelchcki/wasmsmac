"""Validate Morgan's original Industrial Economics award at the stock campaign boundary."""

from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_morgan_free_market_contract as market


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-morgan-research-award.json'
DOCUMENT = DIRECTORY / 'ai-morgan-research-award-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-later-opening-turns.json'
MARKET_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-morgan-free-market.json'
PROFILE = 'ai-morgan-research-award-v1'
CHECKPOINTS = ('year-2107', 'year-2108')
TECH_NAMES = {'0': 'Biogenetics', '45': 'Industrial Economics'}
TECH_IDS = [0, 45]
MORGAN = 'player:4'
CAPITAL = [37, 53]


def edge(kind, labs, target, owned, **payload):
    return dict(kind=kind, turn=7, owner=4, labs=labs, target=target, owned=owned,
                credits=94, current_economics=0, pending_economics=0, **payload)


def observed_edges():
    before, granted = [1], [1, 45]
    return [
        edge('research-entry', 9, 45, before, city_slot=3, tile=CAPITAL, contribution=2),
        edge('threshold-test', 11, 45, before, required=10),
        edge('advance-entry', 11, 45, before),
        edge('target-cleared', 11, -1, before),
        edge('acquisition-entry', 11, -1, before, arguments=[4, 45, 0, 0]),
        edge('ownership-write', 11, -1, granted, technology=45),
        edge('acquisition-return', 11, -1, granted),
        edge('advance-return', 11, -1, granted, result=45),
        edge('labs-reset', 0, -1, granted),
        edge('selection-entry', 0, -1, granted),
        edge('chooser-entry', 0, -1, granted, arguments=[4, 0, -1, 0]),
        edge('chooser-return', 0, -1, granted, result=0),
        edge('target-write', 0, 0, granted),
        edge('selection-return', 0, 0, granted, result=0),
        edge('research-return', 0, 0, granted),
    ]


def research(row):
    return dict(accumulated=row['labs'], target_id=row['target'], owned_tech_ids=row['owned'])


def policy_comparison(worlds, states):
    before, after = worlds
    for world in worlds:
        policy = world['social_engineering']
        if set(policy) != market.ROSTER or policy != states[world['turn']]['social_engineering']:
            raise ProtocolError('Original Morgan award lost an independently verified settled policy state')
    older = {row['kind']: row for row in states[9]['morgan_policy_trace']['events'] if row['turn'] == 7}
    upkeep, selection = (older[phase] for phase in ('policy-upkeep-return', 'policy-selection-entry'))
    samples = [{key: row[key] for key in ('kind', 'turn', 'owner', 'energy', 'prerequisite_owned', 'models', 'pending_models')}
               for row in (upkeep, selection)]
    if ([(row['owner'], row['prerequisite_owned'], row['energy']) for row in samples] != [(4, False, 94), (4, True, 95)]
            or any(row['models'] != market.SIMPLE or row['pending_models'] != market.SIMPLE for row in samples)):
        raise ProtocolError('Original Morgan award lost its independent policy availability bracket')
    if (before['social_engineering'][MORGAN]['models'], after['social_engineering'][MORGAN]['models'],
            after['social_engineering'][MORGAN]['pending_models']) != (market.SIMPLE, market.SIMPLE, market.MARKET):
        raise ProtocolError('Original Morgan award lost the known settled pending Free Market result')
    return samples


def normalize(worlds, events, names, definition, market_states):
    if events != observed_edges():
        raise ProtocolError('Original Morgan award changed its call order, capital, labs, ownership or next target')
    before, after = worlds
    if (before['turn'], after['turn']) != (7, 8) or names != TECH_NAMES or definition != market.DEFINITION:
        raise ProtocolError('Original Morgan award loaded different technology, rules or calendar checkpoints')
    city = None
    for world, event in zip(worlds, (events[0], events[-1]), strict=True):
        if (set(world['research']) != market.ROSTER or {row['id'] for row in world['players']} != market.ROSTER
                or world['research'][MORGAN] != research(event)):
            raise ProtocolError('Original Morgan award differs from the settled all-faction research projection')
        capital = [row for row in world['bases'] if row['owner'] == MORGAN]
        if (len(capital) != 1 or [capital[0]['x'], capital[0]['y']] != CAPITAL
                or (city is not None and capital[0]['id'] != city)):
            raise ProtocolError('Original Morgan award lost its settled capital identity or terrain coordinates')
        city = capital[0]['id']
    return {'capital': city, 'technology_labels': names, 'events': events, 'policy_prerequisite': definition,
            'archived_policy_availability': policy_comparison(worlds, market_states)}
