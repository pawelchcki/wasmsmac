"""Check the original TRACE950 Condenser order and full-map climate diff."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-condenser'
SOIL = 'workshop-t950-soil-enricher'
PHASES = ('terraform-menu', 'condenser-issued', '956-uhq-power', 'my3057', '957-society-power', 'my3058',
          '958-uhq-power', '958-society-power', 'my3059', '959-uhq-power', '959-society-power', '959-energy-market',
          'my3060', '960-society-power', '960-energy-market', 'condenser-completed')
WORK = ('condenser-issued', 'my3057', 'my3058', 'my3059', 'my3060', 'condenser-completed')
VIEWPORT, SITE = [1024, 768], [5, 37]


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT950CondenserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = reference(SLUG)
        cls.phases = {point['id']: point for point in cls.output['trace']}

    def test_exact_copied_original_preserves_prior_branch_through_menu(self):
        _, soil_archive, soil, digest = reference(SOIL)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], soil_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['soil_archive_sha256'])
        self.assertEqual(self.output['load'], soil['load'])
        self.assertEqual(self.output['replayed_birth_checkpoints'], soil['replayed_birth_checkpoints'])
        self.assertEqual(self.output['replayed_field_checkpoints'], [point['id'] for point in soil['trace'][:8]])
        self.assertEqual(tuple(self.phases), PHASES)
        menu = self.phases['terraform-menu']
        added = {'input', 'terrain_area', 'climate_changes', 'condenser_item_bit_changes'}
        self.assertEqual({key: value for key, value in menu.items() if key not in added},
                         {key: value for key, value in soil['trace'][7].items() if key != 'input'})
        control = elements(menu)['condenser']
        self.assertEqual((control['label'], control['bounds'], control['enabled']),
                         ('CONSTRUCT CONDENSER (6 TURNS)', [140, 261, 491, 281], True))
        self.assertEqual(menu['input'], {'control': 'condenser', 'click_viewport_point': [254, 271]})

    def test_original_work_schedule_city_guard_and_all_faction_positions(self):
        work = [self.phases[name] for name in WORK]
        self.assertEqual([point['native_turn'] for point in work], list(range(956, 962)))
        self.assertEqual([point['painted_work_remaining'] for point in work], [6, 5, 4, 3, 2, None])
        self.assertEqual([(point['worker']['runtime_id'], point['worker']['order_code'], point['worker']['movement_spent'],
                           point['worker']['work']) for point in work],
                         [(395, 16, 3, 4), (384, 16, 3, 8), (382, 16, 3, 12), (379, 16, 3, 16), (378, 16, 3, 20), (378, 0, 3, 0)])
        self.assertEqual([point['oak']['minerals'] for point in work], list(range(3, 9)))
        for point in self.phases.values():
            self.assertEqual([row['id'] for row in point['world']['native']['players']], list(range(1, 8)))
            actor = point['worker']
            self.assertEqual((actor['owner'], actor['prototype_id'], actor['home_base_id'], [actor['x'], actor['y']]),
                             (1, 72, 39, SITE))
            self.assertIn(actor, point['world']['native']['units'])
            self.assertEqual((point['all_faction_energy']['player:1'], point['oak_native_minerals']['mineral_surplus'],
                              point['oak']['project'], point['oak']['waiting']), (0, 1, 72, []))
        self.assertEqual([self.phases[f'{year}-energy-market']['market_deadline_mission_year'] for year in (959, 960)],
                         [3079, 3080])
        pending = self.phases['960-energy-market']
        self.assertEqual([unit for unit in pending['world']['native']['units'] if unit['order_code'] == 16], [pending['worker']])
        self.assertFalse(any(unit['order_code'] == 16 for unit in work[-1]['world']['native']['units']))
        self.assertEqual(self.output['outcome']['ordinary_turn_advances_after_assignment'], 5)

    def test_original_terrain_completion_and_climate_changes(self):
        final = self.phases['condenser-completed']
        for phase in PHASES[:-1]:
            self.assertEqual(self.phases[phase]['climate_changes'], [])
            self.assertEqual(self.phases[phase]['condenser_item_bit_changes'], [])
        expected = {(6, 34): (97, 105), (5, 35): (98, 106), (7, 35): (98, 106), (9, 35): (98, 106),
                    (4, 36): (98, 106), (6, 36): (97, 113), (8, 36): (98, 106), (3, 37): (97, 105),
                    (5, 37): (98, 114), (7, 37): (97, 113), (9, 37): (97, 105), (4, 38): (98, 106),
                    (6, 38): (97, 113), (8, 38): (97, 105), (5, 39): (97, 105), (7, 39): (97, 105),
                    (9, 39): (97, 105), (6, 40): (97, 105)}
        self.assertEqual({tuple(row['tile_xy']): (row['before'], row['after']) for row in final['climate_changes']}, expected)
        self.assertEqual(len(final['climate_changes']), 18)
        self.assertEqual(final['condenser_item_bit_changes'], [{'tile_xy': SITE, 'tile_viewport_point': [576, 288],
                                                               'before': 537957378, 'after': 542151682}])
        self.assertEqual([(row['tile_xy'], row['native_row'][3]) for row in final['terrain_area']],
                         [([5, 37], 114), ([3, 37], 105), ([7, 37], 113), ([5, 35], 106), ([5, 39], 105),
                          ([4, 36], 106), ([6, 36], 113), ([4, 38], 106), ([6, 38], 113)])
        painted = elements(final)
        self.assertEqual(painted['tile-terrain']['label'], 'FLAT & RAINY')
        self.assertEqual(painted['tile-farm']['label'], 'FARM,')
        self.assertEqual(painted['tile-condenser']['label'], 'CONDENSER')
        self.assertEqual(painted['unit-moves']['label'], 'ALREADY MOVED')
        self.assertEqual(painted['unit-orders']['label'], 'NO ORDERS')

    def test_viewport_and_native_site_bindings(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and phase == 'condenser-completed' and space == MAP_TILE and value == SITE
                            for kind, _, _, phase, space, value in geometry))
        projections = [value for kind, path, _, phase, space, value in geometry if kind == 'point' and
                       phase == 'condenser-completed' and space == VIEWPORT_SPACE and 'climate_changes' in path]
        self.assertEqual(len(projections), 18)
        self.assertIn([576, 288], projections)
        for point in self.phases.values():
            click = point.get('input')
            if click:
                x, y = click['click_viewport_point']
                left, top, right, bottom = elements(point)[click['control']]['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom, point['id'])


    def test_index_links_all_original_clicks_and_both_climate_coordinate_spaces(self):
        archive = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / archive.name
            path.parent.mkdir(parents=True)
            path.symlink_to(archive.resolve())
            indexed = list(locations(directory, ('rectangle', 'point')))
        clicks = [row for row in indexed if row['pointer'].endswith('/input/click_viewport_point')]
        expected = [(point['id'], point['input']['control'], point['input']['click_viewport_point'])
                    for point in self.output['trace'] if 'click_viewport_point' in point.get('input', {})]
        self.assertEqual(len(expected), 15)
        self.assertEqual([(row['checkpoint'], row['control_id'], row['point']) for row in clicks], expected)
        by_pointer = {row['pointer']: row for row in indexed}
        for entry in clicks:
            phase = entry['checkpoint']
            original = elements(self.phases[phase])[entry['control_id']]
            control = by_pointer[entry['control_pointer']]
            self.assertEqual((control['checkpoint'], control['bounds']), (phase, original['bounds']))
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom, phase)
        final = self.phases['condenser-completed']
        sites = [row for row in indexed if '/climate_changes/' in row['pointer']]
        self.assertEqual(len(sites), 36)
        self.assertEqual({row['checkpoint'] for row in sites}, {'condenser-completed'})
        self.assertEqual([row['point'] for row in sites if row['space'] == MAP_TILE],
                         [cell['tile_xy'] for cell in final['climate_changes']])
        self.assertEqual([row['point'] for row in sites if row['space'] == VIEWPORT_SPACE],
                         [cell['tile_viewport_point'] for cell in final['climate_changes']])


if __name__ == '__main__':
    unittest.main()
