"""Validate the bounded original TRACE950 Planetary Energy Grid checkpoints."""

from pathlib import Path
import re

from protocol import ProtocolError

CASES = Path(__file__).with_name('cases') / 't950-hive-energy-grid.json'
ROUTE = ('MY3051', 'notice-952-1', 'MY3052', 'notice-953-1', 'MY3053', 'notice-954-1', 'notice-954-2',
         'MY3054', 'notice-955-1', 'notice-955-2', 'MY3055')
NOTICES = (
    ('notice-952-1', 'SOCIETY GRID', [17, 13], 'NESSUS MINING STATION'),
    ('notice-953-1', 'U.N. HEADQUARTERS', [14, 60], 'ORBITAL POWER TRANSMITTER'),
    ('notice-954-1', 'U.N. HEADQUARTERS', [14, 60], 'ORBITAL POWER TRANSMITTER'),
    ('notice-954-2', 'SOCIETY GRID', [17, 13], 'ORBITAL POWER TRANSMITTER'),
    ('notice-955-1', 'SPARTA COMMAND', [32, 20], 'THE PLANETARY ENERGY GRID'),
    ('notice-955-2', 'SOCIETY GRID', [17, 13], 'ORBITAL POWER TRANSMITTER'),
)
STOCK = (1, 46, 67, 108, 165, 214, 214, 304, 52, 52, 52)


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


def validate(output, fixture):
    points = output['trace']
    if (output['space'] != 'viewport-pixels-top-left' or output['size'] != fixture['campaign']['viewport'] or
            output['load']['fresh_native_turn'] != 1 or output['load']['requested_year'] != fixture['years'][0] or
            output['end'] != 'settled' or tuple(point['id'] for point in points) != ROUTE or
            [point['native_turn'] for point in points if point['id'].startswith('MY')] !=
            [year - 2100 for year in fixture['years']] or output['events'] != [notice[0] for notice in NOTICES]):
        raise ProtocolError('Original Planetary Energy Grid route did not finish its bounded ordinary turns')
    source_city, project = fixture['city'], fixture['project']
    index = project['registry_index']
    initial = points[0]['registry_locations']
    if len(initial) != 64 or initial[index] != -1:
        raise ProtocolError('Original Planetary Energy Grid baseline registry differs')
    for ordinal, (point, stock) in enumerate(zip(points, STOCK, strict=True)):
        city, registry, trace_project = (point[k] for k in ('city', 'registry_locations', 'project'))
        installed = ordinal >= 8
        wanted = initial.copy()
        if installed:
            wanted[index] = source_city['initial_native_slot']
        site_identity = {'native_slot': source_city['initial_native_slot'],
                         **{key: source_city[key] for key in ('owner_slot', 'tile_xy', 'name')}}
        if (registry != wanted or trace_project['location_slot'] != wanted[index] or
                any(trace_project[k] != project[k] for k in project) or
                any(city[k] != v for k, v in site_identity.items()) or city['minerals'] != stock or city['waiting'] or
                city['project'] != (project['queue_id'] if ordinal <= 8 else -26)):
            raise ProtocolError('Original Planetary Energy Grid registry, queue or stock differs')
        if installed:
            if any(trace_project['assignment'][k] != v for k, v in site_identity.items()):
                raise ProtocolError('Original installed Planetary Energy Grid differs from its actual city')
        elif trace_project['assignment'] is not None:
            raise ProtocolError('Original uninstalled Planetary Energy Grid has a fabricated assignment')
        if ([row['owner_slot'] for row in point['research']] != list(range(1, 8)) or
                set(point['faction_counts']) != {str(slot) for slot in range(1, 8)} or
                set(point['faction_credits']) != {f'player:{slot}' for slot in range(1, 8)} or
                point['native_counts']['factions'] != 7 or point['native_counts']['tiles'] != 1600 or
                not re.fullmatch(r'[0-9a-f]{64}', point['world_sha256'])):
            raise ProtocolError('Original native faction or map census is incomplete')
        if point['id'].startswith('MY') and (point['modal'] != 0 or
                point['selection'] != {'mode': 0, 'selected_native_slot': -1}):
            raise ProtocolError('Original settled map is not idle')
    by_id = {point['id']: point for point in points}
    for identity, city_name, tile, notice_title in NOTICES:
        point = by_id[identity]
        native_toward = int(identity.split('-')[1])
        bounds = elements(point)['ok']['bounds']
        if (point['native_turn'] != native_toward - 1 or point['toward_native_turn'] != native_toward or
                point['modal'] != 1 or point['aisite'] != city_name or point['notice_city']['tile_xy'] != tile or
                point['notice_city']['owner_slot'] != 2 or point['ai_project'] != notice_title or
                bounds != ([182, 488, 840, 508] if identity == 'notice-955-1' else [182, 422, 840, 442])):
            raise ProtocolError('An original pending Hive notice differs from its guarded native geography or paint')
