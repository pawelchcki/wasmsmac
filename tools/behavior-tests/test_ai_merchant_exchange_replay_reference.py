"""Asset-free validation for the original MY2481 Merchant Exchange replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_merchant_exchange_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-merchant-exchange-replay.json')


class MerchantExchangeReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {checkpoint['id']: checkpoint for checkpoint in cls.output['trace']}

    def test_pinned_original_two_fresh_runs_and_selected_save(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['uninterrupted_source'], self.fixture['campaign'])
        load = self.output['load']
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2481))
        selected, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertTrue(selected['selected'])
        self.assertEqual(selected['label'], 'TRACE380.SAV')
        contract.validate(self.output, self.fixture)

    def test_project_completion_samples_old_year_and_same_headquarters(self):
        for year in range(2481, 2487):
            prev = self.trace[f'MY{year}']
            self.assertEqual((prev['city']['project'], prev['city']['minerals']), (-73, 134 + 16 * (year - 2481)))
            self.assertEqual(prev['project_locations'], {'weather': 6, 'merchant': -1})
        built = self.trace['merchant-completed']
        self.assertEqual((built['native_turn'], built['pending_toward']), (386, 2487))
        self.assertEqual(built['city'], {**contract.chain.HQ, 'project': -73, 'minerals': 10, 'waiting': []})
        self.assertEqual(built['project_locations'], {'weather': 6, 'merchant': 6})
        for year, minerals in ((2487, 10), (2488, 26)):
            next_year = self.trace[f'MY{year}']
            self.assertEqual((next_year['city']['project'], next_year['city']['minerals']), (-77, minerals))
            self.assertEqual(next_year['project_locations'], built['project_locations'])

    def test_research_prompt_has_actual_followup_choice_and_readback(self):
        breakthrough = self.trace['research-breakthrough']
        title, = (row['label'] for row in breakthrough['locations']['elements'] if row['id'] == 'title')
        self.assertEqual(title, 'POLYMORPHIC SOFTWARE')
        chooser = self.trace['research-choice']
        chosen, = (card for card in chooser['locations']['elements'] if card.get('chosen'))
        self.assertEqual(chosen['label'], 'DOCTRINE: AIR POWER')
        for checkpoint in (breakthrough, chooser):
            self.assertEqual((checkpoint['native_turn'], checkpoint['pending_toward']), (387, 2487))
            self.assertEqual((checkpoint['city']['project'], checkpoint['city']['minerals']), (-77, 10))
            gaian = checkpoint['research'][0]
            self.assertEqual((gaian['target_id'], gaian['accumulated'], gaian['observed_owned_tech_ids']), (-1, 111, [22]))
        for stage in ('MY2487', 'MY2488'):
            gaian, peacekeepers = self.trace[stage]['research']
            self.assertEqual((gaian['owner_slot'], gaian['target_id']), (1, 39))
            self.assertIn(22, gaian['observed_owned_tech_ids'])
            self.assertEqual((peacekeepers['owner_slot'], peacekeepers['target_id']), (7, 39))
            self.assertIn(79, peacekeepers['observed_owned_tech_ids'])

    def test_rejects_an_early_project_assignment_or_notice_on_new_native_date(self):
        for index, field, value in ((5, 'project_locations', {'weather': 6, 'merchant': 6}),
                                    (6, 'native_turn', 387)):
            with self.subTest(stage=index, field=field):
                changed = deepcopy(self.output)
                changed['trace'][index][field] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(changed, self.fixture)

    def test_measured_project_and_research_controls_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for identity, bounds in (('merchant-completed', [182, 488, 840, 508]),
                                 ('research-breakthrough', [252, 649, 772, 669])):
            ok, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == 'OK'
                   and entry.get('bounds') == bounds]
            self.assertEqual(ok['viewport_size'], [1024, 768])
        point, = [entry for entry in index if entry['checkpoint'] == 'merchant-completed' and entry['kind'] == 'point']
        self.assertEqual((point['space'], point['point']), ('original-map-tile', [14, 60]))


if __name__ == '__main__':
    unittest.main()
