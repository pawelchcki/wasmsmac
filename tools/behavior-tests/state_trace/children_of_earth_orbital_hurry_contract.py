"""Validate the bounded original TRACE870 transmitter transaction and launch."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require


CASES = Path(__file__).with_name('cases') / 'children-of-earth-orbital-hurry.json'
ROUTE = ('loaded', 'pre-main', 'pre-hq', 'pre-summary', 'pre-closed', 'capital-located', 'before-base',
         'quote', 'declined', 'quote-reopened', 'full-focus', 'paid', 'paid-map', 'paid-main', 'paid-hq',
         'paid-summary', 'paid-closed', 'completion', 'proceed-focus', 'settled', 'post-main', 'post-hq',
         'post-summary', 'returned')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def click(point, key, xy):
    require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy},
            'Original Orbital route input differs')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom,
            'Original Orbital route input misses its measured control')


def validate(output, fixture):
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2971) and
            elements(output['load']['selector'])['file-row']['selected'] and
            elements(output['load']['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(output['load']['summary'])['mission-year']['label'] == 'MISSION YEAR 2971',
            'Original TRACE870 load or viewport differs')
    trace = output['trace']
    require(tuple(point['id'] for point in trace) == ROUTE and output['end'] == 'returned',
            'Original Orbital transaction and launch route differs')
    points = {point['id']: point for point in trace}
    for point in trace:
        require(point['native_counts']['factions'] == 7 and point['native_counts']['tiles'] == 1600 and
                point['native_counts']['cities'] == len(point['cities']) and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{owner}' for owner in range(1, 8)},
                'Original TRACE870 census or factions differ')
        city = point['city']
        require(all(city[key] == value for key, value in fixture['city'].items()) and
                fixture['installed_aerospace_id'] in city['facilities'] and not city['waiting'] and
                any(row['native_slot'] == city['native_slot'] and row['tile_xy'] == city['tile_xy']
                    for row in point['cities']), 'Original orbital city location or facility differs')
    require([point['native_turn'] for point in trace] == [871] * 17 + [872] * 7 and
            {point['id'] for point in trace if point['modal']} == {
                'pre-hq', 'pre-summary', 'paid-hq', 'paid-summary', 'post-hq', 'post-summary',
                'quote', 'quote-reopened', 'full-focus', 'completion', 'proceed-focus'},
            'Original Orbital native clock or modal boundary differs')
    for key in ('quote', 'quote-reopened', 'full-focus'):
        row = points[key]
        expected_focus = 'full' if key == 'full-focus' else 'never-mind'
        require(row['quote'] == {'cost': 364, 'reserve': 1238} and row['quote_focus'] == expected_focus and
                [name for name, element in elements(row).items() if element.get('selected')] == [expected_focus],
                'Original Orbital quote, funds, or focus differs')
    require([(point['city']['project'], point['city']['minerals'], point['faction_credits']['player:1']) for point in trace] ==
            [(-67, 5, 1238)] * 11 + [(-67, 96, 874)] * 6 + [(-67, 1, 874)] * 2 + [(-69, 1, 879)] * 5,
            'Original Orbital cancel, paid stock, completion, or settled project differs')
    require([[city['energy'] for city in point['gaian_intakes']] for point in trace] == [[3, 2]] * 19 + [[4, 3]] * 5,
            'Original Gaian city stored energy samples differ')
    for key, bound, count in (('pre-summary', [571, 126, 578, 135], 0), ('paid-summary', [571, 126, 578, 135], 0),
                              ('post-summary', [572, 126, 577, 135], 1)):
        point = points[key]
        rows = point['satellite_rows']
        require([row['owner_slot'] for row in rows] == list(range(1, 8)) and point['selected_tab'] == 'satellite-summary' and
                all(row['counters'] == {
                    'hydroponics': 0, 'nessus': 0, 'transmitter': count if row['owner_slot'] == 1 else 0,
                    'defense': '0/0', 'survey': 0} for row in rows) and
                elements(point)['faction-1-transmitter']['bounds'] == bound and
                point['uninterrupted_transmitter_count'] == count, 'Original Satellite Summary counts or geography differ')
        click(point, 'close', [636, 520])
    for prefix in ('pre', 'paid', 'post'):
        click(points[prefix + '-main'], 'hq', [27, 375])
        click(points[prefix + '-hq'], 'orbital', [260, 610])
    for key, control, xy in (
        ('pre-closed', 'world-map', [800, 657]), ('before-base', 'hurry', [187, 744]), ('quote', 'ok', [510, 460]),
        ('declined', 'hurry', [187, 744]), ('quote-reopened', 'full', [510, 408]), ('full-focus', 'ok', [510, 460]),
        ('paid-closed', 'turn-complete-label', fixture['end_turn_click']), ('completion', 'proceed', [510, 452]),
        ('proceed-focus', 'ok', [675, 482]),
    ):
        click(points[key], control, xy)
    require(points['capital-located']['pointer_input']['target_tile_xy'] == fixture['city']['tile_xy'] and
            points['paid']['key_input'] == {'key': 'Escape'} and points['completion']['notice_focus'] == 'zoom' and
            points['proceed-focus']['notice_focus'] == 'proceed' and 'pointer_input' not in points['returned'],
            'Original Orbital confirmation or final map differs')
    return output
