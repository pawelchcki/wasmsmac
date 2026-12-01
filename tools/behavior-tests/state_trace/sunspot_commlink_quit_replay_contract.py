"""Validate the measured original TRACE930 Commlink Quit cancellation route."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require

CASES = Path(__file__).with_name('cases') / 'sunspot-commlink-quit-replay.json'
ROUTE = ('loaded-map', 'commlink-open', 'quit-default-no', 'quit-canceled', 'returned-map')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def click(point, key, xy):
    require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy},
            'Original Commlink pointer input does not match the observed route')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom,
            'Original Commlink pointer input is outside the measured control')


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, 3031) and
            elements(load['selector'])['file-row']['selected'] and
            elements(load['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == 'MISSION YEAR 3031',
            'Original TRACE930 selector or original load year differs')
    points = {point['id']: point for point in output['trace']}
    require(tuple(points) == ROUTE and len(output['trace']) == len(ROUTE) and
            tuple(p['modal'] for p in points.values()) == (0, 0, 1, 0, 0) and
            tuple(p['contacts_visible'] for p in points.values()) == (False, True, True, True, False) and
            all(p['native_turn'] == fixture['save']['native_turn'] for p in points.values()),
            'Original TRACE930 modal and Commlink lifecycle or turn boundary differs')
    click(points['loaded-map'], 'commlink', fixture['input_controls']['commlink'])
    click(points['quit-default-no'], 'ok', fixture['input_controls']['cancel-default-no'])
    click(points['quit-canceled'], 'commlink', fixture['input_controls']['commlink'])
    require({key: p['key_input'] for key, p in points.items() if 'key_input' in p} ==
            {'commlink-open': {'key': 'Escape'}} and
            {key for key, p in points.items() if 'pointer_input' in p} ==
            {'loaded-map', 'quit-default-no', 'quit-canceled'},
            'Original Commlink route contains an unexpected input')

    for phase in ROUTE:
        point = points[phase]
        opened = point['contacts_visible']
        require(point['contact_widgets'] == [
            {'id': 'commlink-list', 'viewport_bounds': [886, 357, 1024, 513], 'visible': opened},
            {'id': 'council', 'viewport_bounds': [896, 474, 1017, 492], 'visible': opened}],
            'Original Commlink or Council registry geometry/visibility differs')
        widgets = elements(point)
        require(widgets['commlink']['bounds'] == [908, 533, 1014, 547] and ('contacts' in widgets) == opened and
                point['diplomacy_controls'] == {'commlink': 0, 'session': 0, 'peer_slot': 0},
                'Original Commlink button or native call controls differ')
        if opened:
            require((point['contact'], point['relationship_label'], point['council_votes']) == ('Yang', 'TREATY', 17) and
                    widgets['yang']['bounds'] == [897, 369, 932, 378] and widgets['relation']['bounds'] == [974, 369, 1015, 376] and
                    widgets['votes']['bounds'] == [927, 500, 983, 507] and widgets['council']['bounds'] == [896, 474, 1017, 492],
                    'Original Commlink visible contact row or Council count differs')

    quit_point = points['quit-default-no']
    quit_items = elements(quit_point)
    require(quit_point['quit_default'] == 'quit-no' and quit_items['quit-no']['label'] == 'OOPS, NO, WAIT!' and
            quit_items['quit-no']['selected'] and not quit_items['quit-yes']['selected'] and
            quit_items['quit-no']['bounds'] == [183, 420, 838, 440] and
            quit_items['quit-yes']['bounds'] == [183, 442, 838, 462] and
            quit_items['ok']['bounds'] == [183, 472, 838, 492] and
            all('quit-no' not in elements(points[key]) for key in ROUTE if key != 'quit-default-no'),
            'Original Quit default, Cancel confirmation or dialog placement differs')
    require(all(elements(points['loaded-map'])[key] == elements(points['returned-map'])[key]
                for key in ('mission-year', 'turn-complete-label', 'commlink-label')),
            'Original close did not restore measured map landmarks')

    ground = output['ground']
    require(ground['native_counts'] == {'factions': 7, 'cities': 41, 'actors': 313, 'tiles': 1600} and
            len(ground['bases']) == 41 and len(ground['units']) == 313 and len(ground['project_registry_locations']) == 64 and
            [row['owner_slot'] for row in ground['research']] == list(range(1, 8)) and
            set(ground['faction_credits']) == {f'player:{i}' for i in range(1, 8)} and
            all(point['ground_sha256'] == ground['native_payload_sha256'] for point in points.values()),
            'Original Commlink comparison native ground census or digest differs')
    require(output['uninterrupted_ground_comparison'] == {
        'changed_tiles': [{'tile_xy': [3, 1], 'fields': {'occupant_slot': [2, 0]}}],
        'diplomacy_peer_slots': [2, 0], 'other_ground_matches': True},
        'Original load comparison to the uninterrupted world differs')
    require([row['turn'] for row in output['uninterrupted_earlier_route']] == [922, 922, 923] and
            [row['modal'] for row in output['uninterrupted_earlier_route']] == [0, 1, 0],
            'Original uninterrupted witness and the separate replay are not distinguished')
    return output
