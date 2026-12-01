"""Check the exact original BR641 full-payment and live Rover Formers birth."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
OBSERVATIONS = ROOT / 'state_trace/observations'
SLUG = 'thorny-vineyard-funded-production'


class ThornyVineyardFundedProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(OBSERVATIONS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_world_and_frozen_organic_prefix(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save_sha256'])
        prefix = self.output['verified_prefix']
        fallback = OBSERVATIONS / 'smacx-gog-2.0-thorny-vineyard-production.json'
        self.assertEqual(prefix['source_sha256'], sha256(fallback.read_bytes()).hexdigest())
        self.assertEqual(prefix['source_sha256'], self.case['input']['source_archive_sha256'])
        origin = read_json(fallback)['observations'][0]['output']
        self.assertEqual(prefix['source_comparison'], origin['source_comparison'])
        self.assertEqual(prefix['phases'], [row['id'] for row in origin['trace'][:14]])
        self.assertEqual(prefix['phases'][-1], 'funded-quote')
        original_quote = {key: value for key, value in origin['trace'][13].items() if key != 'input_key'}
        paid_quote = {key: value for key, value in self.points['funded-quote'].items() if key != 'input'}
        self.assertEqual(paid_quote, original_quote)

    def test_only_confirmed_full_price_changes_treasury_and_stock(self):
        points = self.points
        quoted, selected, paid, preturn = (points[key] for key in
                                           ('funded-quote', 'full-payment-selected', 'paid-city', 'paid-map'))
        self.assertEqual((quoted['input']['control'], selected['input']['control']), ('spend', 'ok'))
        self.assertEqual([row['id'] for row in selected['locations']['elements'] if row.get('selected')], ['spend'])
        self.assertEqual(selected['quote'], {'cost': 296, 'reserve': 315, 'selected': 'spend',
                                             'full_payment_visible': True})
        self.assertEqual(quoted['world'], selected['world'])
        self.assertEqual([point['city']['queue']['minerals'] for point in (quoted, selected, paid, preturn)],
                         [2, 2, 40, 40])
        self.assertEqual(quoted['all_faction_energy'], selected['all_faction_energy'])
        expected_energy = {**selected['all_faction_energy'], 'player:1': 19}
        self.assertEqual((paid['all_faction_energy'], preturn['all_faction_energy']), (expected_energy, expected_energy))
        self.assertEqual(paid['world'], preturn['world'])
        self.assertEqual(paid['world']['native']['units'], selected['world']['native']['units'])
        self.assertEqual(paid['world']['entity_locations'], selected['world']['entity_locations'])
        self.assertEqual(paid['world']['queues'], [
            paid['city']['queue'] if row['base_slot'] == 45 else row for row in selected['world']['queues']
        ])
        self.assertEqual(paid['city']['queue']['waiting'], [])
        self.assertEqual(paid['city']['queue']['project'], 67)

    def test_new_supported_actor_between_notice_and_settlement(self):
        notice, born = (self.points[key] for key in ('solar-flares-notice', 'born'))
        self.assertEqual((notice['native_turn'], notice['pending_year'], notice['modal'], notice['flare_word']),
                         (644, 2744, 1, 1))
        self.assertEqual((notice['city']['queue']['minerals'], notice['all_faction_energy']['player:1']), (40, 19))
        for point in self.output['trace'][:-1]:
            self.assertFalse(any(unit['prototype_id'] == 67 for unit in point['gaian_units']))
        self.assertEqual((born['native_turn'], born['modal']), (644, 0))
        actor = self.output['outcome']['actor']
        self.assertEqual(actor, {
            'runtime_id': 148, 'owner': 1, 'x': 39, 'y': 37, 'prototype_id': 67,
            'prototype_name': 'Rover Formers', 'damage': 0, 'order_code': 0,
            'movement_spent': 0, 'work': 0, 'home_base_id': 45,
        })
        self.assertEqual(born['gaian_units'], [*notice['gaian_units'], actor])
        self.assertEqual(born['selection'], {'mode': 1, 'selected_native_slot': 148})
        self.assertEqual(born['city']['queue'], {**notice['city']['queue'], 'minerals': 2})
        self.assertEqual(born['all_faction_energy'], {**notice['all_faction_energy'], 'player:1': 20})
        self.assertEqual(len({point['existing_design']['flags'] for point in self.output['trace']}), 1)
        self.assertTrue(born['existing_design']['prototyped'])

    def test_all_faction_positions_and_measured_location_index(self):
        for point in self.output['trace']:
            world = point['world']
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
        self.assertIn(('full-payment-selected', 'SPEND 296 ENERGY CREDITS.', (212, 398, 809, 418)), controls)
        self.assertIn(('solar-flares-notice', 'OK', (182, 422, 840, 442)), controls)
        self.assertIn(('born', 'ROVER FORMERS', (29, 642, 111, 651)), controls)
        self.assertIn(('born', 'THORNY VINEYARD', (14, 670, 100, 680)), controls)
        self.assertTrue(any(row['checkpoint'] == 'born' and row['space'] == MAP_TILE and row['point'] == [39, 37]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
