"""Asset-free verification for the original TRACE720 city intake boundary."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import children_of_earth_heat_wave_expiry_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-children-of-earth-heat-wave-expiry.json')


class ChildrenOfEarthHeatWaveExpiryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seals(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seals'], self.fixture['primary_seals'])
        contract.validate(self.output, self.fixture)

    def test_local_intake_returns_to_3_before_research_acknowledgment(self):
        trace = self.output['trace']
        children = [contract.cities(point)[45] for point in trace]
        oak = [contract.cities(point)[46] for point in trace]
        self.assertEqual([row['energy'] for row in children], [9, 9, 9, 9, 9, 3, 3, 3, 3])
        self.assertTrue(all(row['tile_xy'] == [0, 38] and row['owner_slot'] == 1 for row in children))
        self.assertTrue(all(row['energy'] == 1 and row['tile_xy'] == [4, 38] for row in oak))
        self.assertTrue(all(point['flare_word'] == 0 for point in trace))
        self.assertEqual([(point['native_turn'], point['modal']) for point in trace[5:]],
                         [(726, 1), (726, 1), (726, 0), (726, 0)])
        self.assertTrue(all(point['city_intakes'] == trace[5]['city_intakes'] for point in trace[6:]))
        self.assertTrue(all(len(point['city_intakes']) == 47 and len(point['faction_credits']) == 7 for point in trace))

    def test_applied_relativity_notice_and_genuine_card_selection(self):
        notice, chooser = (self.points[key] for key in ('applied-relativity-notice', 'research-chooser'))
        elements = {item['id']: item for item in notice['locations']['elements']}
        self.assertEqual((elements['technology']['label'], elements['technology']['bounds']),
                         ('APPLIED RELATIVITY', [379, 136, 645, 175]))
        self.assertEqual(elements['ok']['bounds'], [252, 649, 772, 669])
        self.assertEqual(notice['research_click'], {'control': 'ok', 'click_viewport_point': [512, 658]})
        selected, = (element for element in chooser['locations']['elements'] if element['id'] == 'card-0-3')
        self.assertEqual((selected['label'], selected['bounds']),
                         ('ADV. ECOLOGICAL ENGINEERING', [606, 206, 785, 587]))
        self.assertEqual(chooser['research_click'], {'control': 'card-0-3', 'click_viewport_point': [696, 275]})
        self.assertEqual(self.points['after-choice']['gaian_research'],
                         {'owns_applied_relativity': True, 'target_id': 62, 'accumulated': 0})

    def test_uninterrupted_comparison_preserves_hive_city_variation(self):
        for key in ('loaded', 'MY2825', 'applied-relativity-notice', 'MY2826'):
            expected = [] if key in ('loaded', 'MY2825') else [1]
            self.assertEqual(self.points[key]['uninterrupted_intake'],
                             {'flare_word': 0, 'same_city_sites': True, 'different_city_slots': expected})
        settled = self.points['MY2826']
        variant = contract.cities(settled)[1]
        self.assertEqual((variant['tile_xy'], variant['nutrients'], variant['minerals'], variant['energy']),
                         ([37, 53], 20, 5, 3))

    def test_missing_city_wrong_flare_and_delayed_intake_change_are_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][6]['city_intakes'].pop(45)
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][5]['flare_word'] = 1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        next(point for point in wrong['trace'][5]['city_intakes'] if point['native_slot'] == 45)['energy'] = 9
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_native_city_camera_and_actual_inputs(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        card, = (row for row in index if row['checkpoint'] == 'research-chooser'
                 and row.get('label') == 'ADV. ECOLOGICAL ENGINEERING' and row.get('bounds', [None])[0] == 606)
        self.assertEqual(card['bounds'], [606, 206, 785, 587])
        self.assertEqual(card['viewport_size'], [1024, 768])
        for checkpoint, xy in (('applied-relativity-notice', [512, 658]), ('research-chooser', [696, 275]),
                               ('MY2825', [890, 584]), ('MY2826', [0, 38]), ('MY2826', [6, 38])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
