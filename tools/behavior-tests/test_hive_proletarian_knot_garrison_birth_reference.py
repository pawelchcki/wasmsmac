"""Asset-free checks for the original late Hive production allocator witness."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, map_tile, physical_bounds


OBSERVATION = (Path(__file__).with_name('state_trace') / 'original-campaign-observations'
               / 'hive-proletarian-knot-original-garrison-birth.json')


class HiveProletarianKnotGarrisonBirthTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.events = self.trace['original_hardware_events']
        self.points = {sample['stage']: sample for sample in self.trace['samples']}
        self.frames = {frame['checkpoint']: frame for frame in self.trace['human_measured_geometry']}

    def test_paired_allocator_returns_the_born_city_actor(self):
        enter, requested, returned, _, selection, commit, installed, done = self.events[:8]
        self.assertEqual([event['kind'] for event in self.events[:8]], [
            'production-entry', 'allocator-entry', 'allocator-return', 'selection-entry',
            'selection-return', 'commit-entry', 'commit-return', 'production-return',
        ])
        self.assertEqual(len(self.events), 20)
        for event in self.events:
            self.assertEqual((event['turn'], event['city_slot'], event['owner'], event['x'], event['y']),
                             (1011, 7, 2, 31, 1))
        self.assertEqual((enter['project_id'], enter['minerals']), (131, 1665))
        self.assertEqual((requested['requested_design'], requested['requested_owner'], requested['requested_tile']),
                         (131, 2, [31, 1]))
        self.assertEqual((requested['unit_count'], returned['unit_count'], returned['result']), (777, 778, 777))
        target = self.trace['target']
        self.assertEqual(returned['actor'], {'slot': 777, 'owner': 2, 'design': 131, 'tile': [31, 1],
                                            'home': 7, 'order': 0, 'spent': 0})
        self.assertEqual(done['actor'], returned['actor'])
        self.assertEqual(target['allocated_actor'], returned['actor'])
        self.assertEqual(target['runtime_identity_observed_through'], 'production-return')
        self.assertTrue(target['later_slot_readback_is_separate'])
        self.assertEqual(requested['result_design'], returned['result_design'])
        self.assertEqual(returned['result_design'], target['completed_recipe'])
        self.assertEqual(target['completed_recipe'], {
            'slot': 131, 'name': 'ECM Stasis Garrison', 'chassis': 0, 'weapon': 1, 'armor': 8, 'reactor': 4,
            'capacity': 0, 'cost': 6, 'abilities': 262656, 'obsolete': 0, 'flags': 5, 'prototyped': True,
        })
        self.assertEqual(selection['selected'], commit['selected'])
        self.assertEqual(selection['selected'], -69)
        self.assertEqual((installed['project_id'], done['project_id'], done['minerals']), (-69, -69, 1744))
        self.assertEqual([event['project_id'] for event in self.events[8:] if event['kind'] == 'commit-return'],
                         [-69, 131, -69])

    def test_full_replay_receipts_and_uninterrupted_scope(self):
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '8e845959dfb6aed3bdaddb6ad8f5e3d8a3bf2a1b8d487ecdf0fa4e0054cb7860')
        source = self.trace['provenance']
        self.assertEqual(source['original_save_bytes'], 268148)
        self.assertEqual(source['original_save_sha256'], 'b93b80c1ea3c1b2077551e5bb7fa88eb42bf3b4ebc22c8122bdcc4d9d6ff9bef')
        self.assertTrue(all(digest(v) for key, v in source.items() if key.endswith('_sha256')))
        self.assertEqual((self.trace['repeat'], self.trace['ordinary_turn_inputs_per_replay'],
                          self.trace['save_inputs_per_replay']), (2, 1, 0))
        self.assertEqual(len(self.trace['private_receipts']), 2)
        self.assertTrue(all(digest(v) for run in self.trace['private_receipts'] for v in run.values()))
        self.assertEqual(len(self.points), 6)
        for sample in self.points.values():
            self.assertEqual(sample['different_full_world_sections'], [])
            self.assertEqual(set(sample['equal_full_world_sections']), {'native', 'all_faction_diplomacy',
                             'queues', 'prototype_registry', 'world_tiles', 'entity_locations', 'active_selection'})
            self.assertEqual(sample['world_counts']['factions'], 7)
        before, after = self.points['my3111-before'], self.points['MY3112']
        self.assertEqual((before['queue']['project'], before['queue']['minerals'], before['d131_local_count']),
                         (131, 1665, 27))
        self.assertEqual((after['queue']['project'], after['queue']['minerals'], after['d131_local_count']),
                         (-69, 1744, 28))
        self.assertEqual((after['sampled_slot_777']['x'], after['sampled_slot_777']['y']), (17, 1))
        initial, settled = self.trace['compared_uninterrupted_original']
        for entry in initial['replays']:
            self.assertEqual(entry['different_diplomacy_fields'], ['peer_slot'])
        for entry in settled['replays']:
            self.assertEqual(entry['equal_native_sections'], ['turn', 'map', 'players', 'bases'])
            self.assertEqual(entry['equal_world_sections'], ['all_faction_diplomacy', 'queues',
                                                            'prototype_registry', 'active_selection'])
        self.assertEqual([world['stage'] for world in self.trace['native_location_worlds']], list(self.points))
        for world in self.trace['native_location_worlds']:
            sample = self.points[world['stage']]
            self.assertEqual(world['native_receipts'], sample['native_receipts'])
            for field, count in (('units', 'actors'), ('bases', 'cities')):
                self.assertEqual(len(world[field]), sample['world_counts'][count])
                self.assertEqual(len({row['native_slot'] for row in world[field]}), len(world[field]))
                self.assertTrue(all(map_tile(row['tile']) and 0 <= row['owner'] <= 7 for row in world[field]))
        for world in self.trace['settled_turns']:
            self.assertEqual([p['owner_slot'] for p in world['all_factions']], list(range(1, 8)))
            self.assertEqual(sum(p['unit_count'] for p in world['all_factions']) + world['neutral_unit_count'],
                             world['world_counts']['actors'])
            self.assertEqual(sum(len(p['cities']) for p in world['all_factions']), 40)
            self.assertTrue(all(map_tile(city['tile']) for p in world['all_factions'] for city in p['cities']))

    def test_click_receipts_and_native_location_index(self):
        viewport = self.trace['provenance']['viewport']
        for phase, frame in self.frames.items():
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(e['bounds'], viewport)
                                for e in frame['observed_elements'] if 'bounds' in e), phase)
        for action in self.trace['actual_inputs']:
            frame = self.frames[action['stage']]
            self.assertEqual(action['frame_sha256'], frame['viewport_frame_sha256'])
            pressed, = [e for e in frame['observed_elements'] if e['id'] == action['element']]
            self.assertEqual(action['bounds'], pressed['bounds'])
            self.assertTrue(contains(pressed['bounds'], action['point']))
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            rows = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'notice-1012-1' and row.get('point') == [31, 1]
                            and row.get('label') == 'Hive ECM Stasis Garrison slot 777' for row in rows))
        self.assertTrue(any(row['checkpoint'] == 'my3111-before' and row.get('bounds') == [839, 579, 957, 589]
                            and row.get('viewport_size') == viewport for row in rows))

        by_pointer = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(clicks), 5)
        for row, original in zip(clicks, self.trace['actual_inputs'], strict=True):
            control = by_pointer[row['control_pointer']]
            self.assertEqual((row['space'], row['point'], control['bounds']),
                             (VIEWPORT_SPACE, original['point'], original['bounds']))
            self.assertEqual(row['viewport_sha256'], control['viewport_sha256'])
        native = [row for row in rows if row['pointer'].startswith('/native_location_worlds/')]
        self.assertEqual(Counter(row['checkpoint'] for row in native),
                         {stage: point['world_counts']['actors'] + point['world_counts']['cities']
                          for stage, point in self.points.items()})
        self.assertTrue(all(row['space'] == MAP_TILE and row['source_receipt_sha256'] ==
                            self.points[row['checkpoint']]['native_receipts'][0] for row in native))
        for event_index in (2, 7):
            row = by_pointer[f'/original_hardware_events/{event_index}/actor/tile']
            self.assertEqual((row['space'], row['point'], row['home_base_id'], row['native_design_id']),
                             (MAP_TILE, [31, 1], 7, 131))
            self.assertEqual(row['actor'], {'kind': 'unit', 'owner_slot': 2, 'native_slot': 777})
