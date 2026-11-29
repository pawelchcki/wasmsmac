"""Validate the original startup design registry and one enacted AI design."""

from itertools import takewhile
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_university_social_completion_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-original-unit-design.json'
DOCUMENT = SOURCE.parent / 'ai-original-unit-design-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-university-social-completion.json'
PREFIX_CASE = 'gaian-original-university-social-psych-completion'
PROFILE = 'ai-original-unit-design-v1'
PHASES = ['held', 'prepared', *(f'resolved-{year}' for year in range(2102, 2110))]
MORGAN_SLOT, SPARTAN_SLOT, STOCK_SCOUT = 256, 320, 2
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
EXPECTED_SLOTS = [*range(23), MORGAN_SLOT, SPARTAN_SLOT]
MORGAN_CITY = [37, 53]
MORGAN_PROJECTS = [2, 2, 0, 256, 256, 256, 256, 256, 256, 0]
MORGAN_MINERALS = [5, 5, 6, 8, 11, 14, 16, 18, 19, 0]
STARTING_TECHS = ([6], [43], [2], [1], [5], [4], [0])


def check_prefix(points, frozen):
    for point, expected in zip(points, frozen, strict=True):
        world = {key: value for key, value in point['state'].items()
                 if key not in ('unit_designs', 'unit_design_trace')}
        if point['id'] != expected['id'] or world != expected['state']:
            raise ProtocolError(f"Original unit design route differs from the frozen seven-player world at {point['id']}")


def design(slot, name, chassis, weapon, armor, flags):
    return dict(slot=slot, name=name, chassis=chassis, weapon=weapon, armor=armor, reactor=1,
                capacity=0, cost=2, abilities=0, obsolete=0, flags=flags, prototyped=bool(flags & 4))


def check_world(points, fixture):
    frozen, = read_json(prior.CASES)['cases']
    expected = dict(frozen['input']['fixture'])
    for key in ('target', 'completion_turn'):
        expected.pop(key, None)
    expected.update(profile=PROFILE, registry_through_turn=9, observer_phase='before-world-generation')
    if fixture != expected or [point['id'] for point in points] != PHASES:
        raise ProtocolError('Original unit design fixture or settled checkpoints differ from the declared route')
    states = [point['state'] for point in points]
    initial_registry = states[0]['unit_designs']['registry']
    morgan = design(MORGAN_SLOT, 'Synthmetal Sentinels', 0, 0, 1, 197)
    spartan = design(SPARTAN_SLOT, 'Scout Rover', 1, 0, 0, 197)
    if [row['slot'] for row in initial_registry] != EXPECTED_SLOTS or initial_registry[-2:] != [morgan, spartan]:
        raise ProtocolError('Original design registry missed the startup Synthmetal Sentinels or Scout Rover')
    for index, state in enumerate(states):
        turn = max(1, index)
        unit_count = 7 + (turn >= 5) + (turn >= 8) + (turn >= 9)
        prior.check_roster(state, turn, unit_count, 0 if index == 0 else 24)
        if index != 1:
            prior.check_map_paint(state, turn)
        data = state['unit_designs']
        expected_morgan = dict(morgan, flags=5) if turn >= 8 else morgan
        if data['registry'] != initial_registry[:-2] + [expected_morgan, spartan]:
            raise ProtocolError('Original design registry changed outside the observed Morgan flag transition')
        queues = data['city_queues']
        for slot, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if queue != {'base_slot': slot, 'owner': int(base['owner'].split(':')[-1]), 'tile': [base['x'], base['y']],
                          'project': base['project']['id'], 'minerals': base['resources']['minerals'], 'waiting': []}:
                raise ProtocolError('Original design observer missed an all-player current or waiting city project')
        city = queues[3]
        if (city['tile'], city['owner'], city['project'], city['minerals']) != (
                MORGAN_CITY, 4, MORGAN_PROJECTS[index], MORGAN_MINERALS[index]):
            raise ProtocolError('Original Morgan city project or stock differs from its observed lifecycle')
        vehicles = [row for row in state['units'] if row['prototype_id'] == MORGAN_SLOT]
        if len(vehicles) != int(turn == 9):
            raise ProtocolError('Original Morgan design lifecycle changed its actual produced actor count')
        if vehicles:
            row, = vehicles
            location = state['native_entity_locations']['units'][row['id']]
            if (row['native_slot'], row['owner'], row['prototype'], location['tile']) != (
                    9, 'player:4', 'synthmetal-sentinels', MORGAN_CITY) or location['visibility_mask'] & 2:
                raise ProtocolError('Original Morgan design birth changed its owner, slot or Gaian visibility')
    return morgan, spartan, initial_registry[STOCK_SCOUT]


def consideration(rows, turn, owner, techs, award, proposals):
    scope = {'turn': turn, 'active': owner if turn else 0, 'owner': owner}
    start = dict(scope, kind='consider-entry', from_award=award, technologies=techs)
    wanted = [start]
    changed = []
    for before, after in proposals:
        slot = after['slot']
        components = {key: after[key] for key in ('chassis', 'weapon', 'armor', 'reactor', 'abilities')}
        activated = [slot] if before is None else []
        changed.extend(activated)
        wanted.extend((dict(scope, kind='proposal-entry', components=components),
                       dict(scope, kind='proposal-return', result=slot, before=before, after=after, changed=activated)))
    wanted.append(dict(scope, kind='consider-return', from_award=award, changed=changed))
    if rows[:len(wanted)] != wanted:
        raise ProtocolError(f'Original design consideration differs at native turn {turn}, faction {owner}')
    return rows[len(wanted):]


def check_selection(rows):
    kinds = ('project-select-entry', 'project-select-return', 'project-commit-entry', 'project-commit-return')
    if not rows or len(rows) % len(kinds):
        raise ProtocolError('Original Morgan project selection missed its complete paired queue call')
    for index in range(0, len(rows), len(kinds)):
        batch = rows[index:index + len(kinds)]
        previous = MORGAN_SLOT if index else 0
        if (tuple(row['kind'] for row in batch) != kinds
                or any((row['turn'], row['active'], row['city']['owner'], row['city']['x'], row['city']['y']) != (
                       2, 4, 4, *MORGAN_CITY) for row in batch)
                or any(row['city'] != batch[0]['city'] for row in batch[1:3])
                or tuple(row['city']['project_id'] for row in batch) != (previous, previous, previous, MORGAN_SLOT)
                or tuple(row['selected'] for row in batch[1:3]) != (MORGAN_SLOT, MORGAN_SLOT)):
            raise ProtocolError('Original Morgan project selection and commit did not enact the registered design')
    if [rows[index]['city']['minerals'] for index in (0, 3)] != [7, 6]:
        raise ProtocolError('Original Morgan first project commit changed its observed mineral stock')


def normalize(points, fixture, events):
    morgan, spartan, scout = check_world(points, fixture)
    rows = events
    for owner, techs in enumerate(STARTING_TECHS, 1):
        proposals = {4: [(None, morgan)], 5: [(None, spartan)]}.get(owner, [])
        rows = consideration(rows, 0, owner, techs, False, proposals)
    selection = list(takewhile(lambda row: row['kind'].startswith('project-'), rows))
    check_selection(selection)
    rows = consideration(rows[len(selection):], 6, 3, [0, 2, 3], True, [(scout, scout)])
    morgan_after = dict(morgan, flags=5)
    for award in (True, False):
        rows = consideration(rows, 7, 4, [1, 45], award, [(morgan_after, morgan_after)] * 2)
    scope = {'turn': 8, 'active': 4, 'owner': 4, 'design': MORGAN_SLOT, 'prototype': morgan_after}
    city = dict(turn=8, owner=4, x=37, y=53, project_id=MORGAN_SLOT, minerals=0)
    if rows != [dict(scope, kind='unit-create-entry', count=9, city=city),
                dict(scope, kind='unit-create-return', count=10, slot=9, tile=MORGAN_CITY)]:
        raise ProtocolError('Original Morgan production did not make the paired native faction design actor')
    return {'events': events, 'startup_created_slots': [MORGAN_SLOT, SPARTAN_SLOT],
            'morgan_production': {'base_slot': 3, 'tile': MORGAN_CITY, 'selected_design': MORGAN_SLOT,
                                  'first_current_mission_year': 2103, 'observed_birth_mission_year': 2109,
                                  'unit_slot': 9},
            'university_applied_physics': {'mission_year': 2107, 'proposal_result': STOCK_SCOUT,
                                            'new_design_slots': []}}
