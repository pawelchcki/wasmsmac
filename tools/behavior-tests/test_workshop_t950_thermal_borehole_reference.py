"""Check original TRACE950 Thermal Borehole assignment and terrain observations."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-thermal-borehole'
SOIL = 'workshop-t950-soil-enricher'
SITE, VIEWPORT = [5, 37], [1024, 768]


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def elements(point):
    return {element['id']: element for element in point['locations']['elements']}


class WorkshopT950ThermalBoreholeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = reference(SLUG)
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_copied_original_preserves_birth_and_initial_field_route(self):
        _, old_archive, old, digest = reference(SOIL)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, '3d3c2b3f2fca499b17472c664efe2310552a5d5d0840019b350d96448088d5a2')
        self.assertEqual(self.archive['reference']['executable_sha256'], old_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['soil_archive_sha256'])
        for key in ('load', 'replayed_birth_checkpoints'):
            self.assertEqual(self.output[key], old[key])
        self.assertEqual(self.output['replayed_field_checkpoints'], [point['id'] for point in old['trace'][:8]])
        self.assertEqual({key: value for key, value in self.points['terraform-menu'].items() if key not in ('input', 'terrain_area')},
                         {key: value for key, value in old['trace'][7].items() if key != 'input'})

    def test_farm_replacement_warning_has_observed_controls_and_cancel_preserves_world(self):
        menu = self.points['terraform-menu']
        warning = self.points['replacement-cancel-default']
        returned = self.points['cancelled-to-root-menu']
        reopened = self.points['terraform-reopened']
        focused = self.points['replacement-continue-focused']
        for point in (menu, reopened):
            action = elements(point)['terrain-15']
            self.assertEqual((action['label'], action['bounds'], action['enabled']),
                             ('CONSTRUCT THERMAL BOREHOLE (12 TURNS)', [140, 301, 491, 321], True))
        first = elements(warning)
        self.assertEqual(first['farm-replacement']['bounds'], [262, 255, 761, 546])
        self.assertEqual([first[key]['bounds'] for key in ('cancel', 'continue', 'ok')],
                         [[272, 340, 749, 360], [272, 362, 749, 382], [272, 392, 749, 412]])
        self.assertTrue(first['cancel']['selected'])
        self.assertFalse(first['continue']['selected'])
        self.assertFalse(elements(focused)['cancel']['selected'])
        self.assertTrue(elements(focused)['continue']['selected'])
        self.assertEqual(warning['input'], {'control': 'ok', 'click_viewport_point': [511, 400]})
        self.assertEqual(focused['input'], warning['input'])
        self.assertEqual(returned['world'], {**menu['world'], 'diplomacy': {**menu['world']['diplomacy'], 'modal': 0}})
        for point in (warning, returned, reopened, focused):
            for key in ('worker', 'terrain_area', 'oak', 'oak_native_minerals', 'all_faction_energy'):
                self.assertEqual(point[key], menu[key])
        self.assertEqual((elements(returned)['menu-5']['bounds'], returned['input']['click_viewport_point']),
                         ([5, 439, 133, 456], [27, 447]))

    def test_actual_initial_job_then_ordinary_work_progression(self):
        started = self.points['borehole-started']
        progress = [point for point in self.points.values() if point.get('painted_work_remaining') is not None]
        self.assertEqual(len(progress), 11)
        self.assertEqual([(point['native_turn'], point['painted_work_remaining'], point['worker']['work']) for point in progress],
                         [(956 + offset, 12 - offset, 4 * (offset + 1)) for offset in range(11)])
        for point in progress:
            worker = point['worker']
            self.assertEqual([worker[k] for k in ('owner', 'prototype_id', 'home_base_id', 'damage', 'order_code', 'movement_spent')],
                             [1, 72, 39, 0, 18, 3])
            self.assertEqual([worker['x'], worker['y']], SITE)
            if point['native_turn'] <= 959:
                self.assertEqual([row['id'] for row in point['world']['native']['players']], list(range(1, 8)))
                self.assertEqual(point['all_faction_energy']['player:1'], 0)
            else:
                self.assertEqual(point['native_faction_slots'], list(range(1, 8)))
                self.assertEqual(point['gaian_energy'], 0)
                self.assertNotIn('world', point)
                self.assertNotIn('runtime_id', worker)
            self.assertEqual([record['native_row'] for record in point['terrain_area']],
                             [record['native_row'] for record in started['terrain_area']])
            self.assertEqual(point['work_site_viewport_point'], [576, 288] if point['native_turn'] < 962 else [528, 312])
            self.assertEqual(point['oak_native_minerals']['mineral_surplus'], 1)
        self.assertEqual([elements(started)[key]['label'] for key in ('unit-order', 'unit-order-continuation', 'tile-farm', 'turns-to-go')],
                         ['CONSTRUCT THERMAL', 'BOREHOLE', 'FARM', 'TURNS TO GO: 12'])

    def test_outbreak_and_riot_preserve_the_strict_reader_boundary_and_measured_actions(self):
        points = list(self.points.values())
        outbreak, = (point for point in points if point.get('notice') == 'prometheus')
        default, focused = (point for point in points if point.get('notice') == 'capital-drone-riots')
        finish = self.points['borehole-completed']
        self.assertEqual((outbreak['native_turn'], outbreak['modal'], outbreak['painted_pending_work_remaining']), (967, 1, 2))
        self.assertEqual(outbreak['camera']['target_tile_xy'], [19, 5])
        self.assertFalse(outbreak['work_site_inside_viewport'])
        self.assertIsNone(outbreak['work_site_viewport_point'])
        self.assertTrue(all(tile['tile_viewport_point'] is None for tile in outbreak['terrain_area']))
        self.assertEqual(elements(outbreak)['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(outbreak['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        expected_invalid = [(14, [23, 1], 7, 8), (20, [19, 5], 6, 7), (27, [13, 1], 6, 8)]
        for point in (outbreak, default, focused, finish):
            self.assertEqual((point['native_observer'], point['native_reader_diagnostic']), ('unsupported', 'unknown base population'))
            self.assertNotIn('world', point)
            census = point['raw_city_census']
            self.assertEqual(census['base_count'], 40)
            self.assertEqual([row['base_slot'] for row in census['city_tiles']], list(range(40)))
            self.assertEqual([(row['base_slot'], row['tile'], row['population'], row['specialists'])
                              for row in census['invalid_city_fields']], expected_invalid)
            self.assertEqual(point['native_faction_slots'], list(range(1, 8)))
            self.assertEqual(point['gaian_energy'], 0)
            self.assertNotIn('runtime_id', point['worker'])
        self.assertEqual([point['selected_notice_choice'] for point in (default, focused)], ['zoom', 'proceed'])
        self.assertEqual([elements(default)[name]['bounds'] for name in ('zoom', 'proceed', 'no-popup', 'ok')],
                         [[183, 420, 838, 440], [183, 442, 838, 462], [184, 472, 508, 492], [514, 472, 838, 492]])
        self.assertEqual(default['input'], {'control': 'proceed', 'click_viewport_point': [221, 452]})
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [676, 482]})

    def test_ordinary_completion_changes_native_site_and_observed_neighbor_climate(self):
        outcome = self.output['outcome']
        finish = self.points['borehole-completed']
        prior = self.points['my3066']
        self.assertEqual([outcome[k] for k in ('constructed', 'original_removed_improvement', 'tile',
                                              'displayed_estimate_turns', 'ordinary_turn_advances_after_assignment')],
                         ['Thermal Borehole', 'Farm', SITE, 12, 11])
        self.assertEqual([finish[k] for k in ('native_turn', 'modal', 'work_site_viewport_point', 'painted_work_remaining')],
                         [967, 0, [768, 288], None])
        worker = finish['worker']
        self.assertEqual([worker[k] for k in ('owner', 'prototype_id', 'home_base_id', 'damage', 'order_code',
                                             'work', 'movement_spent', 'x', 'y')],
                         [1, 72, 39, 0, 0, 0, 3, 5, 37])
        self.assertEqual(worker, outcome['complete_worker'])
        self.assertEqual((prior['work_tile']['items'], finish['terrain_area'][0]['items']), (0x20109402, 0x21101402))
        self.assertEqual([(point['oak_native_minerals']['minerals_stored'], point['oak_native_minerals']['mineral_surplus'],
                           point['gaian_energy']) for point in (prior, finish)],
                         [(13, 1, 0), (14, 1, 0)])
        self.assertEqual(outcome['observed_neighbor_climate_changes'],
                         [{'tile_xy': tile, 'climate_before': 97, 'climate_after': 98}
                          for tile in ([3, 37], [7, 37], [5, 39], [6, 36], [6, 38])])
        hud = elements(finish)
        self.assertEqual([(hud[name]['label'], hud[name]['bounds'])
                          for name in ('unit-orders', 'tile-improvement', 'tile-improvement-continuation')],
                         [('NO ORDERS', [15, 698, 70, 707]), ('THERMAL', [146, 667, 191, 676]), ('BOREHOLE', [147, 681, 195, 690])])

    def test_native_tiles_and_all_measured_controls_bind_their_coordinate_spaces(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and space == MAP_TILE and value == SITE for kind, _, _, _, space, value in geometry))
        for point in self.points.values():
            if 'input' in point:
                control = point['input']
                x, y = control['click_viewport_point']
                x0, y0, x1, y1 = elements(point)[control['control']]['bounds']
                self.assertTrue(x0 <= x < x1 and y0 <= y < y1, point['id'])
        source = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as work:
            directory = Path(work)
            archive = directory / 'state_trace' / 'observations' / source.name
            archive.parent.mkdir(parents=True)
            archive.symlink_to(source.resolve())
            rows = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {r['pointer']: r for r in rows}
        bound_inputs = [r for r in rows if r['kind'] == 'point' and 'control_pointer' in r]
        expected = [(p['id'], p['input']['click_viewport_point']) for p in self.points.values() if 'input' in p]
        self.assertEqual([(r['checkpoint'], r['point']) for r in bound_inputs], expected)
        for row in bound_inputs:
            control = by_pointer[row['control_pointer']]
            self.assertEqual(row['checkpoint'], control['checkpoint'])


if __name__ == '__main__':
    unittest.main()
