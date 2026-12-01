"""Asset-free verification for the original transmitter payment and launch."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import children_of_earth_orbital_hurry_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-children-of-earth-orbital-hurry.json')


class OrbitalHurryReplayTests(unittest.TestCase):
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
        self.assertEqual(contract.elements(self.output['load']['selector'])['file-row']['bounds'], [359, 230, 664, 246])
        contract.validate(self.output, self.fixture)

    def test_never_mind_and_unconfirmed_focus_hold_the_same_resources(self):
        points = [self.points[key] for key in ('quote', 'declined', 'quote-reopened', 'full-focus')]
        self.assertEqual([point['city']['minerals'] for point in points], [5] * 4)
        self.assertTrue(all(point['city'] == points[0]['city'] and point['faction_credits'] == points[0]['faction_credits']
                            and point['cities'] == points[0]['cities'] for point in points))
        self.assertEqual([point.get('quote_focus') for point in points], ['never-mind', None, 'never-mind', 'full'])
        self.assertEqual([point['quote'] for i, point in enumerate(points) if i != 1], [{'cost': 364, 'reserve': 1238}] * 3)
        self.assertEqual([point['pointer_input']['click_viewport_point'] for point in (points[0], points[-1])], [[510, 460]] * 2)
        self.assertEqual(contract.elements(points[0])['never-mind']['bounds'], [212, 376, 809, 396])
        self.assertEqual(contract.elements(points[0])['partial']['bounds'], [212, 420, 809, 440])
        self.assertEqual(contract.elements(points[-1])['full']['bounds'], [212, 398, 809, 418])

    def test_paid_stock_and_real_next_turn_stockpile(self):
        names = ('loaded', 'paid', 'completion', 'settled')
        stages = [self.points[key] for key in names]
        self.assertEqual([(point['native_turn'], point['modal'], point['city']['project'], point['city']['minerals'],
                           point['faction_credits']['player:1']) for point in stages],
                         [(871, 0, -67, 5, 1238), (871, 0, -67, 96, 874), (872, 1, -67, 1, 874), (872, 0, -69, 1, 879)])
        self.assertEqual([point['native_counts']['actors'] for point in stages], [224, 224, 226, 226])
        self.assertEqual([point['native_counts']['cities'] for point in stages], [41] * 4)
        self.assertTrue(all(point['city']['tile_xy'] == [0, 38] and point['city']['native_slot'] == 39 and
                            29 in point['city']['facilities'] for point in stages))
        self.assertTrue(all(point['city']['waiting'] == [] for point in stages))
        for point in stages:
            for name in ('tile', 'project', 'minerals', 'waiting'):
                self.assertEqual(point['uninterrupted_city'][name], point['city']['tile_xy' if name == 'tile' else name])
        self.assertEqual([point['notice_focus'] for point in (stages[2], self.points['proceed-focus'])], ['zoom', 'proceed'])

    def test_satellite_reports_differ_in_exactly_one_painted_cell(self):
        last, paid, after = [self.points[key] for key in ('pre-summary', 'paid-summary', 'post-summary')]
        self.assertEqual(last['satellite_rows'], paid['satellite_rows'])
        differences = [(row['owner_slot'], key, value, after_row['counters'][key])
                       for row, after_row in zip(paid['satellite_rows'], after['satellite_rows'], strict=True)
                       for key, value in row['counters'].items() if value != after_row['counters'][key]]
        self.assertEqual(differences, [(1, 'transmitter', 0, 1)])
        self.assertEqual([contract.elements(point)['faction-1-transmitter']['bounds'] for point in (paid, after)],
                         [[571, 126, 578, 135], [572, 126, 577, 135]])
        self.assertEqual([contract.elements(after)[name]['bounds'] for name in ('satellite-summary', 'orbital-attack-view',
                                                                                 'datalinks', 'close')],
                         [[193, 31, 511, 51], [513, 31, 831, 51], [265, 510, 511, 530], [513, 510, 759, 530]])

    def test_stored_energy_intakes_belong_to_the_two_actual_city_tiles(self):
        for name, energy in (('loaded', [3, 2]), ('paid', [3, 2]), ('completion', [3, 2]), ('returned', [4, 3])):
            pairs = [(row['tile_xy'], row['energy']) for row in self.points[name]['gaian_intakes']]
            self.assertEqual(pairs, [([0, 38], energy[0]), ([4, 38], energy[1])])

    def test_wrong_payment_timing_wrong_report_cell_and_wrong_input_are_rejected(self):
        mutations = (
            ('full-focus', lambda point: point['city'].update(minerals=96)),
            ('paid-summary', lambda point: point['satellite_rows'][0]['counters'].update(transmitter=1)),
            ('proceed-focus', lambda point: point['pointer_input'].update(click_viewport_point=[510, 452])),
        )
        for key, mutate in mutations:
            with self.subTest(key=key):
                wrong = deepcopy(self.output)
                mutate(next(point for point in wrong['trace'] if point['id'] == key))
                with self.assertRaises(ProtocolError):
                    contract.validate(wrong, self.fixture)

    def test_location_index_includes_original_viewport_controls_and_inputs(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'post-summary' and row.get('bounds') == [572, 126, 577, 135] and
                            row['viewport_size'] == [1024, 768] and row.get('label') == '1' for row in index))
        for phase, xy in (('capital-located', [384, 288]), ('quote', [510, 460]), ('quote-reopened', [510, 408]),
                          ('paid-closed', [890, 584]), ('post-summary', [636, 520]), ('returned', [0, 38])):
            self.assertTrue(any(row['checkpoint'] == phase and row.get('point') == xy for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = {
            f'/observations/0/output/trace/{i}/pointer_input/click_viewport_point': (
                stage['id'], stage['pointer_input']['click_viewport_point'])
            for i, stage in enumerate(self.output['trace']) if 'pointer_input' in stage
        }
        self.assertEqual(len(clicks), 22)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['point']) for row in clicks}, expected)
        self.assertTrue(all(row['viewport_size'] == [1024, 768] for row in clicks))


if __name__ == '__main__':
    unittest.main()
