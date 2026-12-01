"""Validate the original MY2631–MY2633 Workshop, production and road route."""

from pathlib import Path

from state_trace import ai_believer_reload_contract as shared


CASES = Path(__file__).with_name('cases') / 'ai-late-rover-formers.json'
CAPITAL = [19, 67]
ROAD_TILE = [21, 67]
ROAD_MASK = 0x4
STAGES = ('loaded', 'workshop', 'chassis', 'speeder', 'weapon', 'former-draft', 'applied', 'workshop-done',
          'locator', 'capital', 'first-page', 'former-focus', 'queued', 'quote', 'quote-selected', 'paid',
          'before-turn', 'breakthrough', 'technology-chooser', 'birth', 'east', 'root-menu', 'terraform-menu',
          'road', 'retained')


def validate(output, fixture):
    require = shared.require
    require(output['space'] == 'viewport-pixels-top-left' and output['size'] == fixture['campaign']['viewport'],
            'Original late Workshop viewport differs')
    require(output['load']['fresh_native_turn'] == 1 and output['load']['requested_year'] == 2631,
            'Original late Workshop must begin with a fresh Load')
    trace = output['trace']
    require([point['id'] for point in trace] == list(STAGES), 'Original late Workshop stages differ')
    points = {point['id']: point for point in trace}
    for index, point in enumerate(trace):
        city = point['city']
        expected_turn = 531 if index < STAGES.index('breakthrough') else 533 if point['id'] == 'retained' else 532
        require(point['native_turn'] == expected_turn and
                (city['native_slot'], city['owner_slot'], city['tile_xy']) == (0, 1, CAPITAL),
                'Original late Workshop year or Gaia’s Landing identity differs')
        require(point['target_tile']['tile_xy'] == ROAD_TILE, 'Original road tile identity differs')
        require((point['target_tile']['items'] & ROAD_MASK == ROAD_MASK) == (point['id'] in ('road', 'retained')),
                'Original target road was present at the wrong checkpoint')

    for name, chassis, weapon in (('workshop', 0, 4), ('chassis', 0, 4), ('speeder', 1, 4),
                                  ('weapon', 1, 4), ('former-draft', 1, 18), ('applied', 1, 18)):
        draft = points[name]['draft']
        require((draft['slot'], draft['chassis_id'], draft['weapon_id']) == (67, chassis, weapon),
                'Original Workshop draft components differ')
    require(all(point['design'] is None for point in trace[:STAGES.index('applied')]),
            'Original design must first be active at Apply')
    for point in trace[STAGES.index('applied'):]:
        design = point['design']
        require((design['slot'], design['name'], design['chassis_id'], design['weapon_id'],
                 design['armor_id'], design['reactor_id'], design['ability_flags'], design['stored_cost']) ==
                (67, 'Rover Formers', 1, 18, 0, 1, 0, 5), 'Original applied design differs')

    for name, project, minerals, credits in (('capital', -69, 0, 487), ('queued', 67, 0, 487),
                                           ('paid', 67, 40, 167), ('breakthrough', 67, 3, 167),
                                           ('birth', 67, 3, 170), ('retained', 67, 5, 173)):
        stage = points[name]
        require((stage['city']['project'], stage['city']['minerals'], stage['gaian_credits']) ==
                (project, minerals, credits), 'Original Workshop production or payment differs')
    require(points['quote']['quote'] == points['quote-selected']['quote'] == {'cost': 320, 'reserve': 487},
            'Original Rover Formers full Hurry quote differs')
    require(all(point['former'] is None for point in trace[:STAGES.index('breakthrough')]),
            'Original paid project already has a vehicle before Turn Complete')

    for name, tile, spent, selected in (('breakthrough', CAPITAL, 0, False), ('technology-chooser', CAPITAL, 0, False),
                                        ('birth', CAPITAL, 0, True), ('east', ROAD_TILE, 3, True),
                                        ('root-menu', ROAD_TILE, 3, True), ('terraform-menu', ROAD_TILE, 3, True),
                                        ('road', ROAD_TILE, 6, False), ('retained', ROAD_TILE, 0, True)):
        point = points[name]
        actor = point['former']
        require((actor['design_id'], actor['owner_slot'], actor['home_base_slot'], actor['tile_xy'],
                 actor['movement_spent'], actor['active_selection']) == (67, 1, 0, tile, spent, selected),
                'Original Rover Formers birth, movement or active selection differs')
    require(points['east']['target_tile']['items'] ^ points['road']['target_tile']['items'] == ROAD_MASK,
            'Original Build Road changed a different target item')
    require(points['road']['target_tile'] == points['retained']['target_tile'],
            'Original target tile did not retain the road')
    require(17 not in points['before-turn']['research']['owned'] and 17 in points['breakthrough']['research']['owned'] and
            points['technology-chooser']['research']['target'] == -1 and points['birth']['research']['target'] == 7,
            'Original military research award or next research target differs')
    return output
