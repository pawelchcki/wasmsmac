"""Check original Governor off and the same-year workforce after reopening."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_governor_enable_reference import FARMS
from test_workshop_t1070_dome_workforce_reference import ROOT, VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-governor-off'
PRIOR = 'workshop-t1070-dome-governor-enable'
PHASES = ('enable-capital-after', 'off-immediate', 'off-map', 'off-reopened-capital')


class WorkshopT1070DomeGovernorOffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.trace = cls.output['trace']
        cls.active, cls.immediate, cls.landing, cls.reopened = cls.trace
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_enable_prefix(self):
        _, prior_archive, prior, digest = load(PRIOR)
        case = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, 'e793e228e0938b5acda852b9157a310d695f2ef6107238c7949447499e582a65')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], case['source_save_sha256'])
        self.assertEqual(digest, case['enable_archive_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(tuple(row['id'] for row in self.trace), PHASES)
        self.assertEqual({key: value for key, value in self.active.items() if key != 'input'}, prior['trace'][-1])
        self.assertEqual(self.worlds[self.active['world']], prior['worlds'][self.active['world']])

    def test_actual_governor_off_and_separate_city_close_reopen(self):
        steps = [('governor', [511, 82]), ('close-city', [648, 524]), ('capital-map-tile', [528, 312])]
        for row, (control, point) in zip(self.trace[:-1], steps, strict=True):
            self.assertEqual(row['input'], {'control': control, 'click_viewport_point': point, 'messages': [512, 513, 514],
                                            'window_title': "Sid Meier's Alpha Centauri"})
            if control == 'capital-map-tile':
                self.assertEqual(point, row['capital_viewport_point'])
            else:
                left, top, right, bottom = elements(row)[control]['bounds']
                self.assertTrue(left <= point[0] < right and top <= point[1] < bottom)
        self.assertNotIn('input', self.reopened)
        rows = list(trace_input_clicks(self.output))
        self.assertEqual([(label, point) for _, _, label, _, _, point in rows], steps)
        for _, path, _, _, space, _ in rows:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)

    def test_full_typed_world_and_resources_hold_with_governor_off(self):
        world = self.worlds[self.active['world']]
        self.assertEqual(set(self.worlds), {fingerprint(world)})
        self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
        self.assertEqual(len(world['native']['units']), 1661)
        expected_queue = {'base_slot': 38, 'owner': 1, 'tile': [0, 38], 'project': -25, 'waiting': [], 'minerals': 0}
        for i, row in enumerate(self.trace):
            self.assertEqual((row['native_turn'], row['modal'], row['world'], row['all_faction_energy'], row['queue']),
                             (1071, 0, self.active['world'], self.active['all_faction_energy'], expected_queue))
            self.assertEqual(row['native_cities']['oak'], self.active['native_cities']['oak'])
            self.assertEqual(row['native_cities']['capital']['governor_bytes'], [64, 190, 223, 0 if i else 128])
            resources = row['native_cities']['capital']['resources']
            self.assertEqual(resources, self.active['native_cities']['capital']['resources'])
            self.assertEqual((resources['mask'], resources['specialists'], resources['nutrient_intake'],
                              resources['nutrient_surplus'], resources['mineral_surplus'], resources['psych_total']),
                             (511, 6, 30, 2, 0, 12))
            capital = row['capital']
            self.assertEqual((capital['worked_mask'], capital['workers'], capital['specialists'], capital['doctor_codes']),
                             (511, 8, 6, [1] * 6))
        self.assertEqual(self.output['outcome'], {'native_city_slot': 38, 'tile_xy': [0, 38], 'native_project': -25,
                                                  'mineral_stock': 0, 'mineral_surplus': 0, 'governor_active': False,
                                                  'workers_retained': 8, 'doctors_retained': 6, 'work_mask_retained': 511,
                                                  'farm_bits_left_unworked': [9, 10, 11, 12], 'reopened_same_workforce': True,
                                                  'observed_turn': 1071, 'ordinary_turn_advances': 0})

    def test_measured_doctor_slots_and_unchanged_released_farm_pixels(self):
        self.assertIn('tooltip', elements(self.active))
        for row in (self.immediate, self.reopened):
            current = elements(row)
            self.assertNotIn('tooltip', current)
            self.assertTrue(row['resource_map_matches_enabled'])
            self.assertEqual(current['resource-map']['bounds'], [315, 98, 709, 298])
            self.assertEqual(current['governor']['bounds'], [430, 73, 594, 91])
            self.assertEqual(current['governor']['highlighted'], row is self.immediate)
            self.assertEqual(row['radius'], self.active['radius'])
            self.assertEqual([v['bounds'] for v in current.values() if v['label'] == 'Doctor'],
                             [[501, 628, 530, 676], [530, 628, 559, 676], [559, 628, 588, 676], [588, 628, 617, 676],
                              [617, 628, 646, 676], [646, 628, 684, 676]])
            self.assertEqual(row['painted_workforce_resources'], {'nutrient_intake': 30, 'nutrient_surplus': 2,
                                                                 'psych_output': 12, 'growth_turns': 21})
            for bit, tile, point, _ in FARMS:
                observed = row['radius'][bit]
                self.assertEqual((observed['tile_xy'], observed['tile_viewport_point'], observed['worked']), (tile, point, False))
                self.assertNotIn(f'farm-{bit}-resource-marker', current)
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        for _, tile, point, _ in FARMS:
            self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == tile
                                for kind, _, _, _, space, value in geometry))
            self.assertTrue(any(kind == 'point' and space == VIEWPORT_SPACE and value == point
                                for kind, _, _, _, space, value in geometry))


    def test_public_locations_link_actual_off_and_reopen_controls(self):
        name = f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            observation = directory / 'state_trace' / 'observations' / name
            observation.parent.mkdir(parents=True)
            copyfile(ROOT / 'observations' / name, observation)
            rows = {row['pointer']: row for row in locations(directory, ('rectangle', 'point'))}
        clicks = [row for pointer, row in rows.items() if pointer.endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 6)
        city_clicks = [row for row in clicks if 'target_tile_pointer' in row]
        self.assertEqual([row['point'] for row in city_clicks], [[511,82], [648,524], [528,312]])
        for row in city_clicks:
            site = rows[row['target_tile_pointer']]
            self.assertEqual((row['viewport_size'], site['space'], site['point']), (VIEWPORT, MAP_TILE, [0,38]))
            if 'control_pointer' in row:
                left, top, right, bottom = rows[row['control_pointer']]['bounds']
                x, y = row['point']
                self.assertTrue(left <= x < right and top <= y < bottom)
        self.assertEqual(sum('control_pointer' in row for row in clicks), 5)


if __name__ == '__main__':
    unittest.main()
