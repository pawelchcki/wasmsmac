"""Validate the measured original Children of Earth Hab Complex path."""

from pathlib import Path

from state_trace.ai_believer_reload_contract import require

CASES = Path(__file__).with_name('cases') / 't930-children-of-earth-hab-complex.json'
ROUTE = ('MY3031', 'city-before-located', 'city-before', 'production-picker', 'hab-focused', 'hab-queued',
         'hurry-quote', 'hurry-selected', 'hurry-paid', 'preturn-paid', 'hive-notice-1', 'hive-notice-2',
         'capital-completion', 'completion-proceed', 'MY3032', 'city-installed-located', 'city-installed',
         'preturn-installed', 'MY3033', 'hive-notice-4', 'MY3034', 'hive-notice-5', 'MY3035', 'city-grown-located', 'city-grown')
EVENTS = ('hive-notice-1', 'hive-notice-2', 'capital-completion', 'hive-notice-4', 'hive-notice-5')
OBSERVED_AI_NOTICES = (
    ('hive-notice-1', 931, 'U.N. HEADQUARTERS', [14, 60], 'NESSUS MINING STATION', -66, 27, [511, 432]),
    ('hive-notice-2', 931, 'SOCIETY GRID', [17, 13], 'SKY HYDROPONICS LAB', -65, 26, [511, 432]),
    ('hive-notice-4', 933, 'THE COLONY', [27, 1], 'THE NANO FACTORY', -92, 35, [511, 498]),
    ('hive-notice-5', 934, 'SOCIETY GRID', [17, 13], 'SKY HYDROPONICS LAB', -65, 29, [511, 432]),
)


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def click(point, key, xy):
    require(point.get('pointer_input') == {'control': key, 'click_viewport_point': xy}, 'Original Hab Complex input differs')
    left, top, right, bottom = elements(point)[key]['bounds']
    require(left <= xy[0] < right and top <= xy[1] < bottom, 'Original Hab Complex input missed its measured control')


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
            tuple(output['events']) == EVENTS and output['end'] == 'city-grown',
            'Original TRACE930 installed/growth route differs')
    for phase in ROUTE:
        point = points[phase]
        info, population = point['native_counts'], point['city']
        require(info['factions'] == 7 and info['tiles'] == 1600 and len(point['city_sites']) == info['cities'] and
                len(point['project_registry_locations']) == 64 and
                [row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                set(point['faction_credits']) == {f'player:{i}' for i in range(1, 8)} and
                all(population[k] == fixture['city'][k] for k in ('tile_xy', 'native_slot', 'name')) and
                population['owner_slot'] == point['city_intake']['owner_slot'] == 1 and
                [r['bit'] for r in point['worked_tiles']] == [bit for bit in range(21) if point['worked_mask'] & (1 << bit)],
                'Original Hab Complex all-faction city, tile or project registry differs')

    for key in ('MY3031', 'MY3032', 'MY3035'):
        click(points[key], 'world-map', [800, 657])
    for key in ('city-before-located', 'city-installed-located', 'city-grown-located'):
        require(points[key]['pointer_input'] == {'click_viewport_point': [384, 288], 'target_tile_xy': [0, 38]} and
                elements(points[key])['city-map-label']['bounds'] == [339, 307, 429, 316],
                'Original camera and painted capital hit differ')
    for key, control, xy in (
        ('city-before', 'change', [187, 724]), ('production-picker', 'option-17', [512, 445]),
        ('hab-focused', 'ok', [562, 515]), ('hab-queued', 'hurry', [187, 743]),
        ('hurry-quote', 'spend', [510, 408]), ('hurry-selected', 'ok', [510, 460]),
        ('capital-completion', 'proceed', [510, 452]), ('completion-proceed', 'ok', [676, 482]),
    ):
        click(points[key], control, xy)
    for key in ('preturn-paid', 'preturn-installed', 'MY3033', 'MY3034'):
        click(points[key], 'turn-complete-label', fixture['end_turn_click'])
    require({key: x['key_input'] for key, x in points.items() if 'key_input' in x} ==
            {'hurry-paid': {'key': 'Escape'}, 'city-installed': {'key': 'Escape'}},
            'Original Hab Complex route contains an unexpected key input')
    initial, focused = (points[key] for key in ('production-picker', 'hab-focused'))
    require(initial['catalogue']['selected_index'] == 0 and focused['catalogue']['selected_index'] == 17 and
            initial['catalogue']['options'] == focused['catalogue']['options'] and
            initial['catalogue']['options'][17] == {'native_id': 24, 'label': 'Hab Complex',
                                                   'details': ['-No Minerals-', 'Increase Population Limit']} and
            [elements(x)['option-17']['selected'] for x in (initial, focused)] == [False, True] and
            elements(focused)['option-17']['bounds'] == [446, 393, 578, 498],
            'Original Hab Complex card or focus differs')

    before, queued, quote, choice, paid, completion = (points[key] for key in ('city-before', 'hab-queued', 'hurry-quote',
                                                                                'hurry-selected', 'hurry-paid', 'capital-completion'))
    require([(r['city']['project'], r['city']['minerals'], r['faction_credits']['player:1'], 24 in r['city']['facilities'])
             for r in (before, queued, quote, choice, paid, completion)] ==
            [(71, 1, 673, False), (-24, 1, 673, False), (-24, 1, 673, False), (-24, 1, 673, False),
             (-24, 64, 421, False), (-24, 0, 421, True)] and
            quote['quote'] == choice['quote'] == {'cost': 252, 'reserve': 673} and
            elements(quote)['never-mind']['selected'] and elements(choice)['spend']['selected'] and
            [completion['native_turn'], completion['modal'], completion['notice_focus']] == [932, 1, 'zoom'] and
            elements(completion)['notice']['bounds'] == [390, 293, 652, 308] and points['completion-proceed']['notice_focus'] == 'proceed',
            'Original Hab Complex payment or installed bit readback differs')

    calendar = [points[f'MY{y}'] for y in fixture['years']]
    require([(r['native_turn'], r['city']['project'], r['city']['minerals'], r['city']['nutrients'], r['city']['population'],
              r['city']['workers'], r['city']['specialists'], r['worked_mask']) for r in calendar] ==
            [(931, 71, 1, 35, 7, 5, 2, 63), (932, -69, 0, 42, 7, 5, 2, 63), (933, -69, 0, 49, 7, 5, 2, 63),
             (934, -69, 0, 56, 7, 5, 2, 63), (935, -69, 0, 8, 8, 6, 2, 127)] and
            all(24 in point['city']['facilities'] and point['doctor_codes'] == [1, 1] for point in calendar[1:]),
            'Original Hab Complex settlement, growth or citizen journey differs')
    grown = points['city-grown']
    old_bits = {r['bit'] for r in points['MY3034']['worked_tiles']}
    addition = [r for r in grown['worked_tiles'] if r['bit'] not in old_bits]
    require(len(addition) == 1 and addition[0]['bit'] == 6 and addition[0]['tile_xy'] == [38, 38] and
            addition[0]['address_offset_bytes'] == 34276 and addition[0]['items'] == 537957376 and
            grown['painted_nutrient_intake_use'] == [24, 16] and grown['painted_growth_timer'] == 'GROWTH: 8 TURNS' and
            before['painted_nutrient_intake_use'] == [21, 14] and
            elements(grown)['installed-hab']['bounds'] == [720, 196, 794, 207] and
            grown['city_intake']['nutrients'] == 24 and grown['city']['population'] == 8,
            'Original post-growth worked tile or city paint differs')
    for key, turn, name, tile, notice, project, minerals, xy in OBSERVED_AI_NOTICES:
        row = points[key]
        queue = row['ai_builder_queue']
        require((row['native_turn'], row['modal'], row['aisite'], row['ai_project'], queue['tile'], queue['project'], queue['minerals']) ==
                (turn, 1, name, notice, tile, project, minerals) and
                row['ai_builder']['owner_slot'] == 2 and row['ai_builder']['tile_xy'] == tile,
                'Original intervening AI notice, city or native queue differs')
        click(row, 'ok', xy)
    return output
