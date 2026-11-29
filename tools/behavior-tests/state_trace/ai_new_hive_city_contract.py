"""Validate production and same-design defender identities after the original Hive founding."""

import hashlib
from pathlib import Path

from protocol import ProtocolError, canonical


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-new-hive-city.json'
DOCUMENT = DIRECTORY / 'ai-new-hive-city-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-founding.json'
PROFILE = 'ai-new-hive-city-v1'
CHECKPOINTS = tuple(f'year-{year}' for year in (2104, 2105, 2106))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
OWNER = 'player:2'
TILES = {1: [4, 68], 7: [8, 68]}
CITIES = {1: 'base:player:2:4:68:0', 7: 'base:player:2:8:68:0'}
LOCATION_COLUMNS = ('address_offset_bytes', 'x', 'y', 'climate', 'region', 'visibility_mask',
                    'territory_owner_slot', 'occupant_slot', 'items', 'landmarks')
TILE_COUNT = 1600


def check_location_grid(rows):
    if len(rows) != TILE_COUNT:
        raise ProtocolError('Original coastal location projection lost one or more map tiles')
    for index, row in enumerate(rows):
        y, column = divmod(index, 20)
        if len(row) != len(LOCATION_COLUMNS) or row[:3] != [index * 44, column * 2 + y % 2, y]:
            raise ProtocolError('Original coastal location projection changed its ordered coordinates')


def location_digest(rows):
    return hashlib.sha256(canonical(rows).encode()).hexdigest()


def location_map(baseline, current):
    if [row[4] for row in baseline] != [row[4] for row in current]:
        raise ProtocolError('Original coastal contour changed within the observed campaign')
    before, after = [[row[:4] + row[5:] for row in grid] for grid in (baseline, current)]
    check_location_grid(before)
    check_location_grid(after)
    snapshot = {'tile_count': TILE_COUNT, 'tile_columns': list(LOCATION_COLUMNS), 'location_sha256': location_digest(after)}
    if baseline is current:
        return dict(snapshot, tiles=after)
    changes = [row for old, row in zip(before, after, strict=True) if old != row]
    return dict(snapshot, baseline_location_sha256=location_digest(before), changed_tiles=changes)


def recover_locations(baseline, snapshot):
    if snapshot['tile_count'] != TILE_COUNT or snapshot['tile_columns'] != list(LOCATION_COLUMNS):
        raise ProtocolError('Original coastal location snapshot changed its measured fields')
    if 'tiles' in snapshot:
        rows = snapshot['tiles']
    else:
        if snapshot['baseline_location_sha256'] != location_digest(baseline):
            raise ProtocolError('Original coastal location snapshot changed its measured baseline')
        rows = baseline.copy()
        for change in snapshot['changed_tiles']:
            offset = change[0]
            if offset % 44 or not 0 <= offset < TILE_COUNT * 44:
                raise ProtocolError('Original coastal location update referenced an invalid native tile')
            rows[offset // 44] = change
    check_location_grid(rows)
    if location_digest(rows) != snapshot['location_sha256']:
        raise ProtocolError('Original coastal location snapshot changed its measured grid')
    return rows


def city_state(turn, slot, project, minerals, nutrients, population, units):
    x, y = TILES[slot]
    return dict(turn=turn, owner=2, city_slot=slot, x=x, y=y, project_id=project, minerals=minerals,
                nutrients=nutrients, population=population, unit_count=units, base_count=8)


def edge(kind, turn, slot, project, minerals, nutrients, population, units, **extra):
    return dict(kind=kind, **city_state(turn, slot, project, minerals, nutrients, population, units), **extra)


def queue(turn, slot, project, minerals, nutrients, population, units, selected):
    state = (turn, slot, project, minerals, nutrients, population, units)
    return [edge('selection-entry', *state), edge('selection-return', *state, selected=selected),
            edge('queue-entry', *state, selected=selected),
            edge('queue-return', turn, slot, selected, minerals, nutrients, population, units)]


def scout(slot, home, order=0, spent=0):
    x, y = TILES[home]
    return dict(slot=slot, x=x, y=y, design=2, owner=2, order=order, spent=spent, damage=0, home=home)


def build(turn, home, accrued, remaining, nutrients, population, units):
    return [
        edge('mineral-compare', turn, home, 2, accrued, nutrients, population, units, required=9),
        edge('mineral-debit', turn, home, 2, accrued, nutrients, population, units, required=9),
        edge('allocation-entry', turn, home, 2, remaining, nutrients, population, units,
             requested_tile=TILES[home], requested_design=2),
        edge('allocation-return', turn, home, 2, remaining, nutrients, population, units+1, actor=scout(units, home)),
        *queue(turn, home, 2, remaining, nutrients, population, units+1, 0),
        edge('production-return', turn, home, 0, remaining, nutrients, population, units+1, result=0),
    ]


def action(turn, home, minerals, nutrients, population, units, slot, previous_order):
    return [
        edge('unit-action-entry', turn, home, 0, minerals, nutrients, population, units,
             actor=scout(slot, home, previous_order)),
        edge('unit-action-return', turn, home, 0, minerals, nutrients, population, units,
             actor=scout(slot, home, 2, 3), result=1),
    ]


def native_chronology():
    return [
        edge('production-entry', 4, 1, 0, 8, 21, 1, 7),
        *queue(4, 1, 0, 9, 21, 1, 7, 0),
        edge('mineral-compare', 4, 1, 0, 9, 21, 1, 7, required=27),
        edge('production-return', 4, 1, 0, 9, 21, 1, 7, result=0),
        edge('production-entry', 4, 7, 2, 10, 0, 1, 7),
        *queue(4, 7, 2, 11, 0, 1, 7, 2),
        *build(4, 7, 11, 2, 0, 1, 7),
        *queue(4, 1, 0, 9, 10, 2, 8, 2),
        dict(kind='owner-dispatch', turn=4, owner=2,
             cities=[city_state(4, 1, 2, 9, 10, 2, 8), city_state(4, 7, 0, 2, 7, 1, 8)]),
        *action(4, 7, 2, 7, 1, 8, 7, 24),
        edge('production-entry', 5, 1, 2, 9, 10, 2, 8),
        *queue(5, 1, 2, 10, 10, 2, 8, 2),
        *build(5, 1, 10, 1, 10, 2, 8),
        edge('production-entry', 5, 7, 0, 2, 7, 1, 9),
        edge('mineral-compare', 5, 7, 0, 3, 7, 1, 9, required=27),
        edge('production-return', 5, 7, 0, 3, 7, 1, 9, result=0),
        dict(kind='owner-dispatch', turn=5, owner=2,
             cities=[city_state(5, 1, 0, 1, 20, 2, 9), city_state(5, 7, 0, 3, 14, 1, 9)]),
        *action(5, 1, 1, 20, 2, 9, 8, 24),
        *action(5, 7, 3, 14, 1, 9, 7, 2),
    ]


def check_worlds(worlds, events):
    if [world['turn'] for world in worlds] != [4, 5, 6]:
        raise ProtocolError('Original Hive production changed its declared calendar checkpoints')
    for world, count in zip(worlds, (7, 8, 9), strict=True):
        if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
                or (len(world['bases']), len(world['units'])) != (8, count)):
            raise ProtocolError('Original Hive production changed the complete seven-player stock and actor census')
        for slot in CITIES:
            matches = [row for row in world['bases'] if row['id'] == CITIES[slot]]
            tile = world['hive_production_tiles'][str(slot)]
            if (len(matches) != 1 or (matches[0]['owner'], matches[0]['native_slot'], [matches[0]['x'], matches[0]['y']])
                    != (OWNER, slot, TILES[slot]) or (tile[1:3], tile[7]) != (TILES[slot], 2)):
                raise ProtocolError('Original Hive production changed a settled city, territory or coordinates')
        site = world['hive_production_tiles']['7']
        if site[6] != 4 or site[9] & 3 != (1 if world['turn'] == 4 else 3):
            raise ProtocolError('Original Hive production changed independently measured town and vehicle presence')
    for world, event in zip(worlds[1:], (row for row in events if row['kind'] == 'owner-dispatch'), strict=True):
        for city in event['cities']:
            settled = world['bases'][city['city_slot']]
            if (settled['project']['id'], settled['resources']['minerals'], settled['resources']['nutrients'],
                    settled['population']) != (city['project_id'], city['minerals'], city['nutrients'], city['population']):
                raise ProtocolError('Original Hive production cities differ from the independent settled read')
    for world, count in zip(worlds, (0, 1, 2), strict=True):
        units = [row for row in world['units'] if row['owner'] == OWNER and row['home_native_slot'] in CITIES]
        expected = [(7, 7, [8, 68], 2, 3), (8, 1, [4, 68], 2, 3)][:count]
        if [(row['native_slot'], row['home_native_slot'], [row['x'], row['y']], row['order_code'],
             row['movement_spent_thirds']) for row in units] != expected:
            raise ProtocolError('Original Hive production changed separate settled Scout identities, homes or placement')


def normalize(worlds, events):
    if events != native_chronology():
        raise ProtocolError('Original Hive production changed a native city, selected project, comparison, allocation or action')
    check_worlds(worlds, events)
    return {'cities': [CITIES[1], CITIES[7]], 'founding_city_first_scout': 'unit-slot:7',
            'capital_following_scout': 'unit-slot:8', 'observed_coordinate_writes': 0,
            'events': events}
