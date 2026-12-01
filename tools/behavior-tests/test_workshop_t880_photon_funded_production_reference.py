"""Check actual original TRACE880 full Hurry and Photon Garrison birth."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t880-photon-funded-production'
DESIGN = 'workshop-t880-photon-wall'
PHASES = ('photon-applied', 'capital-photon-focus', 'photon-queued', 'full-hurry-offer', 'full-hurry-focused',
          'full-hurry-paid', 'pending-turn', 'birth-settled')


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    archive = read_json(ROOT / f'observations/smacx-gog-2.0-{slug}.json')
    case, = suite['cases']
    return case, archive, validate_observations(archive, suite)[case['id']]


class WorkshopT880PhotonFundedProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output = reference(SLUG)
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_load_and_reproduced_original_workshop_prefix(self):
        self.assertEqual(self.archive['repeat'], 2)
        meta = self.archive['reference']
        self.assertEqual(meta['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(meta['source_save_sha256'], self.case['input']['save_sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE880.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        _, _, original = reference(DESIGN)
        self.assertEqual(self.output['load'], original['load'])
        prefix = original['trace'][:14]
        self.assertEqual(self.output['replayed_workshop_checkpoints'], [row['id'] for row in prefix])
        self.assertEqual(self.points['photon-applied'], next(row for row in prefix if row['id'] == 'photon-applied'))
        self.assertEqual(self.points['capital-photon-focus'],
                         {**prefix[-1], 'input': {'control': 'ok', 'click_viewport_point': [561, 515]}})

    def test_full_quote_offer_and_focused_spend_leave_world_unchanged(self):
        focus, queued, offer, spend = (self.points[name] for name in PHASES[1:5])
        before = focus['capital']
        self.assertEqual(before, {'base_slot': 39, 'owner': 1, 'tile': [0, 38], 'project': -69, 'waiting': [], 'minerals': 1})
        self.assertEqual(queued['capital'], {**before, 'project': 71})
        self.assertEqual(queued['painted_project_turns'], 23)
        self.assertEqual(queued['input'], {'control': 'hurry', 'click_viewport_point': [187, 746]})
        self.assertEqual(offer['quote'], {'cost': 144, 'reserve': 928, 'selected': 'never-mind'})
        self.assertEqual(spend['quote'], {**offer['quote'], 'selected': 'spend'})
        self.assertEqual(offer['input'], {'control': 'spend', 'click_viewport_point': [328, 408]})
        self.assertEqual(spend['input'], {'control': 'ok', 'click_viewport_point': [510, 460]})
        for point, selected in ((offer, 'never-mind'), (spend, 'spend')):
            self.assertEqual(point['capital'], queued['capital'])
            self.assertEqual(point['all_faction_energy'], queued['all_faction_energy'])
            world = queued['world']
            self.assertEqual(point['world'], {**world, 'diplomacy': {**world['diplomacy'], 'modal': 1}})
            self.assertEqual([row['id'] for row in point['locations']['elements'] if row.get('selected')], [selected])

    def test_full_ok_changes_one_treasury_and_stored_minerals_before_any_birth(self):
        offer, paid, pending = (self.points[name] for name in ('full-hurry-offer', 'full-hurry-paid', 'pending-turn'))
        self.assertEqual(offer['all_faction_energy']['player:1'], 928)
        self.assertEqual(paid['all_faction_energy'], {**offer['all_faction_energy'], 'player:1': 784})
        self.assertEqual(self.output['outcome']['full_payment'], 144)
        self.assertEqual(self.output['outcome']['treasury_after_payment'], 784)
        self.assertEqual(paid['capital'], {**offer['capital'], 'minerals': 24})
        self.assertEqual(paid['painted_project_turns'], 0)
        self.assertEqual(paid['input'], {'control': 'close-city', 'click_viewport_point': [648, 524]})
        self.assertEqual(pending['input'], {'control': 'turn-complete', 'click_viewport_point': [890, 584]})
        self.assertEqual(pending['world'], paid['world'])
        native, diplomacy = offer['world']['native'], offer['world']['diplomacy']
        cities = [{**row, 'raw_minerals': 24} if row['runtime_id'] == 39 else row for row in native['bases']]
        queues = [paid['capital'] if row['base_slot'] == 39 else row for row in offer['world']['queues']]
        relationships = {**diplomacy['relationships'], 'player:1': {**diplomacy['relationships']['player:1'], 'energy': 784}}
        expect = {**offer['world'], 'native': {**native, 'bases': cities}, 'queues': queues,
                  'diplomacy': {**diplomacy, 'modal': 0, 'relationships': relationships}}
        self.assertEqual(paid['world'], expect)
        for point in self.output['trace'][:-1]:
            self.assertEqual(point['native_design_registry'], offer['native_design_registry'])
            self.assertFalse(any(row['prototype_id'] == 71 for row in point['world']['native']['units']))

    def test_ordinary_turn_prototypes_design_and_spawns_selected_unit_at_home(self):
        before, after = (self.points[name] for name in PHASES[-2:])
        self.assertEqual((before['native_turn'], after['native_turn'], after['modal']), (881, 882, 0))
        self.assertEqual(self.output['outcome']['ordinary_turns'], 1)
        actor = {'runtime_id': 238, 'owner': 1, 'x': 0, 'y': 38, 'prototype_id': 71, 'prototype_name': 'Photon Garrison',
                 'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': 39}
        self.assertEqual(after['actor'], actor)
        self.assertEqual(self.output['outcome']['native_actor'], actor)
        self.assertEqual([row for row in after['world']['native']['units'] if row['prototype_id'] == 71], [actor])
        self.assertEqual(after['world']['selection'], {'mode': 1, 'selected_native_slot': 238})
        initial = {'slot': 71, 'name': 'Photon Garrison', 'chassis': 0, 'weapon': 1, 'armor': 4, 'reactor': 2,
                   'capacity': 0, 'cost': 3, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}
        self.assertEqual(self.output['outcome']['design_before'], initial)
        final = {**initial, 'flags': 5, 'prototyped': True}
        self.assertEqual(self.output['outcome']['design_after'], final)
        self.assertEqual(next(row for row in after['native_design_registry'] if row['slot'] == 71), final)
        self.assertEqual(after['capital'], {**before['capital'], 'minerals': 1})
        self.assertEqual(after['oak'], {**before['oak'], 'minerals': 3})
        self.assertEqual([after['all_faction_energy'][f'player:{owner}'] for owner in range(1, 8)], [790, 28, 24, 110, 14, 17, 17])
        for point in self.output['trace']:
            self.assertEqual(point['capital_installed_facilities'], [1, 3, 4, 6, 7, 29])
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']]) for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile']) for row in world['entity_locations'][group]])

    def test_painted_quote_build_notice_and_actor_viewport(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        marked = {(phase, label, tuple(value)) for kind, _, label, phase, _, value in entries if kind == 'rectangle'}
        self.assertIn(('full-hurry-offer', 'SPEND 144 ENERGY CREDITS.', (212, 398, 809, 418)), marked)
        self.assertIn(('full-hurry-focused', 'OK', (212, 450, 809, 470)), marked)
        self.assertIn(('pending-turn', 'Turn Complete', (783, 572, 1016, 595)), marked)
        self.assertIn(('birth-settled', 'Children of Earth builds Photon Garrison.', (294, 589, 517, 598)), marked)
        self.assertIn(('birth-settled', 'PHOTON GARRISON', (26, 642, 116, 651)), marked)
        projections = [(path[-1], value) for kind, path, _, _, space, value in entries
                       if kind == 'point' and space == VIEWPORT_SPACE]
        self.assertIn(('birth_viewport_point', [528, 312]), projections)
        self.assertIn(('capital_viewport_point', [528, 312]), projections)
        self.assertTrue(any(kind == 'point' and phase == 'birth-settled' and space == MAP_TILE and value == [0, 38]
                            for kind, _, _, phase, space, value in entries))


if __name__ == '__main__':
    unittest.main()
