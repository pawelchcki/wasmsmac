"""Asset-free verification for the original TRACE640 one-turn comparison."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import chiron_preserve_turn_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-chiron-preserve-turn-replay.json')


class ChironPreserveTurnReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.loaded, cls.settled = cls.output['trace']

    def test_exact_pinned_repeats_and_actual_load_row(self):
        self.assertEqual(self.reference['repeat'], 2)
        metadata = self.reference['reference']
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        selector = self.output['load']['selector']['locations']['elements']
        row, = (element for element in selector if element['id'] == 'file-row')
        self.assertEqual(row['label'], 'TRACE640.SAV')
        self.assertTrue(row['selected'])
        contract.validate(self.output, self.fixture)

    def test_one_original_turn_preserves_city_and_increases_stock(self):
        self.assertEqual(self.loaded['input'], {'control': 'turn-complete-label', 'click_viewport_point': [890, 584]})
        self.assertEqual((self.settled['submitted_clicks'], self.settled['acknowledgments']), (1, 0))
        first, final = (point['replay']['gaian_cities'][0] for point in (self.loaded, self.settled))
        stable = {'native_slot': 45, 'owner_slot': 1, 'tile_xy': [5, 29], 'population': 5,
                  'workers': 3, 'specialists': 2, 'specialist_codes': [0, 1], 'project': 65, 'waiting': []}
        self.assertEqual(first, {**stable, 'minerals': 8, 'nutrients': 16})
        self.assertEqual(final, {**stable, 'minerals': 10, 'nutrients': 20})
        self.assertEqual({row['native_slot'] for row in self.loaded['replay']['gaian_units']}, set(range(126, 134)))
        self.assertEqual({row['native_slot'] for row in self.settled['replay']['gaian_units']}, set(range(122, 130)))

    def test_original_branches_share_baseline_and_diverge_at_the_actual_year(self):
        self.assertEqual(self.loaded['replay'], self.loaded['uninterrupted'])
        fresh, primary = (self.settled[route] for route in ('replay', 'uninterrupted'))
        self.assertEqual(fresh['native_turn'], primary['native_turn'])
        self.assertEqual(fresh['factions'], primary['factions'])
        self.assertEqual(len(fresh['gaian_cities']), 1)
        self.assertEqual(primary['gaian_cities'], [])
        self.assertEqual({tuple(unit['tile_xy']) for unit in primary['gaian_units']}, {(39, 37)})
        self.assertEqual(len(primary['gaian_units']), 9)
        self.assertEqual(primary['selection'], {'mode': 1, 'selected_native_slot': 136})

    def test_missing_city_or_extra_turn_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][1]['replay']['gaian_cities'] = []
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][1]['submitted_clicks'] = 2
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_both_original_native_stacks_and_painted_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for stage in ('loaded', 'settled'):
            label, = (row for row in index if row['checkpoint'] == stage and row.get('label') == contract.NAME)
            self.assertEqual(label['bounds'], [53, 451, 140, 460])
            self.assertEqual(label['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'settled' and row.get('point') == [39, 37] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'settled' and row.get('point') == [5, 29] for row in index))


if __name__ == '__main__':
    unittest.main()
