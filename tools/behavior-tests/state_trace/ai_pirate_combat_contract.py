"""Validate the original Pirates Gunship naval assessment and committed battle."""

from copy import deepcopy
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as census


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-pirate-combat.json'
DOCUMENT = DIRECTORY / 'ai-pirate-combat-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-pirate-naval.json'
PROFILE = 'ai-pirate-combat-v1'
CASE = 'gaian-original-pirate-gunship-naval-attack'
CHECKPOINTS = ('year-2102', 'prepared', 'year-2103')
ACTIONS = (
    ('year-2101', 'snapshot'),
    ('year-2102', 'hold-human-and-end-turn'),
    ('prepared', 'stage-coastal-encounter'),
    ('year-2103', 'hold-human-and-end-turn'),
)
SITES = {'gaia-origin': [13, 53], 'target': [1, 75], 'pirate-capital': [2, 76]}
DECLARED = {'human_slot': 0, 'design_before': 2, 'design_after': 22, 'damage': 9,
            'origin': SITES['gaia-origin'], 'target': SITES['target'], 'relationship_bits_to_add': 24}
ROSTER = {f'player:{i}' for i in range(1, 8)}


def unit(slot, owner, point, damage, order, design=22):
    return {'slot': slot, 'x': point[0], 'y': point[1], 'owner': owner, 'damage': damage,
            'order': order, 'prototype_id': design, 'morale': 1}


def edge(kind, *, turn=2, active=7, count=9, **fields):
    return dict(kind=kind, **fields, turn=turn, active=active, unit_count=count, base_count=8)


def fight(actor, target, offset, option):
    return edge('battle-fight', attacker=actor, target=target, offset=offset, table_offset=0, option=option)


def compute(actor, target, type_code):
    return edge('battle-compute', attacker=actor, defender=target, combat_type=type_code)


def observed_edges():
    point, source = SITES['target'], SITES['pirate-capital']
    pirates = unit(6, 7, source, 0, 0)
    gaian = unit(0, 1, point, 9, 2)
    scout = unit(7, 7, source, 0, 0, design=2)
    committed = dict(pirates, order=88)
    return [
        *(edge('enemy-turn', active=owner, count=7, faction=owner) for owner in range(2, 7)),
        edge('enemy-turn', faction=7),
        fight(pirates, point, 6, 0), compute(pirates, gaian, 2), compute(pirates, gaian, 0),
        fight(gaian, source, 2, 0), compute(gaian, scout, 0), compute(gaian, pirates, 2), compute(gaian, scout, 0),
        fight(committed, point, 6, 1), compute(committed, gaian, 2), compute(committed, gaian, 0),
        edge('vehicle-remove', unit=dict(gaian, damage=13)),
        edge('enemy-turn', turn=3, active=0, count=8, faction=0),
    ]


def check_worlds(worlds):
    if [(world['turn'], len(world['units'])) for world in worlds] != [(2, 7), (2, 7), (3, 8)]:
        raise ProtocolError('Original Pirates naval combat changed its actor census or clock')
    for world in worlds:
        if ({p['id'] for p in world['players']} != ROSTER or len(world['bases']) != 8
                or set(world['research']) != ROSTER or set(world['diplomacy']['relationships']) != ROSTER
                or set(world['treasuries']) != ROSTER):
            raise ProtocolError('Original Pirates naval combat lost a faction, treasury or base')
        shoreline = world['encounter_tiles']
        for key in ('pirate-capital', 'target'):
            row = shoreline[key]
            if (row[1:3], row[3] >> 5, row[4], row[6] & 128) != (SITES[key], 2, 50, 128):
                raise ProtocolError('Original Pirates lost the measured water or faction visibility')
    prior, staged, after = worlds
    gaian_before, gaian_prepared = prior['units'][0], staged['units'][0]
    for actor, ident, tile, damage in ((gaian_before, 2, SITES['gaia-origin'], 0),
                                       (gaian_prepared, 22, SITES['target'], 9)):
        if (actor['owner'], actor['native_slot'], actor['prototype_id'], [actor['x'], actor['y']], actor['damage']) != (
                'player:1', 0, ident, tile, damage):
            raise ProtocolError('Original Pirates preparation did not read back the declared human actor input')
    if staged['units'][1:] != prior['units'][1:] or staged['bases'] != prior['bases'] or staged['research'] != prior['research']:
        raise ProtocolError('Original Pirates preparation changed another original unit, city or research entry')
    diplomacy = deepcopy(prior['diplomacy'])
    for owner, peer in ((1, 7), (7, 1)):
        diplomacy['relationships'][f'player:{owner}']['status'][peer] |= DECLARED['relationship_bits_to_add']
    if staged['diplomacy'] != diplomacy or staged['treasuries'] != prior['treasuries']:
        raise ProtocolError('Original Pirates encounter changed undeclared diplomacy or treasury fields')
    if any(actor['owner'] == 'player:1' for actor in after['units']):
        raise ProtocolError('Original declared Gaian ship was still present after the native removal')
    if after['encounter_tiles']['target'][9] & 2:
        raise ProtocolError('Original Pirates battle left a vehicle on the removed defender tile')
    ship = after['units'][5]
    if (ship['owner'], ship['native_slot'], ship['prototype_id'], [ship['x'], ship['y']], ship['damage'],
            ship['movement_spent_thirds'], ship['order_code']) != ('player:7', 5, 22, SITES['pirate-capital'], 2, 15, 88):
        raise ProtocolError('Original Pirates survivor changed slot, position, damage or spent movement')
    return ship['id']


def normalize(worlds, events):
    survivor = check_worlds(worlds)
    if events != observed_edges():
        raise ProtocolError('Original Pirates changed a native turn, attack evaluation, commitment, or removal')
    return {'survivor': survivor, 'battle_tile': SITES['target'], 'events': events}
