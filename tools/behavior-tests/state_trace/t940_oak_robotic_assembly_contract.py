"""Validate the measured original TRACE940 Oak installation and mineral readbacks."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require

CASES = Path(__file__).with_name('cases') / 't940-oak-robotic-assembly.json'
ROUTE = ('MY3041', 'oak-before-located', 'oak-before', 'production-picker', 'facility-focused', 'facility-queued',
         'hurry-quote', 'hurry-selected', 'hurry-paid', 'preturn-paid', 'hive-notice-1', 'hive-notice-2',
         'oak-completion', 'completion-proceed', 'MY3042', 'oak-installed-located', 'oak-installed',
         'preturn-installed', 'MY3043', 'oak-persistence-located', 'oak-persistence')
EVENTS = ('hive-notice-1', 'hive-notice-2', 'oak-completion')
MINERAL_FIELDS = ('minerals_stored', 'mineral_intake', 'mineral_intake_2', 'mineral_surplus')


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def click(point, key, xy):
    require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy}, 'Original Oak pointer input differs')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom, 'Original Oak input missed its visible control')


def mineral_values(location):
    return tuple(location['mineral_fields'][key] for key in MINERAL_FIELDS)


def validate(output, fixture):
    load = output['load']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (load['fresh_native_turn'], load['requested_year']) == (1, 3041) and
            elements(load['selector'])['file-row']['selected'] and
            elements(load['selector'])['file-row']['label'] == fixture['save']['name'] and
            elements(load['summary'])['mission-year']['label'] == 'MISSION YEAR 3041',
            'Original TRACE940 selector or original load year differs')
    points = {point['id']: point for point in output['trace']}
    require(tuple(points) == ROUTE and len(output['trace']) == len(ROUTE) and
            tuple(output['events']) == EVENTS and output['end'] == 'oak-persistence', 'Original TRACE940 full Oak route differs')
    for point in points.values():
        info, oak = point['native_counts'], point['city']
        require(info['factions'] == 7 and info['tiles'] == 1600 and len(point['city_sites']) == info['cities'] and
                len(point['project_registry_locations']) == 64 and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{i}' for i in range(1, 8)} and
                (oak['population'], oak['workers'], oak['specialists'], oak['worked_mask']) == (10, 5, 5, 63),
                'Original Oak faction census or city scope differs')
        for key in ('city', 'capital'):
            target = point[key]
            require(all(target[field] == fixture[key][field] for field in ('tile_xy', 'native_slot', 'name')) and
                    target['owner_slot'] == 1 and target['minerals'] == mineral_values(target)[0],
                    'Original Oak or capital native identity or stock differs')
        require(mineral_values(point['capital']) == (0, 2, 2, 0), 'Original capital mineral comparison differs')

    for key in ('MY3041', 'MY3042', 'MY3043'):
        click(points[key], 'world-map', [800, 657])
    for key in ('oak-before-located', 'oak-installed-located', 'oak-persistence-located'):
        require(points[key]['pointer_input'] == {'click_viewport_point': [576, 288], 'target_tile_xy': [4, 38]} and
                elements(points[key])['oak-label']['bounds'] == [530, 307, 625, 317], 'Original Oak native camera and painted label differ')
    for key, control, xy in (
        ('oak-before', 'change', [187, 724]), ('production-picker', 'option-17', [512, 445]),
        ('facility-focused', 'ok', [562, 515]), ('facility-queued', 'hurry', [187, 743]),
        ('hurry-quote', 'spend', [510, 408]), ('hurry-selected', 'ok', [510, 460]),
        ('oak-completion', 'proceed', [510, 452]), ('completion-proceed', 'ok', [676, 482]),
    ):
        click(points[key], control, xy)
    for key in ('preturn-paid', 'preturn-installed'):
        click(points[key], 'turn-complete-label', fixture['end_turn_click'])
    require({key: x['key_input'] for key, x in points.items() if 'key_input' in x} ==
            {'hurry-paid': {'key': 'Escape'}, 'oak-installed': {'key': 'Escape'}}, 'Original Oak route has extra key inputs')
    picker, focus = (points[key] for key in ('production-picker', 'facility-focused'))
    require((picker['catalogue']['selected_index'], focus['catalogue']['selected_index']) == (11, 17) and
            picker['catalogue']['options'] == focus['catalogue']['options'] and
            focus['catalogue']['options'][17] == {'native_id': 19, 'label': 'Robotic Assembly Plant',
                                                    'details': ['146 turns', 'Minerals Bonus']} and
            [elements(p)['option-17']['selected'] for p in (picker, focus)] == [False, True] and
            elements(focus)['option-17']['bounds'] == [446, 393, 578, 498], 'Original Oak catalogue or focus differs')

    before, queued, quote, choice, paid, installed = (points[key] for key in (
        'oak-before', 'facility-queued', 'hurry-quote', 'hurry-selected', 'hurry-paid', 'oak-completion'))
    require([(r['city']['project'], r['city']['minerals'], r['faction_credits']['player:1'], 19 in r['city']['facilities'])
             for r in (before, queued, quote, choice, paid, installed)] ==
            [(-4, 14, 461, False), (-19, 14, 461, False), (-19, 14, 461, False), (-19, 14, 461, False),
             (-19, 160, 169, False), (-19, 1, 168, True)] and
            quote['quote'] == choice['quote'] == {'cost': 292, 'reserve': 461} and
            elements(quote)['never-mind']['selected'] and elements(choice)['spend']['selected'] and
            (installed['native_turn'], installed['modal'], installed['notice_focus']) == (942, 1, 'zoom') and
            points['completion-proceed']['notice_focus'] == 'proceed', 'Original Oak quote/payment/completion boundary differs')

    evidence = [points[key] for key in ('oak-before', 'hurry-paid', 'oak-completion', 'MY3042', 'MY3043')]
    require([mineral_values(p['city']) for p in evidence] == [(14, 2, 2, 1), (160, 2, 2, 1), (1, 2, 2, 1), (1, 2, 3, 2), (1, 2, 3, 2)] and
            [p['city']['project'] for p in evidence[-2:]] == [-69, -69] and
            [p['capital']['population'] for p in evidence[-2:]] == [8, 9] and
            all(19 in p['city']['facilities'] for p in evidence[2:]), 'Original Oak adjusted minerals or persistence differs')
    require(before['painted_minerals'] == {'intake': 2, 'used': 1, 'surplus': 1}, 'Original initial Oak mineral panel differs')
    for key in ('oak-installed', 'oak-persistence'):
        point = points[key]
        items = elements(point)
        require(point['painted_minerals'] == {'intake': 3, 'used': 1, 'surplus': 2} and
                items['facility-robotic-assembly']['bounds'] == [720, 168, 818, 179] and
                items['minerals-in-use']['bounds'] == [456, 355, 507, 364] and items['mineral-surplus']['bounds'] == [715, 355, 761, 364],
                'Original settled Oak mineral pane differs')
    for key, name, tile, stock in (('hive-notice-1', 'U.N. HEADQUARTERS', [14, 60], 5),
                                   ('hive-notice-2', 'SOCIETY GRID', [17, 13], 19)):
        point = points[key]
        queue = point['ai_builder_queue']
        require((point['native_turn'], point['toward_native_turn'], point['modal'], point['aisite'], point['ai_project']) ==
                (941, 942, 1, name, 'NESSUS MINING STATION') and (queue['tile'], queue['project'], queue['minerals']) ==
                (tile, -66, stock) and point['ai_builder']['owner_slot'] == 2, 'Original intervening Hive Nessus notice differs')
        click(point, 'ok', [511, 432])
    return output
