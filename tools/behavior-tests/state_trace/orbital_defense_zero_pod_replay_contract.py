"""Validate the measured original TRACE920 zero-pod guard and return path."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require

CASES = Path(__file__).with_name('cases') / 'orbital-defense-zero-pod-replay.json'
ROUTE = ('loaded-map', 'main-menu', 'hq-menu', 'summary-before', 'attack-opened', 'hive-focused', 'lab-focused',
         'denied', 'acknowledged', 'summary-after', 'attack-reopened', 'returned-map')
MODALS = (0, 0, 1, 1, 1, 1, 1, 2, 1, 1, 1, 0)
NOTICE = 'WE HAVE NO ORBITAL DEFENSE PODS WITH WHICH TO CONDUCT AN ATTACK.'
COLUMNS = ('hydroponics', 'nessus', 'transmitter', 'defense', 'survey')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def targeted(point, faction, satellite, trigger):
    rows = elements(point)
    require(point['selected_tab'] == 'orbital-attack-view' and rows['orbital-attack-view']['selected'] and
            not rows['satellite-summary']['selected'] and rows['hive-target']['selected'] == faction and
            rows['hive-target']['bounds'] == [13, 599, 236, 619] and
            point['target_faction_slot'] == (2 if faction else None) and
            point['target_satellite'] == ('Sky Hydroponics Lab' if satellite else None) and
            ('lab-target' in rows) == faction and ('attack' in rows) == trigger,
            'Original Orbital Attack View target focus or button visibility differs')
    if faction:
        require(rows['lab-target']['bounds'] == [788, 599, 1011, 619] and rows['lab-target']['selected'] == satellite,
                'Original Hive satellite row location or focus differs')
    if trigger:
        require(rows['attack']['bounds'] == [265, 477, 759, 497], 'Original Attack! button location differs')


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, 3021) and
            elements(load['selector'])['file-row']['selected'] and
            elements(load['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == 'MISSION YEAR 3021',
            'Original TRACE920 file selector or load year differs')
    points = {point['id']: point for point in output['trace']}
    require(tuple(points) == ROUTE and len(output['trace']) == len(ROUTE) and
            tuple(point['modal'] for point in output['trace']) == MODALS and
            all(point['native_turn'] == fixture['save']['native_turn'] for point in points.values()),
            'Original TRACE920 orbital modal sequence or turn boundary differs')
    for phase in ROUTE[:-1]:
        key, xy = fixture['input_controls'][phase]
        point = points[phase]
        require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy},
                'Original orbital pointer input does not match the declared route')
        left, top, right, bottom = elements(point)[key]['bounds']
        require(left <= xy[0] < right and top <= xy[1] < bottom,
                'Original orbital pointer input is outside the visible control')
    require('pointer_input' not in points['returned-map'] and
            elements(points['loaded-map']) == elements(points['returned-map']),
            'Original orbital Close did not restore the measured map controls')

    info = output['ground']
    require(info['native_counts'] == {'factions': 7, 'cities': 41, 'actors': 300, 'tiles': 1600} and
            len(info['city_sites']) == len(info['facilities']) == 41 and len(info['actor_sites']) == 300 and
            len(info['project_registry_locations']) == 64 and
            [row['owner_slot'] for row in info['factions']] == list(range(1, 8)) and
            set(info['faction_credits']) == {f'player:{i}' for i in range(1, 8)} and
            all(point['ground_sha256'] == info['native_payload_sha256'] for point in points.values()),
            'Original non-modal world digest or census differs during the report')
    require(output['uninterrupted_ground_comparison'] == {
        'changed_tiles': [{'tile_xy': [3, 1], 'fields': {'occupant_slot': [2, 0]}}],
        'diplomacy_peer_slots': [2, 0], 'other_ground_matches': True},
        'Original load comparison to the uninterrupted world differs')

    targeted(points['attack-opened'], False, False, False)
    targeted(points['hive-focused'], True, False, False)
    for phase in ('lab-focused', 'acknowledged', 'attack-reopened'):
        targeted(points[phase], True, True, True)
    targeted(points['denied'], True, True, False)
    message = elements(points['denied'])
    require(message['notice-message']['label'] == NOTICE and message['notice-message']['bounds'] == [388, 325, 843, 337] and
            message['notice-title']['label'] == 'OPERATIONS DIRECTOR' and message['ok']['bounds'] == [182, 454, 840, 474],
            'Original zero-pod notice text, title or OK location differs')

    first, after = (points[key] for key in ('summary-before', 'summary-after'))
    rows = first['satellite_rows']
    require(rows == after['satellite_rows'] and [row['owner_slot'] for row in rows] == list(range(1, 8)) and
            all(set(row['counters']) == set(COLUMNS) for row in rows) and
            all(point['selected_tab'] == 'satellite-summary' and elements(point)['satellite-summary']['selected']
                for point in (first, after)), 'Original 35 painted satellite counts or return tab differs')
    counters = [[row['counters'][key] for key in COLUMNS] for row in rows]
    require(counters == output['uninterrupted_painted_satellite_rows'] ==
            [[1, 0, 1, '0/0', 0], [5, 0, 0, '0/0', 0], *([[0, 0, 0, '0/0', 0]] * 5)],
            'Original Gaian defense and Hive Hydroponics comparison differs')
    for phase in ('summary-before', 'attack-opened', 'hive-focused', 'lab-focused', 'denied', 'acknowledged',
                  'summary-after', 'attack-reopened'):
        nodes = elements(points[phase])
        require([i for i in range(7) if nodes[f'report-icon-{i}']['selected']] == [4] and
                nodes['datalinks']['bounds'] == [265, 510, 511, 530] and nodes['close']['bounds'] == [513, 510, 759, 530],
                'Original Satellite Survey footer or active report icon differs')
    return output
