"""Asset-free integrity checks for the original Classic Former route observations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations

HERE = Path(__file__).with_name('state_trace')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'


def observed(edition, file):
    suite = read_json(HERE / 'cases' / f'{file}.json')
    pack = read_json(HERE / 'observations' / f'{edition}-{file.removeprefix("classic-")}.json')
    return pack, validate_observations(pack, suite)


def phase(trace):
    return {entry['phase']: entry for entry in trace}


def position(unit):
    return [unit['x'], unit['y']]


class ClassicFormerAutomationReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.cases = observed('smac-gog-classic', 'classic-former-automation')
        cls.crossfire, cls.other = observed('smacx-gog-2.0', 'gaian-former-automation')
        cls.routes, cls.other_routes = observed('smacx-gog-2.0', 'gaian-former-construction-to')

    def test_exact_pins_and_full_controlled_roster(self):
        for record, digest in ((self.record, CLASSIC), (self.crossfire, CROSSFIRE), (self.routes, CROSSFIRE)):
            self.assertEqual(record['repeat'], 2)
            self.assertEqual(record['reference']['executable_sha256'], digest)
        for case, route in self.cases.items():
            with self.subTest(case=case):
                self.assertEqual(route['locations'], {'space': 'viewport-pixels-top-left', 'size': [1024, 768]})
                self.assertEqual(route['fixture']['rng'], {'crt': 1, 'game': 1})
                points = phase(route['trace'])
                self.assertEqual(len(points), len(route['trace']))
                for point in points.values():
                    self.assertEqual(point['mission_year'], 2100 + point['world']['turn'])
                    self.assertEqual(point['world']['map'], {'width': 40, 'height': 80})
                    self.assertEqual([actor['slot'] for actor in point['world']['players']], list(range(1, 8)))
                    self.assertEqual(set(point['energy']), set(map(str, range(1, 8))))
                    self.assertRegex(point['tile_census_sha256'], r'^[0-9a-f]{64}$')
                    if 'painted_energy_reserves' in point:
                        self.assertEqual(point['painted_energy_reserves'], point['energy']['1'])
                held, homed, ready = (points[key] for key in ('scout-held', 'homed', 'ready'))
                self.assertEqual([held['worker']['home_slot'], homed['worker']['home_slot']], [-1, 0])
                self.assertEqual(position(homed['worker']), [36, 52])
                self.assertEqual(position(ready['worker']), [37, 53])
                self.assertEqual(ready['selection'], [1, ready['worker']['slot']])
                self.assertEqual([ready['worker'][key] for key in ('order', 'work', 'spent')], [0, 0, 0])
                self.assertEqual(ready['world'], points['menu']['world'])
                self.assertEqual(ready['world'], points['terraform']['world'])

    def test_real_point_matches_prior_measured_control(self):
        for case, route in self.cases.items():
            with self.subTest(case=case):
                for before, after in zip(route['trace'], route['trace'][1:]):
                    action = after.get('action')
                    if not action or 'input_viewport_point' not in action:
                        continue
                    control, = [item for item in before['locations']['elements'] if item['id'] == action['control']]
                    left, top, right, bottom = control['bounds']
                    self.assertEqual(action['input_target_bounds'], control['bounds'])
                    x, y = action['input_viewport_point']
                    self.assertTrue(left <= x < right and top <= y < bottom)
                chosen = phase(route['trace'])['terraform']['chosen_row']
                self.assertEqual(chosen['tone'], 'light')
                self.assertIsNotNone(chosen['caption_bounds'])
                self.assertIsNotNone(chosen['right_glyph_bounds'])

    def test_single_city_road_and_tube_automation_stops_in_both_editions(self):
        for name, terrain in (('automatic-roads', 'ROAD'), ('automatic-tubes', 'TUBE')):
            with self.subTest(name=name):
                classic = phase(self.cases[f'classic-former-{name}']['trace'])
                crossfire = phase(self.other[f'gaian-former-{name}']['trace'])
                issued = classic['issued']
                for result in (issued, crossfire['no-connections']):
                    self.assertIn(f'MORE {terrain} CONNECTIONS', result['stop_notice'])
                    self.assertEqual(result['improvement_changes' if result is issued else 'native_improvement_changes'], [])
                self.assertEqual(position(issued['worker']), position(classic['ready']['worker']))
                self.assertEqual([issued['worker'][key] for key in ('order', 'work', 'spent')], [0, 0, 3])
                self.assertEqual(classic['ready']['tile_census_sha256'], issued['tile_census_sha256'])
                self.assertEqual(classic['ready']['world']['players'], issued['world']['players'])
                self.assertEqual(classic['notice-acknowledged']['selection'], [0, -1])
                self.assertEqual(classic['notice-acknowledged']['modal'], 0)

    def test_automation_modes_have_distinct_native_orders_and_sites(self):
        fungus = phase(self.cases['classic-former-automatic-fungus-removal']['trace'])
        self.assertEqual(position(fungus['issued']['worker']), [39, 53])
        self.assertTrue(fungus['issued']['worker']['state_word'] & 0x200)
        for year, work in ((2103, 2), (2104, 4)):
            after = fungus[f'year-{year}']
            self.assertEqual((after['worker']['order'], after['worker']['work']), (14, work))
            target, = [tile for tile in after['scoped_tiles'] if [tile['x'], tile['y']] == [39, 53]]
            self.assertTrue(target['items'] & 0x20)
        home = phase(self.cases['classic-former-autoimprove-home-base']['trace'])
        self.assertTrue(any(change['tile_xy'] == [37, 53] and change['after'] & 4
                            for change in home['issued']['improvement_changes']))
        self.assertEqual(position(home['year-2103']['worker']), [37, 51])
        full = phase(self.cases['classic-former-fully-automate']['trace'])
        sensor = phase(self.cases['classic-former-automatic-sensors']['trace'])
        self.assertEqual(full['issued']['worker']['order'], 0)
        self.assertEqual(position(full['year-2103']['worker']), [36, 52])
        self.assertTrue(any(change['tile_xy'] == [36, 50] and change['after'] & 4
                            for change in full['year-2105']['improvement_changes']))
        self.assertEqual(fungus['year-2105']['worker']['work'], 6)
        self.assertEqual([sensor[name]['worker']['work'] for name in ('issued', 'year-2103', 'year-2104')],
                         [2, 4, 6])
        self.assertEqual(sensor['year-2105']['worker']['order'], 0)
        self.assertTrue(any(change['tile_xy'] == [37, 53] and change['after'] & 0x80000000
                            for change in sensor['year-2105']['improvement_changes']))

    def test_original_construction_picker_binds_order_to_native_tile(self):
        for name, order in (('construct-road-to', 27), ('construct-tube-to', 28)):
            with self.subTest(name=name):
                route = self.cases[f'classic-former-{name}']
                observed = phase(route['trace'])
                picker = observed['choose-destination']
                tap = observed['issued']
                source = phase(self.other_routes[f'gaian-former-{name}']['trace'])['destination-assigned']
                self.assertEqual(source['worker']['order_code'], order)
                self.assertEqual(tap['worker']['order'], order)
                self.assertEqual(tap['worker']['waypoint'], route['route_destination_tile'])
                target, = [item for item in picker['locations']['elements'] if item['id'] == 'route-destination']
                self.assertEqual(target['tile_xy'], route['route_destination_tile'])
                x, y = target['tile_xy']
                camera = picker['camera']
                self.assertEqual(tap['action']['input_viewport_point'], [
                    pixel + (coordinate - origin) * pitch for pixel, coordinate, origin, pitch in zip(
                        camera['pixel_origin_xy'], (x, y), camera['top_left_tile_xy'],
                        camera['pixels_per_half_tile_xy'], strict=True
                    )])
                self.assertEqual(picker['world'], observed['ready']['world'])
                self.assertTrue(any(change['tile_xy'] == [37, 53] and change['after'] & 4
                                    for change in tap['improvement_changes']))

    def test_route_build_and_research_interruptions_are_distinct(self):
        road = phase(self.cases['classic-former-construct-road-to']['trace'])
        tube = phase(self.cases['classic-former-construct-tube-to']['trace'])
        for trace in (road, tube):
            pending = trace['year-2105-priorities']
            settled = trace['year-2105']
            self.assertEqual([pending['modal'], settled['modal']], [1, 0])
            self.assertEqual(settled['action']['control'], 'research-ok')
            self.assertEqual(pending['mission_year'], settled['mission_year'])
            self.assertEqual([entry['id'] for entry in pending['locations']['elements'] if entry.get('checked')],
                             ['explore'])
        self.assertEqual(road['year-2105']['worker']['order'], 0)
        self.assertEqual(position(road['year-2105']['worker']), [39, 53])
        self.assertTrue(any(change['tile_xy'] == [39, 53] and change['after'] & 4
                            for change in road['year-2104']['improvement_changes']))
        self.assertFalse(any(change['after'] & 8 for change in tube['year-2105-priorities']['improvement_changes']))
        self.assertTrue(any(change['tile_xy'] == [37, 53] and change['after'] & 8
                            for change in tube['year-2105']['improvement_changes']))
        self.assertEqual(position(tube['year-2106']['worker']), [39, 53])
        self.assertEqual(tube['year-2106']['worker']['order'], 28)


if __name__ == '__main__':
    unittest.main()
