"""Validate the original Crawler’s continued orders after an energy bonus loss."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_crawler_energy_contract as energy
from state_trace import ai_supply_crawler_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-crawler-resource-loss.json'
DOCUMENT = SOURCE.parent / 'ai-crawler-resource-loss-contract.md'
PROFILE = 'ai-crawler-resource-loss-v1'
TARGET = energy.TARGET
LOSS_INPUT = {'turn': 5, 'tile': TARGET, 'before_items': 0x00118442, 'after_items': 0x00108042}
CHECKPOINTS = {**energy.CHECKPOINTS, 'loss-prepared': 5, 'year-6': 6, 'year-7': 7}
CONTINUED_ACCOUNTS = {
    False: {6: (1, 4, 4, 2, 0, 2, 15, 3, 5), 7: (1, 4, 4, 2, 0, 2, 17, 3, 7)},
    True: {6: (1, 2, 2, 1, 0, 1, 14, 3, 4), 7: (1, 2, 2, 1, 0, 1, 15, 3, 5)},
}


def energy_fixture():
    case, = read_json(energy.CASES)['cases']
    return case['input']['fixture']


def check_input(fixture):
    removed = fixture['bonus_removed']
    expected = dict(energy_fixture(), kind='original-energy-convoy-bonus-loss', profile=PROFILE,
                    bonus_removed=removed, loss_input=LOSS_INPUT)
    if type(removed) is not bool or fixture != expected:
        raise ProtocolError('Original convoy bonus loss case differs from the frozen energy route or declared tile input')


def check_fixture(before, after, removed):
    expected = deepcopy(before)
    tile = expected['terrain']['route_tiles'][-1]
    if tile[1:3] != TARGET or tile[9] != LOSS_INPUT['before_items']:
        raise ProtocolError('Original convoy bonus input missed its verified energy site')
    if removed:
        tile[9] = LOSS_INPUT['after_items']
    if expected != after:
        raise ProtocolError('Original convoy bonus input changed unrelated actor, faction or terrain state')


def check_world(state, year, removed):
    expected = (prior.CRAWLER, 'player:2', 5, TARGET, 3, 0, 3, prior.BASE, prior.HIVE_HOME)
    caster = state['units'][prior.CRAWLER]
    selected = (caster['native_slot'], caster['owner'], caster['prototype_id'], [caster['x'], caster['y']],
                caster['order_code'], caster['damage'], caster['movement_spent_thirds'],
                caster['home_native_slot'], caster['home_base'])
    if ({p['id'] for p in state['players']} != prior.ROSTER or set(state['research']) != prior.ROSTER
            or set(state['diplomacy']['relationships']) != prior.ROSTER or len(state['units']) != 8 or len(state['bases']) != 7
            or {row['owner'] for row in state['units']} != prior.ROSTER
            or {row['owner'] for row in state['bases']} != prior.ROSTER
            or state['terrain']['tile_count'] != 1600 or state['design'] != prior.DESIGN or state['turn'] != year):
        raise ProtocolError('Original convoy bonus loss missed a faction, actor, base or original year')
    if (selected != expected
            or state['crawler_order'] != {'order_words': TARGET, 'adjacent_order_bytes': [0, 0], 'work': 0}
            or state['convoy_resource'] != {'selector': energy.ENERGY_SELECTOR}):
        raise ProtocolError('Original convoy bonus loss changed the observed position, order or selector')
    tile = state['terrain']['route_tiles'][-1]
    if ((tile[1:3], tile[3] >> 5, tile[4], tile[7], tile[8], tile[9])
        != (TARGET, 3, 64, 2, 2, LOSS_INPUT['after_items' if removed else 'before_items'])):
        raise ProtocolError('Original convoy bonus loss moved the retained Solar Collector or changed the declared terrain')
    prior.check_presentation(state)


def base_account(state, removed):
    year = state['turn']
    base = state['hive_resources']
    treasury = state['diplomacy']['relationships']['player:2']['energy']
    research = state['research']['player:2']
    fields = energy.ENERGY_FIELDS + ('treasury', 'research_target', 'research_accumulated')
    seen = tuple(base[key] for key in energy.ENERGY_FIELDS) + (treasury, research['target_id'], research['accumulated'])
    expected = CONTINUED_ACCOUNTS[removed][year]
    minerals, nutrients = {6: (20, 15), 7: (23, 18)}[year]
    if (seen != expected or (base['x'], base['y'], base['owner'], base['population'], base['mask']) != (1, 3, 2, 1, 3)
            or research['owned_tech_ids'] != [43, 46]
            or (base['mineral_intake'], base['mineral_intake_2'], base['mineral_surplus'], base['minerals_stored'])
                != (3, 3, 3, minerals)
            or (base['nutrient_intake'], base['nutrient_intake_2'], base['nutrient_surplus'], base['nutrients_stored'])
                != (5, 5, 3, nutrients)
            or state['bases'][prior.BASE]['resources'] != {'minerals': minerals, 'nutrients': nutrients}):
        raise ProtocolError('Original convoy bonus loss disagrees with the measured intake, treasury or research')
    return dict(zip(fields, seen, strict=True))


def continued_actions(events):
    if len(events) != 74:
        raise ProtocolError('Original convoy bonus loss omitted a continued original round')
    actions = []
    for index, year in ((56, 5), (65, 6)):
        phase = events[index:index + 9]
        turns = (phase[0], *phase[3:])
        wanted = [(owner, owner, year + (owner == 0)) for owner in (2, 3, 4, 5, 6, 7, 0)]
        if (any(row['kind'] != 'enemy-turn' for row in turns)
                or [(row['faction'], row['active'], row['turn']) for row in turns] != wanted
                or any((row['unit_count'], row['base_count']) != (8, 7) for row in phase)):
            raise ProtocolError('Original convoy bonus loss did not retain the full opponent turn sequence')
        for offset, spent, result in ((1, 0, None), (2, 3, 0)):
            row = phase[offset]
            kind = 'crawler-action-entry' if offset == 1 else 'crawler-action-return'
            wanted_actor = dict(prior.actor(TARGET, 3, spent, prior.BASE), convoy_selector=2)
            if (row['kind'], row['turn'], row['active'], row.get('actor'), row.get('result')) != (
                    kind, year, 2, wanted_actor, result):
                raise ProtocolError('Original convoy bonus loss changed the observed continued Crawler action')
        actions.append({'turn': year, 'entry_index': index + 1, 'return_index': index + 2,
                        'tile': TARGET, 'return_spent': 3, 'order': 3, 'selector': 2})
    return actions


def normalize(points, fixture, events, solar):
    check_input(fixture)
    if [point['id'] for point in points] != list(CHECKPOINTS):
        raise ProtocolError('Original convoy bonus loss omitted a declared checkpoint')
    prefix_length = len(energy.CHECKPOINTS)
    opening = energy.normalize(points[:prefix_length], energy_fixture(), events[:56], solar)
    states = {point['id']: point['state'] for point in points}
    removed = fixture['bonus_removed']
    check_fixture(states['year-5'], states['loss-prepared'], removed)
    accounts = {'year-5': opening['hive_energy']['year-5']}
    for year in (6, 7):
        name = f'year-{year}'
        state = states[name]
        check_world(state, year, removed)
        accounts[name] = base_account(state, removed)
    return {'bonus_removed': removed, 'solar': solar, 'resource_site': TARGET, 'home_slot': prior.BASE,
            'continued_actions': continued_actions(events), 'hive_energy': accounts, 'events': events}
