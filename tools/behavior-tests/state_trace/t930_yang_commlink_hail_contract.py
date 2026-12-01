"""Validate the measured original TRACE930 Yang hover and hail attempt."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require

CASES = Path(__file__).with_name('cases') / 't930-yang-commlink-hail.json'
ROUTE = ('loaded-map', 'commlink-open', 'yang-hovered', 'hail-result', 'returned-map')
IDLE = {'modal': 0, 'commlink': 0, 'session': 0, 'peer_slot': 0}


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def action(point, key, xy, motion=False):
    field, coordinate = ('pointer_motion', 'hover_viewport_point') if motion else ('pointer_input', 'click_viewport_point')
    require(point.get(field) == {'control': key, coordinate: xy}, 'Original TRACE930 Commlink pointer action differs')
    area = elements(point)[key]['bounds']
    require(area[0] <= xy[0] < area[2] and area[1] <= xy[1] < area[3], 'Original Commlink pointer is outside its measured target')


def validate(output, fixture):
    points = {point['id']: point for point in output['trace']}
    require(tuple(points) == ROUTE and len(output['trace']) == len(ROUTE) and
            tuple(p['contacts_visible'] for p in points.values()) == (False, True, True, True, False) and
            all(p['native_turn'] == 931 and {'modal': p['modal'], **p['diplomacy_controls']} == IDLE
                for p in points.values()), 'Original TRACE930 Commlink availability or native calendar differs')
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, 3031) and
            elements(load['selector'])['file-row']['selected'] and
            elements(load['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == 'MISSION YEAR 3031',
            'Original TRACE930 connected save selector, viewport or mission year differs')
    action(points['loaded-map'], 'commlink', fixture['contacts_button_xy'])
    action(points['commlink-open'], 'yang', fixture['contact_xy'], motion=True)
    action(points['yang-hovered'], 'yang', fixture['contact_xy'])
    action(points['hail-result'], 'commlink', fixture['contacts_button_xy'])
    require(not any('key_input' in p for p in points.values()) and
            [key for key, p in points.items() if 'pointer_input' in p] == ['loaded-map', 'yang-hovered', 'hail-result'] and
            [key for key, p in points.items() if 'pointer_motion' in p] == ['commlink-open'],
            'Original TRACE930 Commlink route contains an unexpected input')
    require(output['hail_readback'] == {'minimum_elapsed_ms': fixture['post_click_minimum_ms'],
                                        'sampled_diplomacy_controls': [{**IDLE, 'contacts_visible': True}]},
            'Original hail wait saw a different call, modal or list result')

    for phase in ('commlink-open', 'yang-hovered', 'hail-result'):
        point = points[phase]
        items = elements(point)
        hovering = phase != 'commlink-open'
        require(point['contact_widgets'] == [
            {'id': 'commlink-list', 'viewport_bounds': [886, 357, 1024, 513], 'visible': True},
            {'id': 'council', 'viewport_bounds': [896, 474, 1017, 492], 'visible': True}] and
            (point['contact'], point['relationship_label'], point['council_votes']) == ('Yang', 'TREATY', 17) and
            items['yang']['bounds'] == [897, 369, 932, 378] and items['yang']['highlighted'] == hovering and
            items['relation']['bounds'] == [974, 369, 1015, 376] and items['votes']['bounds'] == [927, 500, 983, 507] and
            ('yang-row-highlight' in items) == hovering, 'Original Yang row, hover or Council geometry differs')
        if hovering:
            require(items['yang-row-highlight']['bounds'] == [887, 363, 1024, 381] and
                    point['pointer_screen_xy'] == fixture['contact_xy'], 'Original Yang hover face or pointer differs')
    require(all(elements(points['loaded-map'])[key] == elements(points['returned-map'])[key]
                for key in ('mission-year', 'turn-complete-label', 'commlink-label')),
            'Original Commlink close failed to restore map landmarks')
    ground = output['ground']
    require(ground['native_counts'] == {'factions': 7, 'cities': 41, 'actors': 313, 'tiles': 1600} and
            len(ground['bases']) == 41 and len(ground['units']) == 313 and len(ground['project_registry_locations']) == 64 and
            [row['owner_slot'] for row in ground['research']] == list(range(1, 8)) and
            set(ground['faction_credits']) == {f'player:{i}' for i in range(1, 8)} and
            all(point['ground_sha256'] == ground['native_payload_sha256'] for point in points.values()),
            'Original Yang hail changed the native ground census or digest')
    require(output['baseline_comparison'] == {'same_reloaded_ground_as_quit_case': True,
                                                 'same_reloaded_open_contacts_as_quit_case': True},
            'Original hailing route does not use the verified TRACE930 baseline')
    return output
