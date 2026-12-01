"""Check the exact original TRACE700 free Recon Speeder proposal and reply outcomes."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t700-free-upgrade'
PHASES = ('MY2801', 'MY2802', 'MY2803', 'MY2804', 'first-offer', 'no-1-focused',
          'second-offer', 'no-2-focused', 'engineer-after-two-no')


class WorkshopT700FreeUpgradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_load_and_actual_research_prefix(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 701, 'TRACE700.SAV'))
        self.assertTrue(all(self.output['source_comparison']['matched_scopes'].values()))
        self.assertEqual(tuple(self.points), PHASES)
        self.assertEqual([self.points[key]['gaian_research']['research_accumulated'] for key in PHASES[:5]], [52, 55, 58, 61, 63])
        self.assertEqual([self.points[key]['gaian_research']['fusion_owned'] for key in PHASES[:5]],
                         [False, False, False, False, True])
        self.assertEqual([self.points[key]['gaian_research']['research_target'] for key in PHASES[:5]], [10, 10, 10, 10, -1])
        self.assertEqual([self.points[key]['cities']['oak']['minerals'] for key in PHASES[:4]], [18, 19, 20, 21])
        divergence = self.output['opening_prefix_primary_comparison']
        self.assertTrue(divergence[0]['native_actors_without_added_home_fields_equal'])
        self.assertFalse(divergence[1]['native_actors_without_added_home_fields_equal'])
        self.assertFalse(divergence[-1]['native_cities_equal'])

    def test_two_genuine_no_choices_and_frame_scoped_registry_deltas(self):
        before, first_focus, repeated, second_focus, final = (self.points[key] for key in PHASES[4:])
        picks = ('yes', 'no', 'yes', 'no')
        for point, focus in zip((before, first_focus, repeated, second_focus), picks, strict=True):
            self.assertEqual([item['id'] for item in point['locations']['elements'] if item.get('selected')], [focus])
        self.assertEqual([point['input']['control'] for point in (before, first_focus, repeated, second_focus)],
                         ['no', 'ok', 'no', 'ok'])
        for point in (first_focus, repeated, second_focus, final):
            self.assertEqual(point['cities'], before['cities'])
            self.assertEqual(point['old_rovers'], before['old_rovers'])
            self.assertEqual(point['all_faction_energy'], before['all_faction_energy'])
        self.assertEqual(len(before['old_rovers']), 5)
        self.assertEqual({(u['x'], u['y'], u['home_base_id']) for u in before['old_rovers']}, {(0, 38, -1)})
        outcome = self.output['outcome']
        once, = outcome['first_no_design_changes']
        self.assertEqual((once['slot'], once['before']['flags'], once['after']['flags']), (65, 5, 13))
        self.assertEqual(once['after'], {**once['before'], 'flags': 13})
        self.assertEqual([row['slot'] for row in outcome['second_no_to_engineer_design_changes']],
                         [1, 64, 65, 66, 67, 69, 127])
        original = {row['slot']: row for row in before['native_design_registry']}
        last = {row['slot']: row for row in final['native_design_registry']}
        self.assertEqual(original[64], {'slot': 64, 'name': 'Recon Speeder', 'chassis': 1, 'weapon': 1,
                                           'armor': 1, 'reactor': 2, 'capacity': 0, 'cost': 3, 'abilities': 0,
                                           'obsolete': 0, 'flags': 389, 'prototyped': True})
        self.assertEqual((original[65]['obsolete'], original[65]['reactor']), (2, 1))
        self.assertEqual((last[65]['obsolete'], last[65]['flags'], last[65]['reactor']), (0, 525, 1))

    def test_sealed_yes_to_all_and_paid_no_boundaries_are_distinct(self):
        primary = self.output['uninterrupted']
        proposed, accepted, engineering = primary['trace']
        self.assertEqual([point['cities']['oak']['project'] for point in (proposed, accepted, engineering)], [65, 64, 64])
        self.assertEqual([point['cities']['oak']['minerals'] for point in (proposed, accepted, engineering)], [21, 21, 21])
        changed, = primary['free_reply_design_changes']
        self.assertEqual((changed['slot'], changed['before']['flags'], changed['after']['flags']), (64, 389, 133))
        self.assertEqual(proposed['yes_to_all_viewport_point'], [224, 394])
        self.assertEqual(accepted['field_upgrade_quote'], {'cost': 150, 'reserve': 333})
        self.assertEqual([point['all_faction_energy']['player:1'] for point in (proposed, accepted, engineering)], [333, 333, 333])
        self.assertEqual(proposed['old_rovers'], engineering['old_rovers'])
        independent = self.points['engineer-after-two-no']
        self.assertEqual(independent['cities']['oak']['project'], 65)
        self.assertEqual((independent['all_faction_energy']['player:2'], engineering['all_faction_energy']['player:2']), (828, 831))
        self.assertEqual([{k: v for k, v in row.items() if k != 'home_base_id'} for row in independent['old_rovers']],
                         engineering['old_rovers'])
        self.assertFalse(self.output['outcome']['paid_prompt_observed_on_independent_route'])

    def test_complete_native_positions_and_measured_location_index(self):
        for point in [*self.output['trace'], *self.output['uninterrupted']['trace']]:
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
        self.assertIn(('first-offer', 'NO.', (182, 362, 839, 382)), controls)
        self.assertIn(('second-offer', 'YES TO ALL.', (182, 384, 839, 404)), controls)
        self.assertIn(('engineer-after-two-no', 'OK', (181, 322, 841, 342)), controls)
        self.assertTrue(any(row['checkpoint'] == 'engineer-after-two-no' and row['space'] == MAP_TILE and row['point'] == [4, 38]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
