"""Check the paired original compact Classic Explore Automatically trace offline."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-field-rover-explore-and-reselect-at-800-by-600'
CASES = UI / 'cases/classic-explore-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-explore-viewport.json'
ADAPTER = UI / 'classic_explore_viewport_original.py'
MAP_CASES = UI / 'cases/classic-map-viewport.json'
MAP_RECORD = UI / 'observations/smac-gog-classic-map-viewport.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '27c5ffc39e9dd589c93d828897d0f813cdeb384d651b142381411c5e6c7cbed2'
FINGERPRINT = '2f658b02a30e5c0cb3f53983820e7e8812f504a2f680524fe94e1b4829e7a495'
PHASES = (
    'loaded-map', 'unspent-field-rover', 'action-headings', 'explore-command', 'recovered-supplies-notice',
    'exploration-applied', 'explorer-reselected',
)


class ClassicExploreViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_original_repeat_and_frozen_map(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'loaded_map_observation_sha256': sha256(MAP_RECORD.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(self.cases['cases'][0]['input']['rng_seed_before_explore'], 1)
        self.assertEqual(self.output['rng_fixture'], {
            'seed': 1, 'checkpoint': 'explore-command', 'readback': {'crt': 1, 'game': 1},
        })
        trace, = validate_observations(read_json(MAP_RECORD), read_json(MAP_CASES)).values()
        original = next(step for step in trace['trace'] if step['id'] == 'map-loaded')
        loaded = self.steps['loaded-map']
        accepted = original['locations']['elements']
        self.assertEqual(loaded['locations']['elements'][:len(accepted)], accepted)
        self.assertEqual(loaded['world'], original['world'])
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_action_command_and_reselect_paint(self):
        field = self.elements('unspent-field-rover')
        self.assertEqual((field['moves']['label'], field['field-markings']['bounds']),
                         ('MOVES: 2', [337, 155, 361, 177]))
        command = self.steps['explore-command']['locations']
        elements = self.elements('explore-command')
        self.assertEqual(elements[command['explore_command']]['label'], 'EXPLORE AUTOMATICALLY')
        self.assertEqual(elements[command['explore_command']]['bounds'], [139, 321, 362, 335])
        self.assertEqual(elements['explore-command-glyph']['bounds'], [151, 325, 266, 335])
        self.assertEqual((elements['explore-shortcut-glyph']['label'], elements['explore-shortcut-glyph']['bounds']),
                         ('/', [347, 325, 350, 334]))
        modal = self.elements('recovered-supplies-notice')
        self.assertEqual(modal['title']['label'], 'OPERATIONS DIRECTOR')
        self.assertEqual(modal['energy']['label'], 'ENERGY: 91')
        self.assertEqual(modal['ok']['bounds'], [152, 252, 646, 272])
        self.assertEqual(self.steps['recovered-supplies-notice']['locations']['reward_energy'], 150)
        auto = self.elements('exploration-applied')
        self.assertEqual(auto['energy']['label'], 'ENERGY: 241')
        final = self.elements('explorer-reselected')
        self.assertEqual(auto['explorer-markings']['bounds'], [417, 105, 458, 121])
        self.assertEqual(auto['explorer-bar']['bounds'], [404, 78, 406, 99])
        self.assertEqual(self.steps['exploration-applied']['locations']['tile_xy'], [28, 22])
        self.assertEqual(self.steps['explorer-reselected']['locations']['tile_xy'], [28, 18])
        self.assertEqual(self.steps['explorer-reselected']['input_viewport_point'], [432, 110])
        self.assertEqual(final['selected-card']['bounds'], [143, 539, 208, 587])
        self.assertTrue(final['selected-card']['selected'])
        self.assertEqual(final['explorer-markings']['bounds'], [417, 201, 458, 217])
        self.assertEqual([final[key]['label'] for key in ('rover', 'home', 'movement', 'orders', 'year', 'energy')],
                         ['UNITY ROVER', 'IRONHOLM', 'ALREADY MOVED', 'NO ORDERS', 'MISSION YEAR 2169', 'ENERGY: 241'])

    def test_full_world_path_waypoint_and_exploration_flag(self):
        initial = self.steps['loaded-map']
        world = initial['world']
        self.assertEqual((len(world['players']), len(world['bases']), len(world['units']),
                          len(world['focus_tiles'])), (7, 6, 9, 3))
        moved = deepcopy(world)
        self.assertEqual((moved['units'][6]['x'], moved['units'][6]['y'], moved['units'][6]['order']), (26, 20, 0))
        moved['units'][6].update(x=28, y=18, moves_spent=6, tile_offset_bytes=(24 * 18 + 14) * 44)
        waypoints = deepcopy(initial['waypoints'])
        self.assertEqual(waypoints[6], {'slot': 6, 'order': 0, 'first_waypoint': [-1, -1]})
        waypoints[6]['first_waypoint'] = [28, 18]
        pending = deepcopy(moved)
        pending['units'][6]['order'] = 24
        pending_waypoints = deepcopy(waypoints)
        pending_waypoints[6]['order'] = 24
        positions = [(26, 20), (26, 18), (28, 18)]
        for phase in PHASES:
            step = self.steps[phase]
            notice = phase == 'recovered-supplies-notice'
            applied = phase in ('exploration-applied', 'explorer-reselected')
            if notice:
                self.assertEqual(step['world'], pending, phase)
                self.assertEqual(step['waypoints'], pending_waypoints, phase)
            else:
                self.assertEqual(step['world'], moved if applied else world, phase)
                self.assertEqual(step['waypoints'], waypoints if applied else initial['waypoints'], phase)
            self.assertEqual([row['slot'] for row in step['exploration_flags']], list(range(9)), phase)
            self.assertEqual([row['slot'] for row in step['exploration_flags'] if row['explore_flag_0x4000']],
                             [6] if notice or phase == 'exploration-applied' else [], phase)
            point = positions[2] if notice or applied else positions[0]
            self.assertEqual([(t['x'], t['y'], t['base_present'], t['unit_present']) for t in step['tiles']],
                             [(x, y, False, (x, y) == point) for x, y in positions], phase)
        self.assertEqual(self.steps['recovered-supplies-notice']['observed_route'], [
            {'tile_xy': [26, 20], 'moves_spent': 0}, {'tile_xy': [26, 18], 'moves_spent': 3},
            {'tile_xy': [28, 18], 'moves_spent': 6},
        ])

    def test_location_index_links_map_sprite_and_native_tiles(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 207)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 154)
        self.assertEqual(sum(row[0] == 'point' and row[4] == VIEWPORT_SPACE for row in rows), 1)
        self.assertTrue(any(kind == 'rectangle' and label == 'Explorer sprite markings'
                            and stage == 'exploration-applied' and value == [417, 105, 458, 121]
                            for kind, _, label, stage, _, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (28,18)' and stage == 'explorer-reselected'
                            and space == MAP_TILE and value == [28, 18] for kind, _, label, stage, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
