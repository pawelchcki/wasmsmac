"""Check the repeat-backed original TRACE960 market persistence capture without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t960_market_load_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t960-market-load.json')


class Trace960MarketLoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        ref = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['source_seal'], self.fixture['source_seal'])
        self.assertEqual(ref['source_world'], self.fixture['source_world'])
        self.assertEqual(ref['uninterrupted'], self.fixture['witnesses'])
        contract.validate(self.output, self.fixture)

    def test_primary_pending_and_saved_market_are_distinct_boundaries(self):
        pending, saved = (self.output['uninterrupted'][key] for key in ('pending', 'saved'))
        self.assertEqual((pending['native_turn'], pending['context']['modal']), (960, 1))
        self.assertEqual((saved['native_turn'], saved['context']['modal']), (961, 0))
        self.assertEqual(pending['market_slots'], saved['market_slots'])
        self.assertEqual(saved['market_slots']['player:2'], {'deadline_turn': 980, 'stake': 1374})
        self.assertEqual(saved['headquarters'], self.points['MY3061']['headquarters'])

    def test_market_fields_survive_load_and_change_at_the_two_real_notices(self):
        loaded, first, second, final = [self.points[key] for key in ('MY3061', 'notice-963-3', 'notice-965-2', 'MY3065')]
        self.assertEqual(self.output['load_comparison']['saved_peer_slot'], 2)
        self.assertEqual(loaded['diplomacy_context']['peer_slot'], 0)
        self.assertTrue(self.output['load_comparison']['same_full_world_except_peer_slot'])
        self.assertEqual([p['market_slots']['player:2'] for p in (loaded, first, second, final)],
                         [{'deadline_turn': 980, 'stake': 1374}, {'deadline_turn': 982, 'stake': 1358},
                          {'deadline_turn': 984, 'stake': 1342}, {'deadline_turn': 984, 'stake': 1342}])
        self.assertEqual([p['painted_deadline_year'] for p in (first, second)], [3082, 3084])
        for p in (first, second):
            ui = contract.elements(p)
            self.assertEqual(ui['market-hq-reference']['bounds'], [389, 313, 842, 328])
            self.assertEqual(ui['market-deadline']['bounds'], [389, 333, 718, 348])
            self.assertEqual(ui['ok']['bounds'], [182, 422, 840, 442])

    def test_two_headquarters_and_both_living_factions_research_are_accounted_for(self):
        maps = [p for p in self.output['trace'] if p['id'].startswith('MY')]
        self.assertTrue(all(p['headquarters'] == contract.HQ for p in maps))
        self.assertEqual([p['faction_credits']['player:1'] for p in maps], [49, 42, 35, 28, 21])
        self.assertEqual([p['research'][0]['accumulated'] for p in maps], [103, 112, 121, 130, 139])
        self.assertEqual([p['research'][1]['accumulated'] for p in maps], [3600, 1154, 4691, 2242, 5917])
        for p in maps[:-1]:
            self.assertEqual(p['pointer_input'], {'control': 'turn-complete-label', 'click_viewport_point': [890, 584]})
        self.assertNotIn('pointer_input', maps[-1])

    def test_index_preserves_both_original_headquarters_and_market_popup(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for tile in ([1, 3], [0, 38]):
            self.assertTrue(any(row['checkpoint'] == 'MY3065' and row.get('point') == tile and
                                row['space'] == 'original-map-tile' for row in index))
        self.assertTrue(any(row.get('bounds') == [447, 266, 577, 276] and
                            row.get('viewport_size') == [1024, 768] for row in index))

    def test_all_original_turn_and_notice_click_locations(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION)
            indexed = [row for row in locations(directory, ('point',))
                       if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = [(point['id'], point['pointer_input']['click_viewport_point'])
                    for point in self.output['trace'] if 'pointer_input' in point]
        self.assertEqual(len(expected), 12)
        self.assertEqual([(row['checkpoint'], row['point']) for row in indexed], expected)
        for checkpoint, (x, y) in expected:
            point = self.points[checkpoint]
            control = contract.elements(point)[point['pointer_input']['control']]
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom, checkpoint)

    def test_mutated_market_or_headquarters_is_rejected(self):
        for phase, update in (
                ('MY3061', lambda p: p['market_slots']['player:2'].update(stake=0)),
                ('MY3065', lambda p: p['headquarters'][0].update(tile_xy=[3, 5]))):
            with self.subTest(stage=phase):
                output = deepcopy(self.output)
                update(next(p for p in output['trace'] if p['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
