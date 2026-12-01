"""Validate the original TRACE970 Probability Mechanics and alternate research route."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't970-probability-research.json'
PLAYERS = {f'player:{owner}' for owner in range(1, 8)}
OFFERS = [(15, 'NANOMETALLURGY'), (61, 'PLANETARY ECONOMICS'), (20, 'UNIFIED FIELD THEORY'), (79, 'FIELD MODULATION')]


def require(condition, message):
    if not condition:
        raise ProtocolError(f'Original TRACE970 {message}')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def validate(output, fixture):
    load = output['load']
    start, *_, end = fixture['years']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            load['requested_year'] == start and load['fresh_native_turn'] == 1 and output['end'] == f'MY{end}',
            'independent loaded research route does not reach its bounded year')
    points = {}
    for point in output['trace']:
        shape = elements(point)
        require(point['id'] not in points and len(shape) == len(point['locations']['elements']) and
                971 <= point['native_turn'] <= 976, 'checkpoint identity or clock differs')
        points[point['id']] = point
        require(set(point['faction_credits']) == set(point['market_slots']) == PLAYERS and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                point['native_counts']['factions'] == 7 and point['native_counts']['tiles'] == 1600 and
                re.fullmatch(r'[0-9a-f]{64}', point['world_sha256']), 'checkpoint lacks the complete original roster')
        for widget in shape.values():
            left, top, right, bottom = widget['bounds']
            require(0 <= left < right <= output['size'][0] and 0 <= top < bottom <= output['size'][1],
                    'element is outside the original viewport')
        if pointer := point.get('pointer_input'):
            require(pointer['control'] in shape, 'input has an unverified original control')
            left, top, right, bottom = shape[pointer['control']]['bounds']
            x, y = pointer['click_viewport_point']
            require(left <= x < right and top <= y < bottom, 'input is outside its original viewport bounds')
        if point.get('notice_kind') == 'hive-energy-market':
            require(point['modal'] == 1 and point['diplomacy_context']['peer_slot'] == 2 and
                    point['painted_deadline_year'] == 2100 + point['market_slots']['player:2']['deadline_turn'],
                    'original market title or native deadline mismatch')
    map_points = [points[f'MY{year}'] for year in fixture['years']]
    require([p['native_turn'] + 2100 for p in map_points] == fixture['years'] and
            all(p['modal'] == 0 for p in map_points), 'ordinary year sequence does not settle')
    player = [p['research'][0] for p in map_points]
    require([(r['target_id'], r['accumulated']) for r in player[:-1]] ==
            [(29, 193), (29, 202), (29, 211), (29, 220), (61, 5)] and
            (player[-1]['target_id'], player[-1]['accumulated']) == (61, 14),
            'original first research credit does not commit the alternate target')
    award, chooser = (points[k] for k in ('probability-mechanics-award', 'research-chooser'))
    require(award['technology'] == fixture['award'] and award['native_turn'] == chooser['native_turn'] == 975 and
            award['modal'] == chooser['modal'] == 1 and award['research'] == chooser['research'] and
            award['research'][0]['target_id'] == -1 and award['research'][0]['accumulated'] == 224 and
            set(award['research'][0]['owned_tech_ids']) - set(player[3]['owned_tech_ids']) == {29} and
            all(29 in r['owned_tech_ids'] and 61 not in r['owned_tech_ids'] for r in player[4:]),
            'original award ownership or pre-selection readback differs')
    require([(row['technology_id'], row['name']) for row in chooser['offers']] == OFFERS and
            [e['id'] for e in elements(chooser).values() if e.get('highlighted')] == ['card-0-0'] and
            chooser['pointer_input']['control'] == 'card-0-1' and
            award['pointer_input'] == {'control': 'ok', 'click_viewport_point': [512, 658]},
            'alternate selection does not use the observed original card')
    require(output['uninterrupted'] == {'choice': fixture['verified_uninterrupted_choice'], 'initial_labs': 5,
                                        'award_native_turn': 975, 'award_actor_count': 560},
            'uninterrupted comparison source differs')
