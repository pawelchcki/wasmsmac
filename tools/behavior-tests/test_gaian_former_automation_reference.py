"""Check repeated original Former automation choices without game assets."""

from hashlib import sha256
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError, fingerprint, probe_request
from state_trace import gaian_former_automation_records as records


with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': str(Path(__file__).parent)}):
    from state_trace import gaian_former_automation_original as original


REFERENCE = original.CASES.parents[1] / 'observations/smacx-gog-2.0-gaian-former-automation.json'
CAPTURE_ADAPTER = '2378a2fbfff6926e7e091ec24a7c420e564ea6aba129c69136f064aed70c94a1'
RECORDER_SOURCE = '3e60edcd11bdca13fcd02c97f2c181f981cd1ff60bfa0087afab956ec9fbca86'
PREFIX = 'gaian-former-'
PATHS = ('roads', 'tubes', 'sensors', 'fungus-removal')
SITE = [20, 68]
NEARBY_FUNGUS = [22, 68]
ROUTES = {
    'autoimprove-home-base': ((20, 68, 0), (20, 66, 0), (20, 66, 0), (19, 65, 24)),
    'fully-automate': ((20, 68, 0), (19, 67, 24), (18, 66, 24), (18, 66, 0)),
}
ACTIVE_PHASES = ('assigned', 'year-2103', 'year-2104', 'year-2105')


def unit_sample(point):
    return tuple(point['worker'][key] for key in ('x', 'y', 'order_code', 'work', 'movement_spent'))


def changed_tiles(point, flag):
    return {tuple(row['tile_xy']) for row in point['native_improvement_changes'] if (row['before'] ^ row['after']) & flag}


def element(point, identity):
    actual, = [item for item in point['locations']['elements'] if item['id'] == identity]
    return actual


class OriginalFormerAutomationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(original.CASES)
        cls.archive = read_json(REFERENCE)
        outputs = validate_observations(cls.archive, suite)
        cls.outputs = {name.removeprefix(PREFIX): value for name, value in outputs.items()}
        cls.traces = {name: {point['phase']: point for point in value['trace']} for name, value in cls.outputs.items()}
        cls.inputs = {case['id'].removeprefix(PREFIX): case['input'] for case in suite['cases']}

    def test_six_fresh_choices_share_original_setup_and_record_every_faction(self):
        names = {f'automatic-{kind}' for kind in PATHS} | set(ROUTES)
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['kind'], 'original-executable')
        self.assertEqual(self.archive['reference']['adapter_sha256'], CAPTURE_ADAPTER)
        self.assertEqual(sha256(Path(original.__file__).read_bytes()).hexdigest(), RECORDER_SOURCE)
        self.assertEqual(set(self.outputs), names)
        self.assertEqual(sum(len(trace) for trace in self.traces.values()), 62)
        first = self.traces['automatic-roads']['year-2102']
        for case in sorted(names):
            with self.subTest(case=case):
                trace = self.traces[case]
                self.assertEqual(self.outputs[case]['locations'], {'size': [1024, 768], 'space': 'viewport-pixels-top-left'})
                self.assertEqual(trace['year-2102'], first)
                for point in trace.values():
                    world = point['world']
                    self.assertEqual(world['map'], {'width': 40, 'height': 80})
                    self.assertEqual([row['id'] for row in world['players']], list(range(1, 8)))
                    self.assertEqual(sorted(row['owner'] for row in world['bases']), list(range(1, 8)))
                    self.assertEqual(sorted(point['energy']), list('1234567'))
                    self.assertEqual(point['editor'], {'active': False, 'used': True})
                    worker = point['worker']
                    self.assertEqual((worker['runtime_id'], worker['prototype_id'], worker['home_base_id']), (7, 1, 0))
                    self.assertEqual(point['camera']['pixels_per_tile_xy'], [96, 48])
                    self.assertRegex(point['tile_census_sha256'], r'^[0-9a-f]{64}$')
        self.assertEqual(first['world']['players'][0]['owned_tech_ids'], [6, 18])

    def test_every_enabled_original_choice_and_pointer_matches_its_measured_row(self):
        for case, top in zip(self.inputs, (361, 381, 401, 421, 441, 461), strict=True):
            with self.subTest(case=case):
                trace = self.traces[case]
                menu = trace['terraform']
                row = menu['chosen_row']
                self.assertEqual(row['label'], self.inputs[case]['command'])
                self.assertEqual(row['tone'], 'light')
                self.assertEqual(row['shortcut'], original.SHORTCUTS[row['label']])
                self.assertEqual(row['bounds'], [140, top, 450, top + 20])
                self.assertEqual(menu['world'], trace['year-2102']['world'])
                phase = trace.get('assigned', trace.get('no-connections'))
                self.assertEqual(phase['action']['input_target_bounds'], row['bounds'])
                self.assertEqual(phase['action']['input_viewport_point'], [295, top + 10])
                for point in trace.values():
                    action = point.get('action', {})
                    if 'input_viewport_point' in action:
                        x, y = action['input_viewport_point']
                        left, top, right, bottom = action['input_target_bounds']
                        self.assertTrue(0 <= left <= x < right <= 1024 and 0 <= top <= y < bottom <= 768)

    def test_roads_and_tubes_show_distinct_refusals_and_spend_the_move(self):
        for command in ('roads', 'tubes'):
            with self.subTest(command=command):
                name = f'automatic-{command}'
                trace = self.traces[name]
                refused, after = trace['no-connections'], trace['acknowledged']
                self.assertEqual(self.outputs[name]['outcome'], 'no-more-connections')
                self.assertEqual(refused['stop_notice'], original.STOP_TEXT[self.inputs[name]['command']])
                self.assertEqual((refused['modal'], after['modal']), (1, 0))
                self.assertEqual(element(refused, 'ok')['bounds'], [181, 322, 841, 342])
                self.assertEqual(after['action']['input_viewport_point'], [512, 332])
                self.assertEqual(unit_sample(refused), (20, 68, 0, 0, 3))
                self.assertEqual(unit_sample(after), (20, 68, 0, 0, 3))
                self.assertEqual(refused['native_improvement_changes'], [])
                self.assertEqual(after['native_improvement_changes'], [])

    def test_sensors_complete_and_original_activation_clears_automation(self):
        trace = self.traces['automatic-sensors']
        final = trace['year-2105']
        self.assertEqual([unit_sample(trace[key]) for key in ACTIVE_PHASES],
                         [(20, 68, 13, work, 3) for work in (2, 4, 6)] + [(20, 68, 0, 0, 3)])
        for phase in ACTIVE_PHASES[:-1]:
            self.assertEqual(changed_tiles(trace[phase], 0x80000000), set())
        self.assertEqual(changed_tiles(final, 0x80000000), {(20, 68)})
        active = trace['activate-key']
        self.assertEqual((final['worker_state_word'], active['worker_state_word'], active['selection']), (0x200, 0, [1, 7]))
        self.assertEqual(final['tile_census_sha256'], active['tile_census_sha256'])

    def test_fungus_removal_moves_works_and_confirms_original_cancellation(self):
        trace = self.traces['automatic-fungus-removal']
        self.assertEqual([unit_sample(trace[key]) for key in ACTIVE_PHASES],
                         [(22, 68, 0, 0, 3)] + [(22, 68, 14, work, 3) for work in (2, 4, 6)])
        warn, focus, done = (trace[key] for key in ('activation-warning', 'cancel-focused', 'cancelled'))
        self.assertEqual(warn['world'], focus['world'])
        self.assertEqual(warn['world'], trace['year-2105']['world'])
        self.assertEqual(element(warn, 'notice-work')['label'], 'TURNS TO GO: 4')
        self.assertTrue(element(warn, 'never-mind')['selected'])
        self.assertTrue(element(focus, 'cancel-orders')['selected'])
        self.assertEqual(focus['action']['input_viewport_point'], [310, 392])
        self.assertEqual(done['action']['input_viewport_point'], [510, 444])
        self.assertEqual((done['worker']['order_code'], done['selection']), (0, [1, 7]))
        self.assertEqual((done['worker']['work'], done['worker']['movement_spent']), (4, 0))
        self.assertEqual(done['tile_census_sha256'], trace['year-2105']['tile_census_sha256'])
        for point in trace.values():
            spot, = [row for row in point['scoped_tiles'] if [row['x'], row['y']] == NEARBY_FUNGUS]
            self.assertTrue(spot['items'] & 0x20)

    def test_home_and_full_automation_build_then_take_distinct_routes(self):
        for case, samples in ROUTES.items():
            with self.subTest(case=case):
                trace = self.traces[case]
                self.assertEqual([unit_sample(trace[phase])[:3] for phase in ACTIVE_PHASES], list(samples))
                self.assertEqual(changed_tiles(trace['assigned'], 4), {tuple(SITE)})
        home, full = (self.traces[case] for case in ROUTES)
        self.assertEqual(changed_tiles(home['year-2104'], 4), {(20, 68), (20, 66)})
        self.assertEqual(changed_tiles(full['year-2105'], 4), {(20, 68), (18, 66)})
        pending = home['activate-key']
        self.assertEqual((pending['selection'], pending['worker']['order_code']), ([0, -1], 24))
        self.assertEqual(pending['worker_state_word'], home['year-2105']['worker_state_word'])
        self.assertEqual((full['activate-key']['selection'], full['activate-key']['worker_state_word']), ([1, 7], 0))

    def test_partition_assembly_requires_exact_inputs_and_one_original_runtime(self):
        suite = read_json(original.CASES)
        parts = records.partitions(suite)
        expected = {entry['id']: entry for entry in self.archive['observations']}
        observed = [dict(self.archive, suite_sha256=fingerprint(probe_request(part)),
                         observations=[expected[case['id']] for case in part['cases']]) for part in parts]
        self.assertEqual(records.combine(suite, observed), self.archive)
        with self.assertRaises(ProtocolError):
            records.combine(suite, observed[:-1])
        with self.assertRaises(ProtocolError):
            records.combine(suite, [observed[0], observed[0], observed[2]])
        drift = dict(observed[-1], reference={**observed[-1]['reference'], 'adapter_version': 2})
        with self.assertRaises(ProtocolError):
            records.combine(suite, [*observed[:-1], drift])


if __name__ == '__main__':
    unittest.main()
