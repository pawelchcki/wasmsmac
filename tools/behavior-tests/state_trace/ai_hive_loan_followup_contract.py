"""Validate the two original loan choices from the same measured Hive offer."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_hive_energy_loan_contract as loan
from state_trace import ai_spartan_expansion_contract as census


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-hive-loan-followup.json'
DOCUMENT = DIRECTORY / 'ai-hive-loan-followup-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-hive-energy-loan.json'
PROFILE = 'ai-hive-loan-followup-v1'
PREFIX_STEPS = loan.PHASES[1:loan.PHASES.index('loan-offered') + 1]
SETTLED = 'settled-year-2102'
PHASES = ('loan-offered', 'decision-selected', 'further-business', 'returned-to-map', SETTLED)
DECISIONS = ('accept-loan', 'refuse-loan')
ROSTER = {f'player:{owner}' for owner in range(1, 8)}
TURN_GLYPHS = {'mission-year': ('MISSION YEAR 2102', [789, 729, 889, 738]),
               'turn-complete': ('TURN COMPLETE', [839, 579, 957, 589])}


def check_input(case_input):
    frozen, = read_json(loan.CASES)['cases']
    base = frozen['input']
    decision = case_input['fixture']['requested_outcome']
    if decision not in DECISIONS:
        raise ProtocolError('Original loan follow-up requires the observed accept or refuse control')
    actions = base['actions'][:len(PREFIX_STEPS) + 1] + [dict(id=label, kind=kind) for label, kind in (
        ('decision-selected', 'select-acceptance' if decision == 'accept-loan' else 'keep-refusal-selected'),
        ('further-business', 'confirm-original-loan-decision'), ('returned-to-map', 'end-original-call'),
        (SETTLED, 'hold-human-and-end-turn'),
    )]
    points = [dict(id=label, after_action=label) for label in PHASES]
    fixture = dict(base['fixture'], profile=PROFILE, requested_outcome=decision)
    if case_input != dict(fixture=fixture, actions=actions, checkpoints=points):
        raise ProtocolError('Original loan follow-up differs from the declared narrow paired route')


def check_locations(state, baseline):
    grid = census.recover_terrain(baseline, state['terrain'])
    tiles = {tuple(row[1:3]): row for row in grid}
    for domain in ('bases', 'units'):
        expected = {actor['id']: {'tile': [actor['x'], actor['y']],
                                  'visibility_mask': tiles[actor['x'], actor['y']][6]} for actor in state[domain]}
        if state['native_entity_locations'][domain] != expected:
            raise ProtocolError('Original loan actor location does not match its native tile')
    return grid


def normalize(points, decision):
    if [point['id'] for point in points] != list(PHASES) or decision not in DECISIONS:
        raise ProtocolError('Original loan follow-up checkpoints or decision differ')
    states = {point['id']: point['state'] for point in points}
    offered, selected, response, closed, settled = (states[label] for label in PHASES)
    before = offered['diplomacy']['relationships']
    if loan.gift.credits(before) != [11, 250] or loan.prefix.bilateral(before) != [0x100020E] * 2:
        raise ProtocolError('Original loan follow-up changed the observed offer treasury or Treaty')
    baseline = offered['terrain']['tiles']
    physical = ('turn', 'map', 'players', 'research', 'units', 'bases', 'native_entity_locations', 'native_camera')
    amounts = [94, 167] if decision == 'accept-loan' else [11, 250]
    for phase, state in states.items():
        native = state['diplomacy']
        grid = check_locations(state, baseline)
        if {row['id'] for row in state['players']} != ROSTER or set(native['relationships']) != ROSTER:
            raise ProtocolError('Original loan follow-up missed part of the faction roster')
        if phase == SETTLED:
            paint = state['turn_paint']
            glyphs = {name: (row['label'], row['bounds']) for name, row in paint['elements'].items()}
            if (state['turn'] != 2 or (native['session'], native['modal'], native['peer_slot'], native['commlink']) != (0, 0, 7, 0)
                    or (paint['space'], paint['size']) != (loan.spatial.VIEWPORT_SPACE, loan.SIZE) or glyphs != TURN_GLYPHS):
                raise ProtocolError('Original loan follow-up did not settle on the measured next ordinary map turn')
            after = [93, 169] if decision == 'accept-loan' else [12, 250]
            if loan.gift.credits(native['relationships']) != after:
                raise ProtocolError('Original loan follow-up changed the paired next-turn treasury result')
            continue
        if any(state[key] != offered[key] for key in physical) or grid != baseline:
            raise ProtocolError('Original loan discussion changed the preturn physical world')
        view = {'loan-offered': phase, 'decision-selected': 'accept-selected' if decision == 'accept-loan' else 'loan-offered',
                'further-business': 'loan-accepted', 'returned-to-map': 'returned-to-map'}[phase]
        loan.check_presentation(view, state)
        expected = deepcopy(before)
        if phase in ('further-business', 'returned-to-map'):
            expected['player:1']['energy'], expected['player:2']['energy'] = amounts
            expected['player:2']['patience'][1] = 1
        if phase == 'returned-to-map':
            for owner, peer in loan.prefix.PAIR:
                expected[owner]['status'][peer] = 0x8900020E
        if native['relationships'] != expected or native['peer_slot'] != 2 or native['commlink'] != 0:
            raise ProtocolError(f'Original loan follow-up changed the observed native relationships at {phase}')
    books = [state['diplomacy']['relationships'] for state in (offered, selected, response, closed, settled)]
    amounts_by_phase = {phase: loan.gift.credits(book) for phase, book in zip(PHASES, books, strict=True)}
    turn_delta = [after - before for before, after in zip(amounts_by_phase['returned-to-map'], amounts_by_phase[SETTLED], strict=True)]
    return {'decision': decision, 'offered_terms': loan.TERMS, 'treasuries': amounts_by_phase, 'turn_delta': turn_delta,
            'hive_patience': [book['player:2']['patience'][1] for book in books],
            'bilateral_status': [loan.prefix.bilateral(book) for book in books]}


def check_pair(rows):
    accepted, refused = ([point['state'] for point in row['output']['checkpoints']] for row in rows)
    if accepted[0] != refused[0]:
        raise ProtocolError('Original loan choices did not share the exact same offer and all-player world')
    for left, right in zip(accepted[2:4], refused[2:4], strict=True):
        if left['loan_presentation'] != right['loan_presentation']:
            raise ProtocolError('Original loan choices changed the recorded common further business or map')
    original, control = accepted[-1], refused[-1]
    result, baseline = original['loan_followup'], control['loan_followup']
    if (result['decision'], baseline['decision']) != DECISIONS:
        raise ProtocolError('Original loan paired cases did not exercise both decisions')
    remaining = deepcopy(original['diplomacy'])
    for owner in ('player:1', 'player:2'):
        remaining['relationships'][owner]['energy'] = control['diplomacy']['relationships'][owner]['energy']
    ignored = {'diplomacy', 'loan_followup'}
    if (remaining != control['diplomacy']
            or {key: value for key, value in original.items() if key not in ignored}
            != {key: value for key, value in control.items() if key not in ignored}):
        raise ProtocolError('Original loan comparison changed the settled nonpayment observations')
    difference = [value - other for value, other in zip(result['turn_delta'], baseline['turn_delta'], strict=True)]
    if difference != [-loan.TERMS['annual_payment'], loan.TERMS['annual_payment']]:
        raise ProtocolError('Original loan repayment contrast differed from the stated annual payment')
