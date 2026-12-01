"""Asset-free checks for the original human facility maintenance observation."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import locations
from original import EXECUTABLE_SHA256


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-human-maintenance.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-human-maintenance.json'
CONTROL = UI / 'observations/smacx-gog-2.0-energy-banks-locations.json'
CONTROL_CASES = UI / 'cases/energy-banks-locations.json'


class CrossfireHumanMaintenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = read_json(CASES)
        cls.case, = fixture['cases']
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, fixture).values()
        cls.trace = {point['id']: point for point in cls.output['trace']}
        old = validate_observations(read_json(CONTROL), read_json(CONTROL_CASES))
        cls.stock = {point['id']: point for point in old[cls.case['input']['stock_control']]['trace']}

    def test_exact_record_reuses_separate_original_stock_control(self):
        self.assertEqual(self.record['repeat'], 2)
        metadata = self.record['reference']
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertRegex(metadata['adapter_sha256'], r'^[0-9a-f]{64}$')
        self.assertEqual(metadata['stock_control_sha256'], sha256(CONTROL.read_bytes()).hexdigest())
        self.assertEqual(list(self.trace), self.case['input']['checkpoints'])
        for point in self.trace.values():
            world = point['state']['world']
            self.assertEqual([actor['id'] for actor in world['players']], list(range(1, 8)))
            self.assertEqual(len(world['units']), 7)
            self.assertEqual(len(world['bases']), 7)
            self.assertEqual(set(point['state']['accounts']['treasuries']), {f'player:{i}' for i in range(1, 8)})
        for original, control in (('stock-budget', 'first-budget'), ('paid-budget', 'second-budget')):
            with self.subTest(checkpoint=original):
                treated = self.trace[original]['state']
                self.assertEqual(treated['world'], self.stock[control]['world'])
                credits = {owner.removeprefix('player:'): entry['credits']
                           for owner, entry in treated['accounts']['treasuries'].items()}
                settled = dict(self.stock[control]['reserves'])
                settled['1'] = 11
                self.assertEqual(credits, settled)

    def test_opening_and_later_real_budget_distinguish_quote_from_treasury(self):
        for name, effect, net in (('stock-budget', 0, 1), ('quoted-budget', 1, 0), ('paid-budget', 1, 0)):
            with self.subTest(checkpoint=name):
                report = self.trace[name]['paint']
                self.assertEqual((report['quoted_income'], report['quoted_maintenance'],
                                  report['quoted_net'], report['treasury']), (1, effect, net, 11))
                self.assertEqual(report['facilities'], {'Headquarters': 0} |
                                 ({'Recreation Commons': 1} if effect else {}))
        treatment = self.trace['ordinary-new-year']['state']['accounts']['treasuries']['player:1']
        self.assertEqual(treatment['credits'], 11)
        self.assertEqual(self.stock['second-budget']['reserves']['1'], 12)
        self.assertEqual(treatment['facility_maintenance'], 1)
        self.assertEqual(self.trace['quoted-budget']['state']['accounts']['treasuries']['player:1'],
                         {'credits': 11, 'facility_maintenance': 0})
        self.assertEqual(self.trace['report-closed']['state'], self.trace['paid-budget']['state'])

    def test_editor_focus_and_budget_rows_have_physical_locations(self):
        self.assertEqual(self.output['size'], [1024, 768])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')
        self.assertTrue(self.trace['facility-installed']['state']['editor']['active'])
        self.assertFalse(self.trace['ordinary-new-year']['state']['editor']['active'])
        self.assertTrue(self.trace['ordinary-new-year']['state']['editor']['used'])
        for name, status in (('facility-selected', 'NOT AVAILABLE'), ('facility-installed', 'PRESENT')):
            pieces = {element['id']: element for element in self.trace[name]['paint']['elements']}
            self.assertTrue(pieces['facility-5']['selected'])
            self.assertEqual(pieces['facility-5-status']['label'], status)
            self.assertEqual(pieces['facility-5']['bounds'][:2], [126, 365])
            self.assertTrue({'toggle', 'done', 'scroll-up', 'scroll-track', 'scroll-down'} <= pieces.keys())
        summary = {element['id']: element for element in self.trace['paid-budget']['paint']['elements']}
        self.assertEqual(summary['base-facility-1-cost']['label'], '1')
        self.assertEqual(summary['global-facility-1-cost']['label'], '-1/YEAR')
        self.assertGreater(summary['global-facility-1-cost']['bounds'][1], 600)
        self.assertTrue(summary['report-icon-1']['selected'])

    def test_location_index_binds_physical_rows_and_all_original_actors(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            copied = directory / 'ui/observations' / OBSERVATION.name
            copied.parent.mkdir(parents=True)
            copyfile(OBSERVATION, copied)
            entries = list(locations(directory, ('rectangle', 'point')))
        reported = [row for row in entries if row['checkpoint'] == 'paid-budget']
        painted = next(row for row in reported if row['label'] == 'RECREATION COMMONS')
        self.assertEqual(painted['viewport_size'], [1024, 768])
        actors = [row for row in reported if row['kind'] == 'point' and 'actor' in row]
        self.assertEqual(len(actors), 14)
        capital = next(row for row in actors if (row['actor']['kind'], row['actor']['owner_slot']) == ('base', 1))
        self.assertEqual(capital['point'], [19, 67])


if __name__ == '__main__':
    unittest.main()
