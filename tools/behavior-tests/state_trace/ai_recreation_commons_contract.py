"""Validate the original natural University Commons and worker allocation change."""

from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as census


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-recreation-commons.json'
DOCUMENT = DIRECTORY / 'ai-recreation-commons-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-spartan-colony-continuation.json'
PROFILE = 'ai-recreation-commons-v1'
YEARS = (2128, 2135, 2136, 2137)
CHECKPOINTS = tuple(f'year-{year}' for year in YEARS)
TURN, CITY_SLOT = 35, 2
OWNER, CITY = 'player:3', 'base:player:3:12:8:0'
TILE = [12, 8]
WORK_TILES = ((12, 8), (13, 7), (14, 8), (13, 9), (12, 10))
ROSTER = {f'player:{slot}' for slot in range(1, 8)}
FACILITY, MASK = 6, 1 << 6
PROJECT = {'id': -6, 'name': 'recreation-commons'}
DEFENDER = {'id': 192, 'name': 'synthmetal-garrison'}


def city(world):
    base, = [row for row in world['bases'] if row['id'] == CITY]
    return base


def check_worlds(worlds):
    if [world['turn'] + 2100 for world in worlds] != list(YEARS):
        raise ProtocolError('Original Commons changed its settled checkpoint calendar')
    baseline = worlds[0]['terrain']['tiles']
    for world, minerals, count in zip(worlds, (17, 35, 2, 5), (16, 17, 18, 17), strict=True):
        if ({row['id'] for row in world['players']} != ROSTER or set(world['research']) != ROSTER
                or len(world['bases']) != 7 or len(world['units']) != count
                or {row['owner'] for row in world['bases']} != ROSTER):
            raise ProtocolError('Original Commons lost a faction, base or original actor')
        base, finished = city(world), world['turn'] > TURN
        work = world['university_city_work']
        if (base['owner'], base['native_slot'], [base['x'], base['y']], base['population'], base['resources']['minerals'],
                base['project'], world['ecology']['cities'][CITY]['facility_ids'], work['facility_bits_0_7']) != (
                OWNER, CITY_SLOT, TILE, 4, minerals, DEFENDER if finished else PROJECT,
                [1, 6, 8] if finished else [1, 8], 66 if finished else 2):
            raise ProtocolError('Original Commons changed its city identity, queue or installed facilities')
        tiles = {tuple(row[1:3]): row for row in census.recover_terrain(baseline, world['terrain'])}
        if (work['base']['population'], work['base']['mask'], work['base']['specialists'], work['specialist_codes']) != (
                base['population'], base['worked_tile_mask'], len(base['jobs']['specialist_codes']),
                base['jobs']['specialist_codes']):
            raise ProtocolError('Original Commons job counters disagreed with the independent native census')
        work_bits = [i for i in range(21) if base['worked_tile_mask'] & (1 << i)]
        if (work_bits != [row['bit'] for row in work['worked_tiles']]
                or any((row['x'], row['y']) != WORK_TILES[row['bit']]
                       or tiles[row['x'], row['y']][9] != row['items'] for row in work['worked_tiles'])):
            raise ProtocolError('Original Commons job coordinates disagreed with the native map')
    _, before, finished, next_year = [city(world) for world in worlds]
    if [(row['jobs'], row['worked_tile_mask']) for row in (before, finished, next_year)] != [
            (dict(workers=2, specialist_codes=[1, 1]), 7),
            (dict(workers=4, specialist_codes=[]), 31),
            (dict(workers=4, specialist_codes=[]), 31)]:
        raise ProtocolError('Original Commons lost the observed conversion from specialists to workers')
    treasuries = [world['ecology']['treasuries'][OWNER] for world in worlds[1:]]
    if treasuries != [dict(credits=19, facility_maintenance=0), dict(credits=18, facility_maintenance=1),
                      dict(credits=18, facility_maintenance=1)]:
        raise ProtocolError('Original Commons changed its independently observed treasury or maintenance figures')


def edge(kind, minerals, project=-6, flags=2, *, later=False, **payload):
    return dict(kind=kind, turn=35, owner=3, x=12, y=8, minerals=minerals, project_id=project, facility_bits_0_7=flags,
                mineral_surplus=3, energy_credits=18 if later else 19, population=4,
                workers=4 if later else 2, specialist_codes=[] if later else [1, 1],
                worked_mask=31 if later else 7, nutrient_intake=14 if later else 8,
                mineral_intake=3, energy_intake=4, **payload)


def choose(minerals, project, flags, selected, *, later=False):
    return [
        edge('selection-entry', minerals, project, flags, later=later),
        edge('selection-return', minerals, project, flags, later=later, selected=selected),
        edge('queue-change-entry', minerals, project, flags, later=later, selected=selected),
        edge('queue-change-return', minerals, selected, flags, later=later),
    ]


def observed_edges():
    return [
        edge('production-entry', 35),
        *choose(38, -6, 2, -6),
        edge('facility-cost-check', 38, required_minerals=36),
        edge('facility-mineral-debit', 2),
        edge('facility-install', 2, flags=66, mask=64),
        *choose(2, -6, 66, 192),
        edge('production-return', 2, project=192, flags=66, result=0),
        *choose(2, 192, 66, 192, later=True),
    ]


def normalize(worlds, events):
    check_worlds(worlds)
    if events != observed_edges():
        raise ProtocolError('Original Commons changed native cost, installation, queue, or worker change chronology')
    before, after = worlds[1:3]
    for world, row in ((before, events[0]), (after, events[-1])):
        working = world['university_city_work']
        base = working['base']
        if (row['worked_mask'], row['population'], row['specialist_codes'], row['nutrient_intake'],
                row['mineral_intake'], row['energy_intake']) != (
                base['mask'], base['population'], working['specialist_codes'], base['nutrient_intake'],
                base['mineral_intake'], base['energy_intake']):
            raise ProtocolError('Original Commons city jobs or intake disagreed with the separately read world')
    return {'owner': OWNER, 'base': CITY, 'facility_id': FACILITY, 'installation_mask': MASK,
            'new_worked_tiles': after['university_city_work']['worked_tiles'][3:], 'events': events}
