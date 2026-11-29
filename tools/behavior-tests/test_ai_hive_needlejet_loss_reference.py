"""Asset-free tests for the original Hive Needlejet's second flight and removal."""

from copy import deepcopy
import hashlib
import re
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_hive_needlejet_loss_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-hive-needlejet-loss.json'


class OriginalHiveNeedlejetLossTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.fixture = case['input']['fixture']
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.before, cls.after = (point['state'] for point in cls.points)
        cls.result = cls.after['needlejet_loss']
        cls.events = cls.result['events']

    def test_repeat_provenance_and_accepted_prefix(self):
        prefix = read_json(contract.PRIOR_RECORD)
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['profile'], contract.PROFILE)
        self.assertEqual(reference['prior_needlejet_sha256'], hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        for key in ('executable_sha256', 'map_sha256', 'hive_source_sha256'):
            self.assertEqual(reference[key], prefix['reference'][key])
        self.assertIsNotNone(re.fullmatch('[a-f0-9]{64}', reference['crash_script_sha256']))
        recorded = prefix['observations'][0]['output']['checkpoints'][-1]['state']
        earlier = {key: value for key, value in recorded.items() if key != 'needlejet_route'}
        self.assertEqual({key: self.before[key] for key in earlier}, earlier)
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events), self.result)

    def test_ten_completed_flight_tiles_have_order_and_movement_spent(self):
        self.assertEqual([row['tile'] for row in self.result['flight']], contract.PATH[1:])
        self.assertEqual([row['movement_spent_thirds'] for row in self.result['flight']], list(range(3, 31, 3)))
        self.assertEqual(len([row for row in self.events if row['kind'] == 'late-air-position-write']), 80)
        self.assertEqual([row['actor']['spent'] for row in self.events if row['kind'] == 'late-air-action-entry'],
                         list(range(0, 30, 3)))

    def test_live_limit_precedes_damage_and_removal_at_the_same_tile(self):
        arrived, comparison, removal, removed, action = self.events[99:104]
        self.assertEqual([row['kind'] for row in (arrived, comparison, removal, removed, action)],
                         ['late-air-position-write', 'late-air-fuel-compare', 'late-air-removal-entry',
                          'late-air-removal-return', 'late-air-action-return'])
        self.assertEqual((comparison['compared_turns'], comparison['chassis_turn_limit']), (2, 2))
        self.assertEqual(comparison['actor'], arrived['actor'])
        self.assertEqual(removal['aircraft'], dict(comparison['actor'], damage=10))
        self.assertEqual((removal['path'], removal['victim_slot'], self.result['loss_tile']), ('plane-crash', 2, [1, 47]))
        self.assertEqual((removal['unit_count'], removed['unit_count'], action['actor'], action['result']), (8, 7, None, 0))

    def test_original_world_positions_and_compacted_identity(self):
        for state in (self.before, self.after):
            self.assertEqual({row['owner'] for row in state['units']}, contract.prior.ROSTER)
            self.assertEqual(len(state['native_entity_locations']['bases']), 7)
            self.assertEqual(set(state['economy']['treasuries']), contract.prior.ROSTER)
        self.assertEqual(self.before['tracked_aircraft_work'], {'unit-slot:2': 1})
        self.assertEqual(self.after['tracked_aircraft_work'], {})
        self.assertEqual(self.before['native_entity_locations']['units']['unit-slot:2']['tile'], [8, 60])
        self.assertEqual(self.after['native_entity_locations']['units']['unit-slot:2']['tile'], [15, 7])
        self.assertEqual((self.after['units'][2]['owner'], self.after['units'][2]['prototype_id']), ('player:3', 2))
        rows = contract.expansion.recover_terrain(self.before['world_tiles']['tiles'], self.after['world_tiles'])
        final = next(row for row in rows if row[1:3] == self.result['loss_tile'])
        self.assertEqual(len(rows), 1600)
        self.assertEqual(final[6], 4)
        self.assertFalse(any([row['x'], row['y']] == [1, 47] for row in self.after['units']))

    def test_measured_hud_scope_contains_no_loss_dialog(self):
        for turn, state in enumerate((self.before, self.after), start=2102):
            viewport = state['presentation']['paint']
            self.assertEqual((viewport['space'], viewport['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({name: row['bounds'] for name, row in viewport['elements'].items()}, contract.PAINT)
            self.assertEqual(viewport['elements']['mission-year']['label'], f'MISSION YEAR {turn}')
            self.assertEqual(state['presentation']['native']['modal_state'], 0)

    def test_contract_rejects_an_altered_native_comparison_or_mislabeled_tile(self):
        for key, value in (('chassis_turn_limit', 3), ('compared_turns', 1)):
            with self.subTest(field=key):
                events = deepcopy(self.events)
                events[100][key] = value
                with self.assertRaisesRegex(ProtocolError, 'fuel-compare'):
                    contract.normalize(self.points, self.fixture, events)
        points = deepcopy(self.points)
        points[1]['state']['native_entity_locations']['units']['unit-slot:2']['tile'] = [1, 47]
        with self.assertRaisesRegex(ProtocolError, 'native entity location'):
            contract.normalize(points, self.fixture, self.events)


if __name__ == '__main__':
    unittest.main()
