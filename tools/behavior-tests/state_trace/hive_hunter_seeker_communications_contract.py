"""Validate the original TRACE690 Hunter-Seeker and communications chronology."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'hive-hunter-seeker-communications.json'


def cities(point):
    return {row['name']: row for row in point['tracked_cities']}


def stable_projection(output):
    """Keep the outbreak city's location and population separate from later production variance."""
    outbreak_fields = ('name', 'native_slot', 'owner_slot', 'tile_xy', 'population', 'workers')
    trace = []
    for point in output['trace']:
        cities_at_point = [{key: city[key] for key in outbreak_fields} if city['name'] == 'House of Martyrs' else city
                           for city in point['tracked_cities']]
        trace.append({**point, 'tracked_cities': cities_at_point})
    return {**output, 'trace': trace}

def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2791),
            'Original TRACE690 load or viewport differs')
    require(output['project'] == fixture['project'], 'Original TRACE690 project identity differs')
    trace = output['trace']
    settled = [point for point in trace if point['modal'] == 0]
    require([point['native_turn'] + 2100 for point in settled] == fixture['years'],
            'Original TRACE690 skipped a settled turn')
    require(len({point['id'] for point in trace}) == len(trace), 'Original TRACE690 duplicates a reported checkpoint')
    for point in trace:
        require([slot['native_slot'] for slot in point['factions']] == list(range(1, 8)),
                'Original TRACE690 does not account for all seven factions')
        require({name: row['tile_xy'] for name, row in cities(point).items()} == fixture['watched_cities'],
                'Original TRACE690 watched city positions differ')
        require(all(unit['tile_xy'] == fixture['watched_cities']['Morgan Antimatter'] for unit in point['rival_site_units']),
                'Original TRACE690 rival-site unit is outside the watched city tile')
        if point['modal'] == 1:
            require(point['acknowledgment']['control'] == 'ok' and point['pending_year'] in fixture['years'],
                    'Original TRACE690 does not bind the measured notice action')
    observed = [point for point in trace if point['modal'] == 1]
    require([(p['id'], p['native_turn'], p['pending_year']) for p in observed] == [
        ('prometheus-house-of-martyrs', 692, 2792), ('hunter-seeker-built', 694, 2795),
        ('peacekeepers-eliminated', 694, 2795), ('communications-restored', 701, 2801)],
        'Original TRACE690 notice clock or order differs')
    _, built, eliminated, restored = observed
    require((built['project_location_slot'], eliminated['project_location_slot'], restored['project_location_slot']) == (9, 9, 9),
            'Original TRACE690 Hunter-Seeker installation does not persist')
    require((built['factions'][6]['alive'], eliminated['factions'][6]['alive'], restored['factions'][6]['alive']) ==
            (True, False, False), 'Original TRACE690 Peacekeeper survival or removal boundary differs')
    require([cities(point)['Morgan Antimatter']['owner_slot'] for point in (built, eliminated, restored)] == [7, 2, 2],
            'Original TRACE690 rival city ownership transition differs')
    for before, after in zip(settled[:-1], settled[1:], strict=True):
        require(before['turn_input'] == {'control': 'turn-complete-label', 'click_viewport_point': fixture['end_turn_click'],
                                         'toward_native_turn': after['native_turn']},
                'Original TRACE690 lacks the measured Turn Complete')
    return output
