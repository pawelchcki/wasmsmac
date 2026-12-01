"""Validate the bounded original TRACE890 direct road and Mag Tube route."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require


CASES = Path(__file__).with_name('cases') / 'gaian-road-mag-tube-replay.json'
ROUTE = ('loaded', 'site-located', 'context', 'active', 'pre-road-root', 'pre-road-menu', 'road-applied',
         'road-ready', 'post-road-first-click', 'post-road-root', 'post-road-menu', 'tube-assigned', 'tube-upkeep', 'tube-completed',
         'movement-ready')
FARMED, ROADED, TUBED = 0x20108402, 0x20108406, 0x2010840E


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def click(point, key, xy):
    require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy},
            'Original direct Mag Tube input differs')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom,
            'Original direct Mag Tube input misses its live control')


def menu(point, expected_count):
    source = point['menu']
    child = source['child']
    require(len(source['headers']) == 9 and child['parent_index'] == 5 and
            len(child['rows']) == expected_count and point['uninterrupted_menu_equal'],
            'Original Terraform menu extent, category or row census differs')
    geometry = elements(point)
    for index, row in enumerate(child['rows']):
        identity = f'terraform-row-{index}'
        require(row['index'] == index and geometry[identity]['bounds'] == row['bounds'],
                'Original Terraform row geometry differs')
        if 'label' in row:
            require(geometry[identity]['label'] == row['label'] and geometry[identity]['tone'] == row['tone'] and
                    geometry[identity + '-label']['bounds'] == row['glyph_bounds'] and
                    (row['right_glyph_bounds'] is None or
                     geometry[identity + '-shortcut']['bounds'] == row['right_glyph_bounds']),
                    'Original Terraform option glyphs differ')
        else:
            require(row['separator'] and geometry[identity]['role'] == 'separator',
                    'Original Terraform separator observation differs')
    return {row['label']: row for row in child['rows'] if 'label' in row}


def validate(output, fixture):
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2991) and
            elements(output['load']['selector'])['file-row']['selected'] and
            elements(output['load']['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(output['load']['summary'])['mission-year']['label'] == 'MISSION YEAR 2991',
            'Original TRACE890 load or viewport differs')
    trace = output['trace']
    require(tuple(point['id'] for point in trace) == ROUTE and output['end'] == 'movement-ready',
            'Original TRACE890 direct road and tube chronology differs')
    points = {point['id']: point for point in trace}
    require([point['native_turn'] for point in trace] == [891] * 7 + [892] * 5 + [893, 894, 895] and
            {point['id'] for point in trace if point['modal']} == {'context', 'pre-road-menu', 'post-road-menu'},
            'Original TRACE890 observed year or modal differs')
    selected = {'active', 'pre-road-root', 'pre-road-menu', 'road-ready', 'post-road-first-click', 'post-road-root',
                'post-road-menu', 'movement-ready'}
    for point in trace:
        require(point['native_counts']['factions'] == 7 and point['native_counts']['tiles'] == 1600 and
                point['native_counts']['cities'] == len(point['cities']) and
                sum(point['actor_owner_counts'].values()) == point['native_counts']['actors'] and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{owner}' for owner in range(1, 8)},
                'Original TRACE890 all-player census differs')
        actor, site = point['actor'], point['site']
        require(actor['tile_xy'] == site['tile_xy'] == fixture['site'] and site['address_offset_bytes'] == 28160 and
                (actor['owner_slot'], actor['name'], actor['design_id']) ==
                (1, fixture['design']['name'], fixture['design']['prototype_id']) and
                any(row['native_slot'] == actor['home_base_slot'] and all(row[name] == fixture['city'][name]
                    for name in ('tile_xy', 'owner_slot', 'name')) for row in point['cities']) and
                [row['tile_xy'] for row in point['nearby_terrain']] == fixture['nearby_tiles'],
                'Original TRACE890 Former, original home or native site differs')
        active = point['id'] in selected
        require(point['selection'] == {'mode': int(active), 'selected_native_slot': actor['native_slot'] if active else -1},
                'Original TRACE890 live selection differs')
    require([point['site']['items'] for point in trace] == [FARMED] * 6 + [ROADED] * 7 + [TUBED] * 2 and
            [(point['actor']['order'], point['actor']['movement_spent'], point['actor']['work']) for point in trace] ==
            [(2, 0, 0)] * 3 + [(0, 0, 0)] * 3 + [(0, 6, 0)] + [(0, 0, 0)] * 4 +
            [(10, 6, 2), (10, 6, 4), (0, 6, 0), (0, 0, 0)],
            'Original TRACE890 terrain bits, work or spent movement differ')
    for earlier, later in (('active', 'road-applied'), ('road-ready', 'tube-assigned')):
        require(points[earlier]['actor']['native_slot'] == points[later]['actor']['native_slot'],
                'Original TRACE890 same-year Former slot changed')
    pre = menu(points['pre-road-menu'], 34)
    post = menu(points['post-road-menu'], 35)
    require(not any(label.startswith('BUILD MAG TUBE') for label in pre) and
            pre['BUILD ROAD (1 TURNS)']['bounds'] == [140, 121, 491, 141] and
            post['BUILD ROAD (3 TURNS)']['bounds'] == [140, 121, 491, 141] and
            post['BUILD MAG TUBE (3 TURNS)']['bounds'] == [140, 141, 491, 161] and
            all(rows['CONSTRUCT TUBE TO']['tone'] == 'light' for rows in (pre, post)),
            'Original direct and route-to tube menu rows differ')
    for key, control, xy in (
        ('loaded', 'world-map', [800, 657]), ('context', 'activate', [511, 215]),
        ('active', 'menu', [60, 539]), ('road-ready', 'menu', [60, 539]),
        ('post-road-first-click', 'menu', [60, 539]),
        ('pre-road-root', 'header-5', [27, 447]), ('post-road-root', 'header-5', [27, 447]),
        ('pre-road-menu', 'terraform-row-6', [315, 131]), ('post-road-menu', 'terraform-row-7', [315, 151]),
    ):
        click(points[key], control, xy)
    require(points['post-road-first-click']['menu_visible'] is False and
            elements(points['post-road-first-click'])['menu']['highlighted'],
            'Original MY2992 first Menu click boundary differs')
    for key in ('road-applied', 'tube-assigned', 'tube-upkeep', 'tube-completed'):
        click(points[key], 'turn-complete-label', fixture['end_turn_click'])
    require(points['site-located']['pointer_input'] == {'right_click_viewport_point': [384, 144],
                                                       'target_tile_xy': fixture['site']} and
            'pointer_input' not in points['movement-ready'], 'Original TRACE890 site or final movement boundary differs')
    return output
