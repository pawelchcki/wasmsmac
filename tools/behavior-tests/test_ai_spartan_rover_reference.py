"""Asset-free checks for original Spartan Scout Rover production and dispatch."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_rover_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-rover.json'


def prefix(path, cases, case):
    return validate_observations(read_json(path), read_json(cases))[case]['checkpoints']


class OriginalSpartanRoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(contract.CASES)
        case, = cases['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, cases)[case['id']]['checkpoints']
        cls.trace = cls.points[-1]['state']['spartan_rover_trace']
        cls.events = cls.trace['events']
        cls.by_id = {point['id']: point['state'] for point in cls.points}

    def test_repeat_and_exact_stock_campaign_prefixes(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(len(self.points), 24)
        social = prefix(contract.SOCIAL_RECORD, contract.prior.prior.CASES, contract.SOCIAL_CASE)
        designs = prefix(contract.DESIGN_RECORD, contract.prior.CASES, contract.DESIGN_CASE)
        contract.check_prefix(self.points, social, designs)
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events), self.trace)
        self.assertEqual(len(self.events), 56)

    def test_startup_scout_design_is_independent_of_the_starting_actor(self):
        first = self.events[2]
        self.assertEqual((first['turn'], first['result'], first['before'], first['changed']), (0, 320, None, [320]))
        self.assertEqual(first['after']['name'], 'Scout Rover')
        held = self.by_id['held']
        self.assertEqual([contract.from_unit(row) for row in contract.standing(held)],
                         [contract.actor(4, [32, 20], 0, 0)])
        self.assertEqual(held['unit_designs']['city_queues'][4]['project'], 2)

    def test_real_selector_and_commit_switch_from_colony_then_retain_scout(self):
        selects = self.events[4:12]
        self.assertEqual([r['kind'] for r in selects],
                         ['selection-entry', 'selection-return', 'commit-entry', 'commit-return'] * 2)
        self.assertEqual([(r['project_id'], r['minerals']) for r in selects],
                         [(0, 7), (0, 7), (0, 7), (320, 6), *([(320, 6)] * 4)])
        self.assertEqual([r['selected'] for r in selects if 'selected' in r], [320] * 4)
        self.assertEqual(self.by_id['resolved-2103']['unit_designs']['city_queues'][4]['project'], 320)

    def test_actual_armed_recon_activation_preserves_existing_scout_and_queue(self):
        before = self.by_id['resolved-2110']['unit_designs']['registry']
        after = self.by_id['resolved-2111']['unit_designs']['registry']
        self.assertNotIn(321, [row['slot'] for row in before])
        entry, proposal, created, existing, returned, end = self.events[12:18]
        self.assertEqual((entry['turn'], entry['from_award'], entry['technologies']), (10, True, [3, 5]))
        self.assertEqual(proposal['components'], {'chassis': 1, 'weapon': 1, 'armor': 0, 'reactor': 1, 'abilities': 0})
        self.assertEqual((created['result'], created['before'], created['after']['name']), (321, None, 'Recon Rover'))
        self.assertEqual(existing['components']['weapon'], 0)
        self.assertEqual((returned['result'], returned['after'], end['changed']), (320, returned['before'], [321]))
        self.assertEqual(after[-1], created['after'])
        self.assertEqual(self.by_id['resolved-2111']['unit_designs']['city_queues'][4]['project'], 320)

    def test_normal_production_builds_second_scout_then_selects_colony_pod(self):
        start, entering, allocated, end = self.events[30:34]
        self.assertEqual((start['turn'], start['project_id'], start['minerals']), (18, 320, 21))
        self.assertEqual((entering['units'], entering['minerals'], entering['prototype']['slot']), (10, 0, 320))
        self.assertEqual((allocated['units'], allocated['actor']), (11, contract.actor(10, [32, 20], 0, 0)))
        self.assertEqual((end['project_id'], end['minerals'], end['result']), (0, 0, 0))
        self.assertEqual(self.by_id['resolved-2119']['unit_designs']['city_queues'][4]['project'], 0)

    def test_new_rover_holds_before_old_rover_moves_with_native_coordinates(self):
        self.assertEqual(self.trace['first_actor_action_slots'], [10, 4, 4])
        first, result = self.events[34:36]
        self.assertEqual(first['actor'], contract.actor(10, [32, 20], 24, 0))
        self.assertEqual((result['actor'], result['result']), (contract.actor(10, [32, 20], 2, 6), 1))
        writes = [e for e in self.events if e['kind'] == 'rover-position-write']
        self.assertEqual(len(writes), 16)
        self.assertEqual({e['actor']['slot'] for e in writes}, {4})
        tiles = [e['actor']['tile'] for e in writes if e['write'] == 'drop-y']
        self.assertEqual(tiles, [[-2, -2], [36, 24], [-2, -2], [38, 24]])

    def test_real_gaian_alerts_and_map_paint_with_separate_native_actor_locations(self):
        last = self.by_id['resolved-2119']
        self.assertEqual({p['id'] for p in last['players']}, contract.prior.ROSTER)
        self.assertEqual(len(last['unit_designs']['registry']), 27)
        self.assertEqual(last['native_entity_locations']['units']['unit-slot:10'],
                         {'tile': [32, 20], 'visibility_mask': 32})
        view = last['capital_guard_presentation']
        self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
        self.assertEqual(view['elements']['gaia-city']['bounds'], [488, 235, 569, 246])
        self.assertEqual(view['elements']['turn-complete']['bounds'], [839, 579, 957, 589])
        self.assertEqual(view['elements']['mission-year']['label'], 'MISSION YEAR 2119')
        self.assertEqual(last['capital_guard_native']['camera']['target_tile'], [19, 71])
        self.assertEqual(len([p for p in self.points if 'gaian_research_presentation' in p['state']]), 4)

    def test_rejects_wrong_selected_design_or_invented_newborn_movement(self):
        events = deepcopy(self.events)
        events[5]['selected'] = 321
        with self.assertRaisesRegex(ProtocolError, 'did not select and retain'):
            contract.normalize(self.points, self.fixture, events)
        events = deepcopy(self.events)
        events[35]['actor']['tile'] = [34, 20]
        with self.assertRaisesRegex(ProtocolError, 'first Rover actions differ'):
            contract.normalize(self.points, self.fixture, events)


if __name__ == '__main__':
    unittest.main()
