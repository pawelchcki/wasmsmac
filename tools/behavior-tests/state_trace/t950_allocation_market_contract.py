"""Validate the bounded original TRACE950 allocation and market route."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't950-allocation-market.json'
BASELINE = ('MY3051', 'notice-952-1', 'MY3052', 'notice-953-1', 'MY3053')
APPLY = ('MY3051', 'lab-before-main', 'lab-before-hq', 'lab-before', 'lab-before-closed',
         'social-main', 'social-hq', 'social-opened', 'labs-focused', 'allocation-applied',
         'lab-applied-main', 'lab-applied-hq', 'lab-applied', 'lab-applied-closed',
         *BASELINE[1:], 'lab-settled-main', 'lab-settled-hq', 'lab-settled', 'lab-settled-closed')
STAGES = {
    'apply': (APPLY, (13, 22, 31), (119, 112, 105)),
    'no-change': (BASELINE, (13, 21, 29), (119, 114, 109)),
}
OLD, NEW = ({'economy': 50, 'psych': 0, 'labs': 50}, {'economy': 40, 'psych': 0, 'labs': 60})
FACTIONS = {str(owner) for owner in range(1, 8)}
PLAYERS = {f'player:{owner}' for owner in range(1, 8)}


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def validate(output, fixture):
    variant = fixture['variant']
    stages, accumulated, treasuries = STAGES[variant]
    points = output['trace']
    if (output['variant'] != variant or output['end'] != 'settled' or
            output['space'] != 'viewport-pixels-top-left' or output['size'] != fixture['campaign']['viewport'] or
            output['load']['fresh_native_turn'] != 1 or output['load']['requested_year'] != 3051 or
            tuple(p['id'] for p in points) != stages or output['events'] != ['notice-952-1', 'notice-953-1']):
        raise ProtocolError('Original TRACE950 allocation case misses its measured ordinary turn window')
    by_id = {point['id']: point for point in points}
    maps = [by_id[key] for key in ('MY3051', 'MY3052', 'MY3053')]
    if ([p['native_turn'] for p in maps] != [951, 952, 953] or any(p['modal'] for p in maps) or
            [p['research'][0]['accumulated'] for p in maps] != list(accumulated) or
            [p['faction_credits']['player:1'] for p in maps] != list(treasuries) or
            [p['faction_credits']['player:2'] for p in maps] != [1094, 963, 952] or
            [p['city']['minerals'] for p in maps] != [1, 67, 165]):
        raise ProtocolError('Original TRACE950 settled credits, laboratories or Hive city stock differ')
    for ordinal, point in enumerate(points):
        rates, slots, policies = (point[key] for key in ('allocations', 'market_slots', 'policies'))
        rate = NEW if variant == 'apply' and ordinal >= stages.index('labs-focused') else OLD
        if (set(rates) != FACTIONS or any(sum(row.values()) != 100 for row in rates.values()) or rates['1'] != rate or
                set(policies) != FACTIONS or set(slots) != PLAYERS or
                slots['player:2'] != {'deadline_turn': 726, 'stake': 1000} or
                [person['owner_slot'] for person in point['research']] != list(range(1, 8)) or
                point['research'][0]['target_id'] != 29 or point['city']['project'] != -106 or
                point['native_counts']['factions'] != 7 or point['native_counts']['tiles'] != 1600 or
                not re.fullmatch(r'[0-9a-f]{64}', point['world_sha256_without_gaian_labs_and_treasury'])):
            raise ProtocolError('Original TRACE950 direct all-faction allocation, political or market readback differs')
        city_labs = point['gaian_city_labs']
        if ([row['tile_xy'] for row in city_labs] != [[0, 38], [4, 38]] or
                [row['specialist_codes'] for row in city_labs] != [[1, 1], [3, 1, 1, 1, 1]] or
                [row['labs_total'] for row in city_labs] != [4 if rate == NEW else 3, 5]):
            raise ProtocolError('Original TRACE950 stored city Labs or specialist readings differ')
    for index, (identity, site, title) in enumerate((('notice-952-1', [17, 13], 'NESSUS MINING STATION'),
                                                    ('notice-953-1', [14, 60], 'ORBITAL POWER TRANSMITTER')), 951):
        point = by_id[identity]
        if (point['notice_kind'] != 'hive-build' or point['notice_city']['tile_xy'] != site or
                point['ai_project'] != title or point['native_turn'] != index or point['modal'] != 1 or
                elements(point)['ok']['bounds'] != [182, 422, 840, 442]):
            raise ProtocolError('Original TRACE950 authentic Hive notice or location differs')
    scope = output['frozen_grid']
    if set(scope) != set(BASELINE) or [scope[stage]['native_world_identical'] for stage in BASELINE] != (
            [True] * 5 if variant == 'no-change' else [True, True, False, False, False]):
        raise ProtocolError('Original TRACE950 replay does not have the measured frozen Grid overlap')
    primary = output['uninterrupted']
    if (primary['market_turn'] != 952 or primary['market_slots']['player:2'] != {'deadline_turn': 972, 'stake': 1374} or
            primary['lab_rates'] != [8, 9] or primary['first_native_credit'] != 9):
        raise ProtocolError('Original uninterrupted market or Laboratory witness differs')
    if variant == 'apply':
        for key, stock, estimate in (('lab-before', 13, 8), ('lab-applied', 13, 9), ('lab-settled', 31, 9)):
            if by_id[key]['estimate'] != {'cost': 222, 'accumulated': stock, 'per_turn': estimate}:
                raise ProtocolError('Original TRACE950 Laboratory Summary reading differs')
        for key in ('social-opened', 'labs-focused'):
            point = by_id[key]
            if (not point['social_visible'] or point['map_registration_count'] != 10 or
                    elements(point)['labs-increase']['bounds'] != [738, 709, 758, 729] or
                    elements(point)['ok']['bounds'] != [265, 515, 427, 535]):
                raise ProtocolError('Original TRACE950 live allocation controls differ')
