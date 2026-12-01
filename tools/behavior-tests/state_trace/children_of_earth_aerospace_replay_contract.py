"""Validate the measured original Children of Earth Aerospace transition."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require


CASES = Path(__file__).with_name('cases') / 'children-of-earth-aerospace-replay.json'
ROUTE = ('MY2961', 'MY2962', 'MY2963', 'MY2964', 'MY2965', 'before-capital-located', 'before-base',
         'before-picker', 'before-cancel', 'before-return', 'completion', 'proceed-focus', 'MY2966',
         'postinstall-capital-located', 'postinstall-base', 'postinstall-picker', 'postinstall-focus', 'confirmed',
         'returned')


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


def click(point, key, xy):
    require(point['input'] == {'control': key, 'click_viewport_point': xy},
            'Original Aerospace route input differs')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom,
            'Original Aerospace route input misses its measured control')


def catalogue(point):
    native = point['catalogue']
    options = native['options']
    first, selected = native['first_index'], native['selected_index']
    last = min(len(options), first + native['visible_capacity'])
    require(0 <= first <= selected < last <= len(options) and native['visible_capacity'] == 20,
            'Original Aerospace catalogue page or selected slot differs')
    visible = [item for item in point['locations']['elements'] if item['role'] == 'option']
    require([(entry['id'], entry['native_id'], entry['label'], entry['selected']) for entry in visible] ==
            [(f'option-{index}', options[index]['native_id'], options[index]['label'], index == selected)
             for index in range(first, last)], 'Original Aerospace catalogue paint differs from its ordered native list')
    return options, selected


def scope(output, fixture):
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2961) and
            elements(output['load']['selector'])['file-row']['selected'] and
            elements(output['load']['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(output['load']['summary'])['mission-year']['label'] == 'MISSION YEAR 2961',
            'Original TRACE860 save selector or source date differs')
    trace = output['trace']
    require(tuple(point['id'] for point in trace) == ROUTE and output['end'] == 'confirmed',
            'Original Aerospace installation and confirmation route differs')
    for point in trace:
        require(point['native_counts']['factions'] == 7 and point['native_counts']['tiles'] == 1600 and
                point['native_counts']['cities'] == len(point['cities']) and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{owner}' for owner in range(1, 8)},
                'Original TRACE860 full observation scope differs')
        require(all(point['city'][key] == value for key, value in fixture['city'].items()) and
                any(all(row[key] == point['city'][key] for key in ('native_slot', 'owner_slot', 'tile_xy', 'name'))
                    for row in point['cities']), 'Original Children of Earth is not bound to the capital site')
    return {point['id']: point for point in trace}


def validate(output, fixture):
    points = scope(output, fixture)
    early, late = ROUTE[:10], ROUTE[10:]
    require([points[key]['native_turn'] for key in early] == [861, 862, 863, 864, 865] + [865] * 5 and
            all(points[key]['native_turn'] == 866 for key in late),
            'Original Aerospace installation clocks differ')
    modal_keys = {'before-picker', 'completion', 'proceed-focus', 'postinstall-picker', 'postinstall-focus'}
    require({key for key, row in points.items() if row['modal']} == modal_keys and
            all(points[key]['modal'] == 1 for key in modal_keys), 'Original Aerospace modal lifecycle differs')
    require([points[key]['city']['minerals'] for key in early] == [59, 60, 61, 62, 63] + [63] * 5 and
            all((points[key]['city']['project'], points[key]['city']['facilities']) == (-29, [1, 3, 4, 6, 7])
                for key in early) and
            all(points[key]['city']['facilities'] == [1, 3, 4, 6, 7, 29] and points[key]['city']['minerals'] == 0
                for key in late), 'Original Aerospace mineral balance or installation differs')
    require([points[key]['city']['project'] for key in late] == [-29, -29] + [-69] * 5 + [-67, -67],
            'Original Aerospace to orbital project lifecycle differs')

    before, initial, focused = (points[key] for key in ('before-picker', 'postinstall-picker', 'postinstall-focus'))
    old, old_selection = catalogue(before)
    new, initial_selection = catalogue(initial)
    options, new_selection = catalogue(focused)
    require(old_selection == 19 and before['catalogue']['first_index'] == 0 and len(old) == 23 and
            old[old_selection] == {'native_id': 29, 'label': 'Aerospace Complex', 'details': ['1 turns', '+2 Morale:Air']},
            'Original pre-installation Aerospace production card differs')
    targets = {(option['id'], option['name']) for option in fixture['orbital_options']}
    require(not targets.intersection((entry['native_id'], entry['label']) for entry in old) and
            {(entry['native_id'], entry['label']) for entry in new} >= targets and len(new) == 24 and
            not any((entry['native_id'], entry['label']) == (29, 'Aerospace Complex') for entry in new) and
            new == options and initial_selection == 22 and new_selection == 21 and
            (new[new_selection]['native_id'], new[new_selection]['label']) == (67, 'Orbital Power Transmitter'),
            'Original post-installation orbital availability or focus differs')

    for key in ('MY2961', 'MY2962', 'MY2963', 'MY2964', 'before-return'):
        click(points[key], 'turn-complete-label', fixture['end_turn_click'])
    for key in ('MY2965', 'MY2966'):
        click(points[key], 'world-map', [800, 657])
    for key in ('before-capital-located', 'postinstall-capital-located'):
        entry = points[key]
        require(entry['input'] == {'click_viewport_point': entry['capital_center_xy'],
                                   'target_tile_xy': fixture['city']['tile_xy']} and
                elements(entry)['city-map-label']['label'] == 'CHILDREN OF EARTH',
                'Original Aerospace capital paint or map input differs')
    click(points['before-base'], 'change', [187, 724])
    click(before, 'cancel', [665, 515])
    click(points['completion'], 'proceed', [510, 452])
    click(points['proceed-focus'], 'ok', [675, 482])
    click(points['postinstall-base'], 'change', [187, 724])
    click(initial, f'option-{new_selection}', [377, 445])
    click(focused, 'ok', [562, 515])
    require(points['completion']['notice_focus'] == 'zoom' and points['proceed-focus']['notice_focus'] == 'proceed' and
            elements(points['postinstall-base'])['installed-aerospace']['label'] == 'AEROSPACE COMPLEX' and
            all(points[key]['input'] == {'key': 'Escape'} for key in ('before-cancel', 'confirmed')) and
            'input' not in points['returned'], 'Original Aerospace Proceed focus or bounded return differs')
    return output
