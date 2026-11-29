"""Validate the original U.N. Headquarters Formers choice and production rollover."""

from pathlib import Path

from protocol import ProtocolError


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-peacekeeper-formers.json'
DOCUMENT = DIRECTORY / 'ai-peacekeeper-formers-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
PROFILE = 'ai-peacekeeper-formers-v1'
CHECKPOINTS = tuple(f'year-{year}' for year in (2110, 2111, 2114, 2115))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')
OWNER = 'player:7'
CITY = 'base:player:7:14:60:0'
ACTOR = 'unit-slot:9'


def edge(kind, turn, project_id, minerals, *, ecology=True, units=9, **extra):
    return dict(kind=kind, turn=turn, owner=7, x=14, y=60, city_slot=6, project_id=project_id,
                minerals=minerals, owns_centauri_ecology=ecology, unit_count=units, base_count=7, **extra)


def queue(turn, project, minerals, selected, *, ecology=True, units=9):
    options = dict(ecology=ecology, units=units)
    return [edge('selection-entry', turn, project, minerals, **options),
            edge('selection-return', turn, project, minerals, selected=selected, **options),
            edge('queue-entry', turn, project, minerals, selected=selected, **options),
            edge('queue-return', turn, selected, minerals, **options)]


def before_build():
    result = [
        edge('production-entry', 10, 0, 14, ecology=False),
        *queue(10, 0, 15, 0, ecology=False),
        edge('mineral-compare', 10, 0, 15, ecology=False, required=30),
        edge('production-return', 10, 0, 15, ecology=False, result=0),
        *queue(10, 0, 15, 1),
        *queue(10, 1, 15, 1),
        edge('owner-dispatch', 10, 1, 15),
    ]
    for turn, entry, compared, settled in ((11, 15, 16, 17), (12, 17, 18, 18), (13, 18, 19, 19)):
        result.extend([
            edge('production-entry', turn, 1, entry),
            *queue(turn, 1, compared, 1),
            edge('mineral-compare', turn, 1, compared, required=20),
            edge('production-return', turn, 1, compared, result=0),
            *queue(turn, 1, settled, 1),
            edge('owner-dispatch', turn, 1, settled),
        ])
    return result


def birth_record():
    return dict(slot=9, x=14, y=60, design=1, owner=7, order=0, spent=0, work=0, damage=0, home=6)


def production():
    return [
        edge('production-entry', 14, 1, 19),
        *queue(14, 1, 20, 1),
        edge('mineral-compare', 14, 1, 20, required=20),
        edge('mineral-debit', 14, 1, 20, required=20),
        edge('allocation-entry', 14, 1, 0, requested_design=1, requested_tile=[14, 60]),
        edge('allocation-return', 14, 1, 0, units=10, actor=birth_record()),
        *queue(14, 1, 0, 0, units=10),
        edge('production-return', 14, 0, 0, units=10, result=0),
        edge('owner-dispatch', 14, 0, 0, units=10),
    ]


def check_worlds(worlds):
    if [world['turn'] for world in worlds] != [10, 11, 14, 15]:
        raise ProtocolError('Original Peacekeeper Formers changed its calendar scope')
    for world, (project, minerals, ecology, unit_count) in zip(
            worlds, ((0, 14, False, 9), (1, 15, True, 9), (1, 19, True, 9), (0, 0, True, 10)), strict=True):
        if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
                or (len(world['bases']), len(world['units'])) != (7, unit_count)):
            raise ProtocolError('Original Peacekeeper Formers lost its complete seven-faction world')
        city = [base for base in world['bases'] if base['id'] == CITY]
        if (len(city) != 1 or (city[0]['owner'], city[0]['native_slot'], city[0]['x'], city[0]['y']) != (OWNER, 6, 14, 60)
                or (city[0]['project']['id'], city[0]['resources']['minerals']) != (project, minerals)
                or (6 in world['research'][OWNER]['owned_tech_ids']) != ecology):
            raise ProtocolError('Original Peacekeeper production changed its settled capital, stock, project or research')
        matches = [unit for unit in world['units'] if (unit['owner'], unit['prototype_id']) == (OWNER, 1)]
        if world['turn'] < 15 and matches:
            raise ProtocolError('Original Peacekeeper Formers is present before its measured allocation')
        if world['turn'] == 15:
            if (len(matches) != 1 or (matches[0]['id'], matches[0]['home_base'], matches[0]['x'], matches[0]['y'],
                                     matches[0]['movement_spent_thirds'], matches[0]['order_code'])
                    != (ACTOR, CITY, 14, 58, 3, 24)):
                raise ProtocolError('Original Peacekeeper Formers changed its independent settled placement or order')


def first_action():
    actor = dict(birth_record(), order=24)
    rows = [edge('unit-action-entry', 14, 0, 0, units=10, actor=actor)]
    positions = ((-1, 60), (-1, -1), (-2, -1), (-2, -2), (-1, -2), (-1, -1), (14, -1), (14, 58))
    phases = ('lift-x', 'lift-y', 'drop-x', 'drop-y') * 2
    for phase, (x, y) in zip(phases, positions, strict=True):
        rows.append(edge('unit-coordinate-write', 14, 0, 0, units=10, coordinate_phase=phase,
                         actor=dict(actor, x=x, y=y, spent=3)))
    rows.append(edge('unit-action-return', 14, 0, 0, units=10, result=0,
                     actor=dict(actor, x=14, y=58, spent=3)))
    return rows


def normalize(worlds, events):
    check_worlds(worlds)
    if events != before_build() + production() + first_action():
        raise ProtocolError('Original Peacekeeper Formers changed a native project, mineral, allocation or action edge')
    return {'owner': OWNER, 'capital': CITY, 'actor': ACTOR,
            'initial_project': {'id': 0, 'name': 'Colony Pod'},
            'completed_project': {'id': 1, 'name': 'Formers'},
            'original_mineral_cost': 20, 'birth_tile': [14, 60], 'first_action_end_tile': [14, 58],
            'events': events}
