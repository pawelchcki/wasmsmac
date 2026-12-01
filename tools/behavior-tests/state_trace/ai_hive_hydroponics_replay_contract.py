"""Validate the bounded original TRACE900 Hive Hydroponics observations."""

from copy import deepcopy
from pathlib import Path

from state_trace.ai_believer_reload_contract import require


CASES = Path(__file__).with_name('cases') / 'ai-hive-hydroponics-replay.json'


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def click(point, key, xy):
    require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy},
            'Original Hydroponics trace input differs')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom,
            'Original Hydroponics input misses its measured control')


def repeat_projection(output):
    result = deepcopy(output)
    for point in result['trace']:
        turn = point['native_turn']
        if turn < 910:
            continue
        del point['native_counts']['actors'], point['actor_owner_counts']
        for city in point['city_sites']:
            if city['tile_xy'] == [34, 8] or (turn == 911 and city['tile_xy'] == [9, 13]):
                del city['population']
        if turn == 911:
            del point['faction_credits']['player:2']
            point['research'] = [row for row in point['research'] if row['owner_slot'] != 2]
    return result


def scope(output, fixture):
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 3001) and
            elements(output['load']['selector'])['file-row']['selected'] and
            elements(output['load']['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(output['load']['summary'])['mission-year']['label'] == 'MISSION YEAR 3001',
            'Original TRACE900 load or viewport differs')
    trace = output['trace']
    points = {point['id']: point for point in trace}
    require(len(points) == len(trace), 'Original Hydroponics replay checkpoint identities repeat')
    origin = fixture['builder']
    for point in trace:
        turn, counts = point['native_turn'], point['native_counts']
        owners = set(range(1, 8)) - ({2} if turn == 911 else set())
        require(counts['factions'] == 7 and counts['tiles'] == 1600 and counts['cities'] == len(point['city_sites']) and
                len(point['project_registry_locations']) == 64 and
                [row['owner_slot'] for row in point['research']] == sorted(owners) and
                set(point['faction_credits']) == {f'player:{owner}' for owner in owners},
                'Original TRACE900 all-player world or project registry differs')
        if turn < 910:
            require(set(point['actor_owner_counts']) == set(map(str, range(8))) and
                    sum(point['actor_owner_counts'].values()) == counts['actors'],
                    'Original TRACE900 owner actor accounting differs')
        else:
            require('actors' not in counts and 'actor_owner_counts' not in point,
                    'Original TRACE900 late ambient actor values are outside the repeat')
        for city in point['city_sites']:
            variable_size = (turn >= 910 and city['tile_xy'] == [34, 8]) or (turn == 911 and city['tile_xy'] == [9, 13])
            require(('population' in city) != variable_size, 'Original TRACE900 variable city-size scope differs')
        builder, queue = point['builder'], point['queue']
        require(all(builder[key] == value for key, value in origin.items()) and
                (queue['base_slot'], queue['owner'], queue['tile']) ==
                (builder['native_slot'], builder['owner_slot'], builder['tile_xy']) and
                all(point['builder_intake'][key] == builder[key] for key in ('native_slot', 'owner_slot', 'tile_xy')) and
                point['builder_tile']['tile_xy'] == origin['tile_xy'],
                'Original Hydroponics builder identity, queue or intake binding differs')
        alternate = point['alternate_site']
        require(all(alternate['city'][key] == value for key, value in fixture['alternate_site'].items()) and
                (alternate['queue']['base_slot'], alternate['queue']['owner'], alternate['queue']['tile']) ==
                (alternate['city']['native_slot'], alternate['city']['owner_slot'], alternate['city']['tile_xy']) and
                all(alternate['intake'][key] == alternate['city'][key] for key in ('native_slot', 'owner_slot', 'tile_xy')),
                'Original Hydroponics alternate site or native binding differs')
        if 'launcher' in point:
            launcher = point['launcher']
            require(point['modal'] == 1 and launcher['city']['name'].upper() == point['reported_builder'] and
                    launcher['queue']['project'] == fixture['launch_project']['id'] and
                    (launcher['queue']['base_slot'], launcher['queue']['owner'], launcher['queue']['tile']) ==
                    (launcher['city']['native_slot'], 2, launcher['city']['tile_xy']) and
                    all(launcher['intake'][key] == launcher['city'][key] for key in ('native_slot', 'owner_slot', 'tile_xy')),
                    'Original Hydroponics notice is detached from its Hive builder')
        if 'satellite_rows' in point:
            require([row['owner_slot'] for row in point['satellite_rows']] == list(range(1, 8)) and
                    point['selected_tab'] == 'satellite-summary' and
                    all(len(row['counters']) == 5 for row in point['satellite_rows']),
                    'Original Satellite Summary faction or counter coverage differs')
    return trace, points


ROUTE = ('MY3001', 'baseline-main', 'baseline-hq', 'baseline-summary', 'baseline-closed', 'MY3002', 'MY3003',
         'MY3004', 'MY3005', 'MY3006', 'MY3007', 'launch-1', 'MY3008', 'after-launch-1-main', 'after-launch-1-hq',
         'after-launch-1-summary', 'after-launch-1-closed', 'nano-award', 'nano-chooser', 'MY3009', 'launch-2',
         'perihelion-recession', 'MY3010', 'after-launch-2-main', 'after-launch-2-hq', 'after-launch-2-summary',
         'after-launch-2-closed', 'MY3011', 'final-main', 'final-hq', 'final-summary', 'final-closed')
EVENTS = ('launch-1', 'nano-award', 'nano-chooser', 'launch-2', 'perihelion-recession')
REPORTS = ('baseline', 'after-launch-1', 'after-launch-2', 'final')
TURN_SOURCES = ('baseline-closed', 'MY3002', 'MY3003', 'MY3004', 'MY3005', 'MY3006', 'MY3007',
                'after-launch-1-closed', 'MY3009', 'after-launch-2-closed')


def validate(output, fixture):
    trace, points = scope(output, fixture)
    require(tuple(points) == ROUTE and output['end'] == 'final-closed' and tuple(output['events']) == EVENTS,
            'Original TRACE900 observed continuation route differs')
    require({point['id'] for point in trace if point['modal']} ==
            set(EVENTS) | {f'{name}-{part}' for name in REPORTS for part in ('hq', 'summary')} and
            all(point['selection'] == {'mode': 0, 'selected_native_slot': -1} and 'key_input' not in point for point in trace),
            'Original TRACE900 modal order or passive human route differs')
    for key in TURN_SOURCES:
        click(points[key], 'turn-complete-label', fixture['end_turn_click'])
    expected_builder = [(-30, 80), (-34, 16), (-34, 52), (-34, 79), (131, 28), (-29, 4),
                        (-29, 40), (-29, 76), (-65, 32), (-65, 68), (-65, 104)]
    expected_alternate = [(-15, 26), (-15, 74), (-29, 2), (-29, 45), (-65, 13), (-65, 61),
                          (-65, 109), (-65, 37), (-65, 85), (-65, 13), (-65, 61)]
    years = [points[f'MY{year}'] for year in fixture['years']]
    require([row['native_turn'] for row in years] == list(range(901, 912)) and
            [(row['queue']['project'], row['queue']['minerals']) for row in years] == expected_builder and
            [(row['alternate_site']['queue']['project'], row['alternate_site']['queue']['minerals'])
             for row in years] == expected_alternate and
            [row['builder_intake']['nutrients'] for row in years] == [57] * 8 + [58, 59, 59] and
            [row['alternate_site']['intake']['nutrients'] for row in years] == [67] * 7 + [70, 70, 71, 71],
            'Original TRACE900 observed settled Hive queue or intake journey differs')
    for key, pending, target, minerals, intake, primary_turn, primary_minerals in (
        ('launch-1', 907, 908, 37, 67, 906, 0), ('launch-2', 909, 910, 13, 70, 909, 2),
    ):
        row = points[key]
        launcher = row['launcher']
        previous = row['uninterrupted_builder']
        require((row['native_turn'], row['toward_native_turn'], launcher['city']['native_slot'],
                 launcher['city']['tile_xy'], launcher['queue']['minerals'], launcher['intake']['nutrients']) ==
                (pending, target, 25, [17, 13], minerals, intake) and launcher['city']['name'] == 'Society Grid' and
                29 in launcher['facilities'] and
                (previous['native_turn'], previous['queue']['tile'], previous['queue']['minerals']) ==
                (primary_turn, [14, 60], primary_minerals), 'Original Hydroponics notice or sealed builder comparison differs')
        click(row, 'ok', [511, 432])
    for prefix, turn, count, bound in (
        ('baseline', 901, 0, [367, 175, 374, 184]), ('after-launch-1', 908, 1, [368, 175, 373, 184]),
        ('after-launch-2', 910, 2, [368, 175, 373, 184]), ('final', 911, 2, [368, 175, 373, 184]),
    ):
        row = points[prefix + '-summary']
        require(row['native_turn'] == turn and row['satellite_rows'][1]['counters']['hydroponics'] == count and
                row['uninterrupted_hive_hydroponics'] == count and elements(row)['faction-2-hydroponics']['bounds'] == bound,
                'Original Hive Satellite Summary counter, glyph or date differs')
        click(points[prefix + '-main'], 'hq', [27, 375])
        click(points[prefix + '-hq'], 'orbital', [260, 610])
        click(row, 'close', [636, 520])
    click(points['nano-award'], 'ok', [512, 658])
    click(points['nano-chooser'], 'industrial-nanorobotics', [511, 275])
    click(points['perihelion-recession'], 'ok', [511, 432])
    require(42 in points['nano-award']['research'][0]['owned_tech_ids'] and
            points['nano-chooser']['research'][0]['target_id'] == -1 and points['MY3009']['research'][0]['target_id'] == 73 and
            (points['perihelion-recession']['native_turn'], points['perihelion-recession']['toward_native_turn']) == (910, 910) and
            'pointer_input' not in points['final-closed'], 'Original TRACE900 measured research or closing boundary differs')
    return output
