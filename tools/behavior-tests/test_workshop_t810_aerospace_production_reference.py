"""Check the exact original TRACE810 Workshop return and Aerospace production change."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t810-aerospace-production'
PHASES = ('load-settled', 'base-locator', 'children-city', 'production-picker', 'workshop-open',
          'workshop-cancelled', 'aerospace-focused', 'queued', 'map-return')


class WorkshopT810AerospaceProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_load_and_native_primary_samples(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE810.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        rows = {point['id']: point['primary_comparison'] for point in self.output['trace'] if 'primary_comparison' in point}
        self.assertEqual(set(rows), {'load-settled', 'aerospace-focused', 'queued', 'map-return'})
        for row in rows.values():
            self.assertEqual(row['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
            self.assertEqual(set(row['matched_scopes']), {'queues', 'prototype_registry', 'world_tiles', 'entity_locations',
                                                          'active_selection', 'native', 'diplomacy'})
            self.assertTrue(all(row['matched_scopes'].values()))
        self.assertEqual(self.points['load-settled']['input'], {'control': 'base-locator', 'key': 'ctrl+b'})
        self.assertEqual(self.points['base-locator']['input'], {'control': 'zoom', 'click_viewport_point': [567, 354]})
        self.assertEqual(self.points['children-city']['input'], {'control': 'change', 'click_viewport_point': [187, 724]})

    def test_original_workshop_opens_focused_current_design_and_cancel_restores(self):
        menu, workshop, cancelled = [self.points[key] for key in ('production-picker', 'workshop-open', 'workshop-cancelled')]
        self.assertEqual(menu['input'], {'control': 'workshop', 'click_viewport_point': [459, 515]})
        self.assertEqual(workshop['input'], {'control': 'cancel', 'click_viewport_point': [727, 525]})
        self.assertEqual(workshop['draft'], {'slot': 70, 'chassis_id': 1, 'weapon_id': 18, 'armor_id': 0,
                                            'reactor_id': 2, 'ability_flags': 8192, 'custom_name': ''})
        self.assertEqual(workshop['preview'], {'name': 'Fungicidal Fusion Formers', 'cost_minerals': 32, 'prototyped': True})
        self.assertIn('apply', [item['id'] for item in workshop['locations']['elements']])
        self.assertIsNone(cancelled['draft'])
        self.assertEqual(menu['production_picker']['selected'], 5)
        self.assertEqual(cancelled['production_picker'], menu['production_picker'])
        for key in ('world', 'native_design_registry', 'all_city_facilities', 'all_faction_energy', 'capital'):
            self.assertEqual(workshop[key], menu[key])
            self.assertEqual(cancelled[key], menu[key])
        production_cancel, = [item for item in cancelled['locations']['elements'] if item['id'] == 'cancel']
        self.assertIs(production_cancel['occluded'], True)

    def test_original_aerospace_card_focus_and_confirm_preserve_stock_and_installations(self):
        offered, focused, queued, closed = [self.points[key] for key in ('production-picker', 'aerospace-focused', 'queued', 'map-return')]
        catalogue = offered['production_picker']
        self.assertEqual((len(catalogue['options']), catalogue['first'], catalogue['visible_cells']), (23, 0, 20))
        self.assertEqual(catalogue['options'][19], {'native_id': 29, 'label': 'Aerospace Complex',
                                                      'details': ['55 turns', '+2 Morale:Air']})
        self.assertEqual(focused['production_picker'], {**catalogue, 'selected': 19})
        self.assertEqual(focused['world'], offered['world'])
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [561, 515]})
        start = {'base_slot': 44, 'owner': 1, 'tile': [0, 38], 'project': 70, 'minerals': 9, 'waiting': []}
        self.assertEqual(focused['capital'], start)
        self.assertEqual(queued['capital'], {**start, 'project': -29})
        self.assertEqual(closed['capital'], queued['capital'])
        native = offered['world']['native']
        self.assertEqual(queued['world']['native'], {**native, 'bases': [{**base, 'project_id': -29}
                          if base['runtime_id'] == 44 else base for base in native['bases']]})
        self.assertEqual(queued['world']['queues'], [queued['capital'] if row['base_slot'] == 44 else row
                                                    for row in offered['world']['queues']])
        self.assertEqual(closed['world'], queued['world'])
        self.assertEqual(queued['all_city_facilities'], offered['all_city_facilities'])
        capital, = [row for row in queued['all_city_facilities'] if row['base_slot'] == 44]
        self.assertEqual(capital['facility_ids'], [1, 3, 4, 6, 7])
        self.assertEqual(queued['all_faction_energy'], offered['all_faction_energy'])
        self.assertEqual(queued['all_faction_energy']['player:1'], 1012)

    def test_scope_and_all_original_city_unit_positions(self):
        offered = self.points['production-picker']['production_picker']
        outcomes = self.output['outcome']
        self.assertTrue(outcomes['native_catalogue_matches_primary'])
        self.assertEqual(outcomes['observed_city_satellite_offers'], {'Sky Hydroponics Lab': False, 'Nessus Mining Station': False,
                            'Orbital Power Transmitter': False, 'Orbital Defense Pod': False})
        self.assertNotIn('Orbital Defense Pod', [row['label'] for row in offered['options']])
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual(point['native_turn'], 811)
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertIn(77, world['native']['players'][0]['owned_tech_ids'])
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])
            self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native']['bases']],
                             [(row['base_slot'], row['owner'], row['tile']) for row in point['all_city_facilities']])

    def test_original_physical_card_hover_geometry_and_returned_map_locations(self):
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        expected_clicks = {f'/observations/0/output/trace/{index}/input/click_viewport_point': (
            self.output['trace'][index]['id'], self.output['trace'][index]['input']['control'],
            self.output['trace'][index]['input']['click_viewport_point']) for index in range(1, 8)}
        clicks = [row for row in entries if row['pointer'].endswith('/input/click_viewport_point')]
        self.assertEqual(len(clicks), 7)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['label'], row['point']) for row in clicks}, expected_clicks)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        controls = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('production-picker', 'WORKSHOP', (409, 505, 509, 525)), controls)
        self.assertIn(('workshop-open', 'CANCEL', (675, 515, 780, 535)), controls)
        self.assertIn(('workshop-cancelled', 'Cancel unit design', (673, 501, 781, 515)), controls)
        self.assertIn(('aerospace-focused', 'Aerospace Complex', (716, 393, 848, 498)), controls)
        self.assertIn(('aerospace-focused', 'Aerospace Complex', (717, 394, 847, 497)), controls)
        self.assertIn(('aerospace-focused', 'OK', (512, 505, 612, 525)), controls)
        self.assertTrue(any(row['checkpoint'] == 'map-return' and row['space'] == MAP_TILE and row['point'] == [0, 38]
                            for row in entries))
        self.assertTrue(any(row['checkpoint'] == 'map-return' and row['space'] == VIEWPORT_SPACE and row.get('point') == [528, 312]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
