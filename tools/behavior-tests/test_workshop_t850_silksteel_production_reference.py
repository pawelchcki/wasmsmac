"""Check the exact original TRACE850 Silksteel Sentinels prototype birth."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t850-silksteel-production'
DESIGN = 'workshop-t850-silksteel-armor'
PHASES = ('silksteel-applied', 'capital-silksteel-focus', 'silksteel-queued', 'pending-turn', 'birth-settled')


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    archive = read_json(ROOT / f'observations/smacx-gog-2.0-{slug}.json')
    case, = suite['cases']
    return case, archive, validate_observations(archive, suite)[case['id']]


class WorkshopT850SilksteelProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output = reference(SLUG)
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_load_and_reproduced_original_workshop_prefix(self):
        self.assertEqual(self.archive['repeat'], 2)
        meta = self.archive['reference']
        self.assertEqual(meta['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(meta['source_save_sha256'], self.case['input']['save_sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE850.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        _, _, original = reference(DESIGN)
        self.assertEqual(self.output['load'], original['load'])
        prefix = original['trace'][:14]
        self.assertEqual(self.output['replayed_workshop_checkpoints'], [row['id'] for row in prefix])
        self.assertEqual(self.points['silksteel-applied'], next(row for row in prefix if row['id'] == 'silksteel-applied'))
        self.assertEqual(self.points['capital-silksteel-focus'],
                         {**prefix[-1], 'input': {'control': 'ok', 'click_viewport_point': [561, 515]}})

    def test_confirmed_project_and_pending_turn_preserve_native_stock_and_treasuries(self):
        focus, queued, pending = (self.points[name] for name in PHASES[1:4])
        before = focus['capital']
        self.assertEqual(before, {'base_slot': 39, 'owner': 1, 'tile': [0, 38], 'project': -29, 'waiting': [], 'minerals': 49})
        self.assertEqual(queued['capital'], {**before, 'project': 71})
        self.assertEqual(pending['capital'], queued['capital'])
        self.assertEqual(queued['painted_project_turns'], 0)
        self.assertEqual(queued['input'], {'control': 'close-city', 'click_viewport_point': [648, 524]})
        self.assertEqual(pending['input'], {'control': 'turn-complete', 'click_viewport_point': [890, 584]})
        self.assertEqual(pending['world'], queued['world'])
        for point in (focus, queued, pending):
            self.assertEqual(point['all_faction_energy'], focus['all_faction_energy'])
            self.assertEqual(point['all_faction_energy']['player:1'], 1149)
            self.assertEqual(point['native_design_registry'], focus['native_design_registry'])
            self.assertFalse(any(row['prototype_id'] == 71 for row in point['world']['native']['units']))

    def test_ordinary_turn_prototypes_design_and_spawns_selected_unit_at_home(self):
        before, after = (self.points[name] for name in PHASES[-2:])
        self.assertEqual((before['native_turn'], after['native_turn'], after['modal']), (851, 852, 0))
        self.assertEqual(self.output['outcome']['ordinary_turns'], 1)
        actor = {'runtime_id': 193, 'owner': 1, 'x': 0, 'y': 38, 'prototype_id': 71, 'prototype_name': 'Silksteel Sentinels',
                 'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': 39}
        self.assertEqual(after['actor'], actor)
        self.assertEqual(self.output['outcome']['native_actor'], actor)
        self.assertEqual([row for row in after['world']['native']['units'] if row['prototype_id'] == 71], [actor])
        self.assertEqual(after['world']['selection'], {'mode': 1, 'selected_native_slot': 193})
        initial = {'slot': 71, 'name': 'Silksteel Sentinels', 'chassis': 0, 'weapon': 1, 'armor': 3, 'reactor': 2,
                   'capacity': 0, 'cost': 3, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}
        self.assertEqual(self.output['outcome']['design_before'], initial)
        final = {**initial, 'flags': 5, 'prototyped': True}
        self.assertEqual(self.output['outcome']['design_after'], final)
        self.assertEqual(next(row for row in after['native_design_registry'] if row['slot'] == 71), final)
        self.assertEqual(after['capital'], {**before['capital'], 'minerals': 1})
        self.assertEqual(after['oak'], {**before['oak'], 'minerals': 5})
        self.assertEqual([after['all_faction_energy'][f'player:{owner}'] for owner in range(1, 8)], [1154, 0, 24, 110, 14, 17, 17])
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])

    def test_painted_build_notice_and_actor_project_to_actual_viewport(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        marked = {(phase, label, tuple(value)) for kind, _, label, phase, _, value in entries if kind == 'rectangle'}
        self.assertIn(('capital-silksteel-focus', 'OK', (512, 505, 612, 525)), marked)
        self.assertIn(('pending-turn', 'Turn Complete', (783, 572, 1016, 595)), marked)
        self.assertIn(('birth-settled', 'Children of Earth builds Silksteel Sentinels.', (294, 589, 529, 598)), marked)
        self.assertIn(('birth-settled', 'SILKSTEEL SENTINELS', (19, 642, 123, 651)), marked)
        projections = [(path[-1], value) for kind, path, _, _, space, value in entries
                       if kind == 'point' and space == VIEWPORT_SPACE]
        self.assertIn(('birth_viewport_point', [528, 312]), projections)
        self.assertIn(('capital_viewport_point', [528, 312]), projections)
        self.assertTrue(any(kind == 'point' and phase == 'birth-settled' and space == MAP_TILE and value == [0, 38]
                            for kind, _, _, phase, space, value in entries))


if __name__ == '__main__':
    unittest.main()
