"""Asset-free checks for original rival design creation and Morgan production."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_original_unit_design_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-original-unit-design.json'


class OriginalRivalDesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(contract.CASES)
        case, = cases['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, cases)[case['id']]['checkpoints']
        cls.trace = cls.points[-1]['state']['unit_design_trace']
        cls.events = cls.trace['events']
        baseline = validate_observations(read_json(contract.PREFIX_RECORD), read_json(contract.prior.CASES))
        cls.prefix = baseline[contract.PREFIX_CASE]['checkpoints'][:len(cls.points)]

    def test_original_repeats_and_frozen_all_player_prefix(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(self.record['reference']['map_sha256'],
                         'b561f828c7bb1108cb02732d2e9ffcfcc9e920f93e48356dcca7ec85e37c7628')
        self.assertEqual(len(self.points), 10)
        contract.check_prefix(self.points, self.prefix)
        for point in self.points:
            state = point['state']
            self.assertEqual({player['id'] for player in state['players']}, contract.ROSTER)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
            self.assertEqual(len(state['unit_designs']['registry']), 25)

    def test_original_startup_installs_morgan_and_spartan_designs(self):
        startup, = {row['turn'] for row in self.events[:18]}
        self.assertEqual(startup, 0)
        self.assertEqual([row['owner'] for row in self.events[:18] if row['kind'] == 'consider-entry'],
                         [1, 2, 3, 4, 5, 6, 7])
        commits = [row for row in self.events[:18] if row['kind'] == 'proposal-return']
        self.assertEqual([row['result'] for row in commits], [256, 320])
        self.assertTrue(all(row['before'] is None and row['after']['prototyped'] for row in commits))
        self.assertEqual([tuple(row['after'][key] for key in ('chassis', 'weapon', 'armor', 'reactor', 'abilities', 'cost'))
                          for row in commits], [(0, 0, 1, 1, 0, 2), (1, 0, 0, 1, 0, 2)])

    def test_native_ai_selects_then_commits_and_builds_morgan_design(self):
        selected, returned, committing, committed = self.events[18:22]
        self.assertEqual([row['kind'] for row in (selected, returned, committing, committed)],
                         ['project-select-entry', 'project-select-return', 'project-commit-entry', 'project-commit-return'])
        self.assertEqual((returned['selected'], committing['selected'], committed['city']['project_id']), (256, 256, 256))
        self.assertEqual(selected['city']['project_id'], 0)
        self.assertEqual([selected['city']['minerals'], committed['city']['minerals']], [7, 6])
        reselected, re_returned, _, retained = self.events[22:26]
        self.assertEqual((reselected['city']['project_id'], re_returned['selected'], retained['city']['project_id']),
                         (256, 256, 256))
        self.assertEqual([reselected['city']['minerals'], retained['city']['minerals']], [8, 8])
        start, end = self.events[-2:]
        self.assertEqual((start['kind'], start['city']['minerals'], start['design']), ('unit-create-entry', 0, 256))
        self.assertEqual((end['kind'], end['tile'], end['owner'], end['slot'], end['count']),
                         ('unit-create-return', [37, 53], 4, 9, 10))
        self.assertEqual(self.points[-1]['state']['unit_designs']['city_queues'][3]['project'], 0)

    def test_university_award_proposal_returns_stock_and_morgan_redesign_reuses_existing(self):
        entry, proposal, result, end = self.events[26:30]
        self.assertEqual((entry['turn'], entry['technologies'], entry['from_award']), (6, [0, 2, 3], True))
        self.assertEqual(proposal['components']['weapon'], 0)
        self.assertEqual((result['result'], result['before'], end['changed']), (2, result['after'], []))
        self.assertEqual(result['after']['name'], 'Scout Patrol')
        morgan = [row for row in self.events[30:-2] if row['kind'] == 'proposal-return']
        self.assertEqual([row['result'] for row in morgan], [256, 256, 256, 256])
        self.assertTrue(all(row['before'] == row['after'] and not row['changed'] for row in morgan))
        self.assertEqual([self.points[n]['state']['unit_designs']['registry'][-2]['flags'] for n in (7, 8, 9)],
                         [197, 5, 5])

    def test_original_painted_view_and_hidden_native_production_location(self):
        last = self.points[-1]['state']
        view = last['capital_guard_presentation']
        self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
        self.assertEqual(view['elements']['gaia-city']['bounds'], [488, 331, 569, 342])
        self.assertEqual(view['elements']['turn-complete']['bounds'], [839, 579, 957, 589])
        self.assertEqual(view['elements']['mission-year']['label'], 'MISSION YEAR 2109')
        self.assertEqual(last['native_entity_locations']['units']['unit-slot:9'],
                         {'tile': [37, 53], 'visibility_mask': 16})
        self.assertEqual(last['native_entity_locations']['bases']['base:player:4:37:53:0'],
                         {'tile': [37, 53], 'visibility_mask': 16})

    def test_normalizer_rejects_edited_creation_and_selection_edges(self):
        self.assertEqual(len(self.events), 44)
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events), self.trace)
        events = deepcopy(self.events)
        events[8]['after']['armor'] = 0
        with self.assertRaisesRegex(ProtocolError, 'design consideration differs'):
            contract.normalize(self.points, self.fixture, events)
        events = deepcopy(self.events)
        events[20]['selected'] = 2
        with self.assertRaisesRegex(ProtocolError, 'project selection and commit'):
            contract.normalize(self.points, self.fixture, events)

    def test_normalizer_rejects_unrelated_registry_change_or_wrong_birth_tile(self):
        changed = deepcopy(self.points)
        changed[7]['state']['unit_designs']['registry'][-1]['flags'] = 5
        with self.assertRaisesRegex(ProtocolError, 'registry changed outside'):
            contract.normalize(changed, self.fixture, self.events)
        events = deepcopy(self.events)
        events[-1]['tile'] = [39, 53]
        with self.assertRaisesRegex(ProtocolError, 'paired native faction design actor'):
            contract.normalize(self.points, self.fixture, events)


if __name__ == '__main__':
    unittest.main()
