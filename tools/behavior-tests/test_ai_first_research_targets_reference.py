"""Asset-free checks for the original six rivals' capital research calls."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_first_research_targets_contract as contract
from state_trace import ai_spartan_expansion_contract as census


LATER_CASES = contract.DIRECTORY / 'cases/ai-later-opening-turns.json'
REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-first-research-targets.json'
OWNERS = {f'player:{slot}' for slot in range(1, 8)}


class FirstResearchTargetReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.worlds = [point['state'] for point in cls.points]
        cls.result = cls.worlds[-1]['first_research_targets']
        cls.events = cls.result['events']
        cls.older = read_json(contract.PREFIX_RECORD)
        older_suite = read_json(LATER_CASES)
        old, = older_suite['cases']
        cls.prefix = validate_observations(cls.older, older_suite)[old['id']]['checkpoints'][:4]

    def test_two_originals_match_the_four_frozen_opening_worlds(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], self.older['repeat'], reference['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(reference['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(reference[key], self.older['reference'][key])
        for current, old in zip(self.points, self.prefix, strict=True):
            self.assertEqual(current['id'], old['id'])
            self.assertEqual({key: current['state'][key] for key in contract.WORLD_KEYS}, old['state'])
            self.assertEqual(set(current['state']['research']), OWNERS)

    def test_original_chooser_return_precedes_target_store_for_five_capitals(self):
        calls = [(2, 3, 32), (2, 4, 45), (2, 5, 3), (2, 7, 6), (3, 2, 3)]
        self.assertEqual(len(self.events), 67)
        self.assertEqual(contract.check_events(self.worlds, self.events), self.result['calls'])
        self.assertEqual(len(self.result['calls']), 12)
        self.assertEqual(self.result['technology_labels'], {
            '3': 'Applied Physics', '6': 'Centauri Ecology', '32': 'Planetary Networks', '45': 'Industrial Economics',
        })
        for kind in ('chooser-return', 'target-write', 'selection-return'):
            found = [row for row in self.events if row['kind'] == kind]
            self.assertEqual([(row['turn'], row['owner'], row.get('result', row['target'])) for row in found], calls)
            self.assertEqual([row['target'] for row in found], [-1] * 5 if kind == 'chooser-return'
                             else [target for _, _, target in calls])
        entries = [row for row in self.events if row['kind'] == 'chooser-entry']
        self.assertEqual([row['arguments'] for row in entries], [[owner, 0, -1, 0] for _, owner, _ in calls])

    def test_zero_contribution_calls_return_without_selecting_and_ownership_is_unchanged(self):
        zero = [row for row in self.result['calls'] if row['contribution'] == 0]
        self.assertEqual([(row['from_turn'], row['owner'], row['location']) for row in zero],
                         [(2, 'player:2', [1, 3]), (2, 'player:6', [9, 13]), (3, 'player:6', [9, 13])])
        for call in zero:
            self.assertEqual(call['before'], call['after'])
            self.assertEqual((call['after']['target'], call['after']['labs']), (-1, 0))
            self.assertIsNone(call['comparison_requirement'])
        for owner in OWNERS:
            technologies = [world['research'][owner]['owned_tech_ids'] for world in self.worlds[1:]]
            self.assertTrue(all(current == technologies[0] for current in technologies))
        self.assertEqual([world['research']['player:3']['owned_tech_ids'] for world in self.worlds[:2]],
                         [[2], [2, 3]])

    def test_next_round_compares_four_retained_targets_against_actual_required_labs(self):
        comparisons = [row for row in self.events if row['kind'] == 'threshold-test']
        self.assertEqual([(row['turn'], row['owner'], row['target'], row['labs'], row['required']) for row in comparisons],
                         [(3, 3, 32, 4, 10), (3, 4, 45, 3, 10), (3, 5, 3, 2, 10), (3, 7, 6, 2, 10)])
        self.assertEqual([row['faction'] for row in self.events if row['kind'] == 'faction-dispatch'],
                         [2, 3, 4, 5, 6, 7, 0] * 2)

    def test_native_grid_visibility_and_original_viewport_receipts(self):
        baseline = self.worlds[1]['terrain']['tiles']
        for world in self.worlds[1:]:
            with self.subTest(turn=world['turn']):
                tiles = census.recover_terrain(baseline, world['terrain'])
                index = {tuple(row[1:3]): row for row in tiles}
                self.assertEqual(len(index), 1600)
                self.assertEqual(set(world['native_diplomacy']['relationships']), OWNERS)
                self.assertEqual(world['native_diplomacy']['modal'], 0)
                for domain in ('bases', 'units'):
                    expected = {row['id']: {'tile': [row['x'], row['y']],
                                            'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                    self.assertEqual(world['native_entity_locations'][domain], expected)
                    self.assertEqual({row['owner'] for row in world[domain]}, OWNERS)
                view = world['presentation']
                self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
                self.assertEqual({name: row['bounds'] for name, row in view['elements'].items()}, {
                    'mission-year': [789, 729, 890 if world['turn'] == 4 else 889, 738],
                    'turn-complete': [839, 579, 957, 589],
                    'gaia-city': [488, 331, 569, 342],
                })

    def test_rejects_an_early_target_write_and_changed_settled_research(self):
        rows = deepcopy(self.events)
        index = next(i for i, row in enumerate(rows) if row['kind'] == 'chooser-return')
        rows[index], rows[index+1] = rows[index+1], rows[index]
        with self.assertRaisesRegex(ProtocolError, 'event order'):
            contract.check_events(self.worlds, rows)
        worlds = deepcopy(self.worlds)
        worlds[-1]['research']['player:6']['target_id'] = 3
        with self.assertRaisesRegex(ProtocolError, 'settled labs and target'):
            contract.check_events(worlds, self.events)


if __name__ == '__main__':
    unittest.main()
