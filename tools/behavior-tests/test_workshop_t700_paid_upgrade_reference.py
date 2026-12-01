"""Check the exact original TRACE700 paid Recon Speeder actor refit."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t700-paid-upgrade'
PHASES = ('first-offer', 'free-yes-to-all-focused', 'paid-offer', 'paid-yes-focused', 'engineer-after-paid-yes')


class WorkshopT700PaidUpgradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_frozen_opening_and_free_production_confirmation(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save_sha256'])
        prefix = RECORDS / 'smacx-gog-2.0-workshop-t700-free-upgrade.json'
        proof = self.output['verified_opening']
        self.assertEqual(proof['archive_sha256'], sha256(prefix.read_bytes()).hexdigest())
        self.assertEqual(proof['archive_sha256'], self.case['input']['source_archive_sha256'])
        original = read_json(prefix)['observations'][0]['output']
        self.assertEqual(proof['phases'], [row['id'] for row in original['trace'][:5]])
        self.assertEqual(tuple(self.points), PHASES)
        opened, free_focus, offered = (self.points[key] for key in PHASES[:3])
        self.assertEqual({key: value for key, value in opened.items() if key != 'input'},
                         {key: value for key, value in original['trace'][4].items() if key != 'input'})
        self.assertEqual([row['id'] for row in free_focus['locations']['elements'] if row.get('selected')], ['yes-to-all'])
        self.assertEqual((opened['input']['control'], free_focus['input']['control']), ('yes-to-all', 'ok'))
        self.assertEqual(opened['world'], free_focus['world'])
        self.assertEqual((opened['cities']['oak']['project'], offered['cities']['oak']['project']), (65, 64))
        self.assertEqual((opened['cities']['oak']['minerals'], offered['cities']['oak']['minerals']), (21, 21))
        self.assertEqual(opened['old_rovers'], offered['old_rovers'])
        self.assertEqual(opened['all_faction_energy'], offered['all_faction_energy'])
        origin, = self.output['outcome']['free_production_changes']
        self.assertEqual((origin['slot'], origin['before']['flags'], origin['after']['flags']), (64, 389, 133))

    def test_paid_yes_focus_then_exact_debit_and_living_actor_refit(self):
        offered, focused, final = (self.points[key] for key in PHASES[-3:])
        for point, expected in ((offered, 'field-no'), (focused, 'field-yes')):
            self.assertEqual(point['quote'], {'cost': 150, 'reserve': 333})
            self.assertEqual([row['id'] for row in point['locations']['elements'] if row.get('selected')], [expected])
        self.assertEqual((offered['input']['control'], focused['input']['control']), ('field-yes', 'ok'))
        self.assertEqual(offered['world'], focused['world'])
        self.assertEqual(offered['all_faction_energy'], focused['all_faction_energy'])
        self.assertEqual(final['all_faction_energy'], {**offered['all_faction_energy'], 'player:1': 183})
        self.assertEqual(final['cities'], offered['cities'])
        self.assertEqual(final['world']['queues'], offered['world']['queues'])
        self.assertEqual(final['world']['entity_locations'], offered['world']['entity_locations'])
        self.assertEqual(final['old_rovers'], [])
        self.assertEqual([row['runtime_id'] for row in final['refitted_actors']], [42, 43, 44, 45, 46])
        self.assertEqual({(row['owner'], row['x'], row['y'], row['home_base_id'], row['order_code'],
                           row['movement_spent']) for row in final['refitted_actors']}, {(1, 0, 38, -1, 2, 0)})
        refs = self.output['outcome']['refit']
        self.assertEqual([pair['before'] for pair in refs], offered['old_rovers'])
        self.assertEqual([pair['after'] for pair in refs], final['refitted_actors'])
        for pair in refs:
            self.assertEqual(pair['after'], {**pair['before'], 'prototype_id': 64, 'prototype_name': 'Recon Speeder'})

    def test_original_registry_and_declined_field_comparison(self):
        outcome = self.output['outcome']
        after = self.points['engineer-after-paid-yes']
        self.assertEqual([row['slot'] for row in outcome['paid_reply_through_engineer_design_changes']],
                         [1, 65, 66, 67, 127])
        by_slot = {row['slot']: row for row in after['native_design_registry']}
        self.assertEqual([(slot, by_slot[slot]['name'], by_slot[slot]['reactor']) for slot in (64, 65, 66, 67)],
                         [(64, 'Recon Speeder', 2), (65, 'Laser Needlejet', 2), (66, 'Fusion Formers', 2),
                          (67, 'Fusion Speeder Probe Team', 2)])
        self.assertNotIn(69, by_slot)
        refused = outcome['primary_declined_field_upgrade']
        self.assertEqual(refused['city_queues'], after['cities'])
        self.assertEqual(refused['all_faction_energy']['player:1'], 333)
        self.assertEqual(refused['original_designs']['65']['name'], 'Recon Rover')
        self.assertEqual(refused['original_designs']['69']['name'], 'Laser Needlejet')
        self.assertEqual(len(refused['old_rovers']), 5)

    def test_complete_native_positions_and_measured_location_index(self):
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            self.assertEqual(len(point['native_design_registry']), world['prototypes']['count'])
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
        self.assertIn(('free-yes-to-all-focused', 'YES TO ALL.', (182, 384, 839, 404)), controls)
        self.assertIn(('paid-yes-focused', 'YES, WE NEED TO MODERNIZE OUR WEAPONRY.', (183, 442, 838, 462)), controls)
        self.assertIn(('paid-yes-focused', 'OK', (183, 472, 838, 492)), controls)
        self.assertTrue(any(row['checkpoint'] == 'engineer-after-paid-yes' and row['space'] == MAP_TILE and row['point'] == [0, 38]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
