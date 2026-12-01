"""Verify the original mandatory retirement modal and its native calendar."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-mandatory-retirement-replay.json'


def native_focus(state, year, fixture):
    world = shared.comparable_world(state)
    shared.validate_world(world, year, fixture)
    native = world['native']
    return {
        'native_turn': native['turn'], 'modal': world['diplomacy']['modal'],
        'factions': [{key: row[key] for key in ('id', 'faction_filename', 'alive', 'is_human')}
                     for row in native['players']],
        'base_count': len(native['bases']), 'unit_count': len(native['units']),
        'gaian_cities': [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'], 'tile_xy': [row['x'], row['y']],
                         'population': row['population']} for row in native['bases'] if row['owner'] == 1],
    }


def public_scope(full):
    return {**full, 'trace': [{key: value for key, value in point.items()
                              if key != 'unit_count' or point['native_turn'] < 500} for point in full['trace']]}


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original retirement replay viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == fixture['years'][0],
            'Original retirement replay did not use a freshly initialized original')
    trace = output['trace']
    require([point['id'] for point in trace if point['pending_toward'] is None] ==
            [f'MY{year}' for year in fixture['years']], 'Original retirement replay settled years differ')
    for point in trace:
        require([row['id'] for row in point['factions']] == list(range(1, 8)), 'Original faction roster differs')
        if point['pending_toward'] is None:
            require(point['modal'] == 0 and point['id'] == f'MY{2100 + point["native_turn"]}', 'Original settled year differs')
        else:
            require(point['modal'] in (1, 2), 'Original observed modal did not pause the game')
    terminal, score, archives, highest = trace[-4:]
    require((terminal['id'], terminal['native_turn'], terminal['pending_toward'], terminal['modal']) ==
            ('mandatory-retirement', 500, 2600, 1) and 'acknowledgment' not in terminal,
            'Original terminal modal was not captured before acknowledgment')
    require([point['id'] for point in (score, archives, highest)] == ['score', 'archives', 'highest-score'],
            'Original terminal score presentation order differs')
    require(all((point['native_turn'], point['modal'], point['factions'], point['base_count']) ==
                (500, 1, terminal['factions'], terminal['base_count']) for point in (score, archives, highest)),
            'Original terminal score presentation lost its registered source world')
    require(output['terminal_acknowledgment'] == {'control': 'ok', 'click_viewport_point': [511, 452]},
            'Original terminal acknowledgment misses its measured OK')
    return output
