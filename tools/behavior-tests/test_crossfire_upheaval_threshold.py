"""Asset-free verification of the original exact Social Engineering threshold."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations


UI = Path(__file__).with_name('ui')
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-upheaval-threshold.json'
OLD = UI / 'observations/smacx-gog-2.0-crossfire-paid-upheaval.json'
PREFIX = 'gaian-transcend-police-state-upheaval-'


def account(point):
    own = point['state']['factions']['1']
    return own['energy'], own['upheaval_cost_paid'], own['models'][0], own['pending_models'][0]


class CrossfireUpheavalThresholdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = read_json(UI / 'cases/crossfire-upheaval-threshold.json')
        cls.cases = fixture['cases']
        cls.record = read_json(OBSERVATION)
        verified = validate_observations(cls.record, fixture)
        cls.warn, cls.pay = ({point['id']: point for point in verified[case['id']]['trace']} for case in cls.cases)
        cls.old_record = read_json(OLD)
        cls.old_states = validate_observations(cls.old_record, read_json(UI / 'cases/crossfire-paid-upheaval.json'))

    def test_exact_fresh_original_and_complete_world_guards(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['paid_reference_sha256'], sha256(OLD.read_bytes()).hexdigest())
        self.assertEqual([case['input']['funding_bonus'] for case in self.cases], [28, 29])
        for case in self.cases:
            self.assertEqual(metadata['sources'][case['id']]['map_sha256'], self.old_record['reference']['sources']['map_sha256'])
        self.assertNotEqual(*(metadata['sources'][case['id']]['gaian_fixture_sha256'] for case in self.cases))
        for actual, control, adjustment in ((self.warn, 'declined', -72), (self.pay, 'paid', -71)):
            earlier = self.old_states[PREFIX + control]['trace']
            for point, old in zip(actual.values(), earlier, strict=True):
                normalized = deepcopy(old['state'])
                normalized['factions']['1']['energy'] += adjustment
                if point['id'] == 'warning':
                    normalized['view'] = 'refusal'
                self.assertEqual(point['state'], normalized)
                world = point['state']['world']
                self.assertEqual(len(world['players']), 7)
                self.assertEqual(len(world['bases']), 7)
                self.assertEqual(len(world['units']), 14)

    def test_39_credit_warning_and_exact_40_credit_commit_then_normal_turn(self):
        warning = self.warn['warning']['paint']
        self.assertEqual((warning['quoted_cost'], warning['available_reserves']), (40, 39))
        self.assertEqual([row['id'] for row in warning['elements'] if row['role'] in ('button', 'option')], ['refusal-ok'])
        self.assertEqual(self.warn['warning-dismissed']['state']['draft']['models'][0], 1)
        self.assertEqual(account(self.warn['cancelled-map']), (39, 0, 0, 0))
        self.assertEqual(account(self.warn['reopened']), (40, 0, 0, 0))
        for phase, selection in (('quote-default', 0), ('quote-pay-selected', 1)):
            point = self.pay[phase]
            self.assertEqual((point['paint']['quoted_cost'], point['paint']['available_reserves'], point['paint']['selected']),
                             (40, 40, selection))
            self.assertEqual(account(point), (40, 0, 0, 0))
        self.assertEqual(account(self.pay['paid-map']), (0, 40, 0, 1))
        self.assertEqual(account(self.pay['held']), (0, 40, 0, 1))
        self.assertEqual(account(self.pay['reopened']), (1, 0, 1, 1))
        self.assertEqual(self.pay['reopened']['state']['world']['turn'], 2)
        self.assertEqual(self.warn['new-year']['state']['world'], self.pay['new-year']['state']['world'])

    def test_dialog_choice_focus_and_native_positions_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            copied = directory / 'ui/observations' / OBSERVATION.name
            copied.parent.mkdir(parents=True)
            copyfile(OBSERVATION, copied)
            entries = list(locations(directory, ('rectangle', 'point')))
        for phase, caption in (('quote-default', 'NEVER MIND.'), ('quote-pay-selected', 'PAY 40 ENERGY CREDITS.')):
            selected, = [row for row in entries if row['checkpoint'] == phase and row.get('element_state', {}).get('selected')]
            self.assertEqual(selected['label'], caption)
            self.assertEqual(selected['viewport_size'], [1024, 768])
        warning_ok, = [row for row in entries if row['checkpoint'] == 'warning' and row.get('bounds') == [182, 454, 840, 474]]
        self.assertEqual(warning_ok['label'], 'OK')
        capital, = [row for row in entries if row['checkpoint'] == 'paid-map' and row.get('actor', {}).get('kind') == 'base'
                    and row['actor']['owner_slot'] == 1]
        self.assertEqual(capital['point'], [38, 70])


if __name__ == '__main__':
    unittest.main()
