"""Check actual original TRACE910 Algorithmic Enhancement and production offer."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t910-algorithmic-probe'
PHASES = ('load-settled', 'workshop', 'fusion-probe', 'ability-picker', 'algorithmic-focused', 'algorithmic-draft',
          'algorithmic-reopened', 'ability-dialog-cancelled', 'algorithmic-applied', 'workshop-done', 'base-locator',
          'locator-oak-selected', 'oak-city', 'oak-choose-production', 'oak-enhanced-focus', 'oak-cancelled', 'final-map')
NAME = 'Enhanced Fusion Speeder Probe T'


class WorkshopT910AlgorithmicProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / f'cases/{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_load_and_actual_nanominiaturization_award(self):
        self.assertEqual(self.archive['repeat'], 2)
        executable = self.archive['reference']['executable_sha256']
        self.assertEqual(executable, '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE910.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        unlock = self.output['source_unlock']
        self.assertEqual((unlock['native_turn'], unlock['technology'], unlock['owner']), (909, 42, 1))
        self.assertEqual([row['bounds'] for row in unlock['locations']['elements']],
                         [[362, 136, 663, 167], [256, 491, 404, 505]])
        origin = self.points['load-settled']
        self.assertIn(42, origin['world']['native']['players'][0]['owned_tech_ids'])
        self.assertEqual(origin['primary_comparison']['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
        self.assertTrue(all(origin['primary_comparison']['matched_scopes'].values()))

    def test_actual_picker_focus_ok_and_reopen_cancel(self):
        first, focused, edited, reopened, closed = (self.points[name] for name in PHASES[3:8])
        labels = ['NO SPECIAL ABILITY', 'DEEP RADAR: SEES 2 SPACES', 'COMM JAMMER: +50% VS. FAST UNITS',
                  'POLYMORPHIC ENCRYPTION: X2 COST TO SUBVERT', 'ALGORITHMIC ENHANCEMENT: HALVES PROBE TEAM FAILURE']
        for point, selected in ((first, 0), (focused, 4), (reopened, 0)):
            entries = {row['id']: row for row in point['locations']['elements']}
            self.assertEqual([row['id'] for row in entries.values() if row.get('selected')], [f'option-{selected}'])
            self.assertEqual(point['ability_picker'], {'selected_row': selected, 'labels': labels,
                                                      'algorithmic_enhancement_add_on_cost': 1})
            self.assertEqual(entries['dialog']['bounds'], [199, 296, 825, 473])
            self.assertEqual(entries['option-4']['bounds'], [211, 412, 811, 428])
            self.assertEqual(entries['option-4-cost']['bounds'], [760, 414, 805, 426])
        self.assertEqual(first['input'], {'control': 'option-4', 'click_viewport_point': [390, 420]})
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [359, 453]})
        self.assertEqual(first['draft'], focused['draft'])
        self.assertEqual(edited['draft'], {**first['draft'], 'slot': 71, 'ability_flags': 268435456})
        self.assertEqual(reopened['draft'], edited['draft'])
        self.assertEqual(reopened['input'], {'control': 'cancel', 'click_viewport_point': [663, 453]})
        self.assertEqual(closed['draft'], edited['draft'])
        self.assertEqual(closed['preview'], edited['preview'])
        self.assertEqual(edited['preview']['status'], 'NEW DESIGN BASED ON OLD')

    def test_apply_preserves_all_actors_and_commits_the_observed_recipe(self):
        points = self.points
        baseline = points['load-settled']
        applied = points['algorithmic-applied']
        design = {'slot': 71, 'name': NAME, 'chassis': 1, 'weapon': 21, 'armor': 1, 'reactor': 2, 'capacity': 0,
                  'cost': 5, 'abilities': 268435456, 'obsolete': 0, 'flags': 261, 'prototyped': True}
        self.assertEqual(self.output['outcome']['applied_design'], design)
        self.assertEqual(self.output['outcome']['source_flags'], [133, 5])
        self.assertEqual(self.output['outcome']['source_obsolete'], 0)
        self.assertEqual(points['ability-dialog-cancelled']['input'], {'control': 'apply', 'click_viewport_point': [295, 499]})
        self.assertFalse(next(row for row in applied['locations']['elements'] if row['id'] == 'apply')['visible'])
        self.assertIsNone(points['workshop-done']['draft'])
        old, new = (points[name]['preview'] for name in ('fusion-probe', 'algorithmic-applied'))
        self.assertEqual([old['cost_minerals'], new['cost_minerals']], [32, 40])
        self.assertEqual([old['prototype_status'], new['prototype_status']], ['PROTOTYPE COMPLETE'] * 2)
        self.assertEqual(new['name'], 'ENHANCED FUSION SPEEDER PROBE TEAM')
        roster = {row['slot']: row for row in baseline['native_design_registry']}
        unchanged = baseline['world']
        native = unchanged['native']
        self.assertEqual(self.output['outcome']['oak_doctor_codes_on_city_open'],
                         {'before': [3, 1, 3, 1], 'after': [3, 1, 1, 1]})
        for point in self.output['trace']:
            if point['id'] == 'oak-city':
                native = {**native, 'bases': [{**row, 'doctor_codes': [3, 1, 1, 1]}
                                              if row['runtime_id'] == 40 else row for row in native['bases']]}
            if point['id'] == 'fusion-probe':
                roster[67] = {**roster[67], 'flags': 5}
            if point['id'] == 'algorithmic-applied':
                roster[71] = design
            self.assertEqual(point['native_design_registry'], [roster[slot] for slot in sorted(roster)])
            self.assertEqual(point['all_faction_energy'], baseline['all_faction_energy'])
            world = point['world']
            self.assertEqual(world, {**unchanged, 'native': native, 'prototypes': world['prototypes'],
                                     'diplomacy': {**unchanged['diplomacy'], 'modal': point['modal']}})
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])

    def test_both_original_probe_offers_and_oak_cancel(self):
        picker, focused = (self.points[name] for name in ('oak-choose-production', 'oak-enhanced-focus'))
        native = picker['production_picker']
        self.assertEqual((native['first'], native['selected'], native['city_slot'], native['visible_cells']), (0, 15, 40, 20))
        self.assertEqual(len(native['options']), 26)
        self.assertEqual(focused['production_picker'], {**native, 'selected': 8})
        self.assertEqual(self.output['outcome']['offers'], [
            {'native_id': 67, 'label': 'Fusion Speeder Probe Team', 'details': ['0 turns', '0-2-2*2']},
            {'native_id': 71, 'label': NAME, 'details': ['8 turns', '0-2-2*2']}])
        self.assertEqual(picker['input'], {'control': 'option-8', 'click_viewport_point': [632, 231]})
        self.assertEqual(focused['input'], {'control': 'cancel', 'click_viewport_point': [665, 515]})
        self.assertEqual(self.output['outcome']['oak_after_cancel'], {'base_slot': 40, 'owner': 1, 'tile': [4, 38],
                                                                  'project': -11, 'waiting': [], 'minerals': 32})
        self.assertEqual(self.points['final-map']['capital'], {'base_slot': 39, 'owner': 1, 'tile': [0, 38],
                                                            'project': -69, 'waiting': [], 'minerals': 1})

    def test_indexed_ability_roster_picker_and_map_bounds(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        rects = {(phase, label, tuple(bounds)) for kind, _, label, phase, _, bounds in entries if kind == 'rectangle'}
        self.assertIn(('ability-picker', 'ALGORITHMIC ENHANCEMENT: HALVES PROBE TEAM FAILURE', (211, 412, 811, 428)), rects)
        self.assertIn(('oak-enhanced-focus', NAME, (581, 177, 713, 282)), rects)
        self.assertIn(('oak-enhanced-focus', '8 turns', (632, 261, 662, 268)), rects)
        points = {(phase, path[-1]): xy for kind, path, _, phase, space, xy in entries
                  if kind == 'point' and space == VIEWPORT_SPACE}
        self.assertEqual(points['load-settled', 'oak_viewport_point'], [720, 408])
        self.assertEqual(points['final-map', 'oak_viewport_point'], [528, 312])
        self.assertTrue(any(kind == 'point' and phase == 'final-map' and space == MAP_TILE and xy == [4, 38]
                            for kind, _, _, phase, space, xy in entries))


if __name__ == '__main__':
    unittest.main()
