"""Verify the original opening research event sequence against all settled research fields."""

from pathlib import Path

from protocol import ProtocolError


SOURCE = Path(__file__).resolve()
DIRECTORY = SOURCE.parent
CASES = DIRECTORY / 'cases/ai-first-research-targets.json'
DOCUMENT = DIRECTORY / 'ai-first-research-targets-contract.md'
PREFIX_RECORD = DIRECTORY / 'observations/smacx-gog-2.0-ai-later-opening-turns.json'
PROFILE = 'ai-rivals-first-research-targets-v1'
CAPITALS = {2: [1, 3], 3: [12, 8], 4: [37, 53], 5: [32, 20], 6: [9, 13], 7: [14, 60]}
# (Native turn, owner): contribution, comparison requirement when reached.
LAB_CALLS = {
    2: {2: (0, None), 3: (2, None), 4: (1, None), 5: (1, None), 6: (0, None), 7: (1, None)},
    3: {2: (1, None), 3: (2, 10), 4: (2, 10), 5: (1, 10), 6: (0, None), 7: (1, 10)},
}
SELECTIONS = {(2, 3): 32, (2, 4): 45, (2, 5): 3, (2, 7): 6, (3, 2): 3}
TECH_IDS = sorted(set(SELECTIONS.values()))
WORLD_KEYS = ('turn', 'map', 'players', 'bases', 'units', 'research')


def event(kind, turn, owner, **fields):
    return dict(kind=kind, turn=turn, owner=owner, **fields)


def owning_capital(world, owner):
    matches = [base for base in world['bases'] if base['owner'] == f'player:{owner}']
    if len(matches) != 1 or [matches[0]['x'], matches[0]['y']] != CAPITALS[owner]:
        raise ProtocolError('Original first research call lost its independently observed capital')
    return matches[0]


def call_sequence(turn, owner, before, after):
    city = owning_capital(before, owner)
    owning_capital(after, owner)
    player = f'player:{owner}'
    start, settled = before['research'][player], after['research'][player]
    contribution, required = LAB_CALLS[turn][owner]
    selected = SELECTIONS.get((turn, owner))
    read = dict(labs=start['accumulated'], target=start['target_id'], owned=start['owned_tech_ids'])
    credited = dict(read, labs=read['labs'] + contribution)
    result = credited
    rows = [event('research-entry', turn, owner, city_slot=owner - 1, tile=CAPITALS[owner],
                  contribution=contribution, **read)]
    if selected is not None:
        if read['target'] != -1 or contribution <= 0 or selected in read['owned']:
            raise ProtocolError('Original first research selection lacks its observed starting context')
        result = dict(credited, target=selected)
        rows.extend([
            event('selection-entry', turn, owner, **credited),
            event('chooser-entry', turn, owner, arguments=[owner, 0, -1, 0], **credited),
            event('chooser-return', turn, owner, result=selected, **credited),
            event('target-write', turn, owner, **result),
            event('selection-return', turn, owner, result=selected, **result),
        ])
    elif required is not None:
        if credited['target'] < 0 or credited['labs'] >= required:
            raise ProtocolError('Original first research comparison lacks its observed below-threshold operands')
        rows.append(event('threshold-test', turn, owner, required=required, **credited))
    expected = dict(accumulated=result['labs'], target_id=result['target'], owned_tech_ids=result['owned'])
    if settled != expected:
        raise ProtocolError('Original first research call did not reach the observed settled labs and target')
    rows.extend([event('research-return', turn, owner, **result),
                 event('faction-dispatch', turn, owner, faction=owner)])
    summary = dict(from_turn=turn, settled_turn=turn+1, owner=player, capital=city['id'],
                   location=CAPITALS[owner], contribution=contribution, before=read, after=result,
                   comparison_requirement=required)
    return rows, summary


def check_events(worlds, events):
    expected = []
    calls = []
    for turn in (2, 3):
        before, after = worlds[turn-1:turn+1]
        if (before['turn'], after['turn']) != (turn, turn+1):
            raise ProtocolError('Original first research observed different calendar boundaries')
        if any(set(world['research']) != {f'player:{slot}' for slot in range(1, 8)} for world in (before, after)):
            raise ProtocolError('Original first research requires all seven settled research projections')
        if before['research']['player:1'] != after['research']['player:1']:
            raise ProtocolError('Original first research changed the held Gaian research state')
        for owner in LAB_CALLS[turn]:
            rows, summary = call_sequence(turn, owner, before, after)
            expected.extend(rows)
            calls.append(summary)
        expected.append(event('faction-dispatch', turn+1, 0, faction=0))
    if events != expected:
        raise ProtocolError('Original first research event order, operands, target write or return changed')
    return calls
