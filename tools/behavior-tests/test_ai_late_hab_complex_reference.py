"""Asset-free checks for the original MY2731 Hab Complex and first growth."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_hab_complex_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-hab-complex.json')


class LateHabComplexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace630_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_actual_facility_card_and_confirmation(self):
        opened, focused, queued = (self.points[key] for key in ('picker', 'hab-highlighted', 'hab-queued'))
        self.assertEqual(opened['catalogue'], {'count': 24, 'visible_count': 20, 'selected': 5})
        self.assertEqual(focused['catalogue'], {'count': 24, 'visible_count': 20, 'selected': 18})
        card, = (element for element in opened['locations']['elements'] if element['id'] == 'hab-complex')
        self.assertEqual((card['bounds'], card['native_id']), ([581, 393, 713, 498], 24))
        self.assertEqual(opened['input'], {'control': 'hab-complex', 'click_viewport_point': [647, 447]})
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [561, 515]})
        self.assertEqual((opened['city']['project'], queued['city']['project']), (67, -24))

    def test_hurry_payment_applies_before_installation(self):
        quote, selected, paid = (self.points[key] for key in ('hurry-quote', 'hurry-selected', 'hurry-paid'))
        self.assertEqual(quote['quote'], {'cost': 256, 'reserve': 511})
        self.assertEqual(quote['input'], {'control': 'spend', 'click_viewport_point': [510, 408]})
        self.assertEqual(selected['input'], {'control': 'ok', 'click_viewport_point': [510, 460]})
        self.assertEqual([point['gaian_credits'] for point in (quote, selected, paid)], [511, 511, 255])
        self.assertEqual([point['city']['minerals'] for point in (quote, selected, paid)], [0, 0, 64])
        self.assertEqual(paid['facilities'], [1, 3])

    def test_facility_is_present_at_notice_and_later_city_readback(self):
        pending, installed = (self.points[key] for key in ('build-notice', 'installed'))
        self.assertEqual([point['native_turn'] for point in (pending, installed)], [632, 632])
        self.assertEqual([point['facilities'] for point in (pending, installed)], [[1, 3, 24], [1, 3, 24]])
        self.assertEqual([point['city']['project'] for point in (pending, installed)], [-24, -69])
        self.assertEqual([point['city']['population'] for point in (pending, installed)], [7, 7])
        self.assertEqual([point['city']['nutrients'] for point in (pending, installed)], [55, 64])
        facility, = (item for item in installed['locations']['elements'] if item['id'] == 'hab-complex-installed')
        self.assertEqual(facility['bounds'], [720, 154, 794, 165])

    def test_next_turn_population_eight_and_actual_riot_acknowledgment(self):
        before, pending, after = (self.points[key] for key in ('growth-before-turn', 'growth-riot', 'grown'))
        self.assertEqual([point['native_turn'] for point in (before, pending, after)], [632, 633, 633])
        self.assertEqual([point['city']['population'] for point in (before, pending, after)], [7, 8, 8])
        self.assertEqual([point['city']['workers'] for point in (before, pending, after)], [7, 8, 8])
        self.assertEqual([point['city']['specialists'] for point in (before, pending, after)], [0, 0, 0])
        self.assertEqual([point['city']['worked_mask'] for point in (before, pending, after)], [255, 511, 511])
        self.assertEqual([point['city']['nutrients'] for point in (before, pending, after)], [64, 10, 10])
        self.assertEqual(pending['input'], {'control': 'ok', 'click_viewport_point': [676, 482]})

    def test_early_installation_or_wrong_population_is_rejected(self):
        early = deepcopy(self.output)
        early['trace'][0]['facilities'].append(24)
        with self.assertRaises(ProtocolError):
            contract.validate(early, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['city']['population'] = 7
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_production_card_facility_and_capital(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        card, = (item for item in index if item['checkpoint'] == 'picker' and item['label'] == 'Hab Complex'
                 and item.get('bounds') == [581, 393, 713, 498])
        self.assertEqual(card['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'grown' and row.get('point') == [19, 67]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
