"""Check the original Peacekeeper aircraft's continuous outbound and return trace."""

from collections import Counter
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-peacekeeper-air-sortie'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
TILES = [[12, 48], [10, 48], [9, 49], [8, 50], [7, 51], [6, 52], [5, 53], [4, 54]]


class PeacekeeperAirSortieTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_load_and_original_owned_prerequisites(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 451, 'TRACE450.SAV'))
        trace = self.output['trace']
        self.assertEqual([point['year'] for point in trace], self.fixture['years'])
        self.assertTrue(all(trace[0]['comparison_to_primary_campaign']['native_exact'].values()))
        rules = self.output['rules']
        self.assertEqual({row['native_id']: row['name'] for row in rules['technologies']},
                         {39: 'Doctrine: Air Power', 16: 'Superstring Theory',
                          10: 'Fusion Power', 17: 'Advanced Military Algorithms'})
        self.assertEqual(rules['ability'], {'native_flag': 2, 'name': 'Deep Radar',
                                           'required_technology_id': 17, 'required_source_key': 'MilAlg'})
        expected = [(TILES[0], 36, 0, 2), (TILES[-1], 39, 1, 24), (TILES[0], 36, 0, 0)]
        for point, mechanical in zip(trace, expected, strict=True):
            owner = point['peacekeepers']
            self.assertFalse(owner['human'])
            self.assertTrue({39, 16, 10, 17} <= set(owner['owned_tech_ids']))
            self.assertEqual(owner['prototype'], {
                'slot': 458, 'name': 'Chaos Needlejet', 'chassis': 5, 'weapon': 5, 'armor': 0, 'reactor': 2,
                'capacity': 0, 'cost': 3, 'abilities': 2, 'obsolete': 0, 'flags': 5, 'prototyped': True,
            })
            actor, = owner['aircraft']
            self.assertEqual([actor[key] for key in ('runtime_id', 'owner', 'prototype_id', 'home_base_id', 'damage')],
                             [47, 7, 458, 6, 0])
            self.assertEqual(tuple(actor[key] for key in ('tile', 'movement_spent', 'work', 'order_code')), mechanical)
            self.assertEqual(point['base_names']['6'], 'U.N. Headquarters')
            self.assertEqual(point['base_names']['11'], 'U.N. Information Agency')
            queues = {item['base_slot']: item for item in point['world']['queues']}
            self.assertEqual([(queues[slot]['owner'], queues[slot]['tile']) for slot in (6, 11)],
                             [(7, [14, 60]), (7, TILES[0])])

    def test_native_dispatch_and_tile_assignments_out_and_back(self):
        events = self.output['events']
        self.assertEqual(len(events), 156)
        for turn, tiles, dispatch_count, write_count, tallies in (
            (451, TILES, 8, 56, {'lift-x': 14, 'lift-y': 14, 'drop-x': 14, 'drop-y': 14}),
            (452, TILES[::-1], 7, 60, {'lift-x': 15, 'lift-y': 15, 'drop-x': 14, 'drop-y': 14, None: 2}),
        ):
            round_events = [event for event in events if event['turn'] == turn]
            calls = [event for event in round_events if event['kind'].startswith('aircraft-action-')]
            writes = [event for event in round_events if event['kind'] == 'aircraft-coordinate-write']
            self.assertEqual([event['kind'] for event in calls],
                             ['aircraft-action-entry', 'aircraft-action-return'] * dispatch_count)
            self.assertEqual(len(writes), write_count)
            self.assertEqual(Counter(event['write'] for event in writes), tallies)
            self.assertEqual([event['actor']['tile'] for event in writes
                              if event['write'] == 'drop-y' and 'tile' in event['actor']], tiles[1:])
            for event in calls + writes:
                actor = event['actor']
                self.assertEqual([event['active'], actor['slot'], actor['owner'], actor['prototype_id'],
                                  actor['home_base_id'], actor['damage']], [7, 47, 7, 458, 6, 0])
            returned = [event['actor'] for event in calls[1::2]]
            self.assertEqual([actor['tile'] for actor in returned], tiles[1:] + ([tiles[-1]] if turn == 451 else []))
            self.assertEqual((returned[-1]['movement_spent'], returned[-1]['work'], returned[-1]['order']),
                             (39, 1, 24) if turn == 451 else (36, 0, 0))
        self.assertEqual([row['dispatch_count'] for row in self.output['sorties']], [8, 7])
        self.assertEqual([row['coordinate_writes'] for row in self.output['sorties']], [56, 60])
        self.assertEqual([row['completed_tiles'] for row in self.output['sorties']],
                         [[{'tile': tile} for tile in TILES[1:]], [{'tile': tile} for tile in TILES[-2::-1]]])

    def test_battle_calculations_preserve_original_actor_identity(self):
        computed = [event for event in self.output['events'] if event['kind'] == 'aircraft-battle-compute']
        self.assertEqual([row['battle_compute_count'] for row in self.output['sorties']], [10, 0])
        self.assertEqual(len(computed), 10)
        self.assertEqual({(event['turn'], event['active'], event['attacker']['slot'],
                           event['attacker']['owner'], event['attacker']['prototype_id']) for event in computed},
                         {(451, 7, 47, 7, 458)})
        defenders = Counter((event['defender']['owner'], event['defender']['slot'], event['defender']['prototype_id'],
                             tuple(event['defender']['tile'])) for event in computed)
        self.assertEqual(defenders, {(4, 40, 268, (1, 53)): 4, (4, 70, 6, (2, 54)): 6})

    def test_measured_original_map_and_contact_focus(self):
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
            painted = {row['id']: row for row in point['locations']['elements']}
            self.assertEqual(painted['mission-year']['label'], f'MISSION YEAR {point["year"]}')
            self.assertEqual(painted['turn-complete']['bounds'], [783, 572, 1016, 595])
        project, contact, decline = self.output['notices']
        self.assertEqual([(row['id'], row['native_turn']) for row in (project, contact, decline)],
                         [('hive-project-notice', 451), ('hive-call', 452), ('hive-call-decline', 452)])
        self.assertIn('THE HUMAN GENOME PROJECT', project['locations']['elements'][3]['label'])
        for record, selected in ((contact, 'option-0'), (decline, 'option-1')):
            controls = {row['id']: row for row in record['locations']['elements']}
            self.assertEqual([name for name, row in controls.items() if row.get('selected')], [selected])
            self.assertEqual(controls['option-1']['label'], 'NO, CLOSE THE CHANNEL.')
            self.assertEqual(controls['option-1']['bounds'], [183, 436, 838, 456])
            self.assertEqual(controls['ok']['bounds'], [183, 488, 838, 508])
        indexed_battle_tiles = set()
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and space == MAP_TILE and 'events' in path and 'defender' in path:
                indexed_battle_tiles.add(tuple(location))
        self.assertEqual(indexed_battle_tiles, {(1, 53), (2, 54)})


if __name__ == '__main__':
    unittest.main()
