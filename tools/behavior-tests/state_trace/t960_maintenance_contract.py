"""Validate the bounded original TRACE960 low-reserve observations."""

from pathlib import Path
import re

from protocol import ProtocolError
from state_trace import t960_market_load_contract as market_load

CASES = Path(__file__).with_name('cases') / 't960-maintenance.json'
FLAT_FACILITIES = ([1, 3, 4, 6, 7, 24, 29], [3, 6, 11, 19, 24])
POINTS = {f'player:{owner}' for owner in range(1, 8)}


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def validate(output, fixture):
    points = output['trace']
    if (output['space'] != 'viewport-pixels-top-left' or output['size'] != fixture['campaign']['viewport'] or
            output['load']['fresh_native_turn'] != 1 or output['load']['requested_year'] != fixture['years'][0] or
            output['end'] != 'settled'):
        raise ProtocolError('Original TRACE960 maintenance replay does not reach its declared settled boundary')
    if (tuple(point['id'] for point in points[:13]) != market_load.ROUTE or
            output['frozen_market_prefix'] != [{'id': key, 'identical': True} for key in market_load.ROUTE]):
        raise ProtocolError('Original TRACE960 maintenance replay diverges from its frozen 13-point prefix')
    settled = [point for point in points if point['id'].startswith('MY')]
    if ([point['native_turn'] for point in settled] != [year - 2100 for year in fixture['years']] or
            [point['faction_credits']['player:1'] for point in settled[:9]] != [49, 42, 35, 28, 21, 14, 7, 0, 0] or
            any(point['modal'] != 0 or point['selection'] != {'mode': 0, 'selected_native_slot': -1} for point in settled)):
        raise ProtocolError('Original TRACE960 low-reserve fiscal or world clock differs')
    for point in settled[5:]:
        if point['painted_gaian_credits'] != point['faction_credits']['player:1'] or 'gaian-energy' not in elements(point):
            raise ProtocolError('Original painted and native Gaian credit values differ')
    for point in points:
        if ([row['owner_slot'] for row in point['research']] != list(range(1, 8)) or
                set(point['faction_credits']) != POINTS or set(point['facility_maintenance']) != POINTS or
                set(point['market_slots']) != POINTS or point['headquarters'] != market_load.HQ or
                point['native_counts']['factions'] != 7 or point['native_counts']['cities'] != 40 or
                point['native_counts']['tiles'] != 1600 or not re.fullmatch(r'[0-9a-f]{64}', point['world_sha256'])):
            raise ProtocolError('Original TRACE960 complete native faction and city census differs')
    for point in settled[4:]:
        cities = point['city_facilities']
        human = [row for row in cities if row['owner_slot'] == 1]
        if (len(cities) != 40 or len({tuple(row['tile_xy']) for row in cities}) != 40 or
                [row['tile_xy'] for row in human] != [[0, 38], [4, 38]] or
                [row['facilities'] for row in human] != [row['facilities'] for row in point['gaian_cities']]):
            raise ProtocolError('Original TRACE960 installed facility bits are not bound to the named cities')
    notices = [p for p in points if p['id'].startswith('notice-') and not p['id'].endswith('-proceed')]
    if output['events'] != [notice['id'] for notice in notices]:
        raise ProtocolError('Original TRACE960 recorded notice sequence is incomplete')
    outbreaks = [p for p in notices if p['notice_kind'] == 'prometheus-epidemic']
    if (len(outbreaks) != 1 or outbreaks[0]['native_turn'] != 967 or outbreaks[0]['radius'] != 6 or
            outbreaks[0]['epidemic_city']['tile_xy'] != [19, 5] or
            [(c['tile_xy'], c['population'], c['specialists']) for c in outbreaks[0]['specialist_anomalies']] !=
            [([23, 1], 7, 8), ([19, 5], 6, 7), ([13, 1], 6, 8)]):
        raise ProtocolError('Original TRACE960 epidemic and raw population/specialist readbacks differ')
    for point in (p for p in points if p.get('notice_kind') == 'gaian-riots'):
        focus = point['id'].endswith('-proceed')
        controls = elements(point)
        if (point['riot_city']['tile_xy'] != [0, 38] or point['notice_focus'] != ('proceed' if focus else 'zoom') or
                not controls[point['notice_focus']]['selected'] or
                point['pointer_input'] != ({'control': 'ok', 'click_viewport_point': [676, 482]} if focus else
                                          {'control': 'proceed', 'click_viewport_point': [510, 452]})):
            raise ProtocolError('Original TRACE960 riot focus or ordinary acknowledgment location differs')
