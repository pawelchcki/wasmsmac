"""Validate original Spartan Colony Pod continuity across rival removals and actions."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as expansion
from state_trace import ai_spartan_colony_completion_contract as prior
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-colony-continuation.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-colony-continuation-contract.md'
PRIOR_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-colony-completion.json'
PRIOR_CASE = 'gaian-original-spartan-colony-pod-completion'
PROFILE = 'ai-spartan-colony-continuation-v1'
FIRST_YEAR, LAST_YEAR, START_TURN = 2121, 2137, 21
YEARS = (2121, 2126, 2127, 2128, 2130, 2135, 2136, 2137)
PHASES = tuple(f'year-{year}' for year in YEARS)
PATH = ([32, 14], [30, 14], [29, 13], [28, 12], [27, 11], [26, 10], [25, 9], [24, 8],
        [23, 7], [21, 7], [20, 6], [19, 5], [18, 4], [17, 3], [16, 2], [18, 2], [17, 3])
ACTION_COUNTS = (20, 20, 21, 21, 21, 18, 16, 16, 18, 17, 16, 19, 18, 18, 17, 18)
REMOVALS = (
    (26, 2, 21, 1, 2, [28, 4]), (26, 3, 20, 1, 2, [0, 12]), (26, 4, 19, 1, 2, [30, 52]),
    (26, 7, 18, 3, 2, [38, 66]), (27, 3, 17, 10, 2, [10, 8]), (27, 6, 16, 2, 2, [27, 9]),
    (29, 6, 18, 8, 2, [10, 16]), (33, 4, 19, 5, 256, [37, 39]),
)
# Calendar boundary, tracked slot, tile mask, unit count, original capital values, and optional second pod.
SETTLED = (
    (21, 18, 96, 20, (2, 7, 22, 0), None),
    (26, 18, 104, 21, (3, 22, 15, 0), None),
    (27, 14, 104, 17, (3, 25, 20, 0), None),
    (28, 12, 40, 16, (3, 28, 25, 0), None),
    (30, 11, 40, 17, (3, 1, 5, 322), (15, [32, 22])),
    (35, 10, 36, 17, (3, 11, 30, 322), (14, [32, 32])),
    (36, 10, 36, 18, (3, 13, 35, 322), (14, [32, 34])),
    (37, 10, 36, 17, (3, 15, 40, 323), (14, [32, 36])),
)


def check_input(fixture):
    old, = read_json(prior.CASES)['cases']
    expected = dict(old['input']['fixture'], profile=PROFILE, continuation_years=[FIRST_YEAR, LAST_YEAR])
    if fixture != expected:
        raise ProtocolError('Original Spartan continuation requires the unchanged approved farm-resource input')


def check_paint(state):
    paint = state['spartan_colony_continuation_presentation']
    project = state['bases'][0]['project']['id']
    project_label = {0: '(GOV: COLONY POD)', -3: '(GOV: RECYCLING TANKS)'}.get(project)
    elements = paint['elements']
    expected = {'mission-year': f"MISSION YEAR {2100 + state['turn']}", 'turn-complete': 'TURN COMPLETE',
                'gaia-city': "GAIA'S LANDING", 'gaia-governor-project': project_label}
    if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
            or {key: row['label'] for key, row in elements.items()} != expected
            or state['capital_guard_native']['camera'] != {'zoom_factor': 0, 'target_tile': [19, 71]}
            or elements['gaia-city']['bounds'] != [488, 235, 569, 246]
            or elements['gaia-governor-project']['bounds'] != {0: [479, 249, 575, 260],
                                                              -3: [466, 249, 589, 260]}.get(project)):
        raise ProtocolError('Original Spartan continuation lost its measured Gaian viewport geometry')


def check_positions(state, tiles, slot, tile, mask, second):
    visibility = {tuple(row[1:3]): row[6] for row in tiles}
    positions = state['native_entity_locations']
    for domain in ('bases', 'units'):
        expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': visibility[row['x'], row['y']]}
                    for row in state[domain]}
        if positions[domain] != expected:
            raise ProtocolError('Original Spartan continuation lost verified original actor and terrain positions')
    entries = [row for row in state['units'] if row['owner'] == 'player:5' and row['prototype_id'] == 0]
    expected = [(slot, tile)] + ([second] if second else [])
    if [(row['native_slot'], [row['x'], row['y']]) for row in entries] != expected:
        raise ProtocolError('Original Spartan continuation conflated the two original Spartan Colony Pods')
    actor = entries[0]
    if (actor['home_native_slot'], actor['home_base'], actor['movement_spent_thirds'], actor['damage'],
            actor['order_code'], positions['units'][f'unit-slot:{slot}']) != (
                4, prior.CAPITAL_ID, 3, 0, 0, {'tile': tile, 'visibility_mask': mask}) or mask & 2:
        raise ProtocolError('Original Spartan continuation changed the tracked pod home, order, or visibility')


def check_world(points):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original Spartan continuation missed a bounded calendar checkpoint')
    tiles = points[0]['state']['terrain']['tiles']
    for point, (turn, slot, mask, count, stock, second) in zip(points, SETTLED, strict=True):
        state = point['state']
        if (state['turn'] != turn or {row['id'] for row in state['players']} != expansion.ROSTER
                or set(state['research']) != expansion.ROSTER or set(state['ecology']['treasuries']) != expansion.ROSTER
                or {row['owner'] for row in state['bases']} != expansion.ROSTER or len(state['bases']) != 7
                or len(state['units']) != count or len(state['capital_guard_native']['relations']) != 56):
            raise ProtocolError('Original Spartan continuation missed a faction, city, relationship or settled actor')
        capital = expansion.city(state)
        actual = (capital['population'], capital['resources']['minerals'], capital['resources']['nutrients'],
                  capital['project']['id'])
        if (capital['native_slot'], [capital['x'], capital['y']], actual) != (4, prior.CAPITAL, stock):
            raise ProtocolError('Original Spartan continuation changed the original capital or its production inventory')
        queues = state['unit_designs']['city_queues']
        for idx, (queue, base) in enumerate(zip(queues, state['bases'], strict=True)):
            if queue != {'base_slot': idx, 'owner': int(base['owner'].split(':')[-1]),
                         'tile': [base['x'], base['y']], 'project': base['project']['id'],
                         'minerals': base['resources']['minerals'], 'waiting': []}:
                raise ProtocolError('Original Spartan continuation lost one of the original faction city queues')
        tiles = expansion.recover_terrain(tiles, state['terrain'])
        check_positions(state, tiles, slot, PATH[turn - START_TURN], mask, second)
        check_paint(state)


def check_events(events):
    actions = [((turn, 5), ('pod-action-entry', 'pod-action-return'))
               for turn in range(START_TURN, LAST_YEAR - 2100)]
    removals = [((turn, active), ('pod-compaction-entry', 'pod-compaction-return'))
                for turn, active, *_ in REMOVALS]
    order = [(turn, active, kind) for ((turn, active), kinds) in sorted(actions + removals) for kind in kinds]
    if [(e['turn'], e['active'], e['kind']) for e in events] != order:
        raise ProtocolError('Original Spartan continuation lost the observed ordered action/compaction pairs')
    slot, tile = 18, PATH[0]
    remaps = []
    deletions = {(turn, active): (count, removed, design, place) for turn, active, count, removed, design, place in REMOVALS}
    for entry, returned in zip(events[::2], events[1::2], strict=True):
        turn, active = entry['turn'], entry['active']
        watched = {'slot': slot, 'owner': 5, 'prototype_id': 0, 'home_native_slot': 4, 'tile': tile,
                   'order_code': 0, 'movement_spent_thirds': 0 if active == 5 else 3, 'damage': 0}
        if entry['actor'] != watched or entry['base_count'] != 7 or returned['base_count'] != 7:
            raise ProtocolError('Original Spartan continuation lost its tracked native identity or base inventory')
        if active == 5:
            index = turn - START_TURN
            tile = PATH[index + 1]
            count = ACTION_COUNTS[index]
            if (entry['unit_count'], returned['unit_count'], returned['result'], returned['actor']) != (
                    count, count, 0, dict(watched, tile=tile, movement_spent_thirds=3)):
                raise ProtocolError('Original Spartan continuation changed one original action return or world tile')
        else:
            before, victim, design, site = deletions[turn, active]
            removed = entry['removed_actor']
            if ((entry['unit_count'], returned['unit_count'], removed['slot'], removed['owner'],
                 removed['prototype_id'], removed['tile'], returned['removed_slot']) !=
                    (before, before - 1, victim, active, design, site, victim)
                    or not victim < slot or returned['actor'] != dict(watched, slot=slot - 1)):
                raise ProtocolError('Original Spartan continuation changed exact vehicle compaction continuity')
            remaps.append({'turn': turn, 'active': active, 'slot_before': slot, 'slot_after': slot - 1})
            slot -= 1
    return remaps


def normalize(points, fixture, events):
    check_input(fixture)
    check_world(points)
    return {'events': events, 'tile_path': list(PATH), 'slot_compactions': check_events(events),
            'last_observed_year': LAST_YEAR, 'founding_events': 0, 'tracked_pod_removals': 0}
