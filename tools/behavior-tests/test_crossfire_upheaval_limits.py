"""Asset-free checks for the original insufficient reserves and full refund."""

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
CASES = UI / 'cases/crossfire-upheaval-limits.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-upheaval-limits.json'
PAID_RECORD = UI / 'observations/smacx-gog-2.0-crossfire-paid-upheaval.json'
PAID_CASES = UI / 'cases/crossfire-paid-upheaval.json'
UNFUNDED = 'gaian-transcend-police-state-upheaval-insufficient-reserves'
REFUND = 'gaian-transcend-police-state-upheaval-same-year-refund'
PAID = 'gaian-transcend-police-state-upheaval-paid'


def account(point):
    own = point['state']['factions']['1']
    return own['energy'], own['upheaval_cost_paid'], own['models'][0], own['pending_models'][0]


class CrossfireUpheavalLimitsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        output = validate_observations(cls.record, fixture)
        cls.unfunded = {point['id']: point for point in output[UNFUNDED]['trace']}
        cls.refund = {point['id']: point for point in output[REFUND]['trace']}
        original = read_json(PAID_RECORD)
        cls.paid = validate_observations(original, read_json(PAID_CASES))[PAID]['trace']
        cls.paid_source = original['reference']['sources']

    def test_exact_funded_prefix_and_declared_unfunded_fixture(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['paid_reference_sha256'], sha256(PAID_RECORD.read_bytes()).hexdigest())
        self.assertEqual(metadata['sources'][REFUND], self.paid_source)
        self.assertEqual(metadata['sources'][UNFUNDED]['map_sha256'], self.paid_source['map_sha256'])
        self.assertNotEqual(metadata['sources'][UNFUNDED]['gaian_fixture_sha256'], self.paid_source['gaian_fixture_sha256'])
        self.assertEqual(list(self.refund.values())[:6], self.paid[:6])
        baseline = deepcopy(self.paid[0]['state'])
        baseline['factions']['1']['energy'] = 11
        self.assertEqual(self.unfunded['initial-map']['state'], baseline)
        for path, checkpoints in ((self.unfunded, 7), (self.refund, 13)):
            self.assertEqual(len(path), checkpoints)
            for point in path.values():
                state = point['state']
                world = state['world']
                self.assertEqual(world, baseline['world'])
                self.assertEqual(state['difficulty'], 5)
                self.assertEqual(world['turn'], 1)
                self.assertEqual(len(world['units']), 14)
                self.assertEqual(len(world['bases']), 7)
                self.assertEqual(len(state['factions']), 7)
                for owner in ('2', '3', '4', '5', '6', '7'):
                    self.assertEqual(state['factions'][owner], baseline['factions'][owner])

    def test_original_refusal_keeps_uncommitted_draft_then_cancel_restores_frontier(self):
        refusal = self.unfunded['insufficient-reserves']['paint']
        self.assertEqual((refusal['quoted_cost'], refusal['available_reserves']), (40, 11))
        controls = [row['id'] for row in refusal['elements'] if row['role'] in ('button', 'option')]
        self.assertEqual(controls, ['refusal-ok'])
        for point in self.unfunded.values():
            self.assertEqual(account(point), (11, 0, 0, 0))
        self.assertEqual(self.unfunded['refusal-dismissed']['state']['draft']['models'][0], 1)
        self.assertIsNone(self.unfunded['cancelled-map']['state']['draft'])
        self.assertEqual(self.unfunded['reopened']['state']['draft']['models'][0], 0)

    def test_cancel_preserves_original_payment_and_confirm_refunds_in_same_year(self):
        for phase in ('reversal-draft', 'reversal-draft-again'):
            point = self.refund[phase]
            self.assertEqual(point['paint']['quoted_refund'], 40)
            self.assertEqual(point['state']['draft']['models'][0], 0)
            self.assertEqual(account(point), (71, 40, 0, 1))
        self.assertEqual(account(self.refund['reversal-cancelled']), (71, 40, 0, 1))
        self.assertEqual(self.refund['pending-reopened-again']['state']['draft']['models'][0], 1)
        self.assertEqual(account(self.refund['refunded-map']), (111, 0, 0, 0))
        self.assertEqual(account(self.refund['refunded-reopened']), (111, 0, 0, 0))
        initial = self.refund['initial-map']['state']['factions']['1']
        self.assertEqual(self.refund['refunded-reopened']['state']['factions']['1'], initial)

    def test_original_refusal_and_refund_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            copied = directory / 'ui/observations' / OBSERVATION.name
            copied.parent.mkdir(parents=True)
            copyfile(OBSERVATION, copied)
            index = list(locations(directory, ('rectangle', 'point')))
        notice, = [row for row in index if row['checkpoint'] == 'insufficient-reserves'
                   and row['label'] == 'Downward graph']
        self.assertEqual(notice['viewport_size'], [1024, 768])
        self.assertEqual(notice['bounds'], [178, 320, 355, 434])
        ok, = [row for row in index if row['checkpoint'] == 'insufficient-reserves'
               and row['label'] == 'OK' and row['bounds'] == [182, 454, 840, 474]]
        self.assertEqual(ok['space'], 'viewport-pixels-top-left')
        refund, = [row for row in index if row['checkpoint'] == 'reversal-draft'
                   and row['label'] == 'UPHEAVAL REFUND: +40 CREDITS']
        self.assertEqual(refund['space'], 'viewport-pixels-top-left')
        self.assertEqual(refund['bounds'], [513, 628, 676, 639])
        base, = [row for row in index if row['checkpoint'] == 'refunded-map'
                 and row.get('actor', {}).get('kind') == 'base' and row['actor']['owner_slot'] == 1]
        self.assertEqual(base['point'], [38, 70])


if __name__ == '__main__':
    unittest.main()
