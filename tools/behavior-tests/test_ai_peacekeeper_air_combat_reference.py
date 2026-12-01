"""Check the distinct original Peacekeeper assessment and committed air combat calls."""

from collections import Counter
import hashlib
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-peacekeeper-air-combat'
PREFIX = ROOT / 'observations/smacx-gog-2.0-ai-peacekeeper-air-sortie.json'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'


class PeacekeeperAirCombatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_load_and_three_frozen_sortie_checkpoints(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['source_save_sha256'])
        prefix_sha = hashlib.sha256(PREFIX.read_bytes()).hexdigest()
        self.assertEqual((metadata['prefix_archive_sha256'], self.fixture['prefix_archive_sha256']),
                         (prefix_sha, prefix_sha))
        prefix = read_json(PREFIX)['observations'][0]['output']
        self.assertEqual(self.output['load'], prefix['load'])
        self.assertEqual(self.output['trace'][:3], prefix['trace'])
        self.assertEqual(self.output['notices'][:3], prefix['notices'])

    def test_nine_assessments_and_only_one_committed_attack(self):
        events = self.output['events']
        self.assertEqual(len(events), 48)
        self.assertEqual(self.output['outcome'], {'assessment_count': 9, 'commit_count': 1,
                                                 'compute_count': 21, 'tracked_compactions': 3})
        indexes = [index for index, row in enumerate(events) if row['kind'] == 'aircraft-fight-entry']
        exits = [index for index, row in enumerate(events) if row['kind'] == 'aircraft-fight-return']
        self.assertEqual(len(indexes), 10)
        self.assertEqual(len(exits), 10)
        self.assertEqual([(events[index]['turn'], events[index]['option']) for index in indexes],
                         [(453, 0)] * 5 + [(454, 0)] * 4 + [(454, 1)])
        self.assertEqual([events[index]['result'] for index in exits], [15, 67, 19, 17, 15, 15, 141, 15, 141, 1])
        for start, finish in zip(indexes[:-1], exits[:-1], strict=True):
            self.assertLess(start + 1, finish)
            self.assertEqual(events[start]['aircraft'], events[finish]['aircraft'])
            self.assertTrue(all(row['kind'] == 'aircraft-battle-compute' and row['inside_fight']
                                for row in events[start + 1:finish]))
        start, finish = indexes[-1], exits[-1]
        entry, left = events[start], events[finish]
        self.assertEqual((entry['active'], entry['aircraft']['slot'], entry['aircraft']['tile'], entry['target_tile']),
                         (7, 45, [19, 57], [19, 59]))
        a, b, damage, removal, compaction = events[start + 1:finish]
        self.assertEqual([row['kind'] for row in (a, b, damage, removal, compaction)],
                         ['aircraft-battle-compute', 'aircraft-battle-compute', 'aircraft-damage-write',
                          'removal-entry', 'removal-return'])
        for compute in (a, b):
            self.assertTrue(compute['inside_fight'])
            self.assertEqual(compute['attacker'], entry['aircraft'])
            self.assertEqual([compute['defender'][key] for key in ('slot', 'owner', 'prototype_id', 'tile', 'damage')],
                             [40, 4, 257, [19, 59], 12])
        self.assertEqual((damage['previous_damage'], damage['aircraft']['damage'], damage['inside_fight']), (0, 1, True))
        self.assertEqual(removal['victim'], dict(a['defender'], damage=26))
        self.assertFalse(removal['aircraft_is_victim'])
        self.assertEqual(compaction['removed_slot'], 40)
        self.assertEqual(compaction['aircraft'], dict(removal['aircraft'], slot=44))
        self.assertEqual((left['result'], left['aircraft']['slot'], left['aircraft']['damage'],
                          left['aircraft']['movement_spent']), (1, 44, 1, 39))

    def test_survival_across_every_earlier_slot_removal(self):
        events = self.output['events']
        pairs = [(events[index], events[index + 1]) for index, row in enumerate(events) if row['kind'] == 'removal-entry']
        self.assertEqual([(entry['victim']['slot'], entry['aircraft']['slot'], leave['aircraft']['slot'])
                          for entry, leave in pairs], [(17, 47, 46), (22, 46, 45), (40, 45, 44)])
        for entry, leave in pairs:
            self.assertEqual(leave['kind'], 'removal-return')
            self.assertFalse(entry['aircraft_is_victim'])
            self.assertEqual((entry['victim']['slot'], entry['unit_count']),
                             (leave['removed_slot'], leave['unit_count'] + 1))
            self.assertEqual(leave['aircraft'], dict(entry['aircraft'], slot=entry['aircraft']['slot'] - 1))
        before, after = self.output['trace'][-2:]
        subject_before, = before['peacekeepers']['aircraft']
        subject_after, = after['peacekeepers']['aircraft']
        self.assertEqual([(r['runtime_id'], r['owner'], r['prototype_id'], r['home_base_id'], r['tile'],
                           r['damage'], r['movement_spent'], r['work']) for r in (subject_before, subject_after)],
                         [(46, 7, 458, 6, [12, 48], 0, 36, 0), (44, 7, 458, 6, [19, 57], 1, 39, 1)])
        primary, = after['primary_aircraft']
        self.assertEqual(primary, {key: value for key, value in dict(subject_after, damage=2).items()
                                   if key != 'home_base_id'})
        self.assertFalse(any((row['owner'], row['prototype_id']) == (4, 257)
                             for row in after['world']['native']['units']))

    def test_all_factions_and_native_battle_tiles_with_measured_controls(self):
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])
            painted = {row['id']: row for row in point['locations']['elements']}
            self.assertEqual(painted['mission-year']['label'], f'MISSION YEAR {point["year"]}')
            self.assertEqual(painted['turn-complete']['bounds'], [783, 572, 1016, 595])
        initial, focused = self.output['notices'][-2:]
        self.assertEqual([(notice['id'], notice['native_turn']) for notice in (initial, focused)],
                         [('spartan-call', 454), ('spartan-call-decline', 454)])
        for notice, choice in ((initial, 'option-0'), (focused, 'option-1')):
            controls = {row['id']: row for row in notice['locations']['elements']}
            self.assertEqual([key for key, row in controls.items() if row.get('selected')], [choice])
            self.assertEqual(controls['option-1']['bounds'], [183, 436, 838, 456])
            self.assertEqual(controls['portrait']['label'], 'Colonel Santiago')
        tiles = Counter()
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and space == MAP_TILE and 'events' in path and path[-1] == 'target_tile':
                tiles[tuple(location)] += 1
        self.assertEqual(tiles, {(1, 53): 4, (19, 57): 1, (37, 53): 1, (4, 76): 1, (19, 59): 3})


if __name__ == '__main__':
    unittest.main()
