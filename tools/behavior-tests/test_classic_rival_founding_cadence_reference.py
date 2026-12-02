"""Asset-free verification for the first observed rival city in stock Classic with private Save cadence."""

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
CASE = UI / 'cases/classic-rival-founding-cadence.json'
OBSERVATION = UI / 'observations/smac-gog-classic-rival-founding-cadence.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
SIZE = [1024, 768]
TURN = [783, 572, 1016, 595]
YES = [272, 362, 749, 382]
OK = [272, 392, 749, 412]
LIMIT = 35


def site(row):
    return row['x'], row['y']


def rivals_added(before, after):
    old_sites = {site(row) for row in before['bases']}
    return [row for row in after['bases'] if row['owner'] != 1 and site(row) not in old_sites]


def settled(run):
    map_ids = {row['id'] for row in run['trace'] if row['geometry']['view'] == 'map'}
    return [point for point in run['checkpoints'] if point['id'] in map_ids]


class ClassicRivalFoundingCadenceTests(unittest.TestCase):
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
        self.assertEqual(self.output['max_ordinary_turns'], LIMIT)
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

    def test_first_native_blessed_saviour_site_and_preceding_believer_pod(self):
        run = self.runs[0]
        self.assertEqual((run['settled_turns'], run['outcome'], len(run['trace'])),
                         (19, 'first-settled-rival-city', 67))
        before, after = [row['state'] for row in settled(run)[-2:]]
        city, = rivals_added(before, after)
        self.assertEqual((city['slot'], city['name'], city['owner'], site(city), city['population'],
                          city['project'], city['waiting'], city['minerals']),
                         (7, 'Blessed Saviour', 6, (66, 34), 1, 384, [], 10))
        self.assertEqual([(row['owner'], site(row)) for row in before['bases']],
                         [(row['owner'], site(row)) for row in after['bases'] if row != city])
        observed = []
        for stage in settled(run):
            same_design = [actor for actor in stage['state']['units'] if (actor['owner'], actor['prototype']) == (6, 0)]
            if same_design:
                observed.append((stage['year'], [(site(actor), actor['home']) for actor in same_design]))
        self.assertEqual(observed, [(2117, [((69, 33), 5)]), (2118, [((68, 34), 5)]), (2119, [((66, 34), 5)])])

    def test_independent_godwinsons_hope_and_preceding_believer_pod(self):
        run = self.runs[1]
        self.assertEqual((run['settled_turns'], run['outcome'], len(run['trace'])),
                         (18, 'first-settled-rival-city', 64))
        before, after = [row['state'] for row in settled(run)[-2:]]
        city, = rivals_added(before, after)
        self.assertEqual((city['slot'], city['name'], city['owner'], site(city), city['population'],
                          city['project'], city['waiting'], city['minerals']),
                         (7, "Godwinson's Hope", 6, (59, 29), 1, 2, [], 10))
        self.assertEqual([(row['owner'], site(row)) for row in before['bases']],
                         [(row['owner'], site(row)) for row in after['bases'] if row != city])
        observed = []
        for stage in settled(run):
            same_design = [actor for actor in stage['state']['units'] if (actor['owner'], actor['prototype']) == (6, 0)]
            if same_design:
                observed.append((stage['year'], [(site(actor), actor['home']) for actor in same_design]))
        self.assertEqual(observed, [(2115, [((63, 27), 5)]), (2116, [((61, 27), 5)]),
                                    (2117, [((59, 27), 5)]), (2118, [((59, 29), 5)])])

    def test_original_save_cadence_has_real_file_receipts_and_no_native_world_delta(self):
        aliases = {10: 'RIVALEGA.SAV', 20: 'RIVALBEE.SAV', 30: 'RIVALCAT.SAV'}
        self.assertTrue(self.output['save_every_tenth_settled_turn'])
        for run, receipt in zip(self.runs, self.record['reference']['independent_capture_receipts'], strict=True):
            native = receipt['native_world_sha256_by_stage']
            stages = {row['id']: row['geometry'] for row in run['trace']}
            prior = None
            for save in run['original_save_receipts']:
                turns, year, alias = save['turns'], save['year'], save['file']
                self.assertEqual((year, alias), (2101 + turns, aliases[turns]))
                self.assertEqual(save['observed_game_relative_path'].casefold(), f'saves/{alias.casefold()}')
                self.assertGreater(save['size'], 4096)
                self.assertTrue(digest(save['sha256']))
                selector = f'my{year}-save-selector'
                typed = save['save_input_from']
                self.assertEqual(stages[typed]['filename']['expected_private_alias'], alias)
                if prior:
                    self.assertEqual(stages[selector]['filename']['label'], prior)
                self.assertEqual(native[selector], native[typed])
                self.assertEqual(native[f'my{year}-after-save'], save['before_native_sha256'])
                self.assertEqual(native[typed], save['before_native_sha256'])
                prior = alias
            self.assertEqual([row['turns'] for row in run['original_save_receipts']],
                             list(range(10, run['settled_turns'], 10)))

    def test_genuine_turn_and_research_controls_are_individually_bound_to_source(self):
        observed_by_run = []
        for run in self.runs:
            positions = set()
            for event, previous, following in zip(run['actual_inputs'], run['trace'][:-1], run['trace'][1:], strict=True):
                self.assertEqual((event['from'], event['to']), (previous['id'], following['id']))
                geometry = previous['geometry']
                label = event['label']
                if 'key' in event:
                    self.assertIn(label, ('Save Game', 'Type original private filename'))
                    continue
                view = geometry['view']
                if view == 'map':
                    self.assertEqual((label, event['bounds']), ('TURN COMPLETE', TURN))
                    self.assertEqual(event['bounds'], geometry['turn_complete']['bounds'])
                elif label == 'YES, END THE TURN.':
                    self.assertEqual(event['bounds'], YES)
                    self.assertEqual(event['bounds'], geometry['choices'][1]['bounds'])
                    self.assertTrue(following['geometry']['choices'][1]['selected'])
                elif label == 'NO, CLOSE THE CHANNEL.':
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
        native = [row for row in found if row['space'] == MAP_TILE]
        self.assertEqual((len(rects), len(clicks), len(native)), (1209, 125, 1212))
        for original in clicks:
            rect = rects[original['control_pointer']]
            self.assertEqual((original['original_run'], original['checkpoint'], original['viewport_sha256']),
                             (rect['original_run'], rect['checkpoint'], rect['viewport_sha256']))
            self.assertTrue(contains(rect['bounds'], original['point']))
        saves = [row for row in clicks if 'original_save_sha256' in row]
        self.assertEqual(len(saves), 2)
        for row, run in zip(saves, self.runs, strict=True):
            receipt, = run['original_save_receipts']
            self.assertEqual(row['original_save_sha256'], receipt['sha256'])
            self.assertEqual(row['original_save_completed_turns'], 10)
        for row in native:
            receipts = self.record['reference']['independent_capture_receipts']
            view = receipts[row['original_run'] - 1]
            self.assertEqual(row['source_receipt_sha256'], view['native_world_sha256_by_stage'][row['checkpoint']])
