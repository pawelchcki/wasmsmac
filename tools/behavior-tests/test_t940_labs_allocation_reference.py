"""Check the late original allocation, cancellation and research trace without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t940_labs_allocation_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t940-labs-allocation.json')


class Trace940LabsAllocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        for field in ('source_seal', 'primary_world'):
            self.assertEqual(reference[field], self.fixture[field])
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        contract.validate(self.output, self.fixture)

    def test_actual_labs_arrow_cancel_and_ok_rates(self):
        original = {'economy': 50, 'psych': 0, 'labs': 50}
        increased = {'economy': 40, 'psych': 0, 'labs': 60}
        for phase in ('social-open', 'canceled', 'reopened'):
            self.assertEqual(self.points[phase]['allocations']['1'], original)
        for phase in ('cancel-draft', 'commit-draft', 'committed', 'MY3042'):
            self.assertEqual(self.points[phase]['allocations']['1'], increased)
        lanes = self.points['cancel-draft']['lanes']
        self.assertEqual(lanes['labs']['highlighted_arrows'], ['increase'])
        self.assertEqual(lanes['labs']['bar_fill'], [540, 739, 671, 753])
        self.assertEqual(lanes['economy']['bar_fill'], [38, 739, 126, 753])
        self.assertIsNone(lanes['psych']['bar_fill'])
        self.assertTrue(all(not row['locked'] for row in lanes.values()))
        self.assertEqual(contract.elements(self.points['cancel-draft'])['cancel']['bounds'], [595, 515, 757, 535])
        self.assertEqual(contract.elements(self.points['commit-draft'])['ok']['bounds'], [265, 515, 427, 535])

    def test_oak_specialists_change_on_open_and_persist_across_cancel(self):
        def oak(phase):
            row, = (r for r in self.points[phase]['gaian_city_labs'] if r['tile_xy'] == [4, 38])
            return row['specialist_codes']

        self.assertEqual(oak('lab-before'), [3, 1, 3, 3, 1])
        for phase in ('social-open', 'canceled', 'reopened', 'committed', 'MY3042'):
            self.assertEqual(oak(phase), [3, 1, 1, 1, 1])
        self.assertEqual(self.points['MY3041']['policy_sha256'], self.points['committed']['policy_sha256'])
        self.assertNotEqual(self.points['MY3041']['world_sha256'], self.points['canceled']['world_sha256'])

    def test_stored_city_labs_distinguish_dialog_open_from_rate_change(self):
        phases = ('MY3041', 'social-open', 'cancel-draft', 'canceled', 'commit-draft', 'committed', 'MY3042')
        for phase, expected in zip(phases, ((3, 9), (3, 5), (4, 5), (3, 5), (4, 5), (4, 5), (4, 5)), strict=True):
            with self.subTest(phase=phase):
                point = self.points[phase]
                self.assertEqual([row['tile_xy'] for row in point['gaian_city_labs']], [[0, 38], [4, 38]])
                self.assertEqual(tuple(row['labs_total'] for row in point['gaian_city_labs']), expected)
                self.assertEqual(point['city_labs_totals']['1'], sum(expected))

    def test_painted_estimate_and_first_settled_native_progress(self):
        baseline, canceled, confirmed, settled = (self.points[k] for k in
                                                    ('lab-before', 'lab-canceled', 'lab-committed', 'lab-settled'))
        self.assertEqual(baseline['estimate'], {'cost': 211, 'accumulated': 144, 'per_turn': 12})
        self.assertEqual(canceled['estimate'], {'cost': 211, 'accumulated': 144, 'per_turn': 8})
        self.assertEqual(confirmed['estimate'], {'cost': 211, 'accumulated': 144, 'per_turn': 9})
        self.assertEqual(settled['estimate'], {'cost': 211, 'accumulated': 153, 'per_turn': 9})
        self.assertEqual([self.points[key]['research'][0]['target_id'] for key in ('MY3041', 'MY3042')], [81, 81])
        self.assertEqual([self.points[key]['research'][0]['accumulated'] for key in ('MY3041', 'MY3042')], [144, 153])
        self.assertEqual([self.points[key]['native_counts']['cities'] for key in ('MY3041', 'MY3042')], [41, 41])
        self.assertEqual([(point['aisite'], point['ai_project']) for point in self.points.values() if 'aisite' in point],
                         [('U.N. HEADQUARTERS', 'NESSUS MINING STATION'), ('SOCIETY GRID', 'NESSUS MINING STATION')])

    def test_location_index_includes_arrow_summary_and_native_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'cancel-draft' and row.get('bounds') == [738, 709, 758, 729] and
                            row.get('viewport_size') == [1024, 768] and row.get('element_state', {}).get('selected')
                            for row in index))
        self.assertTrue(any(row['checkpoint'] == 'lab-settled' and row.get('bounds') == [390, 606, 721, 613]
                            for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY3042' and row.get('point') == [4, 38] and
                            row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual(len(clicks), 29)
        self.assertEqual({row['checkpoint']: row['point'] for row in clicks}, {
            stage['id']: stage['pointer_input']['click_viewport_point']
            for stage in self.points.values() if 'pointer_input' in stage
        })
        self.assertEqual({row['space'] for row in clicks}, {'viewport-pixels-top-left'})

    def test_changed_native_rate_or_painted_accumulation_fails(self):
        for phase, change in (
                ('canceled', lambda point: point['allocations']['1'].update(labs=60)),
                ('lab-settled', lambda point: point['estimate'].update(accumulated=144)),
                ('MY3042', lambda point: point['city_labs_totals'].update({'1': 1000}))):
            with self.subTest(phase=phase):
                modified = deepcopy(self.output)
                change(next(point for point in modified['trace'] if point['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(modified, self.fixture)


if __name__ == '__main__':
    unittest.main()
