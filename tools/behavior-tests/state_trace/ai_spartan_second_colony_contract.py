"""Validate original second Spartan Colony Pod production and same-turn regrowth."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_city_growth_contract as growth
from state_trace import ai_spartan_colony_continuation_contract as prior
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-second-colony.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-second-colony-contract.md'
PRIOR_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-colony-continuation.json'
PRIOR_CASE = 'gaian-original-spartan-colony-pod-continuation'
PROFILE = 'ai-spartan-second-colony-v1'
expansion = prior.expansion
YEARS = (2128, 2129, 2130, 2131)
PHASES = tuple(f'year-{year}' for year in YEARS)
TURN_WINDOW = (28, 29, 30)
BUILD_TURN, CAPITAL, CAPITAL_ID = 29, [32, 20], 'base:player:5:32:20:0'
SAMPLED = (
    (28, 25, 0, 16, [(12, [24, 8])]),
    (31, 30, 0, 16, [(12, [23, 7])]),
    (1, 5, 322, 17, [(11, [21, 7]), (15, [32, 22])]),
    (3, 10, 322, 16, [(11, [20, 6]), (15, [32, 24])]),
)
ORDINARY = ('second-production-entry', 'second-mineral-compare', 'second-production-return')
COMPLETED = (*ORDINARY[:2], 'second-mineral-debit-entry', 'second-allocation-entry', 'second-allocation-return',
             'second-production-return', 'second-growth-entry', 'second-growth-return')


def check_input(fixture):
    old, = read_json(prior.CASES)['cases']
    expected = dict(old['input']['fixture'], profile=PROFILE, watch_second_colony_turns=list(TURN_WINDOW))
    if fixture != expected:
        raise ProtocolError('Original second Spartan Colony Pod requires the unchanged accepted campaign input')


def check_paint(state):
    paint = state['spartan_second_colony_presentation']
    elements = paint['elements']
    labels = {'mission-year': f"MISSION YEAR {2100 + state['turn']}", 'turn-complete': 'TURN COMPLETE',
              'gaia-city': "GAIA'S LANDING", 'gaia-governor-project': '(GOV: COLONY POD)'}
    if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
            or {key: row['label'] for key, row in elements.items()} != labels
            or state['bases'][0]['project']['id'] != 0
            or state['capital_guard_native']['camera'] != {'zoom_factor': 0, 'target_tile': [19, 71]}
            or elements['gaia-city']['bounds'] != [488, 235, 569, 246]
            or elements['gaia-governor-project']['bounds'] != [479, 249, 575, 260]):
        raise ProtocolError('Original second Spartan Colony Pod missed the measured Gaian map presentation')


def check_locations(state, tiles, pods):
    by_tile = {tuple(row[1:3]): row[6] for row in tiles}
    positions = state['native_entity_locations']
    for domain in ('bases', 'units'):
        expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': by_tile[row['x'], row['y']]}
                    for row in state[domain]}
        if positions[domain] != expected:
            raise ProtocolError('Original second Spartan Colony Pod lost the observed native entity locations')
    actual = [u for u in state['units'] if u['owner'] == 'player:5' and u['prototype_id'] == 0]
    wanted = [{'id': f'unit-slot:{slot}', 'native_slot': slot, 'owner': 'player:5', 'x': x, 'y': y,
               'prototype_id': 0, 'prototype': 'colony-pod', 'home_base': CAPITAL_ID, 'home_native_slot': 4,
               'order_code': 0, 'movement_spent_thirds': 3, 'damage': 0} for slot, (x, y) in pods]
    if (actual != wanted or by_tile[tuple(CAPITAL)] != 32 or any(by_tile[tuple(tile)] & 2 for _, tile in pods)):
        raise ProtocolError('Original second Spartan Colony Pod changed either observed pod identity, home or visibility')


def check_world(points):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original second Spartan Colony Pod missed a scoped checkpoint')
    tiles = points[0]['state']['terrain']['tiles']
    for point, year, (minerals, nutrients, project, count, actors) in zip(points, YEARS, SAMPLED, strict=True):
        state = point['state']
        if (state['turn'] != year - 2100 or {row['id'] for row in state['players']} != expansion.ROSTER
                or set(state['research']) != expansion.ROSTER or set(state['ecology']['treasuries']) != expansion.ROSTER
                or {row['owner'] for row in state['bases']} != expansion.ROSTER or len(state['bases']) != 7
                or len(state['units']) != count or len(state['capital_guard_native']['relations']) != 56):
            raise ProtocolError('Original second Spartan Colony Pod missed a faction, city or active vehicle')
        city = expansion.city(state)
        name = 'colony-pod' if project == 0 else 'synthmetal-garrison'
        if ((city['native_slot'], [city['x'], city['y']], city['population'], city['worked_tile_mask'])
                != (4, CAPITAL, 3, 15) or city['resources'] != {'minerals': minerals, 'nutrients': nutrients}
                or city['project'] != {'id': project, 'name': name}
                or city['jobs'] != {'workers': 3, 'specialist_codes': []}):
            raise ProtocolError('Original second Spartan Colony Pod lost the settled population, resources or project')
        for slot, (queue, base) in enumerate(zip(state['unit_designs']['city_queues'], state['bases'], strict=True)):
            expected = {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]),
                        'tile': [base['x'], base['y']], 'project': base['project']['id'],
                        'minerals': base['resources']['minerals'], 'waiting': []}
            if queue != expected:
                raise ProtocolError('Original second Spartan Colony Pod omitted a faction production queue')
        tiles = expansion.recover_terrain(tiles, state['terrain'])
        check_locations(state, tiles, actors)
        check_paint(state)


def actor(slot, tile):
    return {'slot': slot, 'tile': tile, 'owner': 5, 'prototype_id': 0, 'home_native_slot': 4,
            'order_code': 0, 'movement_spent_thirds': 0, 'damage': 0}


def check_events(events):
    schedule = ((28, ORDINARY), (BUILD_TURN, COMPLETED), (30, ORDINARY))
    if [(row['turn'], row['kind']) for row in events] != [(turn, kind) for turn, names in schedule for kind in names]:
        raise ProtocolError('Original second Spartan Colony Pod lost ordered production, birth or growth edges')
    for row in events:
        state = row['resources']
        if ((row['owner'], row['base_slot'], row['x'], row['y']) != (5, 4, *CAPITAL)
                or set(state) != growth.BASE_FIELDS
                or (state['owner'], state['x'], state['y'], state['minerals_stored']) != (5, *CAPITAL, row['minerals'])):
            raise ProtocolError('Original second Spartan Colony Pod native event escaped Sparta Command')
    relevant = [(r['resources']['population'], r['resources']['nutrients_stored'], r['resources']['mask'],
                 r['minerals'], r['project_id']) for r in events]
    if relevant != [(3, 25, 15, 28, 0), (3, 25, 15, 31, 0), (3, 25, 15, 31, 0),
                    (3, 30, 15, 31, 0), (3, 30, 15, 34, 0), (3, 30, 15, 34, 0),
                    (3, 30, 15, 1, 0), (3, 30, 15, 1, 0), (2, 30, 7, 1, 322),
                    (2, 30, 7, 1, 322), (3, 5, 15, 1, 322),
                    (3, 5, 15, 1, 322), (3, 5, 15, 3, 322), (3, 5, 15, 3, 322)]:
        raise ProtocolError('Original second Spartan Colony Pod changed observed intermediate city resources or size')
    if ([r['required_minerals'] for r in events if 'required_minerals' in r] != [33, 33, 33, 22]
            or [r['result'] for r in events if r['kind'] == ORDINARY[-1]] != [0, 0, 0]):
        raise ProtocolError('Original second Spartan Colony Pod changed measured mineral thresholds or returns')
    first = actor(12, [23, 7])
    expected_first = [actor(12, [24, 8])] * 2 + [first] * 4 + [actor(11, [21, 7])] * 2
    if [r['first_pod'] for r in events if 'first_pod' in r] != expected_first:
        raise ProtocolError('Original second Spartan Colony Pod lost the separate first-pod readback')
    allocation, birth = events[6:8]
    new_actor = actor(17, CAPITAL)
    if (allocation['requested_design'], allocation['requested_tile'], allocation['unit_count'],
            birth['unit_count'], birth['new_actor']) != (0, CAPITAL, 17, 18, new_actor):
        raise ProtocolError('Original second Spartan Colony Pod lost the independently allocated actor')
    return {'first_pod_during_allocation': first, 'new_pod': new_actor}


def normalize(points, fixture, events):
    check_input(fixture)
    check_world(points)
    return {'events': events, **check_events(events), 'native_completion_turn': BUILD_TURN,
            'production_entry_population': 3, 'production_return_population': 2,
            'growth_return_population': 3}
