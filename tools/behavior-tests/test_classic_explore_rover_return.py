import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry
from ui.classic_explore_rover_return_original import CASES, fingerprint


RECORD = CASES.parent.parent / 'observations/smac-gog-classic-explore-rover-return.json'
EXECUTABLE = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
PHASES = ('rover-before-year', 'end-turn-warning', 'end-turn-focused', 'incoming-gaian-channel',
          'close-channel-focused', 'gaian-hostility', 'first-contact-guide', 'first-contact-dismissed',
          'unspent-rover-selected', 'western-move-blocked', 'zone-guide-dismissed', 'rover-moves-south',
          'rover-returns-north')
MOVEMENT = [6] * 6 + [0] * 5 + [3, 6]
WEST, SOUTH, NORTH = 'western-move-blocked', 'rover-moves-south', 'rover-returns-north'


def elements(step):
    return {element['id']: element for element in step['locations']['elements']}


def native_tile(world, slot):
    return next(unit for unit in world['units'] if unit['slot'] == slot)


class ClassicExploreRoverReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(RECORD)
        cls.suite = read_json(CASES)
        cls.cases = validate_observations(cls.archive, cls.suite)

    def test_exact_original_source_and_public_recorder(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual((metadata['kind'], metadata['engine_version'], metadata['executable_sha256']),
                         ('original-executable', 'wine-11.20', EXECUTABLE))
        self.assertEqual(metadata['adapter_sha256'], fingerprint())
        for case in self.cases.values():
            self.assertEqual((case['space'], case['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(case['source']['matched_checkpoints'], 7)
            self.assertEqual(case['rng_fixture'], {'seed': 1, 'readback': {'crt': 1, 'game': 1}})
            self.assertEqual(tuple(step['id'] for step in case['trace']), PHASES)

    def test_actual_gaian_choices_and_two_distinct_original_guides(self):
        for case in self.cases.values():
            steps = {step['id']: step for step in case['trace']}
            incoming = steps['incoming-gaian-channel']
            self.assertEqual(incoming['locations']['channel'], 6)
            self.assertTrue(elements(incoming)['yes']['selected'])
            self.assertTrue(elements(steps['close-channel-focused'])['close']['selected'])
            self.assertEqual(elements(incoming)['close']['bounds'], [153, 290, 644, 309])
            self.assertEqual(elements(incoming)['ok']['bounds'], [153, 340, 644, 360])
            hostility = elements(steps['gaian-hostility'])
            self.assertEqual(hostility['title']['label'], 'GAIANS - OBSTINATE')
            self.assertEqual(hostility['ok']['bounds'], [152, 289, 646, 309])
            first = elements(steps['first-contact-guide'])
            blocked = elements(steps[WEST])
            self.assertEqual(first['guide']['label'], 'First-contact guide')
            self.assertEqual(blocked['guide']['label'], 'Zone of Control guide')
            self.assertEqual(first['close']['bounds'], [24, 557, 424, 577])
            self.assertEqual(blocked['close']['bounds'], [24, 557, 424, 577])
            self.assertEqual(len([key for key in first if key.startswith('Guide-line-')]), 3)
            self.assertEqual(len([key for key in blocked if key.startswith('Guide-line-')]), 9)

    def test_all_players_and_native_movements_across_human_turn_boundary(self):
        for case in self.cases.values():
            steps = case['trace']
            units = [native_tile(step['world'], 6) for step in steps]
            self.assertEqual([unit['moves_spent'] for unit in units], MOVEMENT)
            self.assertEqual([(unit['x'], unit['y']) for unit in units], [(28, 18)] * 11 + [(28, 20), (28, 18)])
            self.assertEqual({(unit['owner'], unit['home_slot'], unit['damage'], unit['order']) for unit in units},
                             {(5, 2, 0, 0)})
            for step in steps:
                world = step['world']
                self.assertEqual([player['slot'] for player in world['players']], list(range(1, 8)))
                self.assertEqual((len(world['bases']), len(world['units'])), (6, 9))
            self.assertEqual(steps[8]['world'], steps[9]['world'])
            self.assertEqual([step['rover_status_raw_at_4'] for step in steps[8:10]], [0x04010000, 0x04010004])
            self.assertEqual([steps[index]['control'] for index in (9, 11, 12)], ['KP_Left', 'KP_Down', 'KP_Up'])
            gaian = native_tile(steps[9]['world'], 5)
            self.assertEqual((gaian['owner'], gaian['x'], gaian['y']), (1, 27, 17))

    def test_distinct_terrain_survives_the_same_actual_movement(self):
        for identifier, case in self.cases.items():
            has_monolith = 'monolith' in identifier
            expected = 0x10103002 if has_monolith else 0x10101002
            for index in (0, 12):
                target, = (tile for tile in case['trace'][index]['tile_fields'] if tile['tile_xy'] == [28, 18])
                self.assertEqual((target['offset'], target['item_word']), (19624, expected))
            selected = case['trace'][8]
            self.assertEqual('monolith' in elements(selected), has_monolith)
            self.assertEqual(elements(selected)['movement']['label'], 'MOVES: 2')
            self.assertEqual(elements(case['trace'][11])['movement']['label'], 'MOVES: 1')

    def test_original_locations_are_indexed_in_their_coordinate_spaces(self):
        for case in self.cases.values():
            locations = list(walk_geometry(case, ('rectangle', 'point')))
            self.assertIn(('point', WEST, MAP_TILE, [27, 17]),
                          [(kind, phase, space, geometry) for kind, _, _, phase, space, geometry in locations])
            pixels = [(phase, geometry) for kind, _, _, phase, space, geometry in locations
                      if kind == 'rectangle' and space == VIEWPORT_SPACE]
            self.assertIn((WEST, [24, 557, 424, 577]), pixels)
            self.assertTrue(all(0 <= l < r <= 800 and 0 <= t < b <= 600 for _, (l, t, r, b) in pixels))
            selection = case['trace'][8]
            x, y = selection['input_viewport_point']
            left, top, right, bottom = elements(selection)['rover-map-markings']['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
