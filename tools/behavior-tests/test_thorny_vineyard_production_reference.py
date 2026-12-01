"""Check original BR641 founding, Rover Formers selection, and ordinary production."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases/thorny-vineyard-production.json'
REFERENCE = ROOT / 'state_trace/observations/smacx-gog-2.0-thorny-vineyard-production.json'
PHASES = ('loaded', 'naming', 'founded-notice', 'city-open', 'picker-open', 'picker-focused', 'queued',
          'shortfall-quote', 'shortfall-dismissed', 'pre-turn-map', 'post-turn-map', 'locator', 'city-reopened',
          'funded-quote', 'funded-dismissed', 'final-map')


class ThornyVineyardProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.archive = read_json(REFERENCE)
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_load_and_actual_founding(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(metadata['source_save_sha256'], self.case['input']['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 642, 'BR641.SAV'))
        self.assertEqual(tuple(self.points), PHASES)
        self.assertTrue(all(all(match['matched_scopes'].values()) for match in self.output['source_comparison'].values()))
        self.assertEqual({key: match['idle_peer_slot'] for key, match in self.output['source_comparison'].items()},
                         {key: {'sealed': 7, 'reloaded': 0} for key in ('reloaded', 'founded')})
        loaded, naming, found = (self.points[key] for key in ('loaded', 'naming', 'founded-notice'))
        self.assertIsNone(loaded['city'])
        self.assertEqual((loaded['selection']['selected_native_slot'], naming['selection']['selected_native_slot'],
                          found['selection']['selected_native_slot']), (144, 144, -1))
        self.assertEqual(naming['suggested_name'], 'THORNY VINEYARD')
        self.assertEqual(naming['gaian_units'], loaded['gaian_units'])
        self.assertEqual(found['gaian_units'], loaded['gaian_units'][:-1])
        self.assertEqual((found['city']['native']['population'], found['city']['native']['workers'],
                          found['city']['native']['doctor_codes']), (5, 3, [1, 1]))
        self.assertEqual(found['city']['queue'], {'base_slot': 45, 'owner': 1, 'tile': [39, 37],
                                                 'project': 65, 'waiting': [], 'minerals': 0})

    def test_real_rover_formers_offer_focus_and_confirm(self):
        opened, focused, queued = (self.points[key] for key in ('picker-open', 'picker-focused', 'queued'))
        self.assertEqual((opened['focus_index'], focused['focus_index']), (2, 5))
        self.assertEqual(opened['production_options'], focused['production_options'])
        self.assertEqual((len(opened['production_options']), opened['visible_count']), (24, 20))
        self.assertEqual(opened['production_options'][5], {'native_id': 67, 'label': 'Rover Formers'})
        card = {row['id']: row for row in focused['locations']['elements'] if row['parent'] == 'option-5'}
        self.assertEqual((card['former-option-turns']['label'], card['former-option-stats']['label']),
                         ('20 TURNS', '0-1-2'))
        self.assertEqual([point['city']['queue']['project'] for point in (opened, focused, queued)], [65, 65, 67])
        self.assertEqual(queued['city']['queue']['waiting'], [])
        self.assertEqual(queued['city']['queue']['minerals'], 0)
        self.assertTrue(queued['existing_design']['prototyped'])
        self.assertEqual(queued['existing_design'], self.points['loaded']['existing_design'])

    def test_shortfall_and_funded_quote_escapes_around_an_ordinary_turn(self):
        first, first_closed, stock, second, second_closed, ending = (self.points[key] for key in (
            'shortfall-quote', 'shortfall-dismissed', 'post-turn-map', 'funded-quote', 'funded-dismissed', 'final-map'))
        self.assertEqual(first['quote'], {'cost': 320, 'reserve': 314, 'full_payment_visible': False,
                                          'applicable_actions': ['never-mind', 'partial']})
        self.assertEqual(second['quote'], {'cost': 296, 'reserve': 315, 'full_payment_visible': True,
                                           'applicable_actions': ['never-mind', 'spend', 'partial']})
        self.assertEqual([point['input_key'] for point in (first, second)], ['Escape', 'Escape'])
        for point in (first, second):
            self.assertEqual([row['id'] for row in point['locations']['elements'] if row.get('selected')],
                             ['never-mind'])
        self.assertEqual([point['city']['queue']['minerals'] for point in
                          (first, first_closed, stock, second, second_closed, ending)], [0, 0, 2, 2, 2, 2])
        self.assertEqual([point['all_faction_energy']['player:1'] for point in
                          (first, first_closed, stock, second, second_closed, ending)], [314, 314, 315, 315, 315, 315])
        self.assertEqual(first['all_faction_energy'], first_closed['all_faction_energy'])
        self.assertEqual(stock['all_faction_energy'], ending['all_faction_energy'])
        self.assertEqual(ending['city']['queue'], {'base_slot': 45, 'owner': 1, 'tile': [39, 37],
                                                  'project': 67, 'waiting': [], 'minerals': 2})
        self.assertEqual(ending['native_turn'], 643)
        self.assertEqual([unit['runtime_id'] for unit in ending['gaian_units']], list(range(135, 143)))
        self.assertFalse(any(unit['prototype_id'] == 67 for unit in ending['gaian_units']))
        self.assertFalse(self.output['outcome']['observed_actor_birth'])

    def test_all_faction_positions_and_physical_geometry(self):
        worlds = [point['world'] for point in self.points.values() if 'world' in point]
        self.assertEqual(len(worlds), 8)
        for world in worlds:
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        controls = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('founded-notice', 'OK', (182, 422, 840, 442)), controls)
        self.assertIn(('picker-focused', 'Rover Formers', (177, 178, 307, 281)), controls)
        self.assertTrue(any(row['checkpoint'] == 'shortfall-quote' and row['label'] == 'MAKE PARTIAL PAYMENT.'
                            for row in entries))
        self.assertTrue(any(row['checkpoint'] == 'funded-quote' and row['label'] == 'SPEND 296 ENERGY CREDITS.'
                            for row in entries))
        self.assertTrue(any(row['checkpoint'] == 'final-map' and row['space'] == MAP_TILE and row['point'] == [39, 37]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
