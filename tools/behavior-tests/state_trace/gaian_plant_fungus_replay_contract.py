"""Validate the bounded original TRACE790 Plant Fungus route."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'gaian-plant-fungus-replay.json'
ROUTE = ('MY2891', 'capital-located', 'capital-context', 'unit-picker', 'former-focused', 'active',
         'north-1', 'north-2', 'MY2892', 'site', 'root-menu', 'terraform-menu', 'replace-farm',
         'replace-farm-focused', 'assigned', *(f'MY{y}' for y in range(2893, 2898)))
FARM = 0x8000
FUNGUS = 0x20


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2891),
            'Original TRACE790 load or viewport differs')
    trace = output['trace']
    require(output['end'] == 'fungus-planted' and [point['id'] for point in trace] == list(ROUTE),
            'Original TRACE790 first fungus route differs')
    points = {point['id']: point for point in trace}
    owners = {str(owner) for owner in range(1, 8)}
    source = fixture['city']
    for point in trace:
        actor = point['actor']
        require((actor['owner_slot'], actor['design_id'], actor['home_base_slot'], actor['name']) ==
                (source['owner_slot'], fixture['design']['prototype_id'], source['native_slot'], fixture['design']['name']),
                'Original TRACE790 Formers design, home or owner differs')
        require([row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                [row['owner_slot'] for row in point['research'] if row['is_human']] == [1] and
                set(point['faction_credits']) == {f'player:{owner}' for owner in owners} and
                set(point['playable_actor_counts']) == owners, 'Original TRACE790 faction scope differs')
        require([row['tile_xy'] for row in point['route_tiles']] == fixture['route_tiles'],
                'Original TRACE790 route tile census differs')
        comparison = point.get('uninterrupted_focus')
        if comparison is not None:
            require(comparison == {
                'actor_tile_xy': actor['tile_xy'], 'home_base_slot': actor['home_base_slot'], 'order': actor['order'],
                'movement_spent': actor['movement_spent'], 'work': actor['work'],
                'target_items': point['route_tiles'][-1]['items']}, 'Original TRACE790 compared route state differs')
    require([points[key]['actor']['order'] for key in ('unit-picker', 'former-focused', 'active')] == [2, 0, 0],
            'Original TRACE790 unit picker did not exercise the watched held unit')
    require(points['capital-located']['map_input'] == {
        'right_click_viewport_point': [384, 288], 'target_tile_xy': [0, 38]}, 'Original capital right-click differs')
    for key, target, spent in (('north-1', [0, 36], 3), ('north-2', [0, 34], 6),
                               ('MY2892', [0, 34], 0), ('site', [0, 32], 3)):
        actor = points[key]['actor']
        require((actor['tile_xy'], actor['movement_spent'], actor['order']) == (target, spent, 0),
                'Original TRACE790 north movement or recharge differs')
    for key, control, xy in (
            ('MY2891', 'world-map', [800, 657]), ('capital-context', 'activate-units-here', [511, 319]),
            ('unit-picker', 'former-icon', [237, 484]), ('former-focused', 'ok', [360, 569]),
            ('site', 'menu', [60, 539]), ('root-menu', 'terraform', [27, 447]),
            ('terraform-menu', 'plant-fungus', [315, 231]), ('replace-farm', 'continue', [313, 373]),
            ('replace-farm-focused', 'ok', [510, 402])):
        require(points[key]['pointer_input'] == {'control': control, 'click_viewport_point': xy},
                'Original TRACE790 pointer route differs')
    project = trace[14:]
    require([(point['native_turn'], point['actor']['order'], point['actor']['work'], point['actor']['movement_spent'])
             for point in project] == [(792, 15, 2, 6), (793, 15, 4, 6), (794, 15, 6, 6),
                                         (795, 15, 8, 6), (796, 15, 10, 6), (797, 0, 0, 6)] and
            all(point['actor']['tile_xy'] == [0, 32] and point['modal'] == 0 for point in project),
            'Original TRACE790 actual planted work or settlement differs')
    terrain = [point['route_tiles'][-1]['items'] for point in project]
    require(terrain == [0x20108402] * 5 + [0x20100422] and terrain[0] ^ terrain[-1] == (FARM | FUNGUS),
            'Original TRACE790 first actual fungus and removed Farm bits differ')
    return output
