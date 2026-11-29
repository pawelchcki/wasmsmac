"""Validate the paired original Classic Nexus dispatch evidence without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-spartan-nexus-close-dispatches-rovers-at-800-by-600'
CASES = UI / 'cases/classic-nexus-dispatch-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-nexus-dispatch-viewport.json'
ADAPTER = UI / 'classic_nexus_dispatch_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-nexus-automate-viewport.json'
PREFIX_CASES = UI / 'cases/classic-nexus-automate-viewport.json'
PREFIX_CASE = 'classic-spartan-nexus-automates-three-rovers-at-800-by-600'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '6f8fd6e612dc9891a0a2c537131b09edc79863b2a6a48e22c16aace80c7a331d'
FINGERPRINT = '89388f0ca16473e7aec1f2c8e6ccd7f72532746dda1c29e1672bd4b212395562'
PHASES = (
    'automated-nexus-before-close', 'close-recovered-supplies', 'recovered-supplies-acknowledged',
    'formers-guide', 'ironholm-rover-processed',
)


class ClassicNexusDispatchViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {element['id']: element for element in self.steps[phase]['locations']['elements']}

    def test_original_pair_matches_frozen_nexus_prefix_and_seed(self):
        ref = self.record['reference']
        self.assertEqual((self.record['repeat'], ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         (2, 'original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'nexus_case': PREFIX_CASE, 'nexus_checkpoints': 7,
            'nexus_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(self.cases['cases'][0]['input']['rng_seed_before_close'], 1)
        self.assertEqual(self.output['rng_fixture'], {
            'seed': 1, 'checkpoint': 'automated-nexus-before-close', 'readback': {'crt': 1, 'game': 1},
        })
        original = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES))[PREFIX_CASE]['trace'][6]
        self.assertEqual(original['id'], 'automate-repeated')
        start = self.steps[PHASES[0]]
        self.assertEqual({**start, 'id': original['id'], 'tiles': start['tiles'][:4]}, original)
        self.assertEqual(tuple(self.steps), PHASES)

    def test_close_and_recovery_geometry_and_later_guide(self):
        self.assertEqual(self.elements(PHASES[0])['close']['bounds'], [401, 342, 647, 362])
        notice = self.steps[PHASES[1]]['locations']
        self.assertEqual(notice['reward_energy'], 150)
        self.assertEqual(self.elements(PHASES[1])['title']['label'], 'OPERATIONS DIRECTOR')
        self.assertEqual(self.elements(PHASES[1])['energy']['label'], 'ENERGY: 91')
        self.assertEqual(self.elements(PHASES[1])['ok']['bounds'], [152, 252, 646, 272])
        self.assertEqual(self.elements(PHASES[3])['guide']['label'], 'Formers solar collector guide')
        self.assertEqual(self.elements(PHASES[3])['close-guide']['bounds'], [273, 557, 518, 577])
        for phase in PHASES[2:]:
            view = self.elements(phase)
            self.assertEqual((view['year']['label'], view['energy']['label']), ('MISSION YEAR 2169', 'ENERGY: 241'))
            self.assertEqual(view['first-rover-status']['bounds'], [404, 122, 406, 143])
            self.assertEqual(view['explorer-sprite']['bounds'], [417, 105, 458, 121])
        for phase in (PHASES[2], PHASES[4]):
            self.assertEqual(self.steps[phase]['locations']['tile_xy'], [25, 23])
            view = self.elements(phase)
            self.assertEqual([view[k]['label'] for k in ('unit', 'home', 'moves', 'orders')],
                             ['SCOUT PATROL', 'IRONHOLM', 'MOVES: 1', 'NO ORDERS'])
        self.assertEqual(self.steps[PHASES[2]]['locations'], self.steps[PHASES[4]]['locations'])

    def test_all_faction_projection_preserves_others_through_three_outcomes(self):
        start = self.steps[PHASES[0]]
        world = start['world']
        self.assertEqual((len(world['players']), len(world['bases']), len(world['units']),
                          len(world['focus_tiles'])), (7, 6, 9, 3))
        pending = deepcopy(world)
        for slot, y in ((2, 20), (6, 18)):
            pending['units'][slot].update(x=28, y=y, order=24, moves_spent=6,
                                          tile_offset_bytes=(24 * y + 14) * 44)
        after = deepcopy(pending)
        after['units'][6]['order'] = 0
        processed = deepcopy(after)
        processed['units'][7].update(order=2, moves_spent=6)
        paths = deepcopy(start['waypoints'])
        for slot in (2, 6):
            paths[slot].update(order=24, first_waypoint=[28, 18])
        for phase, expected in zip(PHASES[1:], (pending, after, after, processed), strict=True):
            result = self.steps[phase]
            if phase == PHASES[2]:
                paths[6]['order'] = 0
            if phase == PHASES[4]:
                paths[7]['order'] = 2
            self.assertEqual(result['world'], expected, phase)
            self.assertEqual(result['waypoints'], paths, phase)
        for phase in PHASES:
            result = self.steps[phase]
            self.assertEqual([row['slot'] for row in result['actor_states'] if row['alert_bit_0x200']],
                             [2, 6, 7], phase)
            self.assertEqual(result['actor_states'][5], start['actor_states'][5], phase)
            self.assertEqual([(row['x'], row['y'], row['base_present'], row['unit_present']) for row in result['tiles']],
                             [(28, 22, False, phase == PHASES[0]), (26, 20, False, phase == PHASES[0]),
                              (23, 21, True, True), (26, 14, False, True), (28, 20, False, phase != PHASES[0]),
                              (26, 18, False, False), (28, 18, False, phase != PHASES[0])], phase)
        self.assertEqual(self.steps[PHASES[1]]['observed_motion'], [
            {'slot': 2, 'tile_xy': [28, 22], 'moves_spent': 3},
            {'slot': 6, 'tile_xy': [26, 20], 'moves_spent': 0},
            {'slot': 7, 'tile_xy': [23, 21], 'moves_spent': 0},
            {'slot': 2, 'tile_xy': [28, 20], 'moves_spent': 6},
            {'slot': 6, 'tile_xy': [26, 18], 'moves_spent': 3},
            {'slot': 6, 'tile_xy': [28, 18], 'moves_spent': 6},
        ])

    def test_location_index_keeps_both_moved_actor_markers_and_native_points(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 136)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 133)
        self.assertTrue(any(kind == 'rectangle' and label == 'Rover at (28,20) status bar'
                            and phase == PHASES[2] and value == [404, 122, 406, 143]
                            for kind, _, label, phase, _, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (23,21)' and phase == PHASES[4]
                            and space == MAP_TILE and value == [23, 21] for kind, _, label, phase, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
