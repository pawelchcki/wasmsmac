"""Validate an observed original Spartan Colony Pod birth and later tile positions."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_city_growth_contract as growth
from state_trace import ai_spartan_expansion_contract as expansion
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-colony-completion.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-colony-completion-contract.md'
PRIOR_CASES = SOURCE.parent / 'cases/ai-rival-pods.json'
PRIOR_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-rival-pods.json'
PRIOR_CASE = 'gaian-citizen-farm-resource-rival-pods'
PROFILE = 'ai-spartan-colony-completion-v1'
FIRST, LAST, BUILD = 13, 20, 18
CAPITAL, BASE_SLOT, POD_SLOT = [32, 20], 4, 18
YEARS = (2101, 2109, 2114, 2117, 2118, 2119, 2120, 2121)
PHASES = ('first-city', *(f'year-{year}' for year in YEARS[1:]))
SETTLED = (
    (1, 5, 0, 2, 3, 7), (2, 4, 4, 0, 7, 11), (2, 19, 24, 0, 7, 15), (3, 28, 5, 0, 15, 16),
    (3, 31, 10, 0, 15, 17), (2, 1, 14, 0, 7, 20), (2, 4, 18, 0, 7, 20), (2, 7, 22, 0, 7, 20),
)
POD_POSITIONS = {19: ([32, 18], 32), 20: ([32, 16], 32), 21: ([32, 14], 96)}
CAPITAL_ID, POD_ID = 'base:player:5:32:20:0', 'unit-slot:18'
TRIPLE = ('production-entry', 'production-mineral-compare', 'production-return')
BUILD_EDGES = (*TRIPLE[:2], 'production-mineral-debit-entry', 'allocation-entry', 'allocation-return',
               'selection-entry', 'selection-return', TRIPLE[-1], 'selection-entry', 'selection-return')


def check_input(fixture):
    old, = read_json(PRIOR_CASES)['cases']
    expected = dict(old['input']['fixture'], profile=PROFILE, watch_spartan_turns=[FIRST, LAST])
    if fixture != expected:
        raise ProtocolError('Original Spartan completion requires exactly the previously verified farm-resource opening')


def check_map_paint(state):
    turn = state['turn']
    value = state['spartan_colony_completion_presentation']
    labels = {'mission-year': f'MISSION YEAR {2100 + turn}', 'turn-complete': 'TURN COMPLETE',
              'gaia-city': "GAIA'S LANDING"}
    camera = [19, 67] if turn == 1 else [19, 71]
    if turn != 1:
        labels['gaia-governor-project'] = '(GOV: COLONY POD)'
    if ((value['space'], value['size']) != (VIEWPORT_SPACE, [1024, 768])
            or {k: row['label'] for k, row in value['elements'].items()} != labels
            or state['capital_guard_native']['camera'] != {'zoom_factor': 0, 'target_tile': camera}):
        raise ProtocolError('Original Spartan completion lost its sampled Gaian map layout')
    city = value['elements']['gaia-city']
    if city['bounds'] != ([488, 331, 569, 342] if turn == 1 else [488, 235, 569, 246]):
        raise ProtocolError('Original Spartan completion lost actual Gaian city glyph placement')


def check_actors(state, tiles):
    by_tile = {tuple(row[1:3]): row[6] for row in tiles}
    positions = state['native_entity_locations']
    for collection in ('bases', 'units'):
        expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': by_tile[row['x'], row['y']]}
                    for row in state[collection]}
        if positions[collection] != expected:
            raise ProtocolError('Original Spartan completion lost actor or city location correspondence')
    if positions['bases'][CAPITAL_ID] != {'tile': CAPITAL, 'visibility_mask': 32}:
        raise ProtocolError('Original Spartan completion changed the observed capital visibility')
    spartan = [row for row in state['units'] if row['owner'] == 'player:5' and row['prototype_id'] == 0]
    if state['turn'] not in POD_POSITIONS:
        if spartan:
            raise ProtocolError('Original Spartan Colony Pod appeared before the watched allocation')
        return
    tile, mask = POD_POSITIONS[state['turn']]
    wanted = {'id': POD_ID, 'native_slot': POD_SLOT, 'owner': 'player:5', 'x': tile[0], 'y': tile[1],
              'prototype_id': 0, 'prototype': 'colony-pod', 'home_base': CAPITAL_ID, 'home_native_slot': BASE_SLOT,
              'order_code': 0, 'damage': 0, 'movement_spent_thirds': 3}
    if spartan != [wanted] or positions['units'][POD_ID] != {'tile': tile, 'visibility_mask': mask}:
        raise ProtocolError('Original Spartan Colony Pod lost its identity, home, movement or visibility')


def check_world(points):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original Spartan completion missed an observed calendar checkpoint')
    baseline = points[0]['state']['terrain']['tiles']
    for point, year, expected in zip(points, YEARS, SETTLED, strict=True):
        state = point['state']
        if (state['turn'] != year - 2100 or {row['id'] for row in state['players']} != expansion.ROSTER
                or set(state['research']) != expansion.ROSTER or set(state['ecology']['treasuries']) != expansion.ROSTER
                or {row['owner'] for row in state['bases']} != expansion.ROSTER or len(state['bases']) != 7
                or len(state['capital_guard_native']['relations']) != 56):
            raise ProtocolError('Original Spartan completion missed a faction, city or directed relation')
        city = expansion.city(state)
        observed = (city['population'], city['resources']['minerals'], city['resources']['nutrients'],
                    city['project']['id'], city['worked_tile_mask'], len(state['units']))
        if ((city['native_slot'], [city['x'], city['y']]) != (BASE_SLOT, CAPITAL) or observed != expected
                or city['jobs'] != {'workers': city['population'], 'specialist_codes': []}):
            raise ProtocolError('Original Spartan completion differs from the observed capital and actor counts')
        queues = state['unit_designs']['city_queues']
        for slot, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if queue != {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]),
                         'tile': [base['x'], base['y']], 'project': base['project']['id'],
                         'minerals': base['resources']['minerals'], 'waiting': []}:
                raise ProtocolError('Original Spartan completion lost a faction production queue')
        check_actors(state, expansion.recover_terrain(baseline, state['terrain']))
        check_map_paint(state)


def check_events(events):
    expected = [(turn, name) for turn in range(FIRST, LAST + 1) for name in (BUILD_EDGES if turn == BUILD else TRIPLE)]
    if [(row['turn'], row['kind']) for row in events] != expected:
        raise ProtocolError('Original Spartan completion differs from actual call, debit, allocation or selection order')
    for row in events:
        raw = row['resources']
        if ((row['owner'], row['base_slot'], row['x'], row['y'], row['project_id']) != (5, BASE_SLOT, *CAPITAL, 0)
                or set(raw) != growth.BASE_FIELDS
                or (raw['owner'], raw['x'], raw['y'], raw['minerals_stored']) != (5, *CAPITAL, row['minerals'])):
            raise ProtocolError('Original Spartan completion event escaped its exact owner, capital or project')
    operand = [(row['minerals'], row['required_minerals']) for row in events if row['kind'] == TRIPLE[1]]
    if operand != [(19, 33), (22, 30), (25, 33), (28, 33), (31, 33), (34, 33), (4, 33), (7, 33)]:
        raise ProtocolError('Original Spartan completion changed the measured mineral comparisons')
    target = [row for row in events if row['turn'] == BUILD]
    before, compare, debit, start, created, choose, chose, returned, _, again = target
    if ([row['minerals'] for row in target] != [31, 34, 34, 1, 1, 1, 1, 1, 1, 1]
            or debit['required_minerals'] != compare['required_minerals']
            or (start['unit_count'], created['unit_count'], start['prototype']) != (18, 19, 0)
            or created['actor'] != {'slot': POD_SLOT, 'owner': 5, 'tile': CAPITAL,
                                    'prototype': 0, 'home': BASE_SLOT, 'movement_spent': 0}
            or (chose['selected'], returned['result'], again['selected']) != (0, 0, 0)):
        raise ProtocolError('Original Spartan completion lost the actual 33-mineral debit or allocated Colony Pod')
    resource_steps = [(row['resources']['population'], row['resources']['mask'], row['resources']['nutrients_stored'])
                      for row in (before, start, created, choose, chose, returned, again)]
    if resource_steps != [(3, 15, 10)] * 3 + [(2, 15, 10), (2, 7, 10), (2, 7, 10), (2, 7, 14)]:
        raise ProtocolError('Original Spartan completion lost intermediate population, worked mask or nutrients')
    if [row['result'] for row in events if row['kind'] == TRIPLE[-1]] != [0] * 8:
        raise ProtocolError('Original Spartan completion changed the observed production returns')
    return created['actor']


def normalize(points, fixture, events):
    check_input(fixture)
    check_world(points)
    return {'events': events, 'created_actor': check_events(events), 'capital_tile': CAPITAL,
            'native_completion_turn': BUILD, 'settled_pod_tiles': {str(turn): tile for turn, (tile, _) in POD_POSITIONS.items()}}
