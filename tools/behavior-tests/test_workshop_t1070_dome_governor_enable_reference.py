"""Check immediate original Governor labor changes with production management off."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_workforce_reference import ROOT, VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-governor-enable'
SETTINGS = 'workshop-t1070-dome-governor-production'
PHASES = ('settings-persisted', 'enable-report', 'enable-map', 'enable-capital-before', 'enable-capital-after')
FARMS = (
    (9, [2, 36], [608, 149], [601, 136, 628, 163]),
    (10, [2, 40], [608, 245], [601, 232, 628, 259]),
    (11, [38, 40], [416, 245], [409, 232, 436, 259]),
    (12, [38, 36], [416, 149], [409, 136, 436, 163]),
)


class WorkshopT1070DomeGovernorEnableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.trace = cls.output['trace']
        cls.settings, cls.report, cls.map, cls.before, cls.after = cls.trace
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_settings_prefix(self):
        _, prior_archive, prior, digest = load(SETTINGS)
        case = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, 'fc9cd742df789e05b54b9d98b3b5245b63196b8559f75db392ab3492fdf0e1a5')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], case['source_save_sha256'])
        self.assertEqual(digest, case['settings_archive_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(tuple(row['id'] for row in self.trace), PHASES)
        self.assertEqual({key: value for key, value in self.settings.items() if key != 'input'}, prior['trace'][-1])
        for row in self.trace[:-1]:
            self.assertEqual(self.worlds[row['world']], prior['worlds'][row['world']])
        self.assertTrue(elements(self.settings)['option-3']['checked'])
        self.assertFalse(elements(self.settings)['manage-production']['checked'])
        self.assertFalse(self.settings['governor_active'])

    def test_actual_return_to_capital_and_governor_button(self):
        clicks = [('cancel', [676, 616]), ('close', [636, 520]), ('capital-map-tile', [528, 312]), ('governor', [511, 82])]
        for row, (control, point) in zip(self.trace[:-1], clicks, strict=True):
            self.assertEqual(row['input'], {'control': control, 'click_viewport_point': point, 'messages': [512, 513, 514],
                                            'window_title': "Sid Meier's Alpha Centauri"})
            if control == 'capital-map-tile':
                self.assertEqual(point, row['capital_viewport_point'])
            else:
                left, top, right, bottom = elements(row)[control]['bounds']
                self.assertTrue(left <= point[0] < right and top <= point[1] < bottom)
        self.assertNotIn('input', self.after)
        self.assertEqual([row['modal'] for row in self.trace], [2, 1, 0, 0, 0])
        rows = list(trace_input_clicks(self.output))
        self.assertEqual([(label, point) for _, _, label, _, _, point in rows], clicks)
        for _, path, _, _, space, _ in rows:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)

    def test_same_year_native_automation_moves_four_workers_to_doctors(self):
        old, new = (self.worlds[r['world']] for r in (self.before, self.after))
        self.assertEqual([row['id'] for row in old['native']['players']], list(range(1, 8)))
        self.assertEqual(len(old['native']['units']), 1661)
        initial = self.before['capital']
        self.assertEqual((initial['worked_mask'], initial['workers'], initial['specialists'], initial['doctor_codes']), (8191, 12, 2, [1, 1]))
        cap = {**initial, 'worked_mask': 511, 'workers': 8, 'specialists': 6, 'doctor_codes': [1] * 6}
        self.assertEqual(self.after['capital'], cap)
        self.assertEqual(new, {**old, 'native': {**old['native'], 'bases': [
            cap if city['runtime_id'] == 38 else city for city in old['native']['bases']]}})
        self.assertEqual(set(self.worlds), {fingerprint(world) for world in self.worlds.values()})
        expected_queue = {'base_slot': 38, 'owner': 1, 'tile': [0, 38], 'project': -25, 'waiting': [], 'minerals': 0}
        for row in self.trace:
            self.assertEqual((row['native_turn'], row['queue'], row['all_faction_energy'], row['camera']),
                             (1071, expected_queue, self.before['all_faction_energy'], self.before['camera']))
            self.assertEqual(row['native_cities']['oak'], self.before['native_cities']['oak'])
            self.assertEqual(row['native_cities']['capital']['governor_bytes'], [64, 190, 223, 128 if row is self.after else 0])
        initial_resources = self.before['native_cities']['capital']['resources']
        self.assertEqual(self.after['native_cities']['capital']['resources'],
                         {**initial_resources, 'mask': 511, 'specialists': 6, 'nutrient_intake': 30, 'nutrient_intake_2': 30,
                          'nutrient_surplus': 2, 'psych_total': 12})
        self.assertEqual(self.output['outcome'], {'native_city_slot': 38, 'tile_xy': [0, 38], 'native_project': -25,
                                                  'mineral_stock': 0, 'mineral_surplus': 0, 'governor_active': True,
                                                  'manages_production': False, 'workers_before': 12, 'workers_after': 8,
                                                  'specialists_before': 2, 'specialists_after': 6, 'released_tile_bits': [9, 10, 11, 12],
                                                  'observed_turn': 1071, 'ordinary_turn_advances': 0})

    def test_measured_farm_markers_doctors_resource_glyphs_and_tooltip(self):
        before, after = elements(self.before), elements(self.after)
        self.assertEqual(before['governor']['bounds'], [430, 73, 594, 91])
        self.assertEqual(after['governor']['bounds'], [430, 73, 594, 91])
        self.assertEqual(after['tooltip']['bounds'], [433, 58, 591, 72])
        self.assertEqual(after['tooltip']['label'], 'TURNS THE GOVERNOR ON OR OFF')
        self.assertEqual(len([v for v in before.values() if v['label'] == 'Doctor']), 2)
        self.assertEqual([v['bounds'] for v in after.values() if v['label'] == 'Doctor'],
                         [[501, 628, 530, 676], [530, 628, 559, 676], [559, 628, 588, 676], [588, 628, 617, 676],
                          [617, 628, 646, 676], [646, 628, 684, 676]])
        self.assertEqual(self.after['painted_workforce_resources'], {'nutrient_intake': 30, 'nutrient_surplus': 2,
                                                                     'psych_output': 12, 'growth_turns': 21})
        for bit, tile, point, bounds in FARMS:
            identity = f'farm-{bit}-resource-marker'
            self.assertEqual((before[identity]['bounds'], before[identity]['map_xy']), (bounds, tile))
            self.assertNotIn(identity, after)
            for row, is_worked in ((self.before, True), (self.after, False)):
                original = row['radius'][bit]
                self.assertEqual((original['tile_xy'], original['tile_viewport_point'], original['worked']), (tile, point, is_worked))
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


    def test_public_locations_link_actual_governor_and_capital_inputs(self):
        name = f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            observation = directory / 'state_trace' / 'observations' / name
            observation.parent.mkdir(parents=True)
            copyfile(ROOT / 'observations' / name, observation)
            rows = {row['pointer']: row for row in locations(directory, ('rectangle', 'point'))}
        clicks = [row for pointer, row in rows.items() if pointer.endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 7)
        governor, = [row for row in clicks if row['point'] == [511, 82]]
        map_pick, = [row for row in clicks if row['point'] == [528, 312]]
        for row in (governor, map_pick):
            target = rows[row['target_tile_pointer']]
            self.assertEqual((row['viewport_size'], target['space'], target['point']),
                             (VIEWPORT, MAP_TILE, [0, 38]))
        self.assertEqual(rows[governor['control_pointer']]['bounds'], [430, 73, 594, 91])


if __name__ == '__main__':
    unittest.main()
