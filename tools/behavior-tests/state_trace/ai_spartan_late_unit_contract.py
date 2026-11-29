"""Validate actual original Synthmetal Garrison production and original action placement."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_city_growth_contract as growth
from state_trace import ai_spartan_second_colony_contract as prior
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-late-unit.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-late-unit-contract.md'
PRIOR_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-second-colony.json'
PRIOR_CASE = 'gaian-original-spartan-second-colony-pod'
PROFILE = 'ai-spartan-late-unit-v1'
expansion = prior.expansion
FIRST_TURN, BUILD_TURN, LAST_TURN = 37, 43, 44
CAPITAL, CAPITAL_ID = [32, 20], 'base:player:5:32:20:0'
YEARS = (2137, 2142, 2143, 2144, 2145)
PHASES = tuple(f'year-{year}' for year in YEARS)
SETTLED = ((3, 15, 40, 323, 17), (4, 25, 30, 323, 18), (4, 27, 36, 322, 17),
           (4, 7, 42, 323, 19), (4, 8, 48, 323, 20))
CITY_INPUTS = ((3, 40, 15, 17, 17), (4, 6, 17, 19, 19), (4, 12, 19, 21, 21), (4, 18, 21, 23, 23),
               (4, 24, 23, 25, 25), (4, 30, 25, 27, 27), (4, 36, 27, 29, 7), (4, 42, 7, 8, 8))
PRODUCTION = ('garrison-production-entry', 'garrison-mineral-compare', 'garrison-production-return')
BUILD = (*PRODUCTION[:2], 'garrison-mineral-debit-entry', 'garrison-allocation-entry',
         'garrison-allocation-return', PRODUCTION[-1])
ACTION = ('garrison-action-entry', 'garrison-action-return')


def check_input(fixture):
    previous, = read_json(prior.CASES)['cases']
    expected = dict(previous['input']['fixture'], profile=PROFILE, watch_spartan_garrison_turns=[FIRST_TURN, LAST_TURN])
    if fixture != expected:
        raise ProtocolError('Original Spartan Garrison requires the unchanged accepted original campaign')


def check_paint(state):
    paint = state['spartan_late_unit_presentation']
    elements = paint['elements']
    labels = {'mission-year': f"MISSION YEAR {2100 + state['turn']}", 'turn-complete': 'TURN COMPLETE',
              'gaia-city': "GAIA'S LANDING", 'gaia-governor-project': '(GOV: RECYCLING TANKS)'}
    if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
            or {key: row['label'] for key, row in elements.items()} != labels
            or state['bases'][0]['project']['id'] != -3
            or state['capital_guard_native']['camera'] != {'zoom_factor': 0, 'target_tile': [19, 71]}
            or elements['gaia-city']['bounds'] != [488, 235, 569, 246]
            or elements['gaia-governor-project']['bounds'] != [466, 249, 589, 260]):
        raise ProtocolError('Original Spartan Garrison missed its measured Gaian viewport geometry')


def check_actors(state, tiles):
    positions = state['native_entity_locations']
    visibility = {tuple(row[1:3]): row[6] for row in tiles}
    for domain in ('bases', 'units'):
        expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': visibility[row['x'], row['y']]}
                    for row in state[domain]}
        if positions[domain] != expected:
            raise ProtocolError('Original Spartan Garrison lost exact actor position correspondence')
    stack = [row for row in state['units'] if row['owner'] == 'player:5' and [row['x'], row['y']] == CAPITAL]
    designs = [(2, 320, 6)] + ([(18, 322, 3)] if state['turn'] > BUILD_TURN else [])
    if ([(row['native_slot'], row['prototype_id'], row['movement_spent_thirds']) for row in stack] != designs
            or any((row['home_base'], row['home_native_slot'], row['order_code'], row['damage'])
                   != (CAPITAL_ID, 4, 2, 0) for row in stack)
            or visibility[tuple(CAPITAL)] != 32):
        raise ProtocolError('Original Spartan Garrison changed its settled capital stack or visibility')
    armed = [row for row in state['units'] if row['owner'] == 'player:5' and row['prototype_id'] in (322, 323)]
    if armed != [row for row in stack if row['prototype_id'] == 322]:
        raise ProtocolError('Original Spartan Garrison changed the observed produced design or its position')


def check_world(points):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original Spartan Garrison missed a scoped year boundary')
    tiles = points[0]['state']['terrain']['tiles']
    for point, year, (size, stock, nutrients, project, count) in zip(points, YEARS, SETTLED, strict=True):
        state = point['state']
        if (state['turn'] != year - 2100 or {row['id'] for row in state['players']} != expansion.ROSTER
                or set(state['research']) != expansion.ROSTER or set(state['ecology']['treasuries']) != expansion.ROSTER
                or {row['owner'] for row in state['bases']} != expansion.ROSTER or len(state['bases']) != 7
                or len(state['units']) != count or len(state['capital_guard_native']['relations']) != 56):
            raise ProtocolError('Original Spartan Garrison missed a faction, location or actor')
        city = expansion.city(state)
        name = 'laser-squad' if project == 323 else 'synthmetal-garrison'
        if ((city['native_slot'], [city['x'], city['y']], city['population'], city['worked_tile_mask'])
                != (4, CAPITAL, size, (1 << (size + 1)) - 1)
                or city['project'] != {'id': project, 'name': name}
                or city['resources'] != {'minerals': stock, 'nutrients': nutrients}
                or city['jobs'] != {'workers': size, 'specialist_codes': []}):
            raise ProtocolError('Original Spartan Garrison changed the observed branch, resources or worked tiles')
        queues = state['unit_designs']['city_queues']
        for slot, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if queue != {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]),
                         'tile': [base['x'], base['y']], 'project': base['project']['id'],
                         'minerals': base['resources']['minerals'], 'waiting': []}:
                raise ProtocolError('Original Spartan Garrison lost a faction production queue')
        tiles = expansion.recover_terrain(tiles, state['terrain'])
        check_actors(state, tiles)
        check_paint(state)


def actor(order, spent):
    return {'slot': 18, 'owner': 5, 'prototype_id': 322, 'home_native_slot': 4, 'tile': CAPITAL,
            'order_code': order, 'movement_spent_thirds': spent, 'damage': 0}


def check_production(turn, rows, inputs):
    size, nutrients, stock, accrued, remaining = inputs
    names = BUILD if turn == BUILD_TURN else PRODUCTION
    project = 322 if turn == BUILD_TURN else 323
    minerals = [stock, accrued, accrued, remaining, remaining, remaining] if turn == BUILD_TURN else [stock, accrued, remaining]
    for row, minerals_seen in zip(rows, minerals, strict=True):
        raw = row['resources']
        current = 323 if row['kind'] == PRODUCTION[-1] else project
        mask = (1 << (size + 1)) - 1
        if ((row['owner'], row['base_slot'], row['x'], row['y'], row['project_id'], row['minerals'])
                != (5, 4, *CAPITAL, current, minerals_seen) or set(raw) != growth.BASE_FIELDS
                or (raw['owner'], raw['x'], raw['y'], raw['population'], raw['nutrients_stored'], raw['mask'],
                    raw['minerals_stored']) != (5, *CAPITAL, size, nutrients, mask, minerals_seen)):
            raise ProtocolError('Original Spartan Garrison lost the selected native city resources or active design')
    cost = 22 if turn == BUILD_TURN else 33
    if rows[1]['required_minerals'] != cost or rows[len(names) - 1]['result'] != 0:
        raise ProtocolError('Original Spartan Garrison lost the original mineral threshold or return')


def check_events(events):
    expected = [(turn, kind) for turn in range(FIRST_TURN, LAST_TURN + 1)
                for kind in ((BUILD + ACTION) if turn == BUILD_TURN else
                             (PRODUCTION + ACTION) if turn == LAST_TURN else PRODUCTION)]
    if [(row['turn'], row['kind']) for row in events] != expected:
        raise ProtocolError('Original Spartan Garrison lost its exact production and actor action sequence')
    for turn, inputs in zip(range(FIRST_TURN, LAST_TURN + 1), CITY_INPUTS, strict=True):
        rows = [row for row in events if row['turn'] == turn and row['kind'] not in ACTION]
        check_production(turn, rows, inputs)
    _, _, debit, request, created, *_ = [row for row in events if row['turn'] == BUILD_TURN]
    if (debit['required_minerals'], request['requested_design'], request['requested_tile'], request['unit_count'],
            created['unit_count'], created['born']) != (22, 322, CAPITAL, 18, 19, actor(0, 0)):
        raise ProtocolError('Original Spartan Garrison lost its actual mineral debit and separate native actor birth')
    actions = [row for row in events if row['kind'] in ACTION]
    for entry, returned in zip(actions[::2], actions[1::2], strict=True):
        order = 24 if entry['turn'] == BUILD_TURN else 2
        if ((entry['active'], returned['active'], entry['base_count'], returned['base_count'],
             entry['unit_count'], returned['unit_count'], entry['addressed_slot'], returned['result'],
             entry['actor'], returned['actor']) != (5, 5, 7, 7, 19, 19, 18, 1, actor(order, 0), actor(2, 3))):
            raise ProtocolError('Original Spartan Garrison lost the two actual stationary native actions')
    return created['born']


def normalize(points, fixture, events):
    check_input(fixture)
    check_world(points)
    return {'events': events, 'created_actor': check_events(events), 'native_completion_turn': BUILD_TURN,
            'settled_tile': CAPITAL, 'settled_order_code': 2}
