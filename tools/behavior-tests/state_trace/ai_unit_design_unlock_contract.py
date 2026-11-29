"""Validate the original University starting-technology design comparison."""

from copy import deepcopy
from pathlib import Path

from compare import read_json
from protocol import ProtocolError
from state_trace import ai_original_unit_design_contract as prior


SOURCE = Path(__file__).resolve()
CASES = SOURCE.parent / 'cases/ai-unit-design-unlock.json'
DOCUMENT = SOURCE.parent / 'ai-unit-design-unlock-contract.md'
PREFIX_RECORD = SOURCE.parent / 'observations/smacx-gog-2.0-ai-original-unit-design.json'
PREFIX_CASE = 'gaian-original-rival-design-creation-and-morgan-production'
PROFILE = 'ai-unit-design-unlock-v1'
PHASES = prior.PHASES[:5]
UNIVERSITY = 'player:3'
STOCK_SOURCE_SHA256 = 'c24b19d31e33343c8c4b1890b555dd071e2e2933f76fa747d9d41a32cfc8692d'
GRANT_SOURCE_SHA256 = '564bd807ef46d31762afa57c6022d59ecf634d05e2314b21e6bf96e5daee2844'


def check_input(fixture):
    parent, = read_json(prior.CASES)['cases']
    extra = fixture['university_extra_starting_technology']
    expected = dict(parent['input']['fixture'], profile=PROFILE, registry_through_turn=4,
                    university_extra_starting_technology=extra)
    if extra not in (None, 'Physic') or fixture != expected:
        raise ProtocolError('Original University design unlock differs from the verified single-source-grant fixture')
    return extra is not None


def research(turn, granted):
    owned = [2] if turn == 1 else [0, 2]
    if granted:
        owned.append(3)
    target = (4 if granted else 3) if turn >= 3 else -1
    return dict(owned_tech_ids=owned, target_id=target, accumulated=max(0, turn - 2) * 2)


def check_prefix(points, events, previous, fixture):
    granted = check_input(fixture)
    if [point['id'] for point in points] != PHASES:
        raise ProtocolError('Original University design unlock is missing settled checkpoints')
    for index, (point, old) in enumerate(zip(points, previous[:len(PHASES)], strict=True)):
        expected = deepcopy(old['state'])
        expected['research'][UNIVERSITY] = research(max(1, index), granted)
        observed = {key: value for key, value in point['state'].items() if key != 'university_design_unlock_trace'}
        if observed != expected:
            raise ProtocolError(f"Original University unlock changed unrelated all-player state at {point['id']}")
    expected = [row for row in previous[-1]['state']['unit_design_trace']['events'] if row['turn'] < 4]
    if granted:
        observed = [row for row in events if row.get('owner') != 3]
        expected = [row for row in expected if row.get('owner') != 3]
    else:
        observed = events
    if observed != expected:
        raise ProtocolError('Original University unlock changed unrelated native design or production chronology')


def normalize(points, fixture, events, source):
    granted = check_input(fixture)
    expected_source = GRANT_SOURCE_SHA256 if granted else STOCK_SOURCE_SHA256
    if source != {'original_sha256': STOCK_SOURCE_SHA256, 'loaded_sha256': expected_source}:
        raise ProtocolError('Original University unlock source fingerprint differs from the one-token input')
    if [point['id'] for point in points] != PHASES or len(events) != (28 if granted else 26):
        raise ProtocolError('Original University unlock lost native events or settled years')
    university_events = [row for row in events if row.get('owner') == 3]
    initial_designs = points[0]['state']['unit_designs']['registry']
    scout = initial_designs[prior.STOCK_SCOUT]
    proposed = [(scout, scout)] if granted else []
    if prior.consideration(university_events, 0, 3, [2, 3] if granted else [2], False, proposed):
        raise ProtocolError('Original University unlock emitted an unobserved additional design call')
    for index, point in enumerate(points):
        state = point['state']
        turn = max(1, index)
        prior.prior.check_roster(state, turn, 7, 0 if index == 0 else 24)
        if index != 1:
            prior.prior.check_map_paint(state, turn)
        if state['research'][UNIVERSITY] != research(turn, granted):
            raise ProtocolError('Original University unlock did not retain the observed native tech and research states')
        designs = state['unit_designs']['registry']
        if designs != initial_designs or [row['slot'] for row in designs] != prior.EXPECTED_SLOTS:
            raise ProtocolError('Original University unlock observed a different active design registry')
        city = state['unit_designs']['city_queues'][2]
        if city != {'base_slot': 2, 'owner': 3, 'tile': [12, 8], 'project': 2 if turn == 1 else 0,
                    'minerals': 4 + turn, 'waiting': []}:
            raise ProtocolError('Original University unlock changed the observed University base production route')
        units = [row for row in state['units'] if row['owner'] == UNIVERSITY]
        if len(units) != 1 or units[0]['prototype_id'] != prior.STOCK_SCOUT:
            raise ProtocolError('Original University unlock changed the observed University field unit design')
    return dict(starting_technology_id=3 if granted else None, source=source,
                startup_proposal_result=prior.STOCK_SCOUT if granted else None,
                local_design_slots=[], events=events)
