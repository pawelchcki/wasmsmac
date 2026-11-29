"""Asset-free checks for the original same-round rival research contrast."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_first_research_targets_contract as first
from state_trace import ai_rival_research_round_contract as contract
from state_trace import ai_spartan_expansion_contract as census


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-rival-research-round.json'
PODS_CASES = contract.DIRECTORY / 'cases/ai-rival-pods.json'


def checkpoints(reference, cases):
    suite, record = read_json(cases), read_json(reference)
    case, = suite['cases']
    return record, validate_observations(record, suite)[case['id']]['checkpoints']


class OriginalRivalResearchRoundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.points = checkpoints(REFERENCE, contract.CASES)
        cls.prior, prior_points = checkpoints(contract.PREFIX_RECORD, PODS_CASES)
        cls.pods = {point['id']: point['state'] for point in prior_points}
        cls.worlds = [point['state'] for point in cls.points]
        cls.result = cls.worlds[-1]['rival_research_round']
        cls.events = cls.result['events']

    def test_two_originals_match_the_frozen_farm_map_worlds(self):
        source = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], source['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(source['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(source[key], self.prior['reference'][key])
        for point in self.points:
            state = point['state']
            self.assertEqual({key: state[key] for key in first.WORLD_KEYS}, self.pods[point['id']])
            self.assertEqual(set(state['research']), contract.OWNERS)
            self.assertEqual(set(state['native_diplomacy']['relationships']), contract.OWNERS)

    def test_original_same_technology_comparisons_differ_by_owner(self):
        compared = [(row['owner'], row['target'], row['labs'], row['required'])
                    for row in self.events if row['kind'] == 'threshold-test']
        self.assertEqual(compared, [(2, 3, 8, 9), (3, 0, 9, 10), (4, 0, 11, 10), (5, 3, 9, 8), (7, 6, 9, 8)])
        self.assertEqual([(row['owner'], row['technology']) for row in self.events if row['kind'] == 'ownership-write'],
                         [(4, 0), (5, 3), (7, 6)])
        self.assertEqual([(row['owner'], row['before']['target'], row['after']['target']) for row in self.result['capital_calls']],
                         [('player:2', 3, 3), ('player:3', 0, 0), ('player:4', 0, 4),
                          ('player:5', 3, 4), ('player:6', -1, -1), ('player:7', 6, 4)])

    def test_all_three_awards_reset_labs_and_install_the_same_chooser_result(self):
        self.assertEqual(len(self.events), 53)
        self.assertEqual(contract.normalize(self.worlds, self.events, self.result['technology_labels']), self.result)
        for owner in (4, 5, 7):
            rows = {row['kind']: row for row in self.events if row['owner'] == owner}
            self.assertEqual(rows['chooser-entry']['arguments'], [owner, 0, -1, 0])
            self.assertEqual((rows['labs-reset']['labs'], rows['chooser-return']['target'],
                              rows['chooser-return']['result'], rows['target-write']['target']), (0, -1, 4, 4))
        self.assertEqual(self.result['technology_labels'], {
            '0': 'Biogenetics', '3': 'Applied Physics', '4': 'Social Psych', '6': 'Centauri Ecology',
        })

    def test_six_capitals_keep_their_native_slots_and_zero_labs_call_returns(self):
        entries = [row for row in self.events if row['kind'] == 'research-entry']
        self.assertEqual([(row['owner'], row['city_slot'], row['tile'], row['contribution']) for row in entries],
                         [(2, 1, [1, 3], 1), (3, 2, [12, 8], 2), (4, 3, [37, 53], 4),
                          (5, 4, [32, 20], 1), (6, 5, [9, 13], 0), (7, 6, [14, 60], 1)])
        self.assertEqual([row['kind'] for row in self.events if row['owner'] == 6],
                         ['research-entry', 'research-return'])
        believer = self.result['capital_calls'][4]
        self.assertEqual(believer['before'], believer['after'])
        self.assertIsNone(believer['comparison_requirement'])

    def test_world_tile_inventory_and_painted_map_labels_are_independent(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            self.assertEqual((len(world['players']), len(world['bases']), len(world['units'])), (7, 7, 13))
            tiles = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in tiles}
            self.assertEqual(len(index), 1600)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 890 if world['turn'] == 10 else 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })

    def test_rejects_substituted_requirement_and_an_incorrect_award(self):
        for kind, owner, key, value in (('threshold-test', 2, 'required', 8),
                                        ('ownership-write', 5, 'technology', 6)):
            with self.subTest(kind=kind):
                events = deepcopy(self.events)
                row = next(row for row in events if (row['kind'], row['owner']) == (kind, owner))
                row[key] = value
                with self.assertRaisesRegex(ProtocolError, 'changed the native owner order'):
                    contract.normalize(self.worlds, events, self.result['technology_labels'])


if __name__ == '__main__':
    unittest.main()
