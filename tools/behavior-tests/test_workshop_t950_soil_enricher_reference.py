"""Check original TRACE950 Soil Enricher, world state and painted controls."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-soil-enricher'
BIRTH = 'workshop-t950-super-former-stock'
PHASES = ('active-at-home', 'moved-northeast', '955-uhq-power', '955-society-power', '955-energy-market',
          'ready-to-work', 'map-menu', 'terraform-menu', 'soil-enricher-issued', '956-uhq-power', 'my3057',
          '957-society-power', 'my3058', '958-uhq-power', '958-society-power', 'soil-enricher-completed')
VIEWPORT, HOME, SITE = [1024, 768], [4, 38], [5, 37]
SOIL, CONDENSER = 'CONSTRUCT SOIL ENRICHER (4 TURNS)', 'CONSTRUCT CONDENSER (6 TURNS)'


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def items(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT950SoilEnricherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = reference(SLUG)
        cls.phases = {point['id']: point for point in cls.output['trace']}

    def test_exact_copied_original_preserves_birth_prefix(self):
        _, birth_archive, birth, digest = reference(BIRTH)
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], birth_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['source_save_sha256'])
        self.assertEqual(digest, self.case['input']['birth_archive_sha256'])
        self.assertEqual(self.output['load'], birth['load'])
        self.assertEqual(self.output['replayed_birth_checkpoints'], [point['id'] for point in birth['trace']])
        self.assertEqual(tuple(self.phases), PHASES)
        self.assertEqual(self.phases['active-at-home']['worker'], birth['outcome']['first_actor'])
        self.assertEqual(self.phases['active-at-home']['world'], birth['trace'][-1]['world'])

    def test_field_movement_and_all_player_census(self):
        home, moved, ready = (self.phases[name] for name in ('active-at-home', 'moved-northeast', 'ready-to-work'))
        self.assertEqual(home['input'], {'control': 'keypad-northeast', 'key': 'KP_Prior'})
        self.assertEqual(([home['worker']['x'], home['worker']['y']], home['work_site_unit_slots']), (HOME, []))
        self.assertEqual(moved['worker'], {**home['worker'], 'x': 5, 'y': 37, 'movement_spent': 3})
        self.assertEqual(moved['world']['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual(ready['worker'], {**moved['worker'], 'movement_spent': 0})
        self.assertEqual(ready['world']['selection'], {'mode': 1, 'selected_native_slot': 395})
        self.assertEqual(self.phases['955-energy-market']['market_deadline_mission_year'], 3075)
        for checkpoint in self.phases.values():
            self.assertEqual([row['id'] for row in checkpoint['world']['native']['players']], list(range(1, 8)))
            worker = checkpoint['worker']
            self.assertEqual((worker['owner'], worker['prototype_id'], worker['home_base_id']), (1, 72, 39))
            self.assertIn(worker, checkpoint['world']['native']['units'])

    def test_actual_terraform_menu_admits_advanced_choices_and_overlaps_advice(self):
        base, menu, chosen = (self.phases[name] for name in ('ready-to-work', 'map-menu', 'terraform-menu'))
        elements = items(chosen)
        self.assertEqual(menu['world'], base['world'])
        self.assertEqual(chosen['world'], {**menu['world'], 'diplomacy': {**menu['world']['diplomacy'], 'modal': 1}})
        self.assertEqual(elements['terrain-submenu']['bounds'], [140, 1, 491, 681])
        self.assertEqual(len(chosen['terrain_options']), 28)
        self.assertTrue(all(option['enabled'] for option in chosen['terrain_options']))
        for key, text, bounds, shortcut in (('soil-enricher', SOIL, [140, 21, 491, 41], 'F'),
                                            ('condenser', CONDENSER, [140, 261, 491, 281], 'N')):
            self.assertEqual((elements[key]['label'], elements[key]['bounds'], elements[key]['enabled']), (text, bounds, True))
            self.assertEqual(elements[key + '-shortcut']['label'], shortcut)
        self.assertEqual(chosen['input'], {'control': 'soil-enricher', 'click_viewport_point': [254, 31]})
        self.assertTrue(elements['minerals-advice-line-1']['clipped'])
        self.assertEqual(elements['minerals-advice-line-1']['bounds'], items(base)['minerals-advice-line-1']['bounds'])
        self.assertNotIn('clipped', elements['minerals-advice-line-3'])
        self.assertEqual(elements['close-tip']['bounds'], items(base)['close-tip']['bounds'])

    def test_observed_job_advance_and_improvement_flags(self):
        workers = [self.phases[name] for name in ('soil-enricher-issued', 'my3057', 'my3058', 'soil-enricher-completed')]
        self.assertEqual([point['native_turn'] for point in workers], [956, 957, 958, 959])
        self.assertEqual([point['painted_work_remaining'] for point in workers], [4, 3, 2, None])
        self.assertEqual([(point['worker']['runtime_id'], point['worker']['order_code'], point['worker']['movement_spent'],
                           point['worker']['work']) for point in workers],
                         [(395, 5, 3, 4), (384, 5, 3, 8), (382, 5, 3, 12), (379, 0, 3, 0)])
        self.assertEqual([point['work_tile']['items'] for point in workers], [537957378] * 3 + [538481666])
        self.assertEqual(workers[0]['work_tile']['items'] ^ workers[-1]['work_tile']['items'], 0x80000)
        self.assertEqual([point['work_tile']['tile_xy'] for point in workers], [SITE] * 4)
        self.assertEqual([point['oak']['minerals'] for point in workers], [3, 4, 5, 6])
        self.assertEqual([(point['all_faction_energy']['player:1'], point['oak_native_minerals']['mineral_surplus'],
                           point['oak']['project'], point['oak']['waiting']) for point in workers], [(0, 1, 72, [])] * 4)
        self.assertEqual(items(workers[-1])['tile-improvement']['label'], 'SOIL ENRICHER')
        self.assertEqual(items(workers[-1])['unit-moves']['label'], 'ALREADY MOVED')
        self.assertEqual(items(workers[-1])['unit-orders']['label'], 'NO ORDERS')
        self.assertEqual(self.output['outcome']['displayed_estimate_turns'], 4)
        self.assertEqual(self.output['outcome']['ordinary_turn_advances_after_assignment'], 3)

    def test_viewport_and_native_site_bindings(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and phase == 'soil-enricher-completed' and space == MAP_TILE and value == SITE
                            for kind, _, _, phase, space, value in geometry))
        projected = [value for kind, path, _, _, space, value in geometry if kind == 'point' and space == VIEWPORT_SPACE
                     and path[-1] == 'work_site_viewport_point']
        self.assertEqual(projected, [[576, 288]] * (len(PHASES) + 1))
        archive = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / archive.name
            path.parent.mkdir(parents=True)
            path.symlink_to(archive.resolve())
            indexed = list(locations(directory, ('rectangle', 'point')))
        workers = [row for row in indexed if row['pointer'].endswith('/worker')]
        self.assertEqual(len(workers), 16)
        for entry in workers:
            worker = self.phases[entry['checkpoint']]['worker']
            self.assertEqual((entry['point'], entry['fields']), ([worker['x'], worker['y']], ['x', 'y']))
            self.assertEqual(entry['actor'], {'kind': 'unit', 'owner_slot': worker['owner'],
                                              'native_slot': worker['runtime_id'], 'prototype_name': worker['prototype_name']})
        oak = [row for row in indexed if row['pointer'].endswith('/oak/tile')]
        self.assertEqual(len(oak), 16)
        self.assertTrue(all(entry['point'] == HOME and entry['actor'] == {
            'kind': 'base', 'owner_slot': 1, 'native_slot': 39,
        } for entry in oak))
        clicks = [row for row in indexed if row['pointer'].endswith('/input/click_viewport_point')]
        expected = [(point['id'], point['input']['control'], point['input']['click_viewport_point'])
                    for point in self.phases.values() if 'click_viewport_point' in point.get('input', {})]
        self.assertEqual(len(expected), 14)
        self.assertEqual([(row['checkpoint'], row['control_id'], row['point']) for row in clicks], expected)
        by_pointer = {row['pointer']: row for row in indexed}
        for entry in clicks:
            phase = entry['checkpoint']
            original = items(self.phases[phase])[entry['control_id']]
            control = by_pointer[entry['control_pointer']]
            self.assertEqual((control['checkpoint'], control['bounds']), (phase, original['bounds']))
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom, phase)


if __name__ == '__main__':
    unittest.main()
