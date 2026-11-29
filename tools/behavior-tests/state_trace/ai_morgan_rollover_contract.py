"""Validate the original late stock Morgan queue reversal, build and signed project rollover."""

from pathlib import Path

from protocol import ProtocolError


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-morgan-rollover.json'
DOCUMENT = DIRECTORY / 'ai-morgan-rollover-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-expansion-stock.json'
PROFILE = 'ai-morgan-rollover-v1'
CHECKPOINTS = tuple(f'year-{year}' for year in range(2127, 2131))
OWNERS = {f'player:{slot}' for slot in range(1, 8)}
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')
OWNER, CAPITAL = 'player:4', 'base:player:4:37:53:0'
DESIGN, FACILITY = 256, 3


def edge(kind, turn, project_id, minerals, units, **extra):
    return dict(kind=kind, turn=turn, owner=4, x=37, y=53, city_slot=3, project_id=project_id, minerals=minerals,
                recycling_tanks_installed=False, unit_count=units, base_count=7, **extra)


def queue(turn, project, minerals, selected, units):
    return [edge('selection-entry', turn, project, minerals, units),
            edge('selection-return', turn, project, minerals, units, selected=selected),
            edge('queue-entry', turn, project, minerals, units, selected=selected),
            edge('queue-return', turn, selected, minerals, units)]


def sentinels(world):
    return [row for row in world['units'] if (row['owner'], row['prototype_id']) == (OWNER, DESIGN)]


def check_worlds(worlds):
    if [world['turn'] for world in worlds] != [27, 28, 29, 30]:
        raise ProtocolError('Original late Morgan rollover changed its calendar scope')
    for world, (project, minerals, count) in zip(worlds, ((0, 18, 8), (256, 18, 7), (256, 19, 7), (-3, 0, 8)), strict=True):
        if ({row['id'] for row in world['players']} != OWNERS or set(world['research']) != OWNERS
                or (len(world['bases']), len(world['units'])) != (7, count)):
            raise ProtocolError('Original late Morgan rollover lost its complete seven-faction world')
        matches = [city for city in world['bases'] if city['id'] == CAPITAL]
        if (len(matches) != 1 or (matches[0]['owner'], matches[0]['native_slot'], matches[0]['x'], matches[0]['y'])
                != (OWNER, 3, 37, 53)
                or (matches[0]['project']['id'], matches[0]['resources']['minerals']) != (project, minerals)):
            raise ProtocolError('Original late Morgan rollover changed its independently settled capital and stock')
        maintenance = world['native_maintenance']
        if (set(maintenance['treasuries']) != OWNERS
                or set(maintenance['installed_facilities']) != {city['id'] for city in world['bases']}
                or FACILITY in maintenance['installed_facilities'][CAPITAL]):
            raise ProtocolError('Original late Morgan rollover lost the independently observed absent facility')
    by_world = [[(row['native_slot'], row['x'], row['y'], row['home_native_slot']) for row in sentinels(world)] for world in worlds]
    if by_world != [[(4, 37, 51, 3)], [(3, 37, 49, 3)], [(3, 37, 47, 3)], [(3, 37, 45, 3), (7, 37, 53, 3)]]:
        raise ProtocolError('Original late Morgan rollover changed its two observed same-design actors')


def birth():
    return dict(slot=7, x=37, y=53, design=DESIGN, owner=4, order=0, spent=0, work=0, damage=0, home=3)


def native_chronology():
    actor = birth()
    return [
        edge('production-entry', 27, 0, 18, 8),
        edge('selection-entry', 27, 0, 19, 8),
        edge('selection-return', 27, 0, 19, 8, selected=DESIGN),
        edge('queue-entry', 27, 0, 19, 8, selected=DESIGN),
        edge('queue-return', 27, DESIGN, 18, 8),
        edge('mineral-compare', 27, DESIGN, 18, 8, required=20),
        edge('production-return', 27, DESIGN, 18, 8, result=0),
        *queue(27, DESIGN, 18, DESIGN, 8),
        edge('owner-dispatch', 27, DESIGN, 18, 8),
        edge('production-entry', 28, DESIGN, 18, 7),
        *queue(28, DESIGN, 19, DESIGN, 7),
        edge('mineral-compare', 28, DESIGN, 19, 7, required=20),
        edge('production-return', 28, DESIGN, 19, 7, result=0),
        *queue(28, DESIGN, 19, DESIGN, 7),
        edge('owner-dispatch', 28, DESIGN, 19, 7),
        edge('production-entry', 29, DESIGN, 19, 7),
        *queue(29, DESIGN, 20, DESIGN, 7),
        edge('mineral-compare', 29, DESIGN, 20, 7, required=20),
        edge('mineral-debit', 29, DESIGN, 20, 7, required=20),
        edge('allocation-entry', 29, DESIGN, 0, 7, requested_design=DESIGN, requested_tile=[37, 53]),
        edge('allocation-return', 29, DESIGN, 0, 8, actor=actor),
        *queue(29, DESIGN, 0, -FACILITY, 8),
        edge('production-return', 29, -FACILITY, 0, 8, result=0),
        edge('owner-dispatch', 29, -FACILITY, 0, 8),
        edge('unit-action-entry', 29, -FACILITY, 0, 8, actor=actor),
        edge('unit-action-return', 29, -FACILITY, 0, 8, actor=dict(actor, order=2, spent=3), result=1),
    ]


def normalize(worlds, events):
    check_worlds(worlds)
    if events != native_chronology():
        raise ProtocolError('Original Morgan rollover changed a verified selector, stock, allocation or unit action')
    return {'capital': CAPITAL, 'owner': OWNER, 'older_actor_at_end': 'unit-slot:3', 'new_actor': 'unit-slot:7',
            'finished_project': {'id': DESIGN, 'name': 'Synthmetal Sentinels'},
            'queued_project': {'id': -FACILITY, 'name': 'Recycling Tanks', 'installed': False},
            'unit_birth_tile': [37, 53], 'observed_coordinate_writes': 0, 'events': events}
