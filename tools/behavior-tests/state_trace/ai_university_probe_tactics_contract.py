"""Validate the original University Probe's two observed missions."""

from copy import deepcopy
from pathlib import Path

from protocol import ProtocolError
from state_trace import ai_hive_probe_theft_contract as precedent
from state_trace import ai_spartan_expansion_contract as census
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-university-probe-tactics.json'
DOCUMENT = DIRECTORY / 'ai-university-probe-tactics-contract.md'
PROFILE = 'ai-university-probe-tactics-v1'
PHASES = ('held', 'prepared', 'notice', 'settled')
ACTIONS = ('hold-original-gaian-scout', 'declare-probe-placement', 'complete-original-turn', 'acknowledge-original-operations-notice')
SITES = {'probe_home': [12, 8], 'probe_adjacent': [19, 69], 'gaia': [19, 67]}
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
TURN, OK = (890, 584), (511, 432)
WATCH_TILE = [18, 64]
TECH_NOTICE_LINES = [('mission', 'THE UNIVERSITY PROBE TEAM HAS DOWNLOADED OUR FILES ON CENTAURI', (382, 280, 840, 310)),
                     ('technology', 'ECOLOGY!', (382, 310, 850, 330))]
MAP_MESSAGE = 'THE UNIVERSITY PROBE TEAM HAS DOWNLOADED OUR WORLD MAP!'
POSITIONS = ([-1, 69], [-1, -1], [-2, -1], [-2, -2], [-1, -2], [-1, -1], [19, -1], [19, 69],
             [-1, 69], [-1, -1], [12, -1], [12, 8])


def expected_input(knows_ecology):
    return {'fixture': dict(kind='original-university-probe-tactics', profile=PROFILE, width=40, height=80,
                            faction='GAIANS', difficulty='Citizen', reference_rng_seed=1, terrain='flat-arid',
                            probe_source_bonus={'faction': 'UNIV', 'prototype_id': 6}, grant_ecology=knows_ecology,
                            directed_vendetta_words=[24, 24], tiles=SITES),
            'actions': [dict(id=phase, kind=action) for phase, action in zip(PHASES, ACTIONS, strict=True)],
            'checkpoints': [dict(id=phase, after_action=phase) for phase in PHASES]}


def check_input(case_input):
    bonus = case_input['fixture']['grant_ecology']
    if type(bonus) is not bool or case_input != expected_input(bonus):
        raise ProtocolError('Original University Probe fixture or ordinary controls differ')


def team(state):
    actors = [row for row in state['units'] if (row['owner'], row['prototype_id']) == ('player:3', 6)]
    if len(actors) != 1:
        raise ProtocolError('Original University Probe team identity differs')
    return actors[0]


def check_locations(state, baseline):
    rows = census.recover_terrain(baseline, state['terrain'])
    by_xy = {tuple(row[1:3]): row for row in rows}
    for key in ('units', 'bases'):
        expected = {actor['id']: {'tile': [actor['x'], actor['y']], 'visibility_mask': by_xy[actor['x'], actor['y']][6]}
                    for actor in state[key]}
        if state['native_entity_locations'][key] != expected:
            raise ProtocolError('Original University Probe all-actor locations do not match their native tiles')
    return rows


def check_paint(state, phase, knows_ecology):
    if phase != 'notice':
        precedent.check_paint(state, phase)
        return
    paint = state['presentation']
    roles = [('OPERATIONS DIRECTOR', [428, 266, 592, 276])]
    if knows_ecology:
        roles.append((MAP_MESSAGE, [388, 293, 794, 308]))
    else:
        roles.extend([(TECH_NOTICE_LINES[0][1], [388, 293, 831, 308]), ('ECOLOGY!', [389, 313, 448, 328])])
    if ((paint['space'], paint['size'], paint['view']) != (VIEWPORT_SPACE, [1024, 768], 'operations-director')
            or [(row['label'], row['bounds']) for row in paint['text']] != roles
            or paint['notice_bounds'] != [172, 255, 852, 546]
            or paint['ok'] != {'label': 'OK', 'bounds': [182, 422, 840, 442], 'glyph_bounds': [501, 426, 520, 438]}):
        raise ProtocolError('Original University Probe notice or acknowledgment geometry differs')


def check_events(events, pre_ack, knows_ecology):
    if len(events) != 14 or pre_ack != 9:
        raise ProtocolError('Original University Probe event or acknowledgment boundary differs')
    for index, row in enumerate(events):
        if (row['turn'], row['active'], row['unit_count'], row['centauri_ecology_owner_mask']) != (
                1, 3, 8, 10 if knows_ecology or index >= pre_ack else 2):
            raise ProtocolError('Original University Probe event changed the active faction or technology timing')
        if 'actor' in row:
            actor = row['actor']
            if (actor['slot'], actor['owner'], actor['prototype_id'], actor['mission_id']) != (3, 3, 6, 0):
                raise ProtocolError('Original University Probe native actor slot or descriptor differs')
    entry = events[8]
    if (entry['kind'], entry['base_slot'], entry['target_vehicle_slot'], entry['call_flag']) != ('probe-entry', 0, -1, 1):
        raise ProtocolError('Original University Probe action did not enter against Gaian base 0')
    if [entry['actor']['x'], entry['actor']['y']] != SITES['probe_adjacent']:
        raise ProtocolError('Original University Probe action used a different tile')
    moves = events[:8] + events[10:]
    if (any(row['kind'] != 'tracked-slot-coordinate-write' for row in moves)
            or tuple([row['actor']['x'], row['actor']['y']] for row in moves) != POSITIONS):
        raise ProtocolError('Original University Probe coordinate writes differ')
    effect = events[pre_ack]
    if knows_ecology:
        if (effect['kind'], effect['tile'], effect['visibility_mask'], [effect['actor']['x'], effect['actor']['y']]) != (
                'world-map-visibility-write', WATCH_TILE, 10, SITES['probe_adjacent']):
            raise ProtocolError('Original University Probe map readback did not follow the acknowledgment')
    elif effect['kind'] != 'centauri-ecology-ownership-write':
        raise ProtocolError('Original University Probe technology ownership did not follow the acknowledgment')


def normalize(points, events, pre_ack, knows_ecology):
    if [point['id'] for point in points] != list(PHASES):
        raise ProtocolError('Original University Probe checkpoints differ from the ordinary turn route')
    states = [point['state'] for point in points]
    held, ready, notice, settled = states
    baseline = held['terrain']['tiles']
    pairing = ([0, 0], [24, 24], [24, 24], [24, 24])
    starts_with = 10 if knows_ecology else 2
    for index, (phase, state) in enumerate(zip(PHASES, states, strict=True)):
        if (set(state['research']) != ROSTER or {row['id'] for row in state['players']} != ROSTER
                or len(state['units']) != 8 or len(state['bases']) != 7
                or set(state['diplomacy']['relationships']) != ROSTER):
            raise ProtocolError('Original University Probe missed part of the complete faction and actor roster')
        native, intelligence = state['native_probe'], state['base_knowledge']
        active, physics, ecology = (native[key] for key in ('active_faction', 'applied_physics_owner_mask', 'centauri_ecology_owner_mask'))
        dip = state['diplomacy']
        relations = dip['relationships']
        if ((state['turn'], dip['modal'], dip['session'], dip['peer_slot'], dip['commlink'])
                != (2 if index == 3 else 1, int(index == 2), 0, (0, 0, 3, 7)[index], 0)
                or [relations['player:1']['status'][3], relations['player:3']['status'][1]] != pairing[index]
                or physics != (0 if index < 2 else 8) or ecology != (starts_with if index < 3 else 10)
                or (index == 2 and active != 3)):
            raise ProtocolError('Original University Probe world lifecycle, research ownership or pair words differ')
        tiles = check_locations(state, baseline)
        counts = [sum(bool(row[6] & (1 << owner)) for row in tiles) for owner in range(1, 8)]
        if intelligence['visible_tile_count_by_player'] != counts:
            raise ProtocolError('Original University Probe visibility census lost a faction or existing tile')
        if counts[2] != (21, 23, 23, 42 if knows_ecology else 23)[index]:
            raise ProtocolError('Original University Probe gained a different number of University-known tiles')
        actor = team(state)
        if ((actor['native_slot'], actor['home_native_slot'], [actor['x'], actor['y']], actor['damage'],
             actor['order_code'], actor['movement_spent_thirds']) != (
                3, -1, SITES['probe_home' if index in (0, 3) else 'probe_adjacent'], 0,
                (0, 0, 24, 0)[index], 6 if index == 3 else 0)):
            raise ProtocolError('Original University Probe placement, orders or capital return differs')
        check_paint(state, phase, knows_ecology)
    unchanged = {'units', 'diplomacy', 'terrain', 'base_knowledge', 'native_entity_locations'}
    if any(held[key] != ready[key] for key in held if key not in unchanged):
        raise ProtocolError('Original University Probe fixture changed an unrelated preturn field')
    held_units = deepcopy(held['units'])
    actor = next(row for row in held_units if row['native_slot'] == 3)
    actor.update(x=19, y=69)
    if ready['units'] != held_units:
        raise ProtocolError('Original University Probe preparation moved a separate actor')
    expected_relations = deepcopy(held['diplomacy']['relationships'])
    for owner, peer in (('player:1', 3), ('player:3', 1)):
        expected_relations[owner]['status'][peer] = 24
    if ready['diplomacy']['relationships'] != expected_relations:
        raise ProtocolError('Original University Probe preparation changed a separate faction field')
    prepared_tiles = deepcopy(baseline)
    for x, y in (SITES['gaia'], SITES['probe_adjacent']):
        prepared_tiles[y * 20 + x // 2][6] = 10
    x, y = SITES['probe_adjacent']
    prepared_tiles[y * 20 + x // 2][8] = 3
    prepared_tiles[y * 20 + x // 2][9] |= 2
    if census.recover_terrain(baseline, ready['terrain']) != prepared_tiles:
        raise ProtocolError('Original University Probe placement changed an undeclared tile')
    notice_tiles = census.recover_terrain(baseline, notice['terrain'])
    final_tiles = census.recover_terrain(baseline, settled['terrain'])
    copied = [row[1:3] for old, row in zip(notice_tiles, final_tiles, strict=True) if (old[6], row[6]) == (2, 10)]
    eligible = [row[1:3] for row in notice_tiles if row[6] == 2]
    if (len(eligible), copied) != (19, eligible if knows_ecology else []):
        raise ProtocolError('Original University Probe recorded a different transfer of the Gaian-known tile set')
    check_events(events, pre_ack, knows_ecology)
    return {'mission': 'world-map-download' if knows_ecology else 'centauri-ecology-download',
            'events_before_acknowledgment': pre_ack, 'events': events, 'copied_tiles': copied,
            'centauri_ecology_owner_masks': [state['native_probe']['centauri_ecology_owner_mask'] for state in states]}


def check_pair(rows):
    copied, learned = ([point['state'] for point in row['output']['checkpoints']] for row in rows)
    shared = ('turn', 'map', 'players', 'units', 'diplomacy', 'native_entity_locations', 'native_camera')
    map_baseline, tech_baseline = (row[0]['terrain']['tiles'] for row in (copied, learned))
    for index, (first, second) in enumerate(zip(copied, learned, strict=True)):
        if any(first[key] != second[key] for key in shared):
            raise ProtocolError('Original University Probe changed unrelated faction, diplomacy or actor locations')
        for lhs, rhs in zip(first['bases'], second['bases'], strict=True):
            if lhs['owner'] == 'player:3':
                expected = ([1, 10], [2, 5]) if index < 2 else ([1, 11], [0, 6])
                native = lambda base: [base['project']['id'], base['resources']['minerals']]
                remaining = lambda base: {key: value for key, value in base.items() if key not in {'project', 'resources'}}
                if (native(lhs), native(rhs)) != expected or remaining(lhs) != remaining(rhs):
                    raise ProtocolError('Original University Probe branch changed its observed original capital projects')
            elif lhs != rhs:
                raise ProtocolError('Original University Probe changed a separate capital')
        adjusted = deepcopy(first['research'])
        if index < 3:
            adjusted['player:3']['owned_tech_ids'].remove(6)
        if adjusted != second['research']:
            raise ProtocolError('Original University Probe changed an unrelated research field')
        map_tiles, tech_tiles = (census.recover_terrain(base, row['terrain']) for base, row in (
            (map_baseline, first), (tech_baseline, second)))
        transferred = {tuple(tile) for tile in first['probe_tactics']['copied_tiles']} if index == 3 else set()
        for known, reference in zip(map_tiles, tech_tiles, strict=True):
            expected_row = reference.copy()
            if tuple(known[1:3]) in transferred:
                expected_row[6] |= 8
            if known != expected_row:
                raise ProtocolError('Original University Probe changed terrain beyond the observed world-map copy')
