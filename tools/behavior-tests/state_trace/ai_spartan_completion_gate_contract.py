"""Verify the observed original Spartan Colony Pod deferral paths."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_spartan_colony_population_contract as prior


SOURCE = Path(__file__).resolve()
STOCK_CASES = SOURCE.parent / 'cases/ai-spartan-completion-gate-stock.json'
POPULATION_CASES = SOURCE.parent / 'cases/ai-spartan-completion-gate-population.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-completion-gate-contract.md'
POPULATION_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-colony-population.json'
POPULATION_CASE = 'gaian-original-spartan-colony-pod-population-input'
PROFILE = 'ai-spartan-completion-gate-v1'
STOCK, POPULATION = 'stock', 'population'
CASE_FILES = {STOCK: STOCK_CASES, POPULATION: POPULATION_CASES}
STOCK_PHASES = ('stock-2168', 'resolved-2169', 'resolved-2170')
PHASES = {STOCK: STOCK_PHASES, POPULATION: prior.PHASES}
OPENING = ('yield-entry', 'yield-return', 'production-entry', 'gate-nutrient-test')
CLOSING = ('gate-early-exit', 'gate-shared-epilogue', 'production-return', 'growth-entry', 'growth-return')
SUFFICIENT = ('production-mineral-compare', 'gate-mineral-branch', 'gate-design-byte-test', 'gate-population-test',
              'gate-faction-word-test', 'gate-human-owner-test', 'gate-difficulty-test', 'gate-size-one-ai-path')


def check_input(fixture):
    source, = read_json(prior.CASES)['cases']
    route = fixture.get('route')
    if route not in CASE_FILES:
        raise ProtocolError('Original Spartan production gate requires a declared reference route')
    input_ = dict(source['input']['fixture'], profile=PROFILE, route=route)
    if route == STOCK:
        del input_['population_input']
    if fixture != input_:
        raise ProtocolError('Original Spartan production gate scenario differs from the frozen opening inputs')
    return route


def check_stock_world(points):
    baseline = points[0]['state']['terrain']['tiles']
    for index, point in enumerate(points):
        state = point['state']
        city = prior.stock.city(state)
        if (state['turn'], city['native_slot'], [city['x'], city['y']], city['population'],
                city['project']['id'], city['resources'], city['worked_tile_mask'], state['native_editor_flags']) != (
                    68 + index, 4, prior.CAPITAL, 1, 0, {'minerals': 49 + index, 'nutrients': 0}, 1, prior.EDITOR_FLAGS):
            raise ProtocolError('Original Spartan stock gate changed the observed city or project')
        if ({row['id'] for row in state['players']} != prior.stock.ROSTER or set(state['research']) != prior.stock.ROSTER
                or set(state['ecology']['treasuries']) != prior.stock.ROSTER or len(state['bases']) != 7
                or len(state['unit_designs']['city_queues']) != 7 or len(state['capital_guard_native']['relations']) != 56
                or len(state['units']) != (15 if index < 2 else 16)):
            raise ProtocolError('Original Spartan stock gate missed an observed faction, actor or queue')
        queues = state['unit_designs']['city_queues']
        for slot, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if queue != {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]), 'tile': [base['x'], base['y']],
                         'project': base['project']['id'], 'minerals': base['resources']['minerals'], 'waiting': []}:
                raise ProtocolError('Original Spartan stock gate lost an observed city queue')
        spartan = [row for row in state['units'] if row['owner'] == 'player:5']
        if [(row['native_slot'], row['prototype_id'], [row['x'], row['y']]) for row in spartan] != [
                (2, 320, [13, 37]), (6, 320, prior.CAPITAL)]:
            raise ProtocolError('Original Spartan stock gate changed its observed two Scout actors')
        tiles = prior.stock.recover_terrain(baseline, state['terrain'])
        visibility = {tuple(row[1:3]): row[6] for row in tiles}
        if visibility[tuple(prior.CAPITAL)] != 32 or any(visibility[row['x'], row['y']] & 2 for row in spartan):
            raise ProtocolError('Original Spartan stock gate changed the observed Gaian visibility boundary')
        for domain in ('bases', 'units'):
            expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': visibility[row['x'], row['y']]}
                        for row in state[domain]}
            if state['native_entity_locations'][domain] != expected:
                raise ProtocolError('Original Spartan stock gate lost actor location and map correspondence')
        prior.check_paint(state, point['id'])


def check_events(route, events):
    kinds = []
    for turn in (68, 69):
        suffix = () if (route, turn) == (POPULATION, 68) else SUFFICIENT
        kinds.extend((turn, name) for name in OPENING + suffix + CLOSING)
    if [(row['turn'], row['kind']) for row in events] != kinds:
        raise ProtocolError('Original Spartan production gate lost its exact observed execution order')
    projections = []
    for turn in (68, 69):
        rows = {row['kind']: row for row in events if row['turn'] == turn}
        before = 49 + int(route == STOCK and turn == 69)
        negative = route == POPULATION and turn == 68
        after = before + int(not negative)
        expected_route = 'negative-nutrients' if negative else 'size-one-ai'
        for row in rows.values():
            raw = row['resources']
            if ((row['owner'], row['base_slot'], row['x'], row['y'], row['project_id'])
                    != (5, prior.BASE_SLOT, *prior.CAPITAL, 0) or set(raw) != prior.growth.BASE_FIELDS
                    or (raw['owner'], raw['x'], raw['y'], raw['minerals_stored'], raw['mask'])
                    != (5, *prior.CAPITAL, row['minerals'], 1)):
                raise ProtocolError('Original Spartan production gate escaped the selected base, project or resources')
        nutrient = rows['gate-nutrient-test']
        if ((nutrient['minerals'], nutrient['resources']['nutrients_stored'], nutrient['below_zero'])
                != (before, -1 if negative else 0, negative)):
            raise ProtocolError('Original Spartan production gate lost its native stored-nutrient operand')
        if ((rows['production-entry']['minerals'], rows['production-return']['minerals'],
             rows['production-return']['result'], rows['gate-early-exit']['route'], rows['gate-shared-epilogue']['route'])
                != (before, after, 0, expected_route, expected_route)
                or any(rows[k]['minerals'] != after for k in ('gate-early-exit', 'gate-shared-epilogue'))):
            raise ProtocolError('Original Spartan production gate lost its paired zero return and mineral stock')
        projection = {'turn': turn, 'exit': expected_route, 'minerals_entry': before, 'minerals_return': after}
        if not negative:
            check_size_one_operands(rows, after)
            projection['mineral_comparison'] = {'stored': after, 'required': 33}
        projections.append(projection)
    if route == POPULATION:
        prior.check_events([row for row in events if not row['kind'].startswith('gate-')])
    return projections


def check_size_one_operands(rows, stock):
    comparison, branch = rows['production-mineral-compare'], rows['gate-mineral-branch']
    if ((comparison['minerals'], comparison['required_minerals'], branch['minerals'], branch['required_minerals'],
         branch['enough_minerals']) != (stock, 33, stock, 33, True)):
        raise ProtocolError('Original Spartan mineral-eligible branch changed its compared operands')
    observed = {
        'gate-design-byte-test': {'design_name': 'Colony Pod', 'design_byte': 8, 'equal_to_eight': True},
        'gate-population-test': {'equal_to_one': True},
        'gate-faction-word-test': {'faction_word': 3, 'greater_than_one': True},
        'gate-human-owner-test': {'human': False, 'human_mask': 2},
        'gate-difficulty-test': {'difficulty_code': 0, 'greater_than_three': False},
    }
    for kind, fields in observed.items():
        row = rows[kind]
        if ({key: row[key] for key in fields} != fields or row['resources']['population'] != 1
                or row['minerals'] != stock):
            raise ProtocolError('Original Spartan size-one exit differs from its measured native operand sequence')


def normalize(points, fixture, events, receipt=None):
    route = check_input(fixture)
    if [point['id'] for point in points] != list(PHASES[route]):
        raise ProtocolError('Original Spartan production gate missed its declared checkpoints')
    if route == STOCK:
        check_stock_world(points)
        if receipt is not None:
            raise ProtocolError('Original Spartan stock gate introduced a fixture mutation')
    else:
        prior.check_world(points)
        if receipt != dict(prior.INPUT, editor_cancelled_exact=True, guarded_bytes=prior.FOOTPRINT):
            raise ProtocolError('Original Spartan gate changed its previously accepted one-byte input')
    result = {'events': events, 'production_paths': check_events(route, events), 'capital_tile': prior.CAPITAL,
              'spartan_colony_pods': 0}
    if receipt:
        result['fixture_receipt'] = receipt
    return result
