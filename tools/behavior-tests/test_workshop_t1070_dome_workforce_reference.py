"""Check the real original TRACE1070 worker relocation at zero mineral surplus."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry
from protocol import fingerprint

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t1070-dome-workforce'
PRIOR = 'workshop-t1070-dome-queue'
PHASES = ('workforce-before', 'worker-released', 'worker-assigned')
VIEWPORT = [1024, 768]


def load(slug):
    cases = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    record = read_json(path)
    return cases['cases'][0], record, validate_observations(record, cases)[slug], sha256(path.read_bytes()).hexdigest()


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT1070DomeWorkforceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.points = {point['id']: point for point in cls.output['trace']}
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_original_queue_prefix(self):
        _, old_archive, old, digest = load(PRIOR)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, 'cd6a8691aa96a0f6fc5e71ebf9ac0affcf3cd6bbfca4f6dbf68397d5ecbaf59a')
        self.assertEqual(self.archive['reference']['executable_sha256'], old_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['queue_archive_sha256'])
        self.assertEqual(self.output['load'], old['load'])
        self.assertEqual(self.output['isolation'], old['isolation'])
        self.assertEqual(self.output['replayed_queue_checkpoints'], [point['id'] for point in old['trace'][:5]])
        self.assertEqual(tuple(self.points), PHASES)
        baseline = self.points['workforce-before']
        self.assertEqual(self.worlds[baseline['world']], old['worlds'][old['trace'][4]['world']])

    def test_only_capital_workforce_varies_across_complete_original_worlds(self):
        start, released, final = (self.points[key] for key in PHASES)
        original = self.worlds[start['world']]
        self.assertEqual(set(self.worlds), {point['world'] for point in self.points.values()})
        self.assertEqual([row['id'] for row in original['native']['players']], list(range(1, 8)))
        self.assertEqual(len(original['native']['units']), 1661)
        for point, mask, workers, doctors in zip((start, released, final), (8191, 8189, 73725),
                                                 (12, 11, 12), (2, 3, 2), strict=True):
            world = self.worlds[point['world']]
            expected = {**start['capital'], 'worked_mask': mask, 'workers': workers,
                        'specialists': doctors, 'doctor_codes': [1] * doctors}
            self.assertEqual(point['capital'], expected)
            self.assertEqual(fingerprint(world), point['world'])
            self.assertEqual(world, {**original, 'native': {**original['native'], 'bases': [
                expected if row['runtime_id'] == 38 else row for row in original['native']['bases']]}})
            self.assertEqual(point['all_faction_energy'], start['all_faction_energy'])

    def test_actual_release_and_assignment_retain_project_and_zero_minerals(self):
        self.assertEqual(self.output['outcome'], {'native_city_slot': 38, 'tile': [0, 38], 'released_tile': [1, 37],
                                                  'assigned_tile': [1, 41], 'active_project': -25,
                                                  'mineral_surplus_after_assignment': 0, 'minerals_stored_after_assignment': 0,
                                                  'observed_turn': 1071, 'ordinary_turn_advances': 0})
        for row, intake, surplus, psych, growth in zip(self.points.values(), (42, 39, 42), (14, 11, 14),
                                                       (4, 6, 4), (4, 5, 4), strict=True):
            self.assertEqual((row['native_turn'], row['modal']), (1071, 0))
            self.assertEqual(row['queue'], {'base_slot': 38, 'owner': 1, 'tile': [0, 38],
                                            'project': -25, 'waiting': [], 'minerals': 0})
            self.assertEqual(row['native_resources']['mineral_intake'], 2)
            self.assertEqual(row['native_resources']['mineral_surplus'], 0)
            self.assertEqual(row['native_resources']['minerals_stored'], 0)
            self.assertEqual(row['native_resources']['nutrient_intake'], intake)
            self.assertEqual(row['native_resources']['nutrient_surplus'], surplus)
            self.assertEqual(row['native_resources']['psych_total'], psych)
            self.assertEqual(row['painted_workforce_resources'], {'nutrient_intake': intake, 'nutrient_surplus': surplus,
                                                                 'psych_output': psych, 'growth_turns': growth})
            self.assertEqual(row['painted_production']['estimate_text'], 'No Minerals')

    def test_actual_resource_markers_and_doctor_portraits(self):
        start, released, assigned = (self.points[key] for key in PHASES)
        for row, expected in ((start, [[617, 628, 646, 676], [646, 628, 684, 676]]),
                              (released, [[588, 628, 617, 676], [617, 628, 646, 676], [646, 628, 684, 676]]),
                              (assigned, [[617, 628, 646, 676], [646, 628, 684, 676]])):
            self.assertEqual([entry['bounds'] for entry in elements(row).values() if entry['label'] == 'Doctor'], expected)
        self.assertEqual(elements(start)['tile-1-resource-marker']['bounds'], [553, 160, 580, 187])
        self.assertNotIn('tile-1-resource-marker', elements(released))
        self.assertNotIn('tile-16-resource-marker', elements(released))
        self.assertEqual(elements(assigned)['tile-16-resource-marker']['bounds'], [553, 256, 580, 283])
        for row, bit, tile, spot in ((start, 1, [1, 37], [560, 173]), (released, 16, [1, 41], [560, 269])):
            self.assertEqual(row['input'], {'control': 'resource-map', 'click_viewport_point': spot,
                                            'tile_xy': tile, 'mask_bit': bit})
            work = row['radius'][bit]
            self.assertEqual((work['tile_xy'], work['tile_viewport_point'], work['other_working_city']), (tile, spot, None))
        self.assertEqual([(point['radius'][1]['worked'], point['radius'][16]['worked']) for point in self.points.values()],
                         [(True, False), (False, False), (False, True)])

    def test_native_city_radius_and_physical_geometry_use_distinct_spaces(self):
        for row in self.points.values():
            self.assertEqual([tile['mask_bit'] for tile in row['radius']], list(range(21)))
            self.assertEqual(len({tuple(tile['tile_xy']) for tile in row['radius']}), 21)
            self.assertEqual([tile['mask_bit'] for tile in row['radius'] if tile['other_working_city'] == 39], [14, 15])
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        for tile in ([1, 37], [1, 41]):
            self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == tile
                                for kind, _, _, _, space, value in geometry))

        source = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as work:
            directory = Path(work)
            archive = directory / 'state_trace' / 'observations' / source.name
            archive.parent.mkdir(parents=True)
            archive.symlink_to(source.resolve())
            indexed = list(locations(directory, ('rectangle', 'point')))
        references = {r['pointer']: r for r in indexed}
        clicks = [r for r in indexed if r['kind'] == 'point' and r['pointer'].endswith('/click_viewport_point')]
        self.assertEqual((len(clicks), len({r['pointer'] for r in clicks})), (5, 5))
        work_clicks = [r for r in clicks if 'target_tile_pointer' in r]
        self.assertEqual([r['point'] for r in work_clicks], [[560, 173], [560, 269]])
        self.assertEqual([references[r['target_tile_pointer']]['point'] for r in work_clicks], [[1, 37], [1, 41]])


if __name__ == '__main__':
    unittest.main()
