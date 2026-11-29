"""Asset-free checks for the original Morgan Industrial Economics award."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_first_research_targets_contract as early
from state_trace import ai_morgan_research_award_contract as contract
from state_trace import ai_spartan_expansion_contract as census


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-morgan-research-award.json'
LATER_CASES = contract.DIRECTORY / 'cases/ai-later-opening-turns.json'


def checkpoints(suite, record):
    case, = suite['cases']
    return validate_observations(record, suite)[case['id']]['checkpoints']


class MorganResearchAwardReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(REFERENCE)
        cls.suite = read_json(contract.CASES)
        cls.worlds = [row['state'] for row in checkpoints(cls.suite, cls.record)]
        cls.trace = cls.worlds[-1]['morgan_research_award']
        cls.events = cls.trace['events']
        cls.opening = read_json(contract.PREFIX_RECORD)
        cls.market = read_json(contract.MARKET_RECORD)
        cls.opening_worlds = checkpoints(read_json(LATER_CASES), cls.opening)
        cls.market_states = {point['state']['turn']: point['state']
                             for point in checkpoints(read_json(contract.market.CASES), cls.market)}

    def test_two_originals_match_the_frozen_opening_and_policy_record(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], self.opening['repeat'], self.market['repeat']), (2, 2, 2))
        self.assertEqual(reference['profile'], contract.PROFILE)
        for key, path in (('opening_sha256', contract.PREFIX_RECORD), ('policy_sha256', contract.MARKET_RECORD)):
            self.assertEqual(reference[key], hashlib.sha256(path.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(reference[key], self.opening['reference'][key])
            self.assertEqual(reference[key], self.market['reference'][key])
        for world in self.worlds:
            turn = world['turn']
            self.assertEqual({key: world[key] for key in early.WORLD_KEYS}, self.opening_worlds[turn-1]['state'])
            self.assertEqual(world['social_engineering'], self.market_states[turn]['social_engineering'])
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.market.ROSTER)

    def test_capital_labs_cross_requirement_and_change_only_the_awarded_bit(self):
        self.assertEqual(len(self.events), 15)
        entry, compare, advance, clear, acquire, write = self.events[:6]
        self.assertEqual((entry['tile'], entry['city_slot'], entry['labs'], entry['contribution']), ([37, 53], 3, 9, 2))
        self.assertEqual((compare['labs'], compare['required'], compare['target']), (11, 10, 45))
        self.assertEqual((advance['target'], clear['target'], acquire['arguments']), (45, -1, [4, 45, 0, 0]))
        self.assertEqual((acquire['owned'], write['technology'], write['owned']), ([1], 45, [1, 45]))
        self.assertEqual(self.trace['technology_labels'], {'0': 'Biogenetics', '45': 'Industrial Economics'})

    def test_labs_reset_and_chooser_return_precede_the_actual_next_target_write(self):
        reset, select, chooser, returned, written, selection_return, research_return = self.events[8:]
        self.assertEqual((reset['kind'], select['kind'], chooser['kind'], returned['kind'], written['kind']),
                         ('labs-reset', 'selection-entry', 'chooser-entry', 'chooser-return', 'target-write'))
        self.assertEqual(chooser['arguments'], [4, 0, -1, 0])
        self.assertEqual((returned['target'], returned['result'], written['target'], selection_return['result']), (-1, 0, 0, 0))
        self.assertTrue(all(row['labs'] == 0 and row['owned'] == [1, 45] for row in self.events[8:]))
        self.assertEqual(self.worlds[-1]['research'][contract.MORGAN], contract.research(research_return))
        self.assertEqual(contract.normalize(self.worlds, self.events, self.trace['technology_labels'],
                                            self.trace['policy_prerequisite'], self.market_states), self.trace)

    def test_research_treasury_and_policy_availability_have_independent_boundaries(self):
        self.assertEqual({(event['credits'], event['current_economics'], event['pending_economics'])
                          for event in self.events}, {(94, 0, 0)})
        self.assertEqual([(row['kind'], row['prerequisite_owned'], row['energy']) for row in
                          self.trace['archived_policy_availability']],
                         [('policy-upkeep-return', False, 94), ('policy-selection-entry', True, 95)])
        after = self.worlds[-1]['social_engineering'][contract.MORGAN]
        self.assertEqual((after['energy'], after['models'], after['pending_models']), (71, [0, 0, 0, 0], [0, 1, 0, 0]))

    def test_map_entity_locations_and_original_viewport_glyphs(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            tiles = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in tiles}
            self.assertEqual(len(index), 1600)
            self.assertEqual(len(world['players']), 7)
            for field in ('bases', 'units'):
                for actor in world[field]:
                    self.assertEqual(world['native_entity_locations'][field][actor['id']],
                                     {'tile': [actor['x'], actor['y']], 'visibility_mask': index[actor['x'], actor['y']][6]})
            self.assertEqual(world['native_entity_locations']['bases'][self.trace['capital']]['tile'], [37, 53])
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual(view['elements']['turn-complete']['bounds'], [839, 579, 957, 589])
        self.assertEqual(self.worlds[1]['presentation']['elements']['gaian-production-notice']['bounds'], [294, 589, 531, 599])

    def test_rejects_changed_award_bits_and_misordered_reset(self):
        for index, field, replacement in ((5, 'owned', [1, 3, 45]), (8, 'kind', 'target-write')):
            with self.subTest(field=field):
                rows = deepcopy(self.events)
                rows[index][field] = replacement
                with self.assertRaisesRegex(ProtocolError, 'changed its call order'):
                    contract.normalize(self.worlds, rows, self.trace['technology_labels'],
                                       self.trace['policy_prerequisite'], self.market_states)


if __name__ == '__main__':
    unittest.main()
