"""Asset-free verification for the original stock Classic three-round opening."""

from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256


UI = Path(__file__).with_name('ui')
CASE = UI / 'cases/classic-opponent-opening.json'
OBSERVATION = UI / 'observations/smac-gog-classic-opponent-opening.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
SIZE = [1024, 768]
YEARS = [2101, 2102, 2103, 2104]
TURN = [783, 572, 1016, 595]
YES = [272, 362, 749, 382]
OK = [272, 392, 749, 412]


def states(run):
    return [point['state'] for point in run['checkpoints']]


def site(row):
    return row['x'], row['y']


def city_for(world, owner):
    city, = (row for row in world['bases'] if row['owner'] == owner)
    return city


class ClassicOpponentOpeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = cls.output['trace']
        cls.phases = {row['id']: row['geometry'] for row in cls.trace}

    def test_original_turn_warning_focus_and_actual_input_locations(self):
        self.assertEqual(len(self.trace), 10)
        self.assertEqual((self.output['ordinary_turns'], self.output['save_inputs']), (3, 0))
        for year in YEARS[:-1]:
            opened = self.phases[f'my{year}-turn-complete']
            focused = self.phases[f'my{year}-yes-focused']
            self.assertEqual((opened['year'], opened['view']), (year, 'turn-warning'))
            self.assertEqual([row['label'] for row in opened['choices'] if row['selected']], ['CANCEL.'])
            self.assertEqual([row['label'] for row in focused['choices'] if row['selected']], ['YES, END THE TURN.'])
            self.assertEqual(self.phases[f'my{year + 1}-map']['campaign_year']['label'], f'MISSION YEAR {year + 1}')
        for event, previous, following in zip(self.output['actual_inputs'], self.trace[:-1], self.trace[1:], strict=True):
            self.assertEqual((event['from'], event['to']), (previous['id'], following['id']))
            geometry = previous['geometry']
            label = event['label']
            if label == 'TURN COMPLETE':
                self.assertEqual(event['bounds'], TURN)
                self.assertEqual(event['bounds'], geometry['turn_complete']['bounds'])
            elif label == 'YES, END THE TURN.':
                self.assertEqual(event['bounds'], YES)
                self.assertEqual(event['bounds'], geometry['choices'][1]['bounds'])
            else:
                self.assertEqual(label, 'OK')
                self.assertEqual(event['bounds'], OK)
                self.assertEqual(event['bounds'], geometry['ok']['bounds'])
            self.assertTrue(physical_bounds(event['bounds'], SIZE))
            self.assertTrue(contains(event['bounds'], event['input_viewport_point']))

    def test_all_seven_rosters_and_location_fields_in_each_world(self):
        self.assertEqual(self.output['native_scope'], {
            'faction_slots': list(range(1, 8)), 'sampled_tile_count': 3200, 'map_dimensions': [80, 80],
            'item_and_landmark_fields': True, 'rosters_include_neutral_actors': True,
        })
        first, second = self.output['original_world_runs']
        self.assertEqual([first['run'], second['run']], [1, 2])
        self.assertNotEqual(first['checkpoints'], second['checkpoints'])
        for run, counts, gaia_tile in ((first, [7, 8, 8, 8], (61, 57)), (second, [8, 11, 12, 12], (77, 43))):
            self.assertEqual([row['year'] for row in run['checkpoints']], YEARS)
            worlds = states(run)
            self.assertEqual([len(world['units']) for world in worlds], counts)
            self.assertEqual([len(world['bases']) for world in worlds], [7, 7, 7, 7])
            self.assertEqual([city_for(world, 1)['minerals'] for world in worlds], [12, 14, 16, 18])
            self.assertEqual([city_for(world, 1)['project'] for world in worlds], [1, 1, 1, 1])
            for world in worlds:
                self.assertEqual([row['slot'] for row in world['factions']], list(range(1, 8)))
                self.assertTrue(digest(world['tile_sample_sha256']))
                human, = (row for row in world['units'] if row['owner'] == 1)
                self.assertEqual((site(human), site(city_for(world, 1))), (gaia_tile, gaia_tile))
                for faction in world['factions']:
                    for group, slots in (('bases', 'base_slots'), ('units', 'unit_slots')):
                        self.assertEqual(faction[slots], [actor['slot'] for actor in world[group]
                                                          if actor['owner'] == faction['slot']])
                self.assertEqual(world['neutral_unit_slots'], [row['slot'] for row in world['units'] if row['owner'] == 0])
                for actor in world['units'] + world['bases']:
                    x, y = site(actor)
                    self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
                    self.assertEqual(actor['tile_offset_bytes'], 44 * (40 * y + x // 2))
                self.assertEqual([(city['owner'], site(city)) for city in world['bases']],
                                 [(city['owner'], site(city)) for city in worlds[0]['bases']])

    def test_shared_production_choices_and_distinct_rival_actors(self):
        changes = self.output['matched_rival_project_changes']
        self.assertEqual([(row['from_year'], row['to_year']) for row in changes], list(zip(YEARS[:-1], YEARS[1:])))
        choices = [[(row['owner'], row['from_design'], row['to_design']) for row in change['projects']]
                   for change in changes]
        self.assertEqual(choices, [[(owner, 2, 0) for owner in range(2, 8)], [(4, 0, 256), (5, 0, 320)], []])
        for run in self.output['original_world_runs']:
            worlds = states(run)
            for owner in range(2, 8):
                self.assertEqual((city_for(worlds[0], owner)['project'], city_for(worlds[1], owner)['project']), (2, 0))
                self.assertEqual(city_for(worlds[0], owner)['minerals'], 6)
                self.assertIn(city_for(worlds[1], owner)['minerals'], (8, 9))
            self.assertEqual([city_for(worlds[2], owner)['project_design'] for owner in (4, 5)],
                             ['Synthmetal Sentinels', 'Scout Rover'])
        first, second = [states(run) for run in self.output['original_world_runs']]
        for worlds, expected in ((first, list(range(2, 7))), (second, list(range(2, 8)))):
            moved = []
            for initial in worlds[0]['units']:
                if initial['owner'] < 2:
                    continue
                next_actor, = (row for row in worlds[1]['units'] if (row['owner'], row['prototype'])
                               == (initial['owner'], initial['prototype']))
                if site(next_actor) != site(initial):
                    moved.append(initial['owner'])
            self.assertEqual(moved, expected)
        self.assertEqual([city_for(first[2], 7)['project'], city_for(second[2], 7)['project']], [0, 2])
        self.assertEqual([city_for(first[3], 4)['minerals'], city_for(second[3], 4)['minerals']], [14, 26])
        self.assertEqual([(row['owner'], row['name'], row['home'], site(row)) for row in second[1]['units'] if row['owner'] in (4, 7) and row['prototype'] in (7, 11)],
                         [(4, 'Alien Artifact', -1, (69, 17)), (7, 'Unity Rover', -1, (8, 36))])

    def test_frozen_original_receipts_tie_settled_world_to_the_preapproval_frames(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], reference['executable_sha256'], reference['engine_version']),
                         (2, CLASSIC_SHA256, 'wine-11.20'))
        self.assertEqual(self.output['source_landing_sha256'], sha256(LANDING.read_bytes()).hexdigest())
        self.assertFalse(reference['whole_world_equality_across_independent_starts'])
        self.assertTrue(self.output['checked_native_world_at_warning_and_yes_focus_matches_same_year_map'])
        for run, receipt in zip(self.output['original_world_runs'], reference['independent_capture_receipts'], strict=True):
            self.assertTrue(digest(receipt['original_capture_sha256']))
            for field in ('frame_sha256_by_stage', 'native_world_sha256_by_stage'):
                self.assertEqual(set(receipt[field]), set(self.phases))
                self.assertTrue(all(digest(value) for value in receipt[field].values()))
            source = receipt['native_world_sha256_by_stage']
            for point in run['checkpoints']:
                key = point['id']
                self.assertEqual(sha256((json.dumps(point['state'], indent=2) + '\n').encode()).hexdigest(), source[key])
                if point['year'] != 2104:
                    self.assertEqual(source[key], source[f"my{point['year']}-turn-complete"])
                    self.assertEqual(source[key], source[f"my{point['year']}-yes-focused"])

    def test_indexed_native_actor_points_and_measured_pointer(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / 'ui' / 'observations' / OBSERVATION.name
            destination.parent.mkdir(parents=True)
            copyfile(OBSERVATION, destination)
            found = list(locations(root, ('rectangle', 'point')))
        self.assertTrue(any(row['space'] == MAP_TILE and row['checkpoint'] == 'my2102-map' and row.get('point') == [8, 36]
                            and row['actor']['owner_slot'] == 7 and row['actor']['kind'] == 'unit' for row in found))
        self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row.get('point') == [510, 402]
                            and row['viewport_size'] == SIZE and row['label'] == 'OK' for row in found))
        receipts = self.record['reference']['independent_capture_receipts']
        inputs = [row for row in found if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE]
        self.assertEqual(len(inputs), 9)
        for row in inputs:
            self.assertIn('control_pointer', row)
            self.assertEqual(row['viewport_sha256'], receipts[0]['frame_sha256_by_stage'][row['checkpoint']])
            self.assertEqual(row['repeat_viewport_sha256'], receipts[1]['frame_sha256_by_stage'][row['checkpoint']])
        native = [row for row in found if row['space'] == MAP_TILE]
        self.assertEqual(len(native), 130)
        self.assertEqual({row['original_run'] for row in native}, {1, 2})
        for row in native:
            receipt = receipts[row['original_run'] - 1]
            self.assertEqual(row['source_receipt_sha256'], receipt['native_world_sha256_by_stage'][row['checkpoint']])
