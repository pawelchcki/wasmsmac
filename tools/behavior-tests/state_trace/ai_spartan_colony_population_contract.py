"""Validate the original population-only Spartan Colony Pod observation."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_city_growth_contract as growth
from state_trace import ai_spartan_expansion_contract as stock
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-colony-population.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-colony-population-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-expansion.json'
PREFIX_CASE = 'gaian-original-spartan-colony-pod-stock-boundary'
PROFILE = 'ai-spartan-colony-population-v1'
BASE_TURN, BASE_SLOT = 68, 4
CAPITAL = stock.CAPITAL
PHASES = ('stock-2168', 'editor-warning', 'editor-cancelled', 'population-input', 'resolved-2169', 'resolved-2170')
TURNS = (68, 68, 68, 68, 69, 70)
FOOTPRINT = {'bases': 2156, 'actors': 780, 'factions': 67168, 'designs': 26624, 'terrain': 70400,
             'technologies': 89, 'editor-flags': 4, 'game-rng': 4}
INPUT = {'base_slot': BASE_SLOT, 'native_byte_offset': 6, 'before': 1, 'after': 2}
EDITOR_FLAGS = {'raw': 2, 'active': False, 'used': False}


def check_input(fixture):
    prior, = read_json(stock.CASES)['cases']
    expected = dict(prior['input']['fixture'], profile=PROFILE, population_input=INPUT, continuation_turns=2)
    if fixture != expected:
        raise ProtocolError('Original Spartan population requires exactly its declared stock prefix and byte input')


def comparable(state):
    return {key: val for key, val in state.items()
            if key not in {'terrain', 'editor_warning_presentation', 'capital_guard_presentation'}}


def check_paint(state, phase):
    if phase == 'editor-warning':
        paint = state['editor_warning_presentation']
        controls = {row['id']: row for row in paint['elements']}
        expected = {'editor-warning', 'editor-title', 'warning-line-0', 'warning-line-1', 'editor-no',
                    'editor-no-label', 'editor-yes', 'editor-yes-label', 'editor-ok', 'editor-ok-label'}
        if (set(controls) != expected or controls['editor-no'].get('selected') is not True
                or controls['editor-yes'].get('selected') is not False
                or controls['editor-ok']['bounds'] != [212, 392, 809, 412]
                or 'capital_guard_presentation' in state):
            raise ProtocolError('Original editor warning lost an option, selection or its measured confirmation')
    else:
        paint = state['capital_guard_presentation']
        labels = {key: value['label'] for key, value in paint['elements'].items()}
        expected = {'mission-year': f"MISSION YEAR {2100 + state['turn']}", 'gaia-city': "GAIA'S LANDING",
                    'turn-complete': 'TURN COMPLETE', 'gaian-unit': 'COLONY POD'}
        if labels != expected or 'editor_warning_presentation' in state:
            raise ProtocolError('Original Spartan population lost its measured Gaian map HUD')
    if (paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768]):
        raise ProtocolError('Original Spartan population changed the measured viewport space')


def check_world(points):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original Spartan population omitted a declared checkpoint')
    states = [point['state'] for point in points]
    baseline = states[0]['terrain']['tiles']
    for phase, turn, state in zip(PHASES, TURNS, states, strict=True):
        pop = 2 if phase == 'population-input' else 1
        minerals = 50 if turn == 70 else 49
        if (state['turn'] != turn or {row['id'] for row in state['players']} != stock.ROSTER
                or set(state['research']) != stock.ROSTER or set(state['ecology']['treasuries']) != stock.ROSTER
                or {row['owner'] for row in state['bases']} != stock.ROSTER or len(state['bases']) != 7
                or len(state['units']) != (16 if turn == 70 else 15)
                or len(state['capital_guard_native']['relations']) != 56 or state['native_editor_flags'] != EDITOR_FLAGS):
            raise ProtocolError('Original Spartan population missed a faction or settled actor')
        capital = stock.city(state)
        if ((capital['native_slot'], [capital['x'], capital['y']], capital['population'], capital['project']['id'])
                != (BASE_SLOT, CAPITAL, pop, 0) or capital['resources'] != {'minerals': minerals, 'nutrients': 0}
                or capital['jobs'] != {'workers': pop - 1, 'specialist_codes': [1]} or capital['worked_tile_mask'] != 1):
            raise ProtocolError('Original Spartan population changed the documented city or queue')
        resources = state['spartan_resources']
        if (set(resources) != growth.BASE_FIELDS or
                (resources['x'], resources['y'], resources['owner'], resources['population'], resources['mask'],
                 resources['specialists'], resources['minerals_stored'], resources['nutrients_stored'])
                != (*CAPITAL, 5, pop, 1, 1, minerals, 0)):
            raise ProtocolError('Original Spartan resource bytes disagree with the corresponding world')
        queues = state['unit_designs']['city_queues']
        for slot, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if queue != {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]), 'tile': [base['x'], base['y']],
                         'project': base['project']['id'], 'minerals': base['resources']['minerals'], 'waiting': []}:
                raise ProtocolError('Original Spartan population omitted a faction production queue')
        units = [row for row in state['units'] if row['owner'] == 'player:5']
        if [(row['native_slot'], row['prototype_id'], [row['x'], row['y']]) for row in units] != [
                (2, 320, [13, 37]), (6, 320, CAPITAL)]:
            raise ProtocolError('Original Spartan population unexpectedly changed its two Scout actors')
        tiles = stock.recover_terrain(baseline, state['terrain'])
        visibility = {tuple(row[1:3]): row[6] for row in tiles}
        if visibility[tuple(CAPITAL)] != 32 or any(visibility[row['x'], row['y']] & 2 for row in units):
            raise ProtocolError('Original Spartan population changed whose map could show its capital or actors')
        for domain in ('bases', 'units'):
            wanted = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': visibility[row['x'], row['y']]}
                      for row in state[domain]}
            if state['native_entity_locations'][domain] != wanted:
                raise ProtocolError('Original Spartan population lost native actor or city position correspondence')
        check_paint(state, phase)
    if any(state['terrain']['census_sha256'] != states[0]['terrain']['census_sha256'] for state in states[1:4]):
        raise ProtocolError('Original editor or population input changed a guarded terrain row')
    if any(comparable(state) != comparable(states[0]) for state in states[1:3]):
        raise ProtocolError('Original editor warning did not retain the stock world through closing')
    if any(state['capital_guard_presentation'] != states[0]['capital_guard_presentation'] for state in states[2:4]):
        raise ProtocolError('Original editor cancellation or fixture changed the measured Gaian map')
    expected = deepcopy(comparable(states[0]))
    expected['bases'][BASE_SLOT]['population'] = 2
    expected['bases'][BASE_SLOT]['jobs']['workers'] = 1
    expected['spartan_resources']['population'] = 2
    if comparable(states[3]) != expected:
        raise ProtocolError('Original Spartan fixture contained more than population and its derived worker count')


def check_events(events):
    first = ('yield-entry', 'yield-return', 'production-entry', 'production-return', 'growth-entry', 'growth-return')
    second = first[:3] + ('production-mineral-compare',) + first[3:]
    if [(row['turn'], row['kind']) for row in events] != ([(68, kind) for kind in first]
                                                         + [(69, kind) for kind in second]):
        raise ProtocolError('Original Spartan upkeep did not preserve its observed call and return order')
    expected_resources = [
        (2, 1, 0, 2, 0, 49),
        (2, 2, 0, 2, 0, 49),
        (2, 2, -1, 4, -2, 49),
        (2, 2, -1, 4, -2, 49),
        (2, 2, -1, 4, -2, 49),
        (1, 2, -2, 4, -2, 49),
        *[(1, 1, 0, 2, 0, 49)] * 3,
        *[(1, 1, 0, 2, 0, 50)] * 4,
    ]
    transition = ('population', 'specialists', 'nutrients_stored', 'nutrient_consumption', 'nutrient_surplus',
                  'minerals_stored')
    for row, expected in zip(events, expected_resources, strict=True):
        raw = row['resources']
        if ((row['owner'], row['base_slot'], row['x'], row['y'], row['project_id'])
                != (5, BASE_SLOT, *CAPITAL, 0) or set(raw) != growth.BASE_FIELDS
                or (raw['owner'], raw['x'], raw['y'], raw['minerals_stored'], raw['mask']) != (5, *CAPITAL, row['minerals'], 1)):
            raise ProtocolError('Original Spartan native event escaped its exact base, project or resource scope')
        if tuple(raw[key] for key in transition) != expected:
            raise ProtocolError('Original Spartan native upkeep differs from the observed size and resource transitions')
    if (events[3]['result'], events[10]['result'], events[9]['required_minerals']) != (0, 0, 33):
        raise ProtocolError('Original Spartan production changed its native return or mineral comparison')


def normalize(points, fixture, events, receipt):
    check_input(fixture)
    check_world(points)
    check_events(events)
    if receipt != dict(INPUT, editor_cancelled_exact=True, guarded_bytes=FOOTPRINT):
        raise ProtocolError('Original Spartan population lost its complete byte-scope receipt')
    return {'events': events, 'fixture_receipt': receipt, 'capital_tile': CAPITAL,
            'observed_settled_population': [1, 1], 'observed_mineral_stock': [49, 50],
            'final_project': 0, 'spartan_colony_pods': 0}
