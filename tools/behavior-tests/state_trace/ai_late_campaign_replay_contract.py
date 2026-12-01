"""Validate the independently reloaded late original campaign worlds."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-campaign-replay.json'
WATCHED_CITY = {'weather-paradigm': [14, 60], 'university-elimination': [17, 1]}


def watched(world):
    native = world['native']
    locations = {}
    for event, tile in WATCHED_CITY.items():
        base, = (row for row in native['bases'] if [row['x'], row['y']] == tile)
        queue, = (row for row in world['queues'] if row['base_slot'] == base['runtime_id'])
        locations[event] = {'owner': base['owner'], 'tile_xy': tile, 'native_slot': base['runtime_id'],
                            'project': queue['project'], 'minerals': queue['minerals']}
    return {'native_year': 2100 + native['turn'], 'modal': world['diplomacy']['modal'],
            'university_alive': native['players'][2]['alive'],
            'university_bases': len([row for row in native['bases'] if row['owner'] == 3]), 'cities': locations}


def validate_full(output, fixture):
    needed = shared.require
    needed(output['size'] == fixture['campaign']['viewport'], 'Original replay viewport differs')
    needed(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2451,
           'Original replay must open the private MY2451 save from a new native game')
    needed([point['year'] for point in output['trace']] == fixture['years'], 'Original replay calendar differs')
    for point in output['trace']:
        shared.validate_world(point['replay'], point['year'], fixture)
        needed(any(element['label'] == f'MISSION YEAR {point["year"]}' for element in point['hud']['elements']),
               'Original replay HUD does not show the current native year')
        needed(point['replay_focus'] == watched(point['replay']), 'Original target does not match the live native world')
    stages = {event['id']: event for event in output['events']}
    for identity, start, end in (('weather-paradigm', 2456, 2457), ('university-elimination', 2459, 2460)):
        event = stages[identity]
        native = event['replay']['native']
        needed((2100 + native['turn'], event['pending_toward'], event['replay']['diplomacy']['modal']) == (start, end, 1),
               'Original pending notice no longer pauses at its measured boundary')
        shared.validate_world(event['replay'], start, fixture)
        needed(event['replay_focus'] == watched(event['replay']), 'Original notice native effects differ')
    project = stages['weather-paradigm']['replay_focus']['cities']['weather-paradigm']
    eliminated = stages['university-elimination']['replay_focus']
    needed((project['owner'], project['project']) == (7, -72), 'Original project authorization differs')
    needed(not eliminated['university_alive'] and eliminated['university_bases'] == 0 and
           eliminated['cities']['university-elimination']['owner'] == 5,
           'Original University is still listed as alive or retaining the city')
    return output


def locations_and_roster(world):
    native = world['native']
    return {'native': {'turn': native['turn'], 'map': native['map'],
                       'players': [{key: row[key] for key in ('id', 'faction_filename', 'alive', 'is_human')}
                                   for row in native['players']],
                       'bases': [{key: row[key] for key in ('runtime_id', 'owner', 'x', 'y')}
                                 for row in native['bases']]}}


def settled_focus(focus):
    return {**focus, 'cities': {name: {key: value for key, value in row.items() if key != 'minerals'}
                               for name, row in focus['cities'].items()}}


def repeat_projection(full):
    result = {key: val for key, val in full.items() if key not in ('trace', 'events')}
    result['trace'] = []
    for i, point in enumerate(full['trace']):
        kept = {key: point[key] for key in ('id', 'year', 'hud', 'uninterrupted_sha256', 'uninterrupted_focus')}
        kept.update(replay=locations_and_roster(point['replay']), replay_focus=settled_focus(point['replay_focus']))
        if i == 0:
            kept.update(loaded_world=point['replay'], comparison=point['comparison'])
        if i == 1:
            kept['first_turn_exact'] = point['comparison']['native_exact']
        result['trace'].append(kept)
    result['events'] = [{**event, 'replay': locations_and_roster(event['replay'])} for event in full['events']]
    return result


def validate(output, fixture):
    require = shared.require
    require(output['size'] == fixture['campaign']['viewport'] and output['load']['requested_year'] == 2451,
            'Original late replay presentation differs')
    require([row['year'] for row in output['trace']] == fixture['years'], 'Original replay calendar differs')
    for point in output['trace']:
        native = point['replay']['native']
        require(native['turn'] == point['year'] - 2100 and [p['id'] for p in native['players']] == list(range(1, 8)),
                'Original replay missed a native year or faction slot')
        require(native['players'][2]['alive'] == point['replay_focus']['university_alive'],
                'Original University focus differs from the roster')
        target = point['replay_focus']['cities']['university-elimination']
        require(any((b['owner'], [b['x'], b['y']], b['runtime_id']) ==
                    (target['owner'], target['tile_xy'], target['native_slot']) for b in native['bases']),
                'Original University focus differs from the native city position')
    first = output['trace'][0]
    shared.validate_world(first['loaded_world'], first['year'], fixture)
    require(all(first['comparison']['native_exact'].values()), 'Original loading changed the full native world')
    events = {event['id']: event for event in output['events']}
    for name, start, end in (('weather-paradigm', 2456, 2457), ('university-elimination', 2459, 2460)):
        event = events[name]
        require((2100 + event['replay']['native']['turn'], event['pending_toward'], event['replay_focus']['modal']) ==
                (start, end, 1), 'Original pending notice boundary differs')
    transfer = events['university-elimination']['replay_focus']
    require(not transfer['university_alive'] and transfer['university_bases'] == 0 and
            transfer['cities']['university-elimination']['owner'] == 5, 'Original University transfer differs')
    return output
