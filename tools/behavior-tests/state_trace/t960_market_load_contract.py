"""Validate the bounded original TRACE960 Energy Market reload."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't960-market-load.json'
ROUTE = ('MY3061', 'notice-962-1', 'notice-962-2', 'MY3062', 'notice-963-1', 'notice-963-2', 'notice-963-3',
         'MY3063', 'notice-964-1', 'MY3064', 'notice-965-1', 'notice-965-2', 'MY3065')
BUILDS = {
    'notice-962-1': ('ORBITAL POWER TRANSMITTER', [14, 60]),
    'notice-962-2': ('ORBITAL POWER TRANSMITTER', [17, 13]),
    'notice-963-1': ('ORBITAL DEFENSE POD', [14, 60]),
    'notice-963-2': ('SKY HYDROPONICS LAB', [17, 13]),
    'notice-964-1': ('NESSUS MINING STATION', [17, 13]),
    'notice-965-1': ('ORBITAL DEFENSE POD', [14, 60]),
}
MARKETS = {'notice-963-3': (982, 1358, 276), 'notice-965-2': (984, 1342, 43)}
HQ = [{'native_slot': 0, 'owner_slot': 2, 'tile_xy': [1, 3], 'name': 'The Hive'},
      {'native_slot': 38, 'owner_slot': 1, 'tile_xy': [0, 38], 'name': 'Children of Earth'}]


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def validate(output, fixture):
    points = output['trace']
    if (output['space'] != 'viewport-pixels-top-left' or output['size'] != fixture['campaign']['viewport'] or
            output['load']['fresh_native_turn'] != 1 or output['load']['requested_year'] != fixture['years'][0] or
            output['end'] != 'settled' or tuple(point['id'] for point in points) != ROUTE or
            output['events'] != [key for key in ROUTE if key.startswith('notice-')]):
        raise ProtocolError('Original TRACE960 Energy Market reload or turn window differs')
    expected_comparison = {'same_native_load': True, 'same_full_world': False, 'same_full_world_except_peer_slot': True,
                           'saved_peer_slot': 2, 'reloaded_peer_slot': 0, 'same_market_slots': True,
                           'same_headquarters': True, 'same_faction_credits': True}
    if output['load_comparison'] != expected_comparison:
        raise ProtocolError('Original TRACE960 reload differs from the measured saved fields')
    deadline, stake = 980, 1374
    for point in points:
        key = point['id']
        if key in MARKETS:
            deadline, stake, reserve = MARKETS[key]
            if (point['notice_kind'] != 'hive-energy-market' or point['painted_deadline_year'] != 2100 + deadline or
                    point['diplomacy_context']['peer_slot'] != 2 or point['faction_credits']['player:2'] != reserve or
                    elements(point)['market-deadline']['bounds'] != [389, 333, 718, 348]):
                raise ProtocolError('Original Hive market notice, native deadline or held reserves differ')
        if (set(point['market_slots']) != {f'player:{owner}' for owner in range(1, 8)} or
                point['market_slots']['player:2'] != {'deadline_turn': deadline, 'stake': stake} or
                any(row != {'deadline_turn': 0, 'stake': 0}
                    for owner, row in point['market_slots'].items() if owner != 'player:2') or
                point['headquarters'] != HQ or point['native_counts']['cities'] != 40 or
                point['native_counts']['factions'] != 7 or point['native_counts']['tiles'] != 1600 or
                [row['owner_slot'] for row in point['research']] != list(range(1, 8)) or
                not re.fullmatch(r'[0-9a-f]{64}', point['world_sha256'])):
            raise ProtocolError('Original market fields, headquartered cities or all-faction world differ')
        if key in BUILDS:
            project, site = BUILDS[key]
            if (point['notice_kind'] != 'hive-build' or point['ai_project'] != project or
                    point['notice_city']['owner_slot'] != 2 or point['notice_city']['tile_xy'] != site):
                raise ProtocolError('Original orbital notice and native launch site differ')
        if key.startswith('notice-'):
            target = int(key.split('-')[1])
            if (point['native_turn'] != target - 1 or point['toward_native_turn'] != target or point['modal'] != 1 or
                    elements(point)['ok']['bounds'] != [182, 422, 840, 442] or
                    point['pointer_input'] != {'control': 'ok', 'click_viewport_point': [511, 432]}):
                raise ProtocolError('Original pending notice or genuine acknowledgment locations differ')
    settled = [point for point in points if point['id'].startswith('MY')]
    if ([point['native_turn'] for point in settled] != [year - 2100 for year in fixture['years']] or
            any(point['modal'] != 0 or point['selection'] != {'mode': 0, 'selected_native_slot': -1} for point in settled) or
            [point['native_counts']['actors'] for point in settled] != [428, 437, 444, 452, 462] or
            [(p['research'][0]['target_id'], p['research'][0]['accumulated']) for p in settled] !=
            [(29, n) for n in (103, 112, 121, 130, 139)] or
            [(p['research'][1]['target_id'], p['research'][1]['accumulated']) for p in settled] !=
            [(88, n) for n in (3600, 1154, 4691, 2242, 5917)] or
            [point['faction_credits']['player:2'] for point in settled] != [564, 1113, 276, 825, 43]):
        raise ProtocolError('Original settled research, faction reserves or actor counts differ')
    historical = output['uninterrupted']
    if (historical['pending']['native_turn'] != 960 or historical['pending']['painted_deadline_year'] != 3080 or
            historical['saved']['native_turn'] != 961 or
            historical['pending']['market_slots'] != historical['saved']['market_slots'] or
            historical['saved']['market_slots']['player:2'] != {'deadline_turn': 980, 'stake': 1374} or
            any(historical[key]['headquarters'] != HQ for key in ('pending', 'saved'))):
        raise ProtocolError('Original uninterrupted market or Headquarters source witness differs')
