"""Validate the original Spartan capital's bounded Colony Pod production."""

import hashlib
import json
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_spartan_recon_use_contract as prior
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-expansion.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-expansion-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-recon-use.json'
PREFIX_CASE = 'gaian-original-spartan-recon-availability-and-use'
PROFILE = 'ai-spartan-expansion-v1'
START, END = 38, 68
YEARS = (2138, 2151, 2152, 2163, 2168)
PHASES = [f'resolved-{year}' for year in YEARS]
ROSTER = prior.ROSTER
CAPITAL = [32, 20]
CITY_SLOTS = (7, 7, 7, 7, 7)
UNIT_COUNTS = (11, 12, 12, 14, 15)
SCOUT_TILES = ([28, 30], [37, 33], [1, 33], [2, 36], [13, 37])
COLUMNS = ('address_offset_bytes', 'x', 'y', 'climate', 'contour', 'region', 'visibility_mask',
           'territory_owner_slot', 'occupant_slot', 'items', 'landmarks')
TILE_COUNT = 1600
TILE_SPACE = 'original-map-tile'


def check_input(fixture):
    base, = read_json(prior.CASES)['cases']
    expected = dict(base['input']['fixture'], profile=PROFILE, registry_through_turn=END)
    if fixture != expected:
        raise ProtocolError('Original Spartan expansion requires the frozen stock campaign')


def census_digest(rows):
    return hashlib.sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()


def check_grid(rows):
    if len(rows) != TILE_COUNT:
        raise ProtocolError('Original Spartan expansion missed part of the complete tile census')
    for index, row in enumerate(rows):
        y, column = divmod(index, 20)
        if len(row) != len(COLUMNS) or row[:3] != [index * 44, column * 2 + y % 2, y]:
            raise ProtocolError('Original Spartan expansion changed native tile order or coordinate space')


def terrain(entry, current):
    check_grid(entry)
    check_grid(current)
    result = {'space': TILE_SPACE, 'tile_count': TILE_COUNT, 'tile_columns': list(COLUMNS),
              'census_sha256': census_digest(current)}
    if entry is current:
        return dict(result, tiles=entry)
    differences = [(before, after) for before, after in zip(entry, current, strict=True) if before != after]
    return dict(result, baseline_census_sha256=census_digest(entry),
                changed_tiles_before=[before for before, _ in differences],
                changed_tiles_after=[after for _, after in differences])


def recover_terrain(baseline, snapshot):
    if (snapshot['space'], snapshot['tile_count'], snapshot['tile_columns']) != (TILE_SPACE, TILE_COUNT, list(COLUMNS)):
        raise ProtocolError('Original Spartan expansion used a different native tile projection')
    if 'tiles' in snapshot:
        rows = snapshot['tiles']
    else:
        if snapshot['baseline_census_sha256'] != census_digest(baseline):
            raise ProtocolError('Original Spartan expansion lost its exact shared tile baseline')
        rows = baseline.copy()
        last = -1
        for before, after in zip(snapshot['changed_tiles_before'], snapshot['changed_tiles_after'], strict=True):
            offset = before[0]
            if offset % 44 or not 0 <= offset < TILE_COUNT * 44 or offset <= last:
                raise ProtocolError('Original Spartan expansion tile deltas do not have unique native positions')
            index = offset // 44
            if rows[index] != before or before[:3] != after[:3] or before == after:
                raise ProtocolError('Original Spartan expansion tile delta missed its exact prior row or coordinates')
            rows[index] = after
            last = offset
    check_grid(rows)
    if census_digest(rows) != snapshot['census_sha256']:
        raise ProtocolError('Original Spartan expansion tile rows do not match their live census')
    return rows


def check_prefix(frames, previous, events):
    for point in previous:
        identity = point['id']
        state = frames[identity]
        wanted = {key: value for key, value in point['state'].items() if key != 'spartan_recon_use_trace'}
        if state != wanted:
            raise ProtocolError(f'Original Spartan expansion changed the frozen world at {identity}')
    if [row for row in events if row['turn'] < START] != previous[-1]['state']['spartan_recon_use_trace']['events']:
        raise ProtocolError('Original Spartan expansion changed the frozen native decision sequence')


def city(state):
    found = [row for row in state['bases'] if row['owner'] == 'player:5']
    if len(found) != 1:
        raise ProtocolError('Original stock Sparta does not have its one observed capital')
    return found[0]


def check_world(points, fixture):
    check_input(fixture)
    if [point['id'] for point in points] != PHASES:
        raise ProtocolError('Original Spartan expansion omitted a sampled calendar boundary')
    baseline = points[0]['state']['terrain']['tiles']
    for index, point in enumerate(points):
        state, year = point['state'], YEARS[index]
        stock = year - 2119
        if (state['turn'] != year - 2100 or {p['id'] for p in state['players']} != ROSTER
                or set(state['research']) != ROSTER or set(state['ecology']['treasuries']) != ROSTER
                or {row['owner'] for row in state['bases']} != ROSTER or len(state['bases']) != CITY_SLOTS[index]
                or len(state['units']) != UNIT_COUNTS[index] or len(state['capital_guard_native']['relations']) != 56):
            raise ProtocolError('Original Spartan expansion missed its complete original faction, actor or city state')
        capital = city(state)
        if ((capital['native_slot'], [capital['x'], capital['y']], capital['population'], capital['project']['id'])
                != (4, CAPITAL, 1, 0) or capital['resources'] != {'minerals': stock, 'nutrients': 0}
                or capital['jobs'] != {'workers': 0, 'specialist_codes': [1]}):
            raise ProtocolError('Original Spartan expansion city population, project or accrued resources differ')
        queues = state['unit_designs']['city_queues']
        for slot, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if (queue != {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]), 'tile': [base['x'], base['y']],
                          'project': base['project']['id'], 'minerals': base['resources']['minerals'], 'waiting': []}):
                raise ProtocolError('Original Spartan expansion missed an all-player current or waiting project')
        seen = [row for row in state['units'] if row['owner'] == 'player:5']
        if [(row['native_slot'], row['prototype_id'], [row['x'], row['y']]) for row in seen] != [
                (2, 320, SCOUT_TILES[index]), (6, 320, CAPITAL)]:
            raise ProtocolError('Original Spartan expansion changed its observed two Scout actors')
        rows = recover_terrain(baseline, state['terrain'])
        by_xy = {tuple(row[1:3]): row[6] for row in rows}
        if by_xy[tuple(CAPITAL)] != 32:
            raise ProtocolError('Original Spartan capital visibility exceeded the observed mask')
        for domain in ('bases', 'units'):
            expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': by_xy[row['x'], row['y']]}
                        for row in state[domain]}
            if state['native_entity_locations'][domain] != expected:
                raise ProtocolError('Original Spartan expansion actor or city positions lost their matching native tiles')
        if any(by_xy[row['x'], row['y']] & 2 for row in seen):
            raise ProtocolError('Original Spartan actor visibility exceeded the measured Gaian map scope')
        paint = state['capital_guard_presentation']
        wanted = {'mission-year': f'MISSION YEAR {year}', 'gaia-city': "GAIA'S LANDING",
                  'turn-complete': 'TURN COMPLETE', 'gaian-unit': 'COLONY POD'}
        if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
                or {key: value['label'] for key, value in paint['elements'].items()} != wanted):
            raise ProtocolError('Original Spartan expansion lost its measured Gaian map HUD')
    return points[-1]['state']


def normalize(points, fixture, events):
    final = check_world(points, fixture)
    expected = []
    for turn in range(START, END):
        stock = turn - 19
        expected.extend((prior.city_event('production-entry', turn, stock),
                         prior.city_event('production-return', turn, stock + 1, result=0)))
    expected.extend((prior.city_event('selection-entry', 67, 49),
                     prior.city_event('selection-return', 67, 49, selected=0)))
    if events != expected:
        raise ProtocolError('Original Spartan expansion native production or final Colony Pod selection differs')
    return {'events': events, 'capital_tile': CAPITAL, 'observed_production_turns': list(range(START, END)),
            'final_project': 0, 'final_stock': city(final)['resources']['minerals'], 'spartan_colony_pods': 0}
