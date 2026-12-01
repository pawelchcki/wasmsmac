"""Check actual original TRACE920 Photon Evasive production and movement."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t920-photon-hovertank-production'
DESIGN = 'workshop-t920-photon-hovertank'
PHASES = ('authoring-map-return', 'build-locator', 'build-oak-city', 'build-picker', 'build-photon-focused', 'photon-queued',
          'pending-turn', 'hive-satellite-notice', 'sunspot-disruption-notice', 'birth-settled', 'first-east-move')


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    archive = read_json(ROOT / f'observations/smacx-gog-2.0-{slug}.json')
    case, = suite['cases']
    return case, archive, validate_observations(archive, suite)[case['id']]


class WorkshopT920PhotonHovertankProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output = reference(SLUG)
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_pinned_load_and_reproduced_authoring_cancel_prefix(self):
        self.assertEqual(self.archive['repeat'], 2)
        meta = self.archive['reference']
        self.assertEqual(meta['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(meta['source_save_sha256'], self.case['input']['save_sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE920.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        _, _, original = reference(DESIGN)
        self.assertEqual(self.output['load'], original['load'])
        prefix = original['trace']
        self.assertEqual(self.output['replayed_workshop_checkpoints'], [row['id'] for row in prefix])
        self.assertEqual(self.points['authoring-map-return'], {**prefix[-1], 'id': 'authoring-map-return',
                         'input': {'control': 'base-locator', 'key': 'ctrl+b'}})
        catalog = next(row['production_picker'] for row in prefix if row['id'] == 'oak-photon-focused')
        self.assertEqual(self.points['build-photon-focused']['production_picker'], catalog)
        self.assertEqual(self.points['build-picker']['production_picker'], {**catalog, 'selected': 15})

    def test_actual_queue_confirmation_preserves_stock_treasury_and_existing_recon_tank(self):
        focus, queued, pending = (self.points[name] for name in PHASES[4:7])
        old = {'base_slot': 40, 'owner': 1, 'tile': [4, 38], 'project': -11, 'waiting': [], 'minerals': 42}
        self.assertEqual(focus['oak'], old)
        self.assertEqual(focus['input'], {'control': 'ok', 'click_viewport_point': [561, 515]})
        self.assertEqual(queued['oak'], {**old, 'project': 72})
        self.assertEqual(queued['painted_project_turns'], 0)
        self.assertEqual(queued['all_faction_energy'], focus['all_faction_energy'])
        self.assertEqual(queued['all_faction_energy']['player:1'], 614)
        self.assertEqual(queued['world'], pending['world'])
        self.assertEqual(pending['input'], {'control': 'turn-complete', 'click_viewport_point': [890, 584]})
        recon = self.output['outcome']['existing_recon_tank']
        self.assertEqual(recon, {'runtime_id': 257, 'owner': 1, 'x': 2, 'y': 38, 'prototype_id': 71,
                                 'prototype_name': 'Recon Tank', 'damage': 0, 'order_code': 2,
                                 'movement_spent': 0, 'work': 0, 'home_base_id': 39})
        for point in self.output['trace']:
            self.assertEqual(point['capital'], focus['capital'])
            native = point['world']['native']
            self.assertEqual([row for row in native['units'] if row['prototype_id'] == 71], [recon])
            self.assertEqual([row['id'] for row in native['players']], list(range(1, 8)))

    def test_both_original_notices_preserve_pending_photon_while_native_year_changes(self):
        pending, satellite, sunspot, born = (self.points[name] for name in PHASES[6:10])
        self.assertEqual((satellite['native_turn'], satellite['notice'], satellite['modal']), (921, 'hive-satellite', 1))
        self.assertEqual((sunspot['native_turn'], sunspot['notice'], sunspot['modal']), (922, 'sunspot-disruption', 1))
        self.assertEqual((born['native_turn'], born['modal']), (922, 0))
        self.assertEqual([(row['all_faction_energy']['player:1'], row['all_faction_energy']['player:2'])
                          for row in (pending, satellite, sunspot, born)], [(614, 55), (614, 72), (614, 110), (615, 110)])
        for point in (satellite, sunspot):
            self.assertEqual(point['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
            self.assertEqual(point['oak'], pending['oak'])
            self.assertFalse(any(row['prototype_id'] == 72 for row in point['world']['native']['units']))
        self.assertEqual(born['oak'], {**pending['oak'], 'minerals': 1})
        _, _, original = reference(DESIGN)
        initial = original['outcome']['applied_design']
        post = self.output['outcome']['design_after_birth']
        self.assertEqual(post, {**initial, 'flags': 5, 'prototyped': True})
        self.assertEqual(self.output['outcome']['ordinary_turns'], 1)

    def test_actual_east_move_keeps_distinct_friendly_actor_and_same_home(self):
        born, moved = (self.points[name] for name in PHASES[-2:])
        newborn = {'runtime_id': 302, 'owner': 1, 'x': 4, 'y': 38, 'prototype_id': 72, 'prototype_name': 'Photon Evasive',
                   'damage': 0, 'order_code': 0, 'movement_spent': 0, 'work': 0, 'home_base_id': 40}
        arrived = {**newborn, 'x': 6, 'movement_spent': 3}
        friend = {'runtime_id': 34, 'owner': 1, 'x': 6, 'y': 38, 'prototype_id': 64, 'prototype_name': 'Recon Speeder',
                  'damage': 0, 'order_code': 2, 'movement_spent': 0, 'work': 0, 'home_base_id': 40}
        self.assertEqual(self.output['outcome']['newborn'], newborn)
        self.assertEqual(self.output['outcome']['after_first_east'], arrived)
        self.assertEqual(self.output['outcome']['friendly_stacked_actor'], friend)
        self.assertEqual(born['input'], {'control': 'move-east', 'key': 'KP_Right'})
        for point, actor, stack in ((born, newborn, [friend]), (moved, arrived, [friend, arrived])):
            world = point['world']
            self.assertEqual(world['selection'], {'mode': 1, 'selected_native_slot': 302})
            self.assertEqual([row for row in world['native']['units'] if row['prototype_id'] == 72], [actor])
            self.assertEqual([row for row in world['native']['units'] if [row['x'], row['y']] == [6, 38]], stack)
            self.assertEqual(point['oak'], born['oak'])
            self.assertEqual(point['all_faction_energy'], born['all_faction_energy'])
            self.assertEqual(world['tiles'], born['world']['tiles'])

    def test_notice_hud_and_active_actor_coordinates(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        rects = {(phase, label, tuple(value)) for kind, _, label, phase, _, value in entries if kind == 'rectangle'}
        for phase in ('hive-satellite-notice', 'sunspot-disruption-notice'):
            self.assertIn((phase, 'OK', (182, 422, 840, 442)), rects)
        self.assertIn(('hive-satellite-notice', 'U.N. HEADQUARTERS (HIVE) BUILDS SKY HYDROPONICS LAB.', (389, 293, 764, 308)),
                      rects)
        self.assertIn(('first-east-move', 'MOVES: 2', (15, 698, 61, 707)), rects)
        projections = {(phase, path[-1]): value for kind, path, _, phase, space, value in entries
                       if kind == 'point' and space == VIEWPORT_SPACE}
        self.assertEqual(projections['birth-settled', 'actor_viewport_point'], [528, 312])
        self.assertEqual(projections['first-east-move', 'actor_viewport_point'], [624, 312])
        self.assertEqual(projections['birth-settled', 'stack_destination_viewport_point'], [624, 312])
        self.assertTrue(any(kind == 'point' and phase == 'first-east-move' and space == MAP_TILE and value == [6, 38]
                            for kind, _, _, phase, space, value in entries))

    def test_pointer_locations_bind_to_actual_controls_and_exclude_keyboard(self):
        source = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state_trace' / 'observations' / source.name
            path.parent.mkdir(parents=True)
            path.symlink_to(source)
            clicks = [row for row in locations(Path(tmp), ('point',)) if row['pointer'].endswith('/click_viewport_point')]

        self.assertEqual(len(clicks), 8)
        expected = []
        for stage in self.output['trace']:
            action = stage.get('input', {})
            if 'click_viewport_point' not in action:
                continue
            control, point = action['control'], action['click_viewport_point']
            (element,) = [row for row in stage['locations']['elements'] if row['id'] == control]
            left, top, right, bottom = element['bounds']
            self.assertTrue(left <= point[0] < right and top <= point[1] < bottom)
            expected.append((stage['id'], control, point, VIEWPORT_SPACE))
        self.assertEqual([(row['checkpoint'], row['label'], row['point'], row['space']) for row in clicks], expected)


if __name__ == '__main__':
    unittest.main()
