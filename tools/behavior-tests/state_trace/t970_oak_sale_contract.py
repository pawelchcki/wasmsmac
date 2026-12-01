"""Validate the bounded original TRACE970 zero-reserve Oak facility sale."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't970-oak-sale.json'
PLAYERS = {f'player:{slot}' for slot in range(1, 8)}
FACILITY = 19


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def require(condition, message):
    if not condition:
        raise ProtocolError(f'Original TRACE970 {message}')


def validate_pointer(point, shape):
    pointer = point.get('pointer_input')
    if not pointer or 'control' not in pointer:
        return
    control = pointer['control']
    require(control != 'scrap-all' and control in shape, 'input has an unverified single-site control')
    left, top, right, bottom = shape[control]['bounds']
    x, y = pointer['click_viewport_point']
    require(left <= x < right and top <= y < bottom, 'input is outside its original viewport bounds')


def validate(output, fixture):
    load = output['load']
    start_year, end_year = fixture['years']
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            load['requested_year'] == start_year and load['fresh_native_turn'] == 1 and
            output['end'] == 'settled-after-sale', 'settled replay boundary differs')
    points = {}
    for point in output['trace']:
        shape = elements(point)
        require(point['id'] not in points and len(shape) == len(point['locations']['elements']) and
                971 <= point['native_turn'] <= 972, 'checkpoint identity or clock differs')
        points[point['id']] = point
        require(set(point['faction_credits']) == set(point['facility_maintenance']) ==
                set(point['market_slots']) == PLAYERS and len(point['research']) == 7 and
                point['native_counts']['factions'] == 7 and point['native_counts']['tiles'] == 1600 and
                re.fullmatch(r'[0-9a-f]{64}', point['world_sha256']), 'checkpoint lacks the full native world guard')
        for label in ('city', 'capital'):
            site, expected = point[label], fixture[label]
            require(site['owner_slot'] == 1 and (site['name'], site['tile_xy']) ==
                    (expected['name'], expected['tile_xy']), 'Gaian city identification differs')
        for element in shape.values():
            left, top, right, bottom = element['bounds']
            require(0 <= left < right <= output['size'][0] and 0 <= top < bottom <= output['size'][1],
                    'element is outside the original viewport')
        validate_pointer(point, shape)
    require(points[f'MY{start_year}']['native_turn'] == fixture['save']['native_turn'],
            'saved calendar differs after original Load Game')
    old, canceled, sold = (points[key] for key in ('oak-before', 'sale-canceled', 'sale-confirmed'))
    require(old['city']['native_slot'] == fixture['city']['native_slot'] and
            old['capital']['native_slot'] == fixture['capital']['native_slot'] and old['city']['project'] == -69 and
            old['city']['facilities'] == [3, 6, 11, 19, 24] and
            old['faction_credits']['player:1'] == 0, 'single-site sale no longer starts at zero reserves')
    require(all(old[key] == canceled[key] for key in
                ('city', 'capital', 'nearby_actors', 'faction_credits', 'world_sha256', 'painted_minerals')),
            'default Never Mind changes original native city, world or reserves')
    for key, focus in (('cancel-menu', 'never-mind'), ('cancel-menu-scrap', 'scrap'),
                       ('sale-menu', 'never-mind'), ('sale-menu-scrap', 'scrap'),
                       ('cancel-quote', 'never-mind'), ('sale-quote', 'never-mind'),
                       ('sale-focused', 'scrap')):
        point = points[key]
        require(point['sale_focus'] == focus and [name for name, element in elements(point).items()
                                                 if element.get('selected')] == [focus],
                'original sale focus differs')
    require([points[key]['quoted_energy'] for key in ('cancel-quote', 'sale-quote', 'sale-focused')] == [100] * 3 and
            sold['faction_credits'] == {**old['faction_credits'], 'player:1': 100} and
            sold['city']['facilities'] == [3, 6, 11, 24] and
            sold['same_year_world_check'] == {'world_matches_except_gaian_credits': True,
                                             'all_city_energy_rows_match_except_oak_facility_19': True},
            'confirmed original scrap removes a different facility or pays a different amount')
    require(all(sold['city'][key] == old['city'][key] for key in ('project', 'waiting', 'minerals', 'supported_units')) and
            sold['capital'] == old['capital'] and sold['nearby_actors'] == old['nearby_actors'],
            'same-year sale changes other sampled stock, queue, actors or support')
    require(old['painted_minerals'] == {'intake': 3, 'used': 1, 'surplus': 2} and
            sold['painted_minerals'] == {'intake': 2, 'used': 1, 'surplus': 1} and
            old['city']['mineral_fields'] == {'minerals_stored': 1, 'mineral_intake': 2,
                                             'mineral_intake_2': 3, 'mineral_surplus': 2} and
            sold['city']['mineral_fields'] == {'minerals_stored': 1, 'mineral_intake': 2,
                                              'mineral_intake_2': 2, 'mineral_surplus': 1},
            'painted and native Oak mineral response differs')
    for key, expected in (('before-budget', (0, 9, -16, 6)), ('before-budget-oak', (0, 9, -16, 10)),
                          ('after-budget', (100, 9, -12, 6)), ('after-budget-oak', (100, 9, -12, 6))):
        point = points[key]
        fields = ('reserves', 'total-income', 'total-maintenance', 'city-cost')
        require(point['painted_budget'] == dict(zip(fields, expected, strict=True)) and
                point['facility_maintenance']['player:1'] == 16,
                'same-year painted report or accumulated maintenance differs')
    year = points[f'MY{end_year}']
    require(year['native_turn'] == 972 and year['modal'] == 0 and year['native_counts']['cities'] == 40 and
            year['city']['facilities'] == sold['city']['facilities'] and year['city']['project'] == -69 and
            year['city']['mineral_fields'] == sold['city']['mineral_fields'] and
            year['facility_maintenance']['player:1'] == 12 and year['faction_credits']['player:1'] == 99 and
            points['next-budget-oak']['painted_budget'] ==
            {'reserves': 99, 'total-income': 11, 'total-maintenance': -12, 'city-cost': 6},
            'next ordinary year lacks the observed settled sale and maintenance')
    events = output['events']
    require(events == ['notice-972-1', 'notice-972-2', 'notice-972-3'] and
            [(points[key]['native_turn'], points[key]['notice_kind']) for key in events] ==
            [(971, 'hive-build'), (971, 'hive-build'), (972, 'gaian-riots')] and
            points['notice-972-3']['notice_focus'] == 'zoom' and
            points['notice-972-3-proceed']['notice_focus'] == 'proceed' and
            points['notice-972-3-proceed']['facility_maintenance']['player:1'] == 0,
            'ordinary turn original modal chronology differs')
