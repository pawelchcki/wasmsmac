"""Asset-free checks for the original Peacekeeper Formers choice and rollover."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_peacekeeper_formers_contract as contract
from state_trace import ai_spartan_expansion_contract as census


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-peacekeeper-formers.json'
STOCK_CASES = contract.DIRECTORY / 'cases/ai-rival-expansion-stock.json'
SENSOR_RECORD = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-peacekeeper-sensor.json'
SENSOR_CASES = contract.DIRECTORY / 'cases/ai-peacekeeper-sensor.json'


def read_worlds(reference, cases):
    suite, record = read_json(cases), read_json(reference)
    case, = suite['cases']
    points = validate_observations(record, suite)[case['id']]['checkpoints']
    return record, {point['id']: point['state'] for point in points}


class OriginalPeacekeeperFormersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.prior, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['peacekeeper_formers']
        cls.events = cls.result['events']

    def test_repeat_pair_matches_the_archived_stock_worlds(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], metadata['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(metadata[key], self.prior['reference'][key])
        for name in ('year-2114', 'year-2115'):
            observed = self.states[name]
            self.assertEqual({key: observed[key] for key in contract.WORLD_KEYS}, self.stock[name])
        self.assertEqual([len(world['units']) for world in self.worlds], [9, 9, 9, 10])

    def test_first_original_formers_choice_observes_current_technology_and_forwards_result(self):
        decisions = [row for row in self.events if row['turn'] == 10 and row['kind'] == 'selection-return']
        self.assertEqual([(row['project_id'], row['selected'], row['minerals'], row['owns_centauri_ecology'])
                          for row in decisions], [(0, 0, 15, False), (0, 1, 15, True), (1, 1, 15, True)])
        queued = [row for row in self.events if row['turn'] == 10 and row['kind'] == 'queue-return']
        self.assertEqual([row['project_id'] for row in queued], [0, 1, 1])
        self.assertEqual([6 in world['research']['player:7']['owned_tech_ids'] for world in self.worlds],
                         [False, True, True, True])

    def test_original_production_debits_twenty_builds_and_queues_colony_pod(self):
        relevant = [row for row in self.events if row['kind'] == 'mineral-compare']
        self.assertEqual([(row['turn'], row['project_id'], row['minerals'], row['required']) for row in relevant],
                         [(10, 0, 15, 30), (11, 1, 16, 20), (12, 1, 18, 20), (13, 1, 19, 20), (14, 1, 20, 20)])
        debit = next(i for i, row in enumerate(self.events) if row['kind'] == 'mineral-debit')
        entry, created, retained = self.events[debit+1:debit+4]
        self.assertEqual((entry['kind'], entry['minerals'], entry['requested_tile']), ('allocation-entry', 0, [14, 60]))
        self.assertEqual((created['actor']['slot'], created['actor']['home'], created['unit_count']), (9, 6, 10))
        self.assertEqual((retained['kind'], retained['project_id'], retained['minerals']), ('selection-entry', 1, 0))
        after = [row for row in self.events if row['turn'] == 14 and row['kind'] == 'queue-return'][-1]
        self.assertEqual((after['project_id'], after['minerals']), (0, 0))

    def test_actual_coordinate_writes_precede_the_first_settled_formers_destination(self):
        self.assertEqual(len(self.events), 77)
        self.assertEqual(contract.normalize(self.worlds, self.events), self.result)
        action = self.events[-10:]
        self.assertEqual([row['coordinate_phase'] for row in action[1:-1]], ['lift-x', 'lift-y', 'drop-x', 'drop-y'] * 2)
        self.assertEqual([(row['actor']['x'], row['actor']['y']) for row in action],
                         [(14, 60), (-1, 60), (-1, -1), (-2, -1), (-2, -2),
                          (-1, -2), (-1, -1), (14, -1), (14, 58), (14, 58)])
        self.assertEqual((action[-1]['actor']['spent'], action[-1]['actor']['order']), (3, 24))
        _, later = read_worlds(SENSOR_RECORD, SENSOR_CASES)
        later_actor, = [a for a in later['year-2118']['units'] if a['id'] == contract.ACTOR]
        self.assertEqual((later_actor['owner'], later_actor['prototype_id'], later_actor['native_slot']), ('player:7', 1, 9))

    def test_native_locations_and_sampled_gaian_viewport(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            rows = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in rows}
            self.assertEqual(len(index), 1600)
            self.assertEqual(set(world['research']), contract.OWNERS)
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            up = world['turn'] >= 14
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 890 if world['turn'] in (10, 14) else 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235 if up else 331, 569, 246 if up else 342],
                'gaian-unit': [48, 642, 94, 651],
            })

    def test_rejects_an_unobserved_project_or_coordinate_write(self):
        for kind in ('allocation-entry', 'unit-coordinate-write'):
            with self.subTest(kind=kind):
                events = deepcopy(self.events)
                event = next(row for row in events if row['kind'] == kind)
                if kind == 'allocation-entry':
                    event['minerals'] = 1
                else:
                    event['actor']['x'] = 17
                with self.assertRaises(ProtocolError):
                    contract.normalize(self.worlds, events)


if __name__ == '__main__':
    unittest.main()
