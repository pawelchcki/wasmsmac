"""Validate the bounded original TRACE800 Farm restoration and second Formers birth."""

from pathlib import Path

from state_trace import gaian_plant_fungus_replay_contract as earlier


CASES = Path(__file__).with_name('cases') / 'gaian-restore-farm-replay.json'
ROUTE = ('MY2901', 'root-menu', 'terraform-menu', 'assigned', 'MY2902', 'second-former-held', 'MY2903', 'MY2904')


def target_row(point):
    return {key: value for key, value in point['route_tiles'][-1].items() if key != 'tile_xy'}


def validate(output, fixture):
    require = earlier.shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'] and
            (output['load']['fresh_native_turn'], output['load']['requested_year']) == (1, 2901),
            'Original TRACE800 load or viewport differs')
    trace = output['trace']
    require(output['end'] == 'farm-restored' and [point['id'] for point in trace] == list(ROUTE),
            'Original TRACE800 Farm route differs')
    require([(point['native_turn'], point['modal']) for point in trace] ==
            [(801, 0), (801, 0), (801, 1), (801, 0), (802, 0), (802, 0), (803, 0), (804, 0)],
            'Original TRACE800 native clock or modal differs')
    owners = {str(owner) for owner in range(1, 8)}
    source = fixture['city']
    for index, point in enumerate(trace):
        actors = point['formers']
        require(len(actors) == 1 + (index >= 4) and all(
            (row['owner_slot'], row['design_id'], row['home_base_slot'], row['name']) ==
            (source['owner_slot'], fixture['design']['prototype_id'], source['native_slot'], fixture['design']['name'])
            for row in actors), 'Original TRACE800 Formers roster, design or home differs')
        require([row['owner_slot'] for row in point['research']] == list(range(1, 8)) and
                [row['owner_slot'] for row in point['research'] if row['is_human']] == [1] and
                set(point['faction_credits']) == {f'player:{owner}' for owner in owners} and
                set(point['playable_actor_counts']) == owners, 'Original TRACE800 faction scope differs')
        require([row['tile_xy'] for row in point['route_tiles']] == fixture['route_tiles'] and
                point['actor']['tile_xy'] == [0, 32] and point['actor'] in actors,
                'Original TRACE800 home worker or route tile census differs')
        if 'uninterrupted_target' in point:
            require(target_row(point) == point['uninterrupted_target'] and actors == point['uninterrupted_formers'],
                    'Original TRACE800 direct uninterrupted target or actor read differs')
    require([(point['actor']['order'], point['actor']['work'], point['actor']['movement_spent']) for point in trace] ==
            [(0, 0, 0)] * 3 + [(4, 2, 6), (4, 4, 6), (4, 4, 6), (4, 6, 6), (0, 0, 6)],
            'Original TRACE800 Cultivate Farm work differs')
    require([point['home_queue']['minerals'] for point in trace] == [30] * 4 + [0, 0, 1, 2] and
            all(point['home_queue']['project'] == fixture['design']['prototype_id'] for point in trace),
            'Original TRACE800 second production stock or project differs')
    birth, = (row for row in trace[4]['formers'] if row['tile_xy'] == source['tile_xy'])
    require((birth['order'], birth['movement_spent'], birth['work']) == (0, 0, 0) and
            trace[4]['selection'] == {'mode': 1, 'selected_native_slot': birth['native_slot']} and
            trace[4]['hold_command'] == {'key': 'h', 'actor': birth['native_slot'], 'tile_xy': source['tile_xy']} and
            all({**birth, 'order': 2} in point['formers'] for point in trace[5:]),
            'Original TRACE800 second Formers birth, selection or genuine Hold differs')
    for index, control, xy in ((0, 'menu', [60, 539]), (1, 'terraform', [27, 447]), (2, 'terrain-0', [315, 11])):
        require(trace[index]['pointer_input'] == {'control': control, 'click_viewport_point': xy},
                'Original TRACE800 pointer route differs')
    item_words = [target_row(point)['items'] for point in trace]
    require(item_words == [0x20100402] * 7 + [0x20108402] and
            item_words[0] ^ item_words[-1] == earlier.FARM and
            [point['whole_target_matches_pre_plant_farm'] for point in trace] == [False] * 7 + [True],
            'Original TRACE800 Farm restoration or complete target row differs')
    return output
