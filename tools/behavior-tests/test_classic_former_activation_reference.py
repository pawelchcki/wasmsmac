"""Asset-free integrity checks for genuine Classic Former activation."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from protocol import fingerprint

HERE = Path(__file__).with_name('state_trace')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'


class ClassicFormerActivationReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(HERE / 'cases/classic-former-activation.json')
        cls.base_suite = read_json(HERE / 'cases/classic-former-automation.json')
        cls.record = read_json(HERE / 'observations/smac-gog-classic-former-activation.json')
        base_record = read_json(HERE / 'observations/smac-gog-classic-former-automation.json')
        cls.results = validate_observations(cls.record, cls.suite)
        cls.prefixes = validate_observations(base_record, cls.base_suite)

    def test_exact_fresh_original_activations_share_matching_prefixes(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['executable_sha256'], CLASSIC)
        for case in self.suite['cases']:
            with self.subTest(case=case['id']):
                source = case['input']
                result = self.results[case['id']]
                input_case, = [row for row in self.base_suite['cases'] if row['id'] == source['prefix_case']]
                prefix = self.prefixes[source['prefix_case']]['trace']
                self.assertEqual(fingerprint(input_case), source['prefix_case_sha256'])
                self.assertEqual(len(prefix), result['matched_prefix_checkpoints'])
                self.assertEqual(fingerprint(prefix), result['matched_prefix_trace_sha256'])
                self.assertEqual(result['trace'][0]['action'], {'key': 'a'})
                for point in result['trace']:
                    self.assertEqual(point['mission_year'], 2105)
                    self.assertEqual(point['world']['turn'], 5)
                    self.assertEqual(point['world']['players'], prefix[-1]['world']['players'])
                    self.assertEqual(point['energy'], prefix[-1]['energy'])
                    self.assertEqual(point['tile_census_sha256'], prefix[-1]['tile_census_sha256'])

    def test_cancel_orders_changes_only_after_real_confirmation(self):
        result = self.results['classic-former-automatic-fungus-removal-activation']
        before = self.prefixes['classic-former-automatic-fungus-removal']['trace'][-1]
        default, focused, returned = result['trace']
        self.assertEqual([point['phase'] for point in result['trace']],
                         ['activation-warning', 'cancel-focused', 'cancelled'])
        self.assertEqual(result['outcome'], 'removal-progress-then-cancelled')
        for modal, expected in ((default, 'never-mind'), (focused, 'cancel-orders')):
            self.assertEqual(modal['modal'], 1)
            self.assertEqual(modal['worker'], before['worker'])
            self.assertEqual(modal['world'], before['world'])
            self.assertEqual([item['id'] for item in modal['locations']['elements'] if item.get('selected')],
                             [expected])
        for prior, next_point in ((default, focused), (focused, returned)):
            action = next_point['action']
            button, = [item for item in prior['locations']['elements'] if item['id'] == action['control']]
            self.assertEqual(button['bounds'], action['input_target_bounds'])
            x, y = action['input_viewport_point']
            l, t, r, b = button['bounds']
            self.assertTrue(l <= x < r and t <= y < b)
        self.assertEqual(returned['modal'], 0)
        self.assertEqual(returned['selection'], [1, before['worker']['slot']])
        self.assertEqual([before['worker'][key] for key in ('order', 'work', 'spent')], [14, 6, 3])
        self.assertEqual([returned['worker'][key] for key in ('order', 'work', 'spent')], [0, 4, 0])
        self.assertEqual([returned['worker'][key] for key in ('x', 'y')], [39, 53])
        self.assertFalse(returned['worker']['state_word'] & 0x200)
        tile, = [tile for tile in returned['scoped_tiles'] if [tile['x'], tile['y']] == [39, 53]]
        self.assertTrue(tile['items'] & 0x20)

    def test_a_activates_completed_sensor_without_removing_it_or_replenishing_movement(self):
        prefix = self.prefixes['classic-former-automatic-sensors']['trace'][-1]
        result = self.results['classic-former-automatic-sensors-activation']
        after, = result['trace']
        self.assertEqual(after['phase'], 'activate-key')
        self.assertEqual(after['modal'], 0)
        self.assertEqual(after['selection'], [1, 1])
        self.assertEqual(result['outcome'], 'activated-after-improvement')
        self.assertTrue(any(change['tile_xy'] == [37, 53] and change['after'] & 0x80000000
                            for change in after['improvement_changes']))
        self.assertEqual([after['worker']['x'], after['worker']['y']], [37, 53])
        self.assertEqual([prefix['worker']['state_word'], after['worker']['state_word']], [0x200, 0])
        self.assertEqual([after['worker'][key] for key in ('order', 'work', 'spent')], [0, 0, 3])


if __name__ == '__main__':
    unittest.main()
