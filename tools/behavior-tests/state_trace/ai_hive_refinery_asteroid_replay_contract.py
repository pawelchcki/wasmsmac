"""Validate the measured original TRACE830 city and project observations."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require


CASES = Path(__file__).with_name('cases') / 'ai-hive-refinery-asteroid-replay.json'
ROUTE = (*[f'MY{year}' for year in range(2931, 2939)], 'refinery-completion', 'MY2939', 'asteroid', 'MY2940')


def elements(checkpoint):
    return {element['id']: element for element in checkpoint['locations']['elements']}


def contains(bounds, point):
    left, top, right, bottom = bounds
    x, y = point
    return left <= x < right and top <= y < bottom


def validate_scope(output, fixture):
    load = output['load']
    trace = output['trace']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, fixture['years'][0]),
            'Original TRACE830 load or viewport differs')
    require(elements(load['selector'])['file-row']['selected'] and
            elements(load['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == f'MISSION YEAR {fixture["years"][0]}',
            'Original TRACE830 selected filename or mission year differs')
    index = fixture['project']['registry_index']
    width, height = (fixture['campaign'][name] for name in ('width', 'height'))
    origin = fixture['city']
    for point in trace:
        require([row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                [row['owner_slot'] for row in point['research'] if row['is_human']] == [1] and
                set(point['faction_credits']) == {f'player:{owner}' for owner in range(1, 8)},
                'Original TRACE830 faction scope differs')
        cities = point['cities']
        slots = {row['native_slot']: row for row in cities}
        places = {tuple(row['tile_xy']): row for row in cities}
        require(len(slots) == len(places) == len(cities) and all(
            1 <= row['owner_slot'] <= 7 and 0 <= x < width and 0 <= y < height and (x + y) % 2 == 0
            for (x, y), row in places.items()), 'Original TRACE830 city location scope differs')
        city = point['society_grid']
        queue = point['society_queue']
        require(city == places.get(tuple(origin['tile_xy'])) and city['name'] == origin['name'] and
                city['owner_slot'] == origin['owner_slot'] and point['society_tile']['tile_xy'] == origin['tile_xy'] and
                (queue['base_slot'], queue['owner'], queue['tile']) ==
                (city['native_slot'], city['owner_slot'], city['tile_xy']), 'Original Society Grid binding differs')
        registry = point['registry_locations']
        assigned = point['refinery_assignment_slot']
        require(len(registry) == 64 and registry[index] == assigned and
                point['refinery_assignment'] == slots.get(assigned) and (assigned == -1 or assigned == city['native_slot']),
                'Original Living Refinery registry location differs from the native city')
        require(point['native_counts']['factions'] == 7 and point['native_counts']['cities'] == len(cities) and
                point['native_counts']['tiles'] == width * height // 2 and
                point['selection'] == {'mode': 0, 'selected_native_slot': -1},
                'Original TRACE830 native scope or selection differs')
        controls = elements(point)
        if point['modal'] == 0:
            require(controls['mission-year']['label'] == f'MISSION YEAR {2100 + point["native_turn"]}',
                    'Original TRACE830 HUD year differs from the settled native turn')
        if 'turn_input' in point:
            action = point['turn_input']
            require(action == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                               'toward_native_turn': point['native_turn'] + 1} and
                    contains(controls[action['control']]['bounds'], action['click_viewport_point']),
                    'Original TRACE830 turn input differs from measured paint')
        if 'acknowledgment' in point:
            action = point['acknowledgment']
            require(point['modal'] == 1 and action['control'] == 'ok' and
                    contains(controls['ok']['bounds'], action['click_viewport_point']),
                    'Original TRACE830 acknowledgment differs from measured modal paint')
    return trace


def validate(output, fixture):
    trace = validate_scope(output, fixture)
    require(output['end'] == 'MY2940' and output['events'] == ['refinery-completion', 'asteroid'] and
            tuple(point['id'] for point in trace) == ROUTE, 'Original TRACE830 bounded route differs')
    clocks = [(turn, 0) for turn in range(831, 839)] + [(838, 1), (839, 0), (840, 1), (840, 0)]
    require([(point['native_turn'], point['modal']) for point in trace] == clocks,
            'Original TRACE830 clock or modal differs')
    require([point['society_queue']['project'] for point in trace] == [-93] * 9 + [-25] * 3 and
            [point['society_queue']['minerals'] for point in trace] ==
            [170, 260, 281, 211, 224, 269, 360, 267, 0, 0, 26, 26] and
            [point['refinery_assignment_slot'] for point in trace] == [-1] * 8 + [30, 30, 26, 26],
            'Original Living Refinery installation or production differs')
    require([point['dust_word'] for point in trace] == [0] * 10 + [10, 10] and
            [len(point['cities']) for point in trace] == [45] * 10 + [41, 41] and
            [point['camera']['target_tile_xy'] for point in trace] == [[0, 38]] * 10 + [[28, 28]] * 2 and
            all(point['society_tile'] == trace[0]['society_tile'] for point in trace),
            'Original asteroid dust, city count, or physical view differs')
    built, before, asteroid, settled = trace[-4:]
    require(built['acknowledgment']['click_viewport_point'] == [511, 498] and
            asteroid['acknowledgment']['click_viewport_point'] == [511, 432] and
            before['turn_input']['toward_native_turn'] == 840 and 'turn_input' not in settled,
            'Original TRACE830 terminal inputs differ')
    lost = {tuple(row['tile_xy']): row for row in asteroid['removed_city_sites']}
    new = {tuple(row['tile_xy']) for row in asteroid['cities']}
    require(set(lost) == {tuple(row['tile_xy']) for row in before['cities']} - new ==
            {(24, 28), (28, 28), (28, 32), (32, 28)} and all(row['owner_slot'] == 2 for row in lost.values()) and
            new == {tuple(row['tile_xy']) for row in settled['cities']},
            'Original asteroid lost city locations differ')
    contours = asteroid['contour_changes']
    require(len(contours) == len({tuple(row['tile_xy']) for row in contours}) == 25 and
            all(row['before'] != row['after'] for row in contours) and asteroid['uninterrupted_contour_sites_match'],
            'Original asteroid contour sites differ')
    require(built['uninterrupted_focus'] == {'native_turn': 839, 'modal': 1, 'queue': -93,
                                           'minerals': 17, 'location_slot': 30} and
            before['uninterrupted_focus'] == {'native_turn': 839, 'modal': 0, 'queue': -93,
                                             'minerals': 396, 'location_slot': -1} and
            asteroid['uninterrupted_focus'] == {'native_turn': 840, 'modal': 1, 'queue': 131,
                                               'minerals': 17, 'location_slot': 26},
            'Original TRACE830 sealed uninterrupted event comparison differs')
    return output
