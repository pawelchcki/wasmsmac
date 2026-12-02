"""Asset-free verification for the first rival city or bounded original Classic opening."""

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
CASE = UI / 'cases/classic-rival-founding.json'
OBSERVATION = UI / 'observations/smac-gog-classic-rival-founding.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
SIZE = [1024, 768]
TURN = [783, 572, 1016, 595]
YES = [272, 362, 749, 382]
OK = [272, 392, 749, 412]
LIMIT = 15


def site(row):
    return row['x'], row['y']


def rivals_added(before, after):
    old_sites = {site(row) for row in before['bases']}
    return [row for row in after['bases'] if row['owner'] != 1 and site(row) not in old_sites]


def settled(run):
    map_ids = {row['id'] for row in run['trace'] if row['geometry']['view'] == 'map'}
    return [point for point in run['checkpoints'] if point['id'] in map_ids]


class ClassicRivalFoundingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.runs = cls.output['original_runs']

    def test_native_world_points_and_queues_at_every_boundary(self):
        self.assertEqual(self.output['native_scope'], {
            'faction_slots': list(range(1, 8)), 'sampled_tile_count': 3200, 'map_dimensions': [80, 80],
        })
        for run in self.runs:
            for point in run['checkpoints']:
                world = point['state']
                self.assertEqual(world['dimensions'], [80, 80])
                self.assertEqual([row['slot'] for row in world['factions']], list(range(1, 8)))
                self.assertTrue(digest(world['tile_sample_sha256']))
                for faction in world['factions']:
                    for group, slots in (('bases', 'base_slots'), ('units', 'unit_slots')):
                        roster = [actor['slot'] for actor in world[group] if actor['owner'] == faction['slot']]
                        self.assertEqual(faction[slots], roster)
                self.assertEqual(world['neutral_unit_slots'], [row['slot'] for row in world['units'] if row['owner'] == 0])
                for base in world['bases']:
                    self.assertGreaterEqual(base['population'], 1)
                    self.assertLessEqual(len(base['waiting']), 8)
                    self.assertTrue(all(type(item) is int for item in base['waiting']))
                for actor in world['bases'] + world['units']:
                    x, y = site(actor)
                    self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
                    self.assertEqual(actor['tile_offset_bytes'], 44 * (40 * y + x // 2))

    def test_only_the_first_observed_new_site_or_real_turn_limit_ends_each_run(self):
        self.assertEqual((self.output['max_ordinary_turns'], self.output['save_inputs']), (LIMIT, 0))
        for run in self.runs:
            worlds = settled(run)
            self.assertEqual([row['year'] for row in worlds], list(range(2101, 2102 + run['settled_turns'])))
            previous = worlds[0]['state']
            self.assertEqual(len(previous['bases']), 7)
            for row in worlds[1:-1]:
                self.assertEqual(rivals_added(previous, row['state']), [])
                previous = row['state']
            final = worlds[-1]['state']
            if run['outcome'] == 'turn-limit':
                self.assertEqual((run['settled_turns'], rivals_added(previous, final)), (LIMIT, []))
                self.assertEqual(run['first_new_rival_sites'], [])
            elif run['outcome'] == 'first-settled-rival-city':
                self.assertEqual(rivals_added(previous, final), run['first_new_rival_sites'])
                self.assertTrue(run['first_new_rival_sites'])
                self.assertEqual(run['trace'][-1]['id'], worlds[-1]['id'])
            else:
                self.assertEqual(run['outcome'], 'rival-city-in-pending-advance')
                self.assertEqual(rivals_added(final, run['checkpoints'][-1]['state']), run['first_new_rival_sites'])
                self.assertTrue(run['first_new_rival_sites'])

    def test_last_turn_rival_pods_and_home_city_transitions_are_separate_native_variants(self):
        def pods(world):
            return [actor for actor in world['units'] if actor['owner'] in range(2, 8) and actor['prototype'] == 0]

        expected = (
            (5, 4, 'Sparta Command', (18, 30), (17, 29), 44, 321, 16, 3, 2111, 'SOCIAL PSYCH'),
            (7, 6, 'U.N. Headquarters', (12, 32), (14, 32), 38, 2, 18, 6, 2116, 'BIOGENETICS'),
        )
        for run, values in zip(self.runs, expected, strict=True):
            owner, home, city_name, city_tile, pod_tile, stock, next_project, slot, moves, research_year, tech = values
            with self.subTest(run=run['run']):
                self.assertEqual((run['settled_turns'], run['outcome'], len(run['trace'])), (15, 'turn-limit', 52))
                for point in run['checkpoints']:
                    if point['year'] < 2116:
                        self.assertEqual(pods(point['state']), [])
                before, after = [row['state'] for row in settled(run)[-2:]]
                pod, = pods(after)
                self.assertEqual((pod['slot'], pod['owner'], pod['home'], pod['name'], site(pod), pod['order'],
                                  pod['spent'], pod['damage']), (slot, owner, home, 'Colony Pod', pod_tile, 24, moves, 0))
                old_city, new_city = before['bases'][home], after['bases'][home]
                for city in (old_city, new_city):
                    self.assertEqual((city['owner'], city['name'], site(city), city['waiting']),
                                     (owner, city_name, city_tile, []))
                self.assertEqual((old_city['project'], old_city['minerals'], old_city['population']), (0, stock, 2))
                self.assertEqual((new_city['project'], new_city['minerals'], new_city['population']), (next_project, 3, 1))
                self.assertEqual([(city['owner'], site(city)) for city in before['bases']],
                                 [(city['owner'], site(city)) for city in after['bases']])
                award, = (row['geometry'] for row in run['trace'] if row['geometry']['view'] == 'research-breakthrough')
                self.assertEqual((award['year'], award['technology']['label']), (research_year, tech))
                if research_year == 2116:
                    for point in run['checkpoints']:
                        if point['year'] == 2116:
                            self.assertEqual(pods(point['state']), [pod])

    def test_genuine_turn_and_research_controls_are_individually_bound_to_source(self):
        observed_by_run = []
        for run in self.runs:
            positions = set()
            for event, previous, following in zip(run['actual_inputs'], run['trace'][:-1], run['trace'][1:], strict=True):
                self.assertEqual((event['from'], event['to']), (previous['id'], following['id']))
                geometry = previous['geometry']
                label = event['label']
                view = geometry['view']
                if view == 'map':
                    self.assertEqual((label, event['bounds']), ('TURN COMPLETE', TURN))
                    self.assertEqual(event['bounds'], geometry['turn_complete']['bounds'])
                elif label == 'YES, END THE TURN.':
                    self.assertEqual(event['bounds'], YES)
                    self.assertEqual(event['bounds'], geometry['choices'][1]['bounds'])
                    self.assertTrue(following['geometry']['choices'][1]['selected'])
                else:
                    source = geometry[label.lower()]
                    self.assertEqual(event['bounds'], source['bounds'])
                    if view == 'turn-warning':
                        self.assertEqual((label, event['bounds']), ('OK', OK))
                    elif view == 'research-priorities':
                        self.assertEqual(label, 'OK')
                        self.assertEqual([row['discipline'] for row in geometry['choices'] if row['checked']], ['EXPLORE'])
                self.assertTrue(physical_bounds(event['bounds'], SIZE))
                self.assertTrue(contains(event['bounds'], event['input_viewport_point']))
                positions.add((view, label, tuple(event['bounds']), tuple(event['input_viewport_point'])))
            observed_by_run.append(positions)
        shared = {(row['source_view'], row['label'], tuple(row['bounds']), tuple(row['input_viewport_point']))
                  for row in self.output['matched_original_controls']}
        self.assertEqual(shared, observed_by_run[0] & observed_by_run[1])

    def test_native_and_physical_receipts_are_bound_to_independent_original_sources(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], reference['executable_sha256'], reference['engine_version']),
                         (2, CLASSIC_SHA256, 'wine-11.20'))
        self.assertFalse(reference['exact_world_match'])
        self.assertEqual(self.output['source_landing_sha256'], sha256(LANDING.read_bytes()).hexdigest())
        for run, receipt in zip(self.runs, reference['independent_capture_receipts'], strict=True):
            ids = {row['id'] for row in run['trace']}
            self.assertTrue(digest(receipt['original_capture_sha256']))
            for field in ('frame_sha256_by_stage', 'native_world_sha256_by_stage'):
                self.assertEqual(set(receipt[field]), ids)
                self.assertTrue(all(digest(value) for value in receipt[field].values()))
            native = receipt['native_world_sha256_by_stage']
            maps = {row['year']: row['id'] for row in settled(run)}
            for point in run['checkpoints']:
                encoded = (json.dumps(point['state'], indent=2) + '\n').encode()
                self.assertEqual(native[point['id']], sha256(encoded).hexdigest())
            for stage in run['trace']:
                geometry = stage['geometry']
                if geometry['view'] == 'turn-warning':
                    self.assertEqual(native[stage['id']], native[maps[geometry['year']]])

    def test_location_index_includes_native_city_and_original_turn_targets(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / 'ui' / 'observations' / OBSERVATION.name
            destination.parent.mkdir(parents=True)
            copyfile(OBSERVATION, destination)
            found = list(locations(root, ('rectangle', 'point')))
        self.assertTrue(any(row['space'] == MAP_TILE and row['actor']['owner_slot'] == 2
                            and row['actor']['kind'] == 'base' for row in found))
        self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row.get('point') == [510, 402]
                            and row['viewport_size'] == SIZE and row['label'] == 'OK' for row in found))
        rects = {row['pointer']: row for row in found if row['kind'] == 'rectangle'}
        clicks = [row for row in found if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE]
        actors = [row for row in found if row['space'] == MAP_TILE]
        self.assertEqual(len(rects), 972)
        self.assertEqual(len(clicks), 102)
        self.assertEqual(len(actors), 930)
        for click in clicks:
            rect = rects[click['control_pointer']]
            self.assertEqual((click['original_run'], click['checkpoint'], click['viewport_sha256']),
                             (rect['original_run'], rect['checkpoint'], rect['viewport_sha256']))
            self.assertTrue(contains(rect['bounds'], click['point']))
        for row in actors:
            receipt = self.record['reference']['independent_capture_receipts'][row['original_run'] - 1]
            self.assertEqual(row['source_receipt_sha256'], receipt['native_world_sha256_by_stage'][row['checkpoint']])
