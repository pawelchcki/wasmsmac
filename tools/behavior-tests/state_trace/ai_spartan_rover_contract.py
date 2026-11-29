"""Validate original Spartan design selection and the first capital-built Rover."""

from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_original_unit_design_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-spartan-rover.json'
DOCUMENT = SOURCE.parent / 'ai-spartan-rover-contract.md'
SOCIAL_RECORD = prior.PREFIX_RECORD
SOCIAL_CASE = prior.PREFIX_CASE
DESIGN_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-original-unit-design.json'
DESIGN_CASE = 'gaian-original-rival-design-creation-and-morgan-production'
PROFILE = 'ai-spartan-rover-v1'
END_TURN = 19
PHASES = [*prior.prior.PHASE_PREFIX, *prior.prior.ALERTS, *(f'resolved-{year}' for year in range(2112, 2120))]
FACTION, CAPITAL, BASE, DESIGN, RECON = 'player:5', [32, 20], 4, 320, 321
ORIGINAL, BUILT = 4, 10


def check_input(fixture):
    base, = read_json(prior.CASES)['cases']
    expected = dict(base['input']['fixture'], profile=PROFILE, registry_through_turn=END_TURN)
    if fixture != expected:
        raise ProtocolError('Original Spartan Rover needs the unmodified seeded stock campaign')


def world_only(state):
    return {key: value for key, value in state.items()
            if key not in ('unit_designs', 'unit_design_trace', 'university_social_completion', 'spartan_rover_trace')}


def check_prefix(points, social, designs):
    for actual, old in zip(points[:len(social)], social, strict=True):
        if actual['id'] != old['id'] or world_only(actual['state']) != world_only(old['state']):
            raise ProtocolError(f"Original Spartan Rover world differs from the frozen campaign at {actual['id']}")
    for actual, old in zip(points[:len(designs)], designs, strict=True):
        if actual['id'] != old['id'] or actual['state']['unit_designs'] != old['state']['unit_designs']:
            raise ProtocolError(f"Original Spartan Rover registry or queues differ at {actual['id']}")


def actor(slot, tile, order, spent):
    return dict(slot=slot, owner=5, design=DESIGN, tile=tile, order=order, spent=spent, damage=0,
                home=BASE if slot == BUILT else -1)


def standing(state):
    return [row for row in state['units'] if row['owner'] == FACTION]


def from_unit(row):
    return dict(slot=row['native_slot'], owner=5, design=row['prototype_id'], tile=[row['x'], row['y']],
                order=row['order_code'], spent=row['movement_spent_thirds'], damage=row['damage'],
                home=row['home_native_slot'])


def check_world(points, fixture):
    check_input(fixture)
    if [point['id'] for point in points] != PHASES:
        raise ProtocolError('Original Spartan Rover capture lost a settled year or Gaian alert')
    scout = prior.design(DESIGN, 'Scout Rover', 1, 0, 0, 197)
    recon = prior.design(RECON, 'Recon Rover', 1, 1, 0, 197)
    after_award = dict(scout, flags=5)
    for point in points:
        identity, state = point['id'], point['state']
        turn = state['turn']
        count = 7 + (turn >= 5) + (turn >= 8) + (turn >= 9) + (turn == END_TURN)
        prior.prior.check_roster(state, turn, count, 0 if identity == 'held' else 24)
        if 'capital_guard_presentation' in state:
            prior.prior.check_map_paint(state, turn)
        native = state['unit_designs']
        registry = native['registry']
        expected = [scout] if turn <= 10 else [after_award, recon]
        if [row for row in registry if 320 <= row['slot'] < 384] != expected:
            raise ProtocolError('Original Spartan Scout and Recon native design states diverged')
        slots = [row['slot'] for row in registry]
        expected_slots = prior.EXPECTED_SLOTS + ([RECON] if turn >= 11 else [])
        if turn == END_TURN:
            expected_slots = [*expected_slots[:23], 64, *expected_slots[23:]]
        if slots != expected_slots:
            raise ProtocolError('Original Spartan Rover missed an active stock or faction design slot')
        queues = native['city_queues']
        for slot, (queue, city) in enumerate(zip(queues, state['bases'], strict=True)):
            if (queue != {'base_slot': slot, 'owner': int(city['owner'].split(':')[-1]), 'tile': [city['x'], city['y']],
                          'project': city['project']['id'], 'minerals': city['resources']['minerals'], 'waiting': []}):
                raise ProtocolError('Original Spartan Rover missed an all-player current or waiting city project')
        capital = queues[BASE]
        project = 2 if turn == 1 else 0 if turn in (2, END_TURN) else DESIGN
        stock = 5 if turn == 1 else 6 if turn == 2 else 0 if turn == END_TURN else turn + 3
        if (capital['tile'], capital['owner'], capital['project'], capital['minerals']) != (CAPITAL, 5, project, stock):
            raise ProtocolError('Original Sparta Command changed its observed queue or mineral stock')
        units = standing(state)
        if [row['native_slot'] for row in units] != ([ORIGINAL, BUILT] if turn == END_TURN else [ORIGINAL]):
            raise ProtocolError('Original Spartan Rover lost the initial/new actor identities')
        if any(row['prototype_id'] != DESIGN or state['native_entity_locations']['units'][row['id']]['visibility_mask'] & 2
               for row in units):
            raise ProtocolError('Original Spartan Rover changed actual design or native vs paint visibility')
    return scout, recon, after_award


def city_event(kind, turn, minerals, project=DESIGN, **extra):
    return dict(kind=kind, turn=turn, owner=5, x=CAPITAL[0], y=CAPITAL[1],
                minerals=minerals, project_id=project, **extra)


def selection_events():
    rows = []
    for previous, before in ((0, 7), (DESIGN, 6)):
        rows.extend((city_event('selection-entry', 2, before, previous),
                     city_event('selection-return', 2, before, previous, selected=DESIGN),
                     city_event('commit-entry', 2, before, previous, selected=DESIGN),
                     city_event('commit-return', 2, 6)))
    return rows


def action(kind, unit, **extra):
    return dict(kind='rover-action-' + kind, turn=18, actor=unit, **extra)


def original_movement(before, after, order, before_spent, after_spent):
    rows = [action('entry', actor(ORIGINAL, [before, 24], order, before_spent))]
    coordinates = [[-1, 24], [-1, -1], [-2, -1], [-2, -2],
                   [-1, -2], [-1, -1], [after, -1], [after, 24]]
    writes = ('lift-x', 'lift-y', 'drop-x', 'drop-y') * 2
    for write, tile in zip(writes, coordinates, strict=True):
        rows.append(dict(kind='rover-position-write', turn=18, write=write,
                         actor=actor(ORIGINAL, tile, 24, after_spent)))
    rows.append(action('return', actor(ORIGINAL, [after, 24], 0, after_spent), result=0))
    return rows


def normalize(points, fixture, events):
    scout, recon, after_award = check_world(points, fixture)
    rows = prior.consideration(events, 0, 5, [5], False, [(None, scout)])
    selected = selection_events()
    if rows[:len(selected)] != selected:
        raise ProtocolError('Original Spartan queue did not select and retain the real Scout Rover')
    rows = prior.consideration(rows[len(selected):], 10, 5, [3, 5], True, [(None, recon), (after_award, after_award)])
    expected = []
    for turn in range(12, 18):
        expected.extend((city_event('production-entry', turn, turn + 3),
                         city_event('production-return', turn, turn + 4, result=0)))
    expected.extend((city_event('production-entry', 18, 21),
                     city_event('rover-create-entry', 18, 0, units=10, prototype=after_award),
                     dict(kind='rover-create-return', turn=18, units=11, actor=actor(BUILT, CAPITAL, 0, 0)),
                     city_event('production-return', 18, 0, 0, result=0),
                     action('entry', actor(BUILT, CAPITAL, 24, 0)),
                     action('return', actor(BUILT, CAPITAL, 2, 6), result=1)))
    expected.extend(original_movement(34, 36, 24, 0, 3))
    expected.extend(original_movement(36, 38, 0, 3, 6))
    if rows != expected:
        raise ProtocolError('Original Spartan production, birth or first Rover actions differ from observed native order')
    final = [from_unit(row) for row in standing(points[-1]['state'])]
    if final != [actor(ORIGINAL, [38, 24], 0, 6), actor(BUILT, CAPITAL, 2, 6)]:
        raise ProtocolError('Original Spartan Rover first actions disagree with both settled actor states')
    return {'events': events, 'sparta_command': CAPITAL, 'startup_scout_design': DESIGN,
            'scout_first_selected_year': 2103, 'armed_recon_design': RECON, 'recon_first_registered_year': 2111,
            'built_scout_slot': BUILT, 'scout_built_year': 2119, 'first_actor_action_slots': [BUILT, ORIGINAL, ORIGINAL]}
