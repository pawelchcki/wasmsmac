"""Validate the bounded original TRACE950 Grid energy follow-through."""

from pathlib import Path

from protocol import ProtocolError
from state_trace import t950_hive_energy_grid_contract as grid

CASES = Path(__file__).with_name('cases') / 't950-grid-energy.json'
ROUTE = (*grid.ROUTE, 'notice-956-1', 'notice-956-2', 'MY3056', 'datalinks-main', 'datalinks-hq',
         'datalinks-open', 'secret-projects', 'planetary-energy-grid', 'datalinks-return')
ENERGY = ('energy_intake', 'energy_intake_2', 'energy_surplus', 'economy_total', 'psych_total', 'labs_total')
HIVE = {
    'MY3054': (880, (616, 626, 451, 1553, 1328, 2842)),
    'notice-955-1': (914, (616, 626, 450, 1571, 1346, 2882)),
    'notice-955-2': (858, (632, 639, 457, 1705, 1361, 2926)),
    'MY3055': (1104, (633, 640, 457, 1705, 1366, 2944)),
    'MY3056': (1317, (673, 681, 485, 1733, 1393, 3036)),
}
DESCRIPTION = {'energy_bank_at_every_base': True, 'stockpile_energy_higher_returns_percent': 25,
               'description_bounds': [[355, 285, 845, 298], [355, 302, 409, 311]]}


def by_tile(point):
    return {tuple(row['tile_xy']): row for row in point['city_energy']}


def validate(output, fixture):
    trace = output['trace']
    if (output['space'] != 'viewport-pixels-top-left' or output['size'] != fixture['campaign']['viewport'] or
            output['load']['fresh_native_turn'] != 1 or output['load']['requested_year'] != fixture['years'][0] or
            output['end'] != 'article' or tuple(point['id'] for point in trace) != ROUTE or
            [point['native_turn'] for point in trace if point['id'].startswith('MY')] !=
            [year - 2100 for year in fixture['years']] or
            output['events'] != [notice[0] for notice in grid.NOTICES] + ['notice-956-1', 'notice-956-2']):
        raise ProtocolError('Original Grid energy source or follow-through differs')
    if output['frozen_grid'] != [{'id': key, 'world_identical': True} for key in grid.ROUTE]:
        raise ProtocolError('Original Grid completion differs from the frozen 11-point prefix')
    points = {point['id']: point for point in trace}
    for key, (treasury, expected_energy) in HIVE.items():
        point = points[key]
        entries = by_tile(point)
        if (len(entries) != 40 or len(point['city_energy']) != 40 or len(point['research']) != 7 or
                point['native_counts']['tiles'] != 1600 or point['faction_credits']['player:2'] != treasury):
            raise ProtocolError('Original Grid energy census or Hive treasury differs')
        rows = [row for row in entries.values() if row['owner_slot'] == 2]
        hive, = [row for row in point['energy_by_owner'] if row['owner_slot'] == 2]
        if (len(rows) != 38 or sum(row['energy_bank_flag'] for row in rows) != 22 or hive['energy_bank_flags'] != 22 or
                tuple(sum(row[field] for row in rows) for field in ENERGY) != expected_energy or
                tuple(hive[field] for field in ENERGY) != expected_energy or
                any(row['energy_bank_flag'] != (fixture['energy_bank_id'] in row['facilities']) for row in entries.values())):
            raise ProtocolError('Original direct facility flags or category energy totals differ')
        sparta = entries[32, 20]
        if ((sparta['name'], sparta['energy_bank_flag'], sparta['economy_total']) != ('Sparta Command', True, 32) or
                [sparta[k] for k in ENERGY[:2]] != ([9, 9] if key == 'MY3054' else [10, 10])):
            raise ProtocolError('Original Sparta Command energy and physical Energy Bank differed')
    before, during = (by_tile(points[key]) for key in ('MY3054', 'notice-955-1'))
    if ({key: row['facilities'] for key, row in before.items()} != {key: row['facilities'] for key, row in during.items()} or
            any({key: row['energy_bank_flag'] for key, row in by_tile(points[stage]).items()} !=
                {key: row['energy_bank_flag'] for key, row in before.items()}
                for stage in ('MY3055', 'MY3056'))):
        raise ProtocolError('Original Planetary Energy Grid must preserve the measured direct Bank flag sequence')
    for key, site in (('notice-956-1', [14, 60]), ('notice-956-2', [17, 13])):
        point = points[key]
        if (point['native_turn'] != 955 or point['toward_native_turn'] != 956 or point['modal'] != 1 or
                point['notice_city']['tile_xy'] != site or point['ai_project'] != 'ORBITAL POWER TRANSMITTER' or
                grid.elements(point)['ok']['bounds'] != [182, 422, 840, 442]):
            raise ProtocolError('Original Grid follow-up notice or physical acknowledgment differs')
    article, returned = (points[k] for k in ('planetary-energy-grid', 'datalinks-return'))
    if ((article['datalinks']['category'], article['datalinks']['article']) != (11, 106) or
            article['datalinks_article'] != 'THE PLANETARY ENERGY GRID' or article['project_description'] != DESCRIPTION or
            grid.elements(article)['grid-selected-row']['bounds'] != [145, 446, 319, 462] or
            returned['native_turn'] != 956 or returned['modal'] != 0 or
            returned['world_sha256'] != points['MY3056']['world_sha256']):
        raise ProtocolError('Original Planetary Energy Grid article, description or return boundary differs')
