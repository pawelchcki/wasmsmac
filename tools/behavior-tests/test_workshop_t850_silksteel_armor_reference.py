"""Check the exact original TRACE850 Silksteel Armor Workshop sequence."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent
SLUG = 'workshop-t850-silksteel-armor'
CASES = ROOT / f'state_trace/cases/{SLUG}.json'
ARCHIVE = ROOT / f'state_trace/observations/smacx-gog-2.0-{SLUG}.json'
PHASES = ('load-settled', 'workshop', 'laser-infantry', 'armor-picker', 'silksteel-draft', 'silksteel-focused-picker',
          'silksteel-picker-dismissed', 'silksteel-applied', 'workshop-done', 'base-locator', 'children-city',
          'children-choose-production', 'capital-first-page', 'capital-silksteel-focus', 'capital-cancelled', 'final-map')


class WorkshopT850SilksteelArmorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.archive = read_json(ARCHIVE)
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_load_and_uninterrupted_technology_unlock(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertEqual(reference['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.output['load']['original_file'], 'TRACE850.SAV')
        unlock = self.output['source_unlock']
        self.assertEqual((unlock['native_turn'], unlock['technology'], unlock['owner']), (846, 11, 1))
        self.assertEqual([row['bounds'] for row in unlock['locations']['elements']],
                         [[398, 136, 627, 175], [257, 474, 370, 488]])
        self.assertEqual(tuple(self.points), PHASES)
        origin = self.points['load-settled']
        self.assertIn(11, origin['world']['native']['players'][0]['owned_tech_ids'])
        self.assertEqual(origin['primary_comparison']['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
        self.assertTrue(all(origin['primary_comparison']['matched_scopes'].values()))

    def test_actual_armor_page_and_escape_draft_lifecycle(self):
        before, focused = (self.points[phase] for phase in ('armor-picker', 'silksteel-focused-picker'))
        wanted = ['NO ARMOR', 'SYNTHMETAL ARMOR', 'PLASMA STEEL ARMOR', 'SILKSTEEL ARMOR', 'PULSE 3 ARMOR']
        for point, selected in ((before, 'cell-0-0'), (focused, 'cell-0-3')):
            rows = {row['id']: row for row in point['locations']['elements']}
            self.assertEqual([row['id'] for row in rows.values() if row.get('selected')], [selected])
            self.assertEqual(rows['armor-picker']['bounds'], [239, 168, 784, 546])
            self.assertEqual(rows['cell-0-3']['bounds'], [567, 172, 672, 263])
            self.assertEqual(rows['cell-0-3-shielding']['bounds'], [571, 251, 615, 260])
            self.assertEqual(rows['cell-0-3-value']['bounds'], [662, 250, 669, 259])
            self.assertEqual(point['armor_picker']['labelled_cells'], wanted)
            self.assertEqual(point['armor_picker']['cell_count'], 14)
            self.assertEqual(point['armor_picker']['silksteel_shielding'], 4)
        self.assertEqual(before['input'], {'control': 'cell-0-3', 'click_viewport_point': [619, 216]})
        self.assertEqual(focused['input'], {'control': 'dismiss-armor-picker', 'key': 'Escape'})
        old = self.points['laser-infantry']
        draft, dismissed = (self.points[phase] for phase in ('silksteel-draft', 'silksteel-picker-dismissed'))
        self.assertEqual(draft['draft'], {**old['draft'], 'slot': 71, 'armor_id': 3})
        self.assertEqual(draft['draft'], focused['draft'])
        self.assertEqual(draft['draft'], dismissed['draft'])
        self.assertEqual(old['preview']['prototype_status'], 'PROTOTYPE COMPLETE')
        self.assertEqual((draft['preview']['roster_highlight'], dismissed['preview']['roster_highlight']), (2, 5))
        self.assertEqual((draft['preview']['status'], dismissed['preview']['status']),
                         ('NEW DESIGN BASED ON OLD', 'DESIGNING NEW UNIT (SLOT #8)'))
        for point in (draft, dismissed):
            self.assertEqual(point['preview']['cost_minerals'], 24)
            self.assertEqual(point['preview']['prototype_status'], 'PROTOTYPE COST: 24')
            self.assertFalse(any(row['slot'] == 71 for row in point['native_design_registry']))

    def test_apply_registers_only_new_design_and_retains_all_seven_factions(self):
        points = self.points
        baseline = points['load-settled']
        applied = points['silksteel-applied']
        self.assertEqual(self.output['outcome']['applied_design'],
                         {'slot': 71, 'name': 'Silksteel Sentinels', 'chassis': 0, 'weapon': 1, 'armor': 3,
                          'reactor': 2, 'capacity': 0, 'cost': 3, 'abilities': 0, 'obsolete': 0,
                          'flags': 1, 'prototyped': False})
        self.assertEqual(self.output['outcome']['source_flags'], [197, 69])
        self.assertEqual(self.output['outcome']['source_obsolete'], 0)
        self.assertEqual(points['silksteel-picker-dismissed']['input'], {'control': 'apply', 'click_viewport_point': [295, 499]})
        self.assertEqual(applied['input'], {'control': 'done', 'click_viewport_point': [295, 525]})
        self.assertFalse(next(row for row in applied['locations']['elements'] if row['id'] == 'apply')['visible'])
        self.assertIsNone(points['workshop-done']['draft'])
        roster = {row['slot']: row for row in baseline['native_design_registry']}
        unchanged_world = baseline['world']
        for point in self.output['trace']:
            if point['id'] == 'laser-infantry':
                roster[68] = {**roster[68], 'flags': 69}
            if point['id'] == 'silksteel-applied':
                roster[71] = self.output['outcome']['applied_design']
            self.assertEqual(point['native_design_registry'], [roster[slot] for slot in sorted(roster)])
            self.assertEqual(point['all_faction_energy'], baseline['all_faction_energy'])
            world = point['world']
            diplomacy = {**unchanged_world['diplomacy'], 'modal': point['modal']}
            self.assertEqual(world, {**unchanged_world, 'prototypes': world['prototypes'], 'diplomacy': diplomacy})
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])

    def test_actual_production_scroll_focus_and_cancel(self):
        first, revealed, focus = (self.points[key] for key in ('children-choose-production', 'capital-first-page',
                                                             'capital-silksteel-focus'))
        pages = [point['production_picker'] for point in (first, revealed, focus)]
        self.assertEqual([(page['first'], page['selected']) for page in pages], [(5, 20), (0, 20), (0, 3)])
        self.assertEqual([len(page['options']) for page in pages], [24, 24, 24])
        self.assertEqual(self.output['outcome']['offers'], [
            {'native_id': 68, 'label': 'Laser Infantry', 'details': ['0 turns', '2-1-1*2']},
            {'native_id': 71, 'label': 'Silksteel Sentinels', 'details': ['0 turns', '2-4-1*2']}])
        self.assertEqual(first['input'], {'control': 'scroll-up', 'click_viewport_point': [876, 99]})
        self.assertEqual(revealed['input'], {'control': 'option-3', 'click_viewport_point': [583, 136]})
        self.assertEqual(focus['input'], {'control': 'cancel', 'click_viewport_point': [665, 515]})
        self.assertEqual(self.output['outcome']['capital_after_cancel'], {'base_slot': 39, 'owner': 1, 'tile': [0, 38],
                                                                        'project': -29, 'waiting': [], 'minerals': 49})
        self.assertEqual(self.points['final-map']['oak'], {'base_slot': 40, 'owner': 1, 'tile': [4, 38],
                                                        'project': 67, 'waiting': [], 'minerals': 4})

    def test_indexed_coordinates_have_measured_spaces(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertTrue(entries)
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        rects = {(checkpoint, label, tuple(bounds)) for kind, _, label, checkpoint, _, bounds in entries
                 if kind == 'rectangle'}
        self.assertIn(('armor-picker', 'SILKSTEEL ARMOR', (567, 172, 672, 263)), rects)
        self.assertIn(('capital-silksteel-focus', 'Silksteel Sentinels', (581, 69, 713, 174)), rects)
        self.assertIn(('capital-silksteel-focus', '0 TURNS', (631, 153, 662, 160)), rects)
        self.assertIn(('capital-silksteel-focus', 'CANCEL', (615, 505, 715, 525)), rects)
        self.assertTrue(any(checkpoint == 'final-map' and space == MAP_TILE and point == [4, 38]
                            for kind, _, _, checkpoint, space, point in entries if kind == 'point'))


if __name__ == '__main__':
    unittest.main()
