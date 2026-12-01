"""Check the exact original TRACE770 specialized Formers design and queue."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t770-fungicidal-formers'
PHASES = ('load-settled', 'workshop', 'weapon-picker', 'terraformer', 'armor-picker', 'unarmored', 'ability-picker',
          'fungicide-focused', 'fungicide-preview', 'applied', 'workshop-done', 'base-locator', 'children-city',
          'production-picker', 'production-focused', 'queued', 'hurry-quote', 'hurry-cancelled')
PARTS = ('chassis_id', 'weapon_id', 'armor_id', 'reactor_id', 'ability_flags')


class WorkshopT770FungicidalFormersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_original_copy_and_native_primary_samples(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE770.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        sampled = {point['id']: point['primary_comparison'] for point in self.output['trace'] if 'primary_comparison' in point}
        self.assertEqual(set(sampled), {'load-settled', 'applied', 'queued', 'hurry-cancelled'})
        for row in sampled.values():
            self.assertEqual(row['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
            self.assertEqual(set(row['matched_scopes']), {'queues', 'prototype_registry', 'world_tiles', 'entity_locations',
                                                          'active_selection', 'native', 'diplomacy'})
            self.assertTrue(all(row['matched_scopes'].values()))

    def test_real_native_draft_progression_and_preview_price(self):
        for phase, recipe in (('workshop', (1, 5, 10, 2, 0)), ('weapon-picker', (1, 5, 10, 2, 0)),
                              ('terraformer', (1, 18, 10, 2, 0)), ('armor-picker', (1, 18, 10, 2, 0)),
                              ('unarmored', (1, 18, 0, 2, 0)), ('ability-picker', (1, 18, 0, 2, 0)),
                              ('fungicide-focused', (1, 18, 0, 2, 0)), ('fungicide-preview', (1, 18, 0, 2, 8192)),
                              ('applied', (1, 18, 0, 2, 8192))):
            draft = self.points[phase]['draft']
            self.assertEqual(draft, dict(zip(PARTS, recipe, strict=True), slot=70, custom_name=''))
        for phase, name, minerals in (('workshop', 'CHAOS SPEEDER', 72), ('terraformer', 'FUSION FORMERS MK2', 56),
                                      ('unarmored', 'FUSION FORMERS', 24), ('fungicide-preview', 'FUNGICIDAL FUSION FORMERS', 32),
                                      ('applied', 'FUNGICIDAL FUSION FORMERS', 32)):
            self.assertEqual(self.points[phase]['preview'], {'name': name, 'cost_minerals': minerals})
        for phase, selected in (('ability-picker', 'none'), ('fungicide-focused', 'fungicide')):
            options = [row for row in self.points[phase]['locations']['elements'] if row['role'] == 'option']
            self.assertEqual(len(options), 6)
            self.assertEqual([row['id'] for row in options if row.get('selected')], [selected])
            self.assertEqual(self.points[phase]['draft']['ability_flags'], 0)
        after = self.points['applied']
        apply, = [row for row in after['locations']['elements'] if row['id'] == 'apply']
        self.assertIs(apply['visible'], False)
        self.assertEqual(after['input']['control'], 'done')

    def test_original_apply_obsoletes_old_formers_and_city_ok_only_switches_project(self):
        before = {row['slot']: row for row in self.points['load-settled']['native_design_registry']}
        self.assertNotIn(70, before)
        self.assertEqual(before[66]['obsolete'], 0)
        after = {row['slot']: row for row in self.points['applied']['native_design_registry']}
        result = self.output['outcome']
        new = {'slot': 70, 'name': 'Fungicidal Fusion Formers', 'chassis': 1, 'weapon': 18, 'armor': 0, 'reactor': 2,
               'capacity': 0, 'cost': 4, 'abilities': 8192, 'obsolete': 0, 'flags': 269, 'prototyped': True}
        self.assertEqual(after, {**before, 66: {**before[66], 'obsolete': 2}, 70: new})
        self.assertEqual(result['authored_design'], new)
        offered, focused = (self.points[key] for key in ('production-picker', 'production-focused'))
        picker = offered['production_picker']
        self.assertEqual((picker['selected'], picker['first'], len(picker['options']), picker['visible_cells']), (21, 5, 23, 20))
        self.assertEqual(picker['options'][5], {'native_id': 70, 'label': new['name'], 'details': ['15 turns', '0-1-2*2']})
        self.assertNotIn('Fusion Formers', [row['label'] for row in picker['options']])
        self.assertEqual(focused['production_picker'], {**picker, 'selected': 5})
        self.assertEqual(offered['world'], focused['world'])
        self.assertEqual(offered['capital'], {'base_slot': 44, 'tile': [0, 38], 'owner': 1,
                                               'project': -69, 'minerals': 2, 'waiting': []})
        self.assertEqual(result['queued_city'], {**offered['capital'], 'project': 70})
        queued = self.points['queued']
        before_native = focused['world']['native']
        self.assertEqual(queued['world']['native'], {**before_native, 'bases': [
            {**base, 'project_id': 70} if base['runtime_id'] == 44 else base for base in before_native['bases']]})
        self.assertEqual(queued['world']['entity_locations'], focused['world']['entity_locations'])
        self.assertEqual(queued['all_faction_energy'], focused['all_faction_energy'])

    def test_real_hurry_quote_dismisses_without_payment_or_production_turn(self):
        queued, offered, cancelled = [self.points[key] for key in ('queued', 'hurry-quote', 'hurry-cancelled')]
        self.assertEqual(offered['quote'], {'cost': 210, 'reserve': 841, 'selected': 'never-mind'})
        self.assertEqual(offered['input'], {'control': 'dismiss-hurry', 'key': 'Escape'})
        self.assertEqual([option['label'] for option in offered['locations']['elements'] if option.get('selected')], ['NEVER MIND.'])
        for field in ('world', 'all_faction_energy', 'capital', 'native_design_registry', 'oak'):
            self.assertEqual(cancelled[field], queued[field])
        self.assertTrue(self.output['outcome']['hurry_dismissed_without_payment'])
        for point in self.output['trace']:
            self.assertFalse(any((unit['owner'], unit['prototype_id']) == (1, 70) for unit in point['world']['native']['units']))
            self.assertEqual(point['native_turn'], 771)

    def test_all_faction_positions_and_painted_picker_locations(self):
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(point['all_faction_energy']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        receipt_indices = (*range(1, 10), *range(11, 16))
        expected_clicks = {f'/observations/0/output/trace/{index}/input/click_viewport_point': (
            self.output['trace'][index]['id'], self.output['trace'][index]['input']['control'],
            self.output['trace'][index]['input']['click_viewport_point']) for index in receipt_indices}
        clicks = [row for row in entries if row['pointer'].endswith('/input/click_viewport_point')]
        self.assertEqual(len(clicks), len(receipt_indices))
        self.assertEqual({row['pointer']: (row['checkpoint'], row['label'], row['point']) for row in clicks}, expected_clicks)
        rectangles = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('weapon-picker', 'TERRAFORMING UNIT', (567, 454, 672, 544)), rectangles)
        self.assertIn(('armor-picker', 'NO ARMOR', (243, 172, 348, 263)), rectangles)
        self.assertIn(('fungicide-focused', 'FUNGICIDE TANKS: CLEAR FUNGUS AT DOUBLE SPEED', (211, 422, 811, 438)), rectangles)
        self.assertIn(('fungicide-preview', 'APPLY', (243, 489, 348, 509)), rectangles)
        self.assertIn(('production-focused', 'Fungicidal Fusion Formers', (177, 70, 307, 173)), rectangles)
        self.assertIn(('hurry-cancelled', "HURRIES THIS BASE'S PRODUCTION", (104, 722, 271, 736)), rectangles)
        changed, = [row for row in self.points['hurry-cancelled']['locations']['elements'] if row['id'] == 'change']
        self.assertEqual(changed['bounds'], [139, 714, 237, 722])
        self.assertIs(changed['occluded'], True)
        self.assertTrue(any(row['checkpoint'] == 'queued' and row['space'] == MAP_TILE and row['point'] == [0, 38]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
