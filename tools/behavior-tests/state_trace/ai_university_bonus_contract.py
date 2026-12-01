"""Validate the original University Secrets, bonus ownership writes and notice."""

from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as census


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-university-bonus.json'
DOCUMENT = DIRECTORY / 'ai-university-bonus-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
PROFILE = 'ai-university-bonus-v1'
CHECKPOINTS = (('year-2126', 'year-2126'), ('secrets-notice', 'year-2127'), ('year-2127', 'year-2127'))
FIRST, OWNER_SLOT = 26, 3
CAPITAL, OWNER = [12, 8], 'player:3'
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')
TECH_NAMES = {'1': 'Industrial Base', '44': 'Ethical Calculus', '48': 'Secrets of the Human Brain'}
TECH_IDS = [1, 44, 48]
START_TECHS = [0, 2, 3, 4, 32]
OK_CLICK = (510, 352)
NOTICE_BOUNDS = {
    'notice-panel': [171, 255, 853, 546],
    'title': [399, 266, 620, 276],
    'discovery-line': [182, 293, 811, 308],
    'bonus-line': [182, 313, 462, 328],
    'ok': [181, 342, 841, 362],
    'ok-label': [501, 346, 520, 358],
}


def research(event):
    return {'target_id': event['target'], 'accumulated': event['labs'], 'owned_tech_ids': event['owned']}


def check_worlds(worlds):
    baseline = worlds[0]['terrain']['tiles']
    capital_id = None
    for world in worlds:
        if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
                or len(world['bases']) != 7 or {base['owner'] for base in world['bases']} != OWNERS
                or {row['id'] for row in world['units']} != set(world['native_entity_locations']['units'])):
            raise ProtocolError('Original University bonus lost complete faction, base or actor coverage')
        capital, = [row for row in world['bases'] if row['owner'] == OWNER]
        loc = world['native_entity_locations']['bases'][capital['id']]
        grid = {tuple(row[1:3]): row for row in census.recover_terrain(baseline, world['terrain'])}
        if ((capital['native_slot'], [capital['x'], capital['y']]) != (2, CAPITAL)
                or loc != {'tile': CAPITAL, 'visibility_mask': grid[tuple(CAPITAL)][6]}
                or (capital_id is not None and capital_id != capital['id'])):
            raise ProtocolError('Original University bonus lost its independent native capital')
        capital_id = capital['id']
    return capital_id


def observed_edges():
    secrets = START_TECHS + [48]
    completed = sorted(secrets + [44])
    city = {'city_slot': 2, 'city_tile': CAPITAL}

    def edge(kind, labs, target, owned, **extra):
        return dict(kind=kind, turn=26, active=3, labs=labs, target=target, owned=owned, **extra)

    return [
        edge('research-entry', 21, 48, START_TECHS, contribution=3, **city),
        edge('threshold-test', 24, 48, START_TECHS, required=22),
        edge('acquisition-entry', 24, -1, START_TECHS, arguments=[3, 48, 0, 0], depth=1),
        edge('ownership-write', 24, -1, secrets, technology=48, depth=1),
        edge('acquisition-return', 24, -1, secrets, technology=48, depth=1),
        edge('chooser-entry', 0, -1, secrets, arguments=[3, 0, -1, 0]),
        edge('chooser-return', 0, -1, secrets, result=44),
        edge('acquisition-entry', 0, -1, secrets, arguments=[3, 44, 0, 0], depth=1),
        edge('ownership-write', 0, -1, completed, technology=44, depth=1),
        edge('acquisition-return', 0, -1, completed, technology=44, depth=1),
        edge('chooser-entry', 0, -1, completed, arguments=[3, 0, -1, 0]),
        edge('chooser-return', 0, -1, completed, result=1),
        edge('research-return', 0, 1, completed, **city),
    ]


def normalize(worlds, events, names):
    if names != TECH_NAMES or events != observed_edges():
        raise ProtocolError('Original University bonus changed the threshold, awards or chooser sequence')
    if [(world['turn'], len(world['units'])) for world in worlds] != [(26, 12), (26, 11), (27, 8)]:
        raise ProtocolError('Original University bonus changed the world calendar or actor census')
    capital = check_worlds(worlds)
    for world, event in zip(worlds, (events[0], events[3], events[-1]), strict=True):
        if world['research'][OWNER] != research(event):
            raise ProtocolError('Original University research edge disagreed with an independent world read')
    notice = worlds[1]
    if notice['notice_execution']['native_event_prefix'] != [event['kind'] for event in events[:4]]:
        raise ProtocolError('Original University notice did not bracket the first ownership write and return')
    view = notice['presentation']
    if ((view['space'], view['size']) != ('viewport-pixels-top-left', [1024, 768])
            or {key: item['bounds'] for key, item in view['elements'].items()} != NOTICE_BOUNDS):
        raise ProtocolError('Original University notice geometry changed')
    return {'capital': capital, 'owner': OWNER, 'technology_labels': names, 'events': events}
