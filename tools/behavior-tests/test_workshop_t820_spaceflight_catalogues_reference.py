"""Check both exact original TRACE820 catalogues and their independent Cancel results."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t820-spaceflight-catalogues'
PHASES = ('load-settled', 'first-locator', 'locator-oak-selected', 'oak-city', 'oak-picker', 'oak-scrolled',
          'oak-page-restored', 'oak-cancelled', 'oak-map', 'second-locator', 'locator-capital-selected',
          'capital-city', 'capital-picker', 'capital-cancelled', 'final-map')


class WorkshopT820SpaceflightCatalogueTests(unittest.TestCase):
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
        self.assertEqual(self.output['load']['original_file'], 'TRACE820.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        comparisons = {point['id']: point['primary_comparison'] for point in self.output['trace'] if 'primary_comparison' in point}
        self.assertEqual(set(comparisons), {'load-settled', 'oak-picker', 'oak-cancelled', 'capital-picker',
                                               'capital-cancelled', 'final-map'})
        for row in comparisons.values():
            self.assertEqual(row['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
            self.assertEqual(set(row['matched_scopes']), {'queues', 'prototype_registry', 'world_tiles', 'entity_locations',
                                                          'active_selection', 'native', 'diplomacy'})
            self.assertTrue(all(row['matched_scopes'].values()))
        for phase, choice in (('first-locator', 'children'), ('locator-oak-selected', 'oak'),
                              ('second-locator', 'oak'), ('locator-capital-selected', 'children')):
            self.assertEqual([row['id'] for row in self.points[phase]['locations']['elements'] if row.get('selected')], [choice])

    def test_complete_native_catalogues_and_scoped_satellite_offer_absence(self):
        oak, capital = [self.points[key]['production_picker'] for key in ('oak-picker', 'capital-picker')]
        expected = self.output['outcome']['verified_complete_catalogues']
        for name, picker, city, count, index, turns in (('oak', oak, 45, 27, 22, '26 turns'),
                                                       ('capital', capital, 44, 24, 19, '45 turns')):
            self.assertEqual((picker['city_slot'], len(picker['options']), picker['first'], picker['visible_cells'],
                              picker['selected']), (city, count, 0, 20, 19))
            slot = {'native_id': 29, 'label': 'Aerospace Complex', 'details': [turns, '+2 Morale:Air']}
            self.assertEqual(picker['options'][index], slot)
            self.assertEqual(expected[name]['aerospace_native_index'], index)
            self.assertEqual(expected[name]['aerospace'], slot)
            self.assertIs(expected[name]['aerospace_visible_on_open'], index < 20)
            absence = expected[name]['satellite_offers']
            self.assertEqual(absence, {'Sky Hydroponics Lab': False, 'Nessus Mining Station': False,
                                       'Orbital Power Transmitter': False, 'Orbital Defense Pod': False})
            self.assertTrue(set(absence).isdisjoint(row['label'] for row in picker['options']))
        self.assertEqual({row['label'] for row in oak['options']} - {row['label'] for row in capital['options']},
                         {'(Relocate) Headquarters', 'Perimeter Defense', 'Energy Bank'})
        self.assertEqual(oak['options'][19]['label'], 'Hab Complex')
        self.assertEqual(capital['options'][19]['label'], 'Aerospace Complex')

    def test_oak_real_scroll_reveals_card_and_preserves_focus(self):
        initial, scrolled, restored = (self.points[key] for key in ('oak-picker', 'oak-scrolled', 'oak-page-restored'))
        p = initial['production_picker']
        self.assertEqual(initial['input'], {'control': 'scroll-down', 'click_viewport_point': [876, 488]})
        self.assertEqual(scrolled['input'], {'control': 'scroll-up', 'click_viewport_point': [876, 99]})
        self.assertEqual(scrolled['production_picker'], {**p, 'first': 5})
        self.assertEqual(restored['production_picker'], p)
        self.assertEqual(self.output['outcome']['oak_page_first_indices'], [0, 5, 0])
        for phase, want in ((initial, False), (scrolled, True), (restored, False)):
            visible = [row for row in phase['locations']['elements'] if row['role'] == 'option']
            self.assertEqual(len(visible), 20)
            self.assertEqual(any(row['id'] == 'option-22' for row in visible), want)
            self.assertEqual([row['id'] for row in visible if row.get('selected')], ['option-19'])
            self.assertEqual(phase['world'], initial['world'])
        self.assertEqual(p['options'][21], {'native_id': 27, 'label': 'Command Center',
                                            'details': ['-6 turns', '+2 Morale:Land']})

    def test_both_original_cancels_preserve_projects_and_all_faction_positions(self):
        start = self.points['load-settled']
        origin = start['world']
        for phase in ('oak-page-restored', 'capital-picker'):
            self.assertEqual(self.points[phase]['input'], {'control': 'cancel', 'click_viewport_point': [665, 515]})
        self.assertEqual(self.output['outcome']['queues_after_both_cancels'], [
            {'base_slot': 44, 'owner': 1, 'tile': [0, 38], 'project': -29, 'waiting': [], 'minerals': 19},
            {'base_slot': 45, 'owner': 1, 'tile': [4, 38], 'project': -24, 'waiting': [], 'minerals': 38}])
        for point in self.output['trace']:
            self.assertEqual(point['native_turn'], 821)
            self.assertEqual(point['all_faction_energy'], start['all_faction_energy'])
            self.assertEqual(point['all_city_facilities'], start['all_city_facilities'])
            self.assertEqual(point['native_design_registry'], start['native_design_registry'])
            world = point['world']
            self.assertEqual(world, {**origin, 'diplomacy': {**origin['diplomacy'], 'modal': point['modal']}})
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertTrue({66, 77} <= set(world['native']['players'][0]['owned_tech_ids']))
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])

    def test_real_controls_card_and_returned_map_locations(self):
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        receipt_indices = (*range(1, 8), *range(9, 14))
        expected_clicks = {f'/observations/0/output/trace/{index}/input/click_viewport_point': (
            self.output['trace'][index]['id'], self.output['trace'][index]['input']['control'],
            self.output['trace'][index]['input']['click_viewport_point']) for index in receipt_indices}
        clicks = [row for row in entries if row['pointer'].endswith('/input/click_viewport_point')]
        self.assertEqual(len(clicks), 12)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['label'], row['point']) for row in clicks}, expected_clicks)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        rects = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('oak-scrolled', 'Aerospace Complex', (446, 393, 578, 498)), rects)
        self.assertIn(('oak-scrolled', '-6 TURNS', (359, 477, 393, 484)), rects)
        self.assertIn(('capital-picker', 'Aerospace Complex', (716, 393, 848, 498)), rects)
        for phase in ('oak-page-restored', 'capital-picker'):
            self.assertIn((phase, 'CANCEL', (615, 505, 715, 525)), rects)
        points = {row['checkpoint']: set() for row in entries}
        for row in entries:
            if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE:
                points[row['checkpoint']].add(tuple(row['point']))
        self.assertTrue({(336, 312), (528, 312)} <= points['oak-map'])
        self.assertTrue({(528, 312), (720, 312)} <= points['final-map'])
        self.assertTrue(any(row['checkpoint'] == 'final-map' and row['space'] == MAP_TILE and row['point'] == [4, 38]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
