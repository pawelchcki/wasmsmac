"""Check the settled original capital click on an Oak-worked tile."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_workforce_reference import VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-overlap'
WORKFORCE = 'workshop-t1070-dome-workforce'
PHASES = ('overlap-before', 'overlap-after')
POINT = [656, 173]
TILE = [3, 37]


class WorkshopT1070DomeOverlapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.before, cls.after = cls.output['trace']
        cls.world = cls.output['worlds'][cls.before['world']]

    def test_exact_fresh_protected_source_and_dome_prefix(self):
        _, prior_archive, prior, digest = load(WORKFORCE)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, '237703773c90a9b2d85d51bb6794973183801a0ed254a0001dcd836970459cb5')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(digest, spec['workforce_archive_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(self.before['radius'], prior['trace'][0]['radius'])
        self.assertEqual(self.before['native_resources'], prior['trace'][0]['native_resources'])
        self.assertEqual(self.world, prior['worlds'][prior['trace'][0]['world']])

    def test_single_actual_input_and_original_work_mask_ownership(self):
        self.assertEqual(tuple(row['id'] for row in self.output['trace']), PHASES)
        self.assertEqual(self.before['input'], {'control': 'resource-map', 'click_viewport_point': POINT, 'tile_xy': TILE,
                                                'mask_bit': 14, 'messages': [512, 513, 514], 'window_origin': [0, 0],
                                                'window_title': "Sid Meier's Alpha Centauri"})
        self.assertNotIn('input', self.after)
        for row in self.output['trace']:
            self.assertEqual(row['overlaps'], [
                {'tile_xy': TILE, 'tile_viewport_point': POINT, 'capital_mask_bit': 14, 'capital_worked': False,
                 'oak_mask_bit': 7, 'oak_worked': True},
                {'tile_xy': [3, 39], 'tile_viewport_point': [656, 221], 'capital_mask_bit': 15, 'capital_worked': False,
                 'oak_mask_bit': 5, 'oak_worked': True}])
            for overlap in row['overlaps']:
                self.assertEqual(bool(row['capital']['worked_mask'] & (1 << overlap['capital_mask_bit'])), overlap['capital_worked'])
                self.assertEqual(bool(row['oak']['worked_mask'] & (1 << overlap['oak_mask_bit'])), overlap['oak_worked'])

    def test_no_settled_delta_across_all_original_factions_or_city_resources(self):
        self.assertEqual(self.after, {**{key: value for key, value in self.before.items() if key != 'input'}, 'id': PHASES[1]})
        self.assertEqual(set(self.output['worlds']), {fingerprint(self.world)})
        self.assertEqual(len(self.world['native']['units']), 1661)
        self.assertEqual([row['id'] for row in self.world['native']['players']], list(range(1, 8)))
        for row in self.output['trace']:
            self.assertEqual((row['native_turn'], row['modal']), (1071, 0))
            self.assertEqual(row['queue'], {'base_slot': 38, 'owner': 1, 'tile': [0, 38],
                                            'project': -25, 'waiting': [], 'minerals': 0})
            self.assertEqual(row['oak_queue'], {'base_slot': 39, 'owner': 1, 'tile': [4, 38],
                                                'project': -69, 'waiting': [], 'minerals': 1})
            self.assertEqual(row['painted_production']['estimate_text'], 'No Minerals')
            for city, area, expected in (
                ('capital', 'native_resources', (8191, 12, 2, 42, 2, 0, 4)),
                ('oak', 'oak_resources', (447, 7, 5, 27, 2, 2, 12)),
            ):
                native = row[city]
                resources = row[area]
                self.assertEqual((native['worked_mask'], native['workers'], native['specialists'],
                                  resources['nutrient_intake'], resources['mineral_intake'], resources['mineral_surplus'],
                                  resources['psych_total']), expected)
        self.assertEqual(self.output['outcome'], {'tile_xy': TILE, 'capital_slot': 38, 'oak_slot': 39,
                                                  'capital_worked': False, 'oak_worked': True, 'resource_map_pixels_equal': True,
                                                  'native_modal': 0, 'observed_turn': 1071, 'ordinary_turn_advances': 0})

    def test_measured_tile_outlines_and_physical_dimensions(self):
        for row in self.output['trace']:
            measured = elements(row)
            self.assertEqual(measured['resource-map']['bounds'], [315, 98, 709, 298])
            for bit, bounds, tile in ((14, [612, 152, 703, 197], TILE), (15, [612, 200, 703, 245], [3, 39])):
                outline = measured[f'overlap-tile-{bit}-outline']
                self.assertEqual((outline['bounds'], outline['parent'], outline['map_xy']), (bounds, 'resource-map', tile))
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == TILE
                            for kind, _, _, _, space, value in geometry))
        self.assertTrue(any(kind == 'point' and space == VIEWPORT_SPACE and value == POINT
                            for kind, _, _, _, space, value in geometry))


    def test_location_index_binds_actual_click_to_shared_native_tile(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / relative
            output.parent.mkdir(parents=True)
            copyfile(Path(__file__).parent / relative, output)
            records = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {entry['pointer']: entry for entry in records}
        click, = [entry for entry in records if entry.get('control_id') == 'resource-map']
        self.assertEqual((click['viewport_size'], click['point'], click['checkpoint']),
                         (VIEWPORT, POINT, PHASES[0]))
        self.assertEqual(by_pointer[click['control_pointer']]['bounds'], [315, 98, 709, 298])
        target = by_pointer[click['target_tile_pointer']]
        self.assertEqual((target['space'], target['point']), (MAP_TILE, TILE))
        load_points = [entry for entry in records if entry['kind'] == 'point'
                       and entry['checkpoint'] in ('load-selector', 'load-summary')
                       and entry['space'] == VIEWPORT_SPACE]
        self.assertEqual(len(load_points), 3)
        for entry in load_points:
            self.assertEqual(by_pointer[entry['control_pointer']]['checkpoint'], entry['checkpoint'])


if __name__ == '__main__':
    unittest.main()
