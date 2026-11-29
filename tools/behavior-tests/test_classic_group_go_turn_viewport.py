"""Check the repeated original Classic group turn progression without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-group-rovers-reach-sparta-next-year-at-800-by-600'
CASES = UI / 'cases/classic-group-go-turn-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-group-go-turn-viewport.json'
ADAPTER = UI / 'classic_group_go_turn_viewport_original.py'
SEED_HELPER = UI / 'classic_group_go_turn_seed_win.py'
DISPATCH_CASES = UI / 'cases/classic-group-go-viewport.json'
DISPATCH = UI / 'observations/smac-gog-classic-group-go-viewport.json'
DISPATCH_CASE = 'classic-ironholm-rovers-group-dispatch-to-sparta-at-800-by-600'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '2c320a336339513c6bb855c7e8fa3e76fdfb7a6fe9302b05c124a670951645dc'
FINGERPRINT = 'd0c8d678ec36f0dce92869206dd361417328cd1e8dcc4cfe1a8a4fceff4ace59'
SEED_HELPER_SHA = 'd2cc077488258304126b52d5324604d00d35d2ce920cce6271b788e055834279'
PHASES = (
    'dispatch-pending', 'end-turn-warning', 'end-turn-confirmation-focused', 'new-year-unspent-rover',
    'next-scout', 'formers-guide-before-arrival', 'first-rover-arrived-with-guide', 'both-rovers-at-sparta-command',
)


class ClassicGroupGoTurnViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_frozen_source_and_original_pair(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((reference['kind'], reference['engine_version'], reference['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(reference['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(reference['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(sha256(SEED_HELPER.read_bytes()).hexdigest(), SEED_HELPER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'home_prefix_case': 'classic-unspent-rover-go-to-ironholm-home-at-800-by-600', 'home_prefix_checkpoints': 8,
            'group_dispatch_case': DISPATCH_CASE, 'group_dispatch_checkpoints': 10,
            'group_dispatch_observation_sha256': sha256(DISPATCH.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(self.cases['cases'][0]['input']['rng_seed_before_end_turn'], 1)
        self.assertEqual(self.output['rng_fixture'], {
            'seed': 1, 'checkpoint': 'end-turn-confirmation-focused', 'readback': {'crt': 1, 'game': 1},
        })
        prior = validate_observations(read_json(DISPATCH), read_json(DISPATCH_CASES))[DISPATCH_CASE]['trace'][-1]
        start = self.steps['dispatch-pending']
        self.assertEqual(start['locations']['elements'][:-2], prior['locations']['elements'])
        self.assertEqual(start['world'], prior['world'])
        self.assertEqual(start['waypoints'], prior['waypoints'])
        self.assertEqual(start['tiles'][:3], prior['tiles'])
        self.assertEqual(tuple(self.steps), PHASES)

    def test_warning_focus_guide_controls_and_final_hud(self):
        original = self.steps['dispatch-pending']['world']
        for phase, selected in (('end-turn-warning', 'cancel'), ('end-turn-confirmation-focused', 'yes')):
            elements = self.elements(phase)
            self.assertEqual(self.steps[phase]['world'], original)
            self.assertEqual(elements['title']['label'], 'OPERATIONS DIRECTOR')
            self.assertEqual((elements['cancel']['selected'], elements['yes']['selected']),
                             (selected == 'cancel', selected == 'yes'))
            self.assertEqual(elements['cancel']['bounds'], [240, 164, 557, 183])
            self.assertEqual(elements['yes']['bounds'], [240, 186, 557, 205])
            self.assertEqual(elements['ok']['bounds'], [240, 214, 557, 234])
        for phase, title, close in (
            ('formers-guide-before-arrival', 'Formers solar collector guide', [273, 557, 518, 577]),
            ('first-rover-arrived-with-guide', 'Rover at Sparta Command guide', [226, 557, 424, 577]),
        ):
            elements = self.elements(phase)
            self.assertEqual(elements['guide']['label'], title)
            self.assertEqual(elements['close-guide']['bounds'], close)
            self.assertEqual(elements['hide-guide']['label'], 'DON’T SHOW AGAIN')
        self.assertEqual(self.elements('dispatch-pending')['turn-complete']['bounds'], [559, 405, 792, 428])
        for phase in PHASES[:3]:
            elements = self.elements(phase)
            self.assertEqual((elements['year']['label'], elements['energy']['label']), ('MISSION YEAR 2169', 'ENERGY: 91'))
        for phase in PHASES[3:]:
            elements = self.elements(phase)
            self.assertEqual((elements['year']['label'], elements['energy']['label']), ('MISSION YEAR 2170', 'ENERGY: 92'))
        final = self.elements('both-rovers-at-sparta-command')
        self.assertEqual([final[key]['label'] for key in ('unit', 'home', 'moves', 'orders', 'sparta-caption')],
                         ['UNITY ROVER', 'IRONHOLM', 'MOVES: 1', 'NO ORDERS', 'SPARTA COMMAND'])
        self.assertEqual(final['selected-card']['bounds'], [209, 539, 274, 587])
        self.assertEqual(self.steps['both-rovers-at-sparta-command']['locations']['tile_xy'], [22, 26])

    def test_natural_year_boundary_accounts_for_all_players(self):
        before = self.steps['dispatch-pending']['world']
        self.assertEqual((len(before['players']), len(before['bases']), len(before['units']),
                          len(before['focus_tiles'])), (7, 6, 9, 3))
        expected = deepcopy(before)
        for slot, minerals in enumerate((25, 2, 7, 3, 2, 0)):
            expected['bases'][slot]['minerals'] = minerals
        for slot in (4, 5):
            expected['bases'][slot].update(project=0, project_name='Colony Pod')
        expected['units'][2]['moves_spent'] = 0
        for slot in (3, 4):
            expected['units'][slot].update(order=2, moves_spent=3)
        expected['units'][5].update(x=27, y=17, moves_spent=9, tile_offset_bytes=(24 * 17 + 27 // 2) * 44)
        expected['units'][6]['moves_spent'] = 0
        expected['focus_tiles'][2]['has_unit'] = False
        for phase in PHASES[3:6]:
            self.assertEqual(self.steps[phase]['world'], expected, phase)
        self.assertEqual(self.steps['new-year-unspent-rover']['waypoints'][5]['first_waypoint'], [27, 17])

    def test_individual_arrivals_clear_orders_without_rehoming(self):
        baseline = self.steps['new-year-unspent-rover']
        expected = deepcopy(baseline['world'])
        paths = deepcopy(baseline['waypoints'])
        self.assertEqual([(u['x'], u['y'], u['moves_spent'], u['order']) for u in expected['units'][6:8]],
                         [(22, 24, 0, 24), (23, 21, 0, 24)])
        for phase, slot, spent in (
            ('first-rover-arrived-with-guide', 6, 1), ('both-rovers-at-sparta-command', 7, 3),
        ):
            expected['units'][slot].update(x=22, y=26, order=0, moves_spent=spent,
                                           tile_offset_bytes=(24 * 26 + 11) * 44)
            paths[slot]['order'] = 0
            actual = self.steps[phase]
            self.assertEqual(actual['world'], expected, phase)
            self.assertEqual(actual['waypoints'], paths, phase)
            self.assertEqual(actual['waypoints'][slot]['first_waypoint'], [22, 26])
            self.assertEqual(actual['world']['units'][slot]['home_slot'], 2)
        final = self.steps['both-rovers-at-sparta-command']['world']
        self.assertEqual([u['slot'] for u in final['units'] if (u['x'], u['y']) == (22, 26)], [0, 6, 7])
        for index, phase in enumerate(PHASES):
            tiles = self.steps[phase]['tiles']
            self.assertEqual([(t['x'], t['y'], t['base_present'], t['unit_present']) for t in tiles], [
                (23, 21, True, index < 7), (22, 24, False, index < 6), (22, 26, True, True),
                (26, 14, False, index < 3), (27, 17, False, index >= 3),
            ], phase)

    def test_index_finds_arrival_and_original_controls(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 130)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 188)
        self.assertTrue(any(kind == 'rectangle' and label == 'Selected Rover card at Sparta Command'
                            and phase == 'both-rovers-at-sparta-command' and value == [209, 539, 274, 587]
                            for kind, _, label, phase, _, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (22,26)' and phase == 'both-rovers-at-sparta-command'
                            and space == MAP_TILE and value == [22, 26] for kind, _, label, phase, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
