"""Check the original two-city worker transfer from a protected TRACE1070 replay."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_workforce_reference import VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-transfer'
PRIOR = 'workshop-t1070-dome-overlap'
PHASES = ('capital-before', 'oak-before', 'oak-after-release', 'capital-before-assignment', 'capital-after-assignment')
TILE = [3, 37]


class WorkshopT1070DomeTransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.trace = cls.output['trace']
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_original_queue_prefix(self):
        _, prior_archive, prior, digest = load(PRIOR)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, '0d84823aacea930eb68c2f9639d1f110acd3303a783ec7d15dc9d7e4924a405d')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['overlap_archive_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(tuple(row['id'] for row in self.trace), PHASES)
        first = self.trace[0]
        baseline = prior['trace'][0]
        self.assertEqual(self.worlds[first['world']], prior['worlds'][baseline['world']])
        self.assertEqual(first['workforce']['capital']['resources'], baseline['native_resources'])
        self.assertEqual(first['workforce']['oak']['resources'], baseline['oak_resources'])

    def test_actual_city_arrows_and_same_tile_inputs(self):
        steps = (('next-city', [744, 601], None), ('resource-map', [464, 173], 7),
                 ('previous-city', [280, 601], None), ('resource-map', [656, 173], 14))
        self.assertEqual([row['visible_city'] for row in self.trace], [38, 39, 39, 38, 38])
        for row, (control, point, bit) in zip(self.trace[:-1], steps, strict=True):
            expected = {'control': control, 'click_viewport_point': point, 'messages': [512, 513, 514],
                        'window_title': "Sid Meier's Alpha Centauri"}
            if bit is not None:
                expected.update({'tile_xy': TILE, 'mask_bit': bit})
            self.assertEqual(row['input'], expected)
            left, top, right, bottom = elements(row)[control]['bounds']
            self.assertTrue(left <= point[0] < right and top <= point[1] < bottom)
        self.assertNotIn('input', self.trace[-1])
        for row, flags in zip(self.trace, ((False, True), (False, True), (False, False), (False, False), (True, False)), strict=True):
            for city, bit, point, active in zip(('capital', 'oak'), (14, 7), ([656, 173], [464, 173]), flags, strict=True):
                current = row['workforce'][city]
                self.assertEqual((current['tile_xy'], current['mask_bit'], current['tile_viewport_point'], current['worked']),
                                 (TILE, bit, point, active))
                self.assertEqual(bool(current['base']['worked_mask'] & (1 << bit)), active)

    def test_both_city_workforces_resources_and_queues(self):
        initial_capital = (8191, 12, 2, 42, 14, 4, 0, 0)
        initial_oak = (447, 7, 5, 27, 3, 12, 1, 2)
        released = (319, 6, 6, 24, 0, 15, 1, 2)
        assigned = (24575, 13, 1, 45, 17, 2, 0, 0)
        for row, capital, oak in zip(self.trace, (initial_capital,) * 4 + (assigned,),
                                     (initial_oak,) * 2 + (released,) * 3, strict=True):
            work = row['workforce']
            for city, expected, project, site, slot in (('capital', capital, -25, [0, 38], 38), ('oak', oak, -69, [4, 38], 39)):
                native = work[city]['base']
                resource = work[city]['resources']
                self.assertEqual((native['worked_mask'], native['workers'], native['specialists'],
                                  resource['nutrient_intake'], resource['nutrient_surplus'], resource['psych_total'],
                                  resource['minerals_stored'], resource['mineral_surplus']), expected)
                self.assertEqual(work[city]['queue'], {'base_slot': slot, 'owner': 1, 'tile': site,
                                                       'project': project, 'waiting': [], 'minerals': expected[-2]})
            visible = capital if row['visible_city'] == 38 else oak
            self.assertEqual(row['painted_resources']['nutrient-surplus'], f'+{visible[4]:03}')
            self.assertEqual(row['painted_resources']['mineral-surplus'], f'+{visible[-1]:03}')
        self.assertEqual(self.output['outcome'], {'tile_xy': TILE, 'before_owner_city': 39, 'released_owner_city': None,
                                                  'assigned_owner_city': 38, 'capital_minerals': 0, 'capital_mineral_surplus': 0,
                                                  'oak_minerals': 1, 'oak_mineral_surplus': 2, 'native_modal': 0,
                                                  'observed_turn': 1071, 'ordinary_turn_advances': 0})

    def test_native_world_change_is_local_to_two_bases_in_the_same_year(self):
        start, opened, released, returned, assigned = self.trace
        source = self.worlds[start['world']]
        self.assertEqual(start['world'], opened['world'])
        self.assertEqual(released['world'], returned['world'])
        self.assertEqual(len(self.worlds), 3)
        self.assertEqual(len(source['native']['units']), 1661)
        self.assertEqual([row['id'] for row in source['native']['players']], list(range(1, 8)))
        for row in self.trace:
            self.assertEqual((row['native_turn'], row['modal'], row['camera'], row['all_faction_energy']),
                             (1071, 0, start['camera'], start['all_faction_energy']))
            world = self.worlds[row['world']]
            changed = {city['base']['runtime_id']: city['base'] for city in row['workforce'].values()}
            self.assertEqual(fingerprint(world), row['world'])
            self.assertEqual(world, {**source, 'native': {**source['native'], 'bases': [
                changed.get(city['runtime_id'], city) for city in source['native']['bases']]}})
        self.assertEqual(assigned['workforce']['oak'], released['workforce']['oak'])
        self.assertEqual(released['workforce']['capital'], start['workforce']['capital'])

    def test_measured_tooltips_arrows_resources_and_tile_markers(self):
        start, oak, released, capital, assigned = map(elements, self.trace)
        for current in (start, oak, released, capital, assigned):
            self.assertEqual(current['previous-city']['bounds'], [271, 586, 288, 617])
            self.assertEqual(current['next-city']['bounds'], [737, 586, 754, 617])
            self.assertEqual(current['resource-map']['bounds'], [315, 98, 709, 298])
        self.assertEqual(oak['tooltip']['bounds'], [633, 570, 858, 584])
        self.assertEqual(oak['tooltip-line-1']['bounds'], [637, 573, 855, 583])
        self.assertTrue(oak['next-city']['highlighted'])
        self.assertEqual(capital['tooltip']['bounds'], [155, 570, 403, 584])
        self.assertEqual(capital['tooltip-line-1']['bounds'], [159, 573, 401, 583])
        self.assertTrue(capital['previous-city']['highlighted'])
        for current in (start, released, assigned):
            self.assertNotIn('tooltip', current)
            self.assertFalse(current['previous-city']['highlighted'])
            self.assertFalse(current['next-city']['highlighted'])
        self.assertEqual(oak['oak-resource-marker']['bounds'], [457, 160, 484, 187])
        self.assertEqual(capital['capital-available-tile-change']['bounds'], [610, 151, 704, 198])
        self.assertEqual(assigned['capital-resource-marker']['bounds'], [649, 160, 676, 187])
        self.assertEqual(assigned['project-estimate']['label'], 'NO MINERALS')
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == TILE for kind, _, _, _, space, value in geometry))
        for point in ([464, 173], [656, 173]):
            self.assertTrue(any(kind == 'point' and space == VIEWPORT_SPACE and value == point
                                for kind, _, _, _, space, value in geometry))


    def test_location_index_binds_city_arrows_and_shared_resource_tile(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / relative
            output.parent.mkdir(parents=True)
            copyfile(Path(__file__).parent / relative, output)
            records = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point' and 'control_pointer' in entry]
        self.assertEqual(len(inputs), 7)
        expected = [([744, 601], [4, 38]), ([464, 173], [3, 37]),
                    ([280, 601], [0, 38]), ([656, 173], [3, 37])]
        city_inputs = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual([(entry['point'], by_pointer[entry['target_tile_pointer']]['point'])
                          for entry in city_inputs], expected)
        for entry in inputs:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)


if __name__ == '__main__':
    unittest.main()
