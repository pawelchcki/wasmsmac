"""Validate original Hive energy convoy selection and the following upkeep."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_crawler_minerals_contract as minerals
from state_trace import ai_rival_infrastructure_contract as infrastructure
from state_trace import ai_supply_crawler_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-crawler-energy.json'
DOCUMENT = SOURCE.parent / 'ai-crawler-energy-contract.md'
PROFILE = 'ai-crawler-energy-v1'
SOLAR = infrastructure.SOLAR
TARGET = prior.PATH[-1]
ENERGY_BONUS, ENERGY_SELECTOR = 0x10000, 2
RESOURCE_INPUT = {'turn': 3, 'tile': TARGET, 'before_items': 0x20108402, 'after_items': 0x00118442}
CHECKPOINTS = minerals.CHECKPOINTS
ENERGY_FIELDS = ('energy_intake', 'energy_intake_2', 'energy_surplus', 'economy_total', 'psych_total', 'labs_total')
EXPECTED_ENERGY = {
    1: (2, 2, 2, 1, 0, 1, 10, -1, 0),
    2: (1, 1, 1, 1, 0, 0, 10, -1, 0),
    3: (1, 1, 1, 0, 0, 1, 11, -1, 0),
    4: (1, 1, 1, 0, 0, 1, 11, 3, 1),
    5: (1, 4, 4, 2, 0, 2, 13, 3, 3),
}


def check_input(fixture):
    reference = [case['input']['fixture'] for case in read_json(prior.CASES)['cases']
                 if case['input']['fixture']['initial_home_slot'] == prior.BASE]
    expected, = reference
    if fixture != dict(expected, kind='original-home-crawler-on-declared-energy-tile',
                       profile=PROFILE, resource_input=RESOURCE_INPUT):
        raise ProtocolError('Original energy Crawler case lost its frozen source, home slot or terrain input')


def check_fixture(arrived, prepared):
    expected = deepcopy(arrived)
    tile = expected['terrain']['route_tiles'][-1]
    if tile[1:3] != TARGET or tile[9] != RESOURCE_INPUT['before_items']:
        raise ProtocolError('Original energy Crawler did not arrive on its verified nutrient tile')
    tile[9] = RESOURCE_INPUT['after_items']
    if prepared != expected:
        raise ProtocolError('Original energy Crawler fixture changed unrelated terrain, units or resources')


def base_account(state):
    year = state['turn']
    base = state['hive_resources']
    world_base = state['bases'][prior.BASE]
    research = state['research']['player:2']
    treasury = state['diplomacy']['relationships']['player:2']['energy']
    observed = tuple(base[key] for key in ENERGY_FIELDS) + (treasury, research['target_id'], research['accumulated'])
    minerals_stored = 5 + (year - 1) * 3
    nutrients_stored = (year - 1) * 3
    if (observed != EXPECTED_ENERGY[year]
            or (base['x'], base['y'], base['owner'], base['population'], base['mask']) != (1, 3, 2, 1, 3)
            or research['owned_tech_ids'] != [43, 46]
            or (base['mineral_intake'], base['mineral_intake_2'], base['mineral_surplus'], base['minerals_stored'])
                != (3, 3, 3, minerals_stored)
            or (base['nutrient_intake'], base['nutrient_intake_2'], base['nutrient_surplus'], base['nutrients_stored'])
                != (5, 5, 3, nutrients_stored)
            or (world_base['native_slot'], world_base['owner'], world_base['resources'])
                != (prior.BASE, 'player:2', {'minerals': minerals_stored, 'nutrients': nutrients_stored})):
        raise ProtocolError('Original energy Crawler’s capital intake, research or treasury differs')
    return dict(zip(ENERGY_FIELDS + ('treasury', 'research_target', 'research_accumulated'), observed, strict=True))


def check_energy_world(state, year):
    units, bases = state['units'], state['bases']
    if ({row['id'] for row in state['players']} != prior.ROSTER or set(state['research']) != prior.ROSTER
            or {unit['owner'] for unit in units} != prior.ROSTER or {city['owner'] for city in bases} != prior.ROSTER
            or set(state['diplomacy']['relationships']) != prior.ROSTER or len(units) != 8 or len(bases) != 7
            or state['turn'] != year or state['design'] != prior.DESIGN or state['terrain']['tile_count'] != 1600):
        raise ProtocolError('Original energy Crawler lost its stock design or a faction from its world')
    crawler = units[prior.CRAWLER]
    if ((crawler['native_slot'], crawler['owner'], crawler['prototype_id'], [crawler['x'], crawler['y']],
         crawler['order_code'], crawler['damage'], crawler['movement_spent_thirds'], crawler['home_native_slot'], crawler['home_base'])
        != (prior.CRAWLER, 'player:2', 5, TARGET, 3, 0, 3, prior.BASE, prior.HIVE_HOME)
        or state['crawler_order'] != {'order_words': TARGET, 'adjacent_order_bytes': [0, 0], 'work': 0}):
        raise ProtocolError('Original energy Crawler changed its native position, convoy order or home')
    tiles = state['terrain']['route_tiles']
    if ([row[1:3] for row in tiles] != prior.PATH
            or (tiles[-1][3] >> 5, tiles[-1][4], tiles[-1][7], tiles[-1][8], tiles[-1][9])
                != (3, 64, 2, 2, RESOURCE_INPUT['after_items'])):
        raise ProtocolError('Original energy Crawler moved away from its measured Solar Collector')
    prior.check_presentation(state)


def selector_trace(events):
    original_shape = deepcopy(events)
    samples = []
    for index, row in enumerate(original_shape):
        if 'actor' in row:
            samples.append((index, row['actor'].pop('convoy_selector')))
    prior.check_events(original_shape, prior.BASE)
    first = next((i for i, value in samples if value == ENERGY_SELECTOR), None)
    if (first != 40
            or any(value != (ENERGY_SELECTOR if index >= first else 0) for index, value in samples)):
        raise ProtocolError('Original energy Crawler did not select verified energy at its assignment return')
    return first


def normalize(points, fixture, events, solar):
    check_input(fixture)
    if [row['id'] for row in points] != list(CHECKPOINTS) or solar != SOLAR:
        raise ProtocolError('Original energy Crawler route lost a checkpoint or native Solar Collector definition')
    states = {row['id']: row['state'] for row in points}
    prior.check_fixture(states['held'], states['prepared'], prior.BASE)
    check_fixture(states['year-3'], states['resource-prepared'])
    energy = {}
    for name, state in states.items():
        year = CHECKPOINTS[name]
        if name in ('held', 'prepared', 'year-2', 'year-3'):
            prior.check_world(state, name, -1 if name == 'held' else prior.BASE)
        elif year >= 4:
            check_energy_world(state, year)
        if state['convoy_resource'] != {'selector': ENERGY_SELECTOR if year >= 4 else 0}:
            raise ProtocolError('Original energy Crawler settled with a different native resource selector')
        energy[name] = base_account(state)
    first = selector_trace(events)
    return {'crawler_slot': prior.CRAWLER, 'home_slot': prior.BASE, 'resource_site': TARGET,
            'solar': solar, 'order_write_index': 39, 'first_energy_selector_sample': first,
            'energy_selector': ENERGY_SELECTOR, 'hive_energy': energy, 'events': events}
