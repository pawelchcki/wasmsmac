"""Asset-free checks for original University consideration after a starting grant."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_unit_design_unlock_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-unit-design-unlock.json'


class OriginalUniversityDesignUnlockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(contract.CASES)
        cls.record = read_json(REFERENCE)
        outputs = validate_observations(cls.record, cases)
        cls.cases = {}
        for case in cases['cases']:
            fixture = case['input']['fixture']
            points = outputs[case['id']]['checkpoints']
            trace = points[-1]['state']['university_design_unlock_trace']
            cls.cases[bool(fixture['university_extra_starting_technology'])] = fixture, points, trace
        baseline = validate_observations(read_json(contract.PREFIX_RECORD), read_json(contract.prior.CASES))
        cls.previous = baseline[contract.PREFIX_CASE]['checkpoints']

    def test_fresh_repeat_counts_and_exact_frozen_original_prefix(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(self.record['reference']['baseline_design_record_sha256'],
                         'bb180d987e211911b417094eff066c44f17c1400d091d533a4c4e4cfb6edd792')
        for granted, (fixture, points, trace) in self.cases.items():
            with self.subTest(granted=granted):
                self.assertEqual(len(points), 5)
                self.assertEqual(len(trace['events']), 28 if granted else 26)
                self.assertEqual(contract.normalize(points, fixture, trace['events'], trace['source']), trace)
                contract.check_prefix(points, trace['events'], self.previous, fixture)

    def test_grant_changes_one_declared_fixture_and_preserves_research_lab_count(self):
        stock, changed = (self.cases[variant] for variant in (False, True))
        self.assertEqual(dict(stock[0], university_extra_starting_technology='Physic'), changed[0])
        self.assertEqual(stock[-1]['source']['loaded_sha256'], changed[-1]['source']['original_sha256'])
        self.assertNotEqual(stock[-1]['source']['loaded_sha256'], changed[-1]['source']['loaded_sha256'])
        for granted, (_, points, _) in self.cases.items():
            with self.subTest(granted=granted):
                years = [point['state']['research'][contract.UNIVERSITY] for point in points]
                self.assertEqual([row['accumulated'] for row in years], [0, 0, 0, 2, 4])
                self.assertEqual([row['target_id'] for row in years], [-1, -1, -1, *([4 if granted else 3] * 2)])
                self.assertEqual(years[0]['owned_tech_ids'], [2, 3] if granted else [2])
                self.assertEqual(years[2]['owned_tech_ids'], [0, 2, 3] if granted else [0, 2])

    def test_actual_startup_proposal_is_stock_and_no_similar_event_in_control(self):
        held = [self.cases[granted][-1]['events'] for granted in (False, True)]
        stock_other, grant_other = [[row for row in rows if row.get('owner') != 3] for rows in held]
        self.assertEqual(stock_other, grant_other)
        stock, grant = [[row for row in rows if row.get('owner') == 3] for rows in held]
        self.assertEqual([row['kind'] for row in stock], ['consider-entry', 'consider-return'])
        self.assertEqual(stock[0]['technologies'], [2])
        entry, proposal, returned, end = grant
        self.assertEqual((entry['turn'], entry['technologies']), (0, [2, 3]))
        self.assertEqual(proposal['components'], {'chassis': 0, 'weapon': 0, 'armor': 0, 'reactor': 1, 'abilities': 0})
        self.assertEqual((returned['result'], returned['after']['name'], returned['after'], end['changed']),
                         (2, 'Scout Patrol', returned['before'], []))

    def test_complete_registry_city_queues_and_world_match_across_grant(self):
        for stock, granted in zip(self.cases[False][1], self.cases[True][1], strict=True):
            with self.subTest(checkpoint=stock['id']):
                expect, seen = deepcopy(stock['state']), deepcopy(granted['state'])
                for state in (expect, seen):
                    state.pop('university_design_unlock_trace', None)
                    self.assertEqual({p['id'] for p in state['players']}, contract.prior.ROSTER)
                    self.assertEqual(len(state['unit_designs']['city_queues']), 7)
                    slots = [row['slot'] for row in state['unit_designs']['registry']]
                    self.assertEqual(slots, contract.prior.EXPECTED_SLOTS)
                    self.assertEqual(state['terrain']['tile_count'], 1600)
                expect['research'][contract.UNIVERSITY] = seen['research'][contract.UNIVERSITY]
                self.assertEqual(expect, seen)

    def test_university_native_and_gaian_painted_locations_are_separate(self):
        for _, points, _ in self.cases.values():
            last = points[-1]['state']
            view = last['capital_guard_presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual(view['elements']['gaia-city']['bounds'], [488, 331, 569, 342])
            self.assertEqual(view['elements']['mission-year']['label'], 'MISSION YEAR 2104')
            city = last['native_entity_locations']['bases']['base:player:3:12:8:0']
            self.assertEqual(city['tile'], [12, 8])
            self.assertFalse(city['visibility_mask'] & 2)
            self.assertEqual(last['unit_designs']['city_queues'][2],
                             {'base_slot': 2, 'owner': 3, 'tile': [12, 8], 'project': 0, 'minerals': 8, 'waiting': []})

    def test_rejects_extra_input_and_altered_university_proposal(self):
        fixture, points, trace = self.cases[True]
        with self.assertRaisesRegex(ProtocolError, 'source fingerprint'):
            contract.normalize(points, fixture, trace['events'], dict(trace['source'], loaded_sha256='0' * 64))
        events = deepcopy(trace['events'])
        proposal = next(row for row in events if row.get('owner') == 3 and row['kind'] == 'proposal-entry')
        proposal['components']['weapon'] = 1
        with self.assertRaisesRegex(ProtocolError, 'design consideration differs'):
            contract.normalize(points, fixture, events, trace['source'])

    def test_rejects_change_in_another_faction_or_original_event(self):
        fixture, points, trace = self.cases[True]
        changed = deepcopy(points)
        changed[-1]['state']['research']['player:4']['accumulated'] += 1
        with self.assertRaisesRegex(ProtocolError, 'unrelated all-player state'):
            contract.check_prefix(changed, trace['events'], self.previous, fixture)
        events = deepcopy(trace['events'])
        first_morgan = next(row for row in events if row.get('owner') == 4)
        first_morgan['technologies'].append(3)
        with self.assertRaisesRegex(ProtocolError, 'unrelated native design or production chronology'):
            contract.check_prefix(points, events, self.previous, fixture)


if __name__ == '__main__':
    unittest.main()
