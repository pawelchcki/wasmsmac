"""Validate original Spartan Recon availability and continued city decisions."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_spartan_rover_contract as prior
from ui.spatial import VIEWPORT_SPACE


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-recon-use.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-recon-use-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-rover.json'
PREFIX_CASE = 'gaian-original-spartan-scout-rover-selection-and-first-unit'
PROFILE = 'ai-spartan-recon-use-v1'
PROPOSAL = 'gaian-design-proposal'
DECLINED = 'gaian-design-proposal-declined'
START, END = 19, 38
PHASES = ['resolved-2119', PROPOSAL, DECLINED, *(f'resolved-{year}' for year in range(2120, 2139))]
UNIT_COUNTS = [11, 11, 12, 12, 12, 12, 12, 12, 9, 9, 9, 10, 10, 11, 11, 11, 11, 11, 11, 11]
SCOUT_TILES = [[38, 24], [2, 24], [6, 24], [10, 24], [14, 24], [18, 24], [22, 24], [25, 25],
               [27, 27], [31, 27], [35, 27], [39, 27], [3, 27], [7, 27], [11, 27],
               [15, 27], [19, 27], [22, 28], [24, 30], [28, 30]]
ROSTER = prior.prior.ROSTER
SPARTANS = prior.FACTION


def check_input(fixture):
    stock, = read_json(prior.CASES)['cases']
    if fixture != dict(stock['input']['fixture'], profile=PROFILE, registry_through_turn=END):
        raise ProtocolError('Original Spartan Recon usage fixture differs from the frozen stock campaign')


def check_prefix(frames, previous):
    for point in previous:
        identity = point['id']
        state, _ = frames[identity]
        wanted = {key: val for key, val in point['state'].items() if key != 'spartan_rover_trace'}
        if state != wanted:
            raise ProtocolError(f'Original Spartan Recon lost the frozen earlier world at {identity}')


def check_proposal(before, opened, declined):
    setup = {key: val for key, val in before.items() if key != 'capital_guard_presentation'}
    observed = {key: val for key, val in opened.items() if key != 'design_proposal_presentation'}
    if setup != observed:
        raise ProtocolError('Original pending design proposal changed unrelated starting world fields')
    paint = opened['design_proposal_presentation']
    items = paint['elements']
    if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
            or items['proposal']['bounds'] != [174, 255, 849, 548]
            or items['proposal-title']['label'] != 'OPERATIONS DIRECTOR'
            or [(items[f'proposal-{name}']['bounds'], items[f'proposal-{name}']['selected'])
                for name in ('no', 'yes', 'ok')] != [([182, 340, 839, 360], True),
                                                     ([182, 362, 839, 382], False),
                                                     ([182, 392, 839, 412], False)]):
        raise ProtocolError('Original Gaian design proposal lost its measured selected No or OK')
    just_after = deepcopy(before)
    just_after['research']['player:1'].update(accumulated=0, target_id=4)
    just_after['ecology']['treasuries']['player:1']['credits'] = 29
    gaian = next(row for row in just_after['unit_designs']['registry'] if row['slot'] == 64)
    gaian['flags'] = 69
    if just_after != declined:
        raise ProtocolError('Original Gaian No confirmation changed unrelated actors, queues or native state')


def spartan_designs(state):
    return [row for row in state['unit_designs']['registry'] if 320 <= row['slot'] < 384]


def check_world(points, fixture):
    check_input(fixture)
    if [point['id'] for point in points] != PHASES:
        raise ProtocolError('Original Spartan Recon calendar, proposal or settled endpoints differ')
    baseline, open_, declined, *later = (point['state'] for point in points)
    check_proposal(baseline, open_, declined)
    scout, recon = spartan_designs(baseline)
    if (scout, recon) != (prior.prior.design(320, 'Scout Rover', 1, 0, 0, 5),
                        prior.prior.design(321, 'Recon Rover', 1, 1, 0, 197)):
        raise ProtocolError('Original Spartan Recon starts with the exact active armed design')
    available_later = dict(recon, flags=5)
    for offset, state in enumerate((baseline, *later)):
        turn = START + offset
        if (state['turn'] != turn or {row['id'] for row in state['players']} != ROSTER
                or set(state['research']) != ROSTER or set(state['ecology']['treasuries']) != ROSTER
                or {row['owner'] for row in state['bases']} != ROSTER or len(state['bases']) != 7
                or len(state['units']) != UNIT_COUNTS[offset] or state['terrain']['tile_count'] != 1600
                or len(state['capital_guard_native']['relations']) != 56):
            raise ProtocolError('Original Spartan Recon missed an all-player roster, actor or terrain projection')
        prior.prior.prior.check_locations(state)
        paint = state['capital_guard_presentation']
        labels = {'mission-year': f'MISSION YEAR {2100 + turn}', 'gaia-city': "GAIA'S LANDING",
                  'turn-complete': 'TURN COMPLETE', 'gaian-unit': 'COLONY POD' if turn >= 32 else 'FORMERS'}
        if ((paint['space'], paint['size']) != (VIEWPORT_SPACE, [1024, 768])
                or {key: row['label'] for key, row in paint['elements'].items()} != labels):
            raise ProtocolError('Original Spartan Recon lost the measured Gaian map HUD')
        designs = spartan_designs(state)
        expected = [scout, recon if turn == START else available_later]
        if turn == END:
            expected.extend([prior.prior.design(322, 'Synthmetal Garrison', 0, 0, 1, 197),
                             dict(prior.prior.design(323, 'Laser Squad', 0, 1, 1, 453), cost=3)])
        if designs != expected or len(state['unit_designs']['registry']) != (29 if turn == END else 27):
            raise ProtocolError('Original Spartan Recon lost the observed active designs or their late change')
        queues = state['unit_designs']['city_queues']
        for slot, (queue, city) in enumerate(zip(queues, state['bases'], strict=True)):
            if (queue != {'base_slot': slot, 'owner': int(city['owner'].split(':')[-1]), 'tile': [city['x'], city['y']],
                          'project': city['project']['id'], 'minerals': city['resources']['minerals'], 'waiting': []}):
                raise ProtocolError('Original Spartan Recon lost an original current or waiting city project')
        if queues[prior.BASE] != {'base_slot': 4, 'owner': 5, 'tile': prior.CAPITAL, 'project': 0,
                                  'minerals': offset, 'waiting': []}:
            raise ProtocolError('Original Spartan Recon city did not keep the observed Colony Pod queue')
        slots = (4, 10) if turn <= 26 else (3, 7) if turn == 27 else (2, 6)
        actors = [prior.from_unit(row) for row in prior.standing(state)]
        expected_actors = [dict(prior.actor(prior.ORIGINAL, SCOUT_TILES[offset], 0, 6), slot=slots[0]),
                           dict(prior.actor(prior.BUILT, prior.CAPITAL, 2, 6), slot=slots[1])]
        if actors != expected_actors or any(state['native_entity_locations']['units'][f'unit-slot:{slot}']['visibility_mask'] & 2
                                            for slot in slots):
            raise ProtocolError('Original Spartan Recon differs from the two observed Scout actors and native visibility')
        tech = state['research'][SPARTANS]
        expected_tech = ({'owned_tech_ids': [3, 5], 'target_id': 0, 'accumulated': 8} if turn == START else
                         {'owned_tech_ids': [0, 1, 3, 5], 'target_id': 6, 'accumulated': 0} if turn == END else
                         {'owned_tech_ids': [0, 3, 5], 'target_id': 1, 'accumulated': offset - 1})
        if tech != expected_tech or state['ecology']['treasuries'][SPARTANS]['credits'] != 12 + offset:
            raise ProtocolError('Original Spartan Recon lost its observed technology or treasury progression')


def city_event(kind, turn, minerals, **extra):
    return dict(prior.city_event(kind, turn, minerals, 0, **extra), base_slot=prior.BASE)


def normalize(points, fixture, events):
    check_world(points, fixture)
    expected = []
    for turn in range(START, END):
        stock = turn - START
        expected.extend((city_event('production-entry', turn, stock),
                         city_event('production-return', turn, stock + 1, result=0)))
        if turn in (START, END - 1):
            expected.extend((city_event('selection-entry', turn, stock + 1),
                             city_event('selection-return', turn, stock + 1, selected=0)))
    if events != expected:
        raise ProtocolError('Original Spartan Recon production and selector chronology differs from the watched route')
    return {'events': events, 'available_design': 321, 'colony_pod_selection_years': [2120, 2138],
            'retained_actor_design': 320, 'new_spartan_designs_2138': [322, 323]}
