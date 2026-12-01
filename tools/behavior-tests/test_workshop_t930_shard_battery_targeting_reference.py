"""Check actual original TRACE930 Long Range Fire and farm destruction."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t930-shard-battery-targeting'
PRODUCTION = 'workshop-t930-paradrop-artillery-presets'
PHASES = ('action-origin', 'menu-targeting', 'far-targeting', 'far-refused', 'far-rearmed', 'local-targeting',
          'quit-question', 'quit-declined', 'local-cancelled', 'local-rearmed', 'farm-destroyed')
OUT_OF_RANGE = 'TARGET IS OUT OF RANGE.'
SUCCESS = 'ARTILLERY BOMBARDMENT SUCCESSFUL! FARM DESTROYED.'


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    archive = read_json(ROOT / f'observations/smacx-gog-2.0-{slug}.json')
    case, = suite['cases']
    return case, archive, validate_observations(archive, suite)[case['id']]


def items(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT930ShardBatteryTargetingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output = reference(SLUG)
        cls.phases = {row['id']: row for row in cls.output['trace']}

    def test_exact_load_and_original_production_prefix(self):
        _, _, source = reference(PRODUCTION)
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['source_save_sha256'])
        self.assertEqual(self.output['load'], source['load'])
        self.assertEqual(self.output['replayed_production_checkpoints'], [point['id'] for point in source['trace']])
        self.assertEqual(tuple(self.phases), PHASES)
        self.assertEqual(self.phases['action-origin'], {**source['trace'][-1], 'id': 'action-origin',
                         'input': {'control': 'action-row-1', 'click_viewport_point': [200, 31]}})
        self.assertEqual(self.output['outcome']['before_actor'], source['outcome']['first_field_actor'])

    def test_original_far_warning_and_local_reticle(self):
        menu, far, refused, rearmed, near = (self.phases[phase] for phase in PHASES[1:6])
        self.assertEqual(items(menu)['aiming-cursor']['bounds'], [187, 19, 213, 45])
        for point in (far, rearmed):
            self.assertEqual(point['target_tile_xy'], [10, 38])
            self.assertEqual(point['reported_pointer_viewport_point'], point['target_viewport_point'])
            self.assertEqual(point['target_viewport_point'], [816, 312])
            self.assertEqual(items(point)['aiming-cursor']['bounds'], [803, 300, 829, 326])
            self.assertFalse(items(point)['aiming-cursor']['enabled'])
        self.assertEqual(far['input'], {'control': 'aiming-cursor', 'click_viewport_point': [816, 312]})
        self.assertEqual(items(refused)['field-notice']['label'], OUT_OF_RANGE)
        self.assertEqual(items(refused)['field-notice']['bounds'], [450, 528, 573, 539])
        self.assertNotIn('aiming-cursor', items(refused))
        self.assertEqual(refused['input'], {'control': 'long-range-fire', 'key': 'f'})
        self.assertEqual(near['target_tile_xy'], [8, 38])
        self.assertEqual(near['target_viewport_point'], [720, 312])
        self.assertEqual(items(near)['aiming-cursor']['bounds'], [705, 297, 736, 328])
        self.assertTrue(items(near)['aiming-cursor']['enabled'])

    def test_escape_opens_quit_and_original_default_no_exits_aiming(self):
        nearby, ask, declined, cancelled, rearmed = (self.phases[phase] for phase in PHASES[5:10])
        self.assertEqual(nearby['input'], {'control': 'escape', 'key': 'Escape'})
        self.assertEqual(ask['modal'], 1)
        self.assertEqual(items(ask)['quit-question']['label'], 'DO YOU REALLY WANT TO QUIT?')
        self.assertTrue(items(ask)['quit-no']['selected'])
        self.assertFalse(items(ask)['quit-yes']['selected'])
        self.assertEqual(items(ask)['ok']['bounds'], [183, 472, 838, 492])
        self.assertEqual(ask['input'], {'control': 'ok', 'click_viewport_point': [511, 482]})
        self.assertEqual(declined['modal'], 0)
        self.assertEqual(cancelled['reported_pointer_viewport_point'], nearby['reported_pointer_viewport_point'])
        self.assertNotIn('aiming-cursor', items(cancelled))
        self.assertEqual(items(cancelled)['unit-moves']['label'], 'MOVES: 2')
        self.assertEqual(items(rearmed)['aiming-cursor'], items(nearby)['aiming-cursor'])
        self.assertEqual(rearmed['input'], {'control': 'aiming-cursor', 'click_viewport_point': [720, 312]})

    def test_confirmation_destroys_farm_and_spends_actor_moves(self):
        near, fired = (self.phases[phase] for phase in PHASES[-2:])
        outcome = self.output['outcome']
        self.assertEqual(outcome['empty_target_notice'], SUCCESS)
        self.assertEqual(outcome['after_actor'], {**outcome['before_actor'], 'movement_spent': 6})
        self.assertEqual(near['world']['selection'], {'mode': 1, 'selected_native_slot': 313})
        self.assertEqual(fired['world']['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual(items(fired)['bombardment-banner']['label'] + ' ' + items(fired)['farm-destroyed-banner']['label'], SUCCESS)
        self.assertEqual(items(fired)['farm-paint-change']['bounds'], [674, 292, 768, 336])
        self.assertEqual(items(fired)['unit-moves']['label'], 'ALREADY MOVED')
        source, local, far = near['sampled_tiles']
        self.assertEqual(source['tile_xy'], [4, 38])
        self.assertIn(313, source['native_unit_slots'])
        self.assertEqual(source['native_base_slots'], [40])
        for tile in (local, far):
            self.assertEqual(tile['occupant_slot'], 2)
            self.assertEqual(tile['native_unit_slots'], [])
            self.assertEqual(tile['native_base_slots'], [])
        self.assertEqual(outcome['target_tile_before'], local)
        self.assertEqual(outcome['target_tile_after'], {**local, 'items': 537920512})
        self.assertEqual((local['items'], local['items'] ^ outcome['target_tile_after']['items']), (537953280, 32768))
        self.assertEqual(fired['sampled_tiles'], [source, outcome['target_tile_after'], far])

    def test_full_actor_and_world_scope_of_the_result(self):
        initial = self.phases['action-origin']['world']
        for checkpoint in self.output['trace'][1:-1]:
            self.assertEqual(checkpoint['world'], {**initial, 'diplomacy': {**initial['diplomacy'], 'modal': checkpoint['modal']}})
        current = self.phases['farm-destroyed']['world']
        result = self.output['outcome']['after_actor']
        units = [result if row['runtime_id'] == 313 else row for row in initial['native']['units']]
        expected = {**initial, 'native': {**initial['native'], 'units': units}, 'selection': {'mode': 0, 'selected_native_slot': -1},
                    'diplomacy': {**initial['diplomacy'], 'modal': 0}, 'tiles': current['tiles']}
        self.assertEqual(current, expected)
        self.assertNotEqual(current['tiles']['sha256'], initial['tiles']['sha256'])
        self.assertEqual(current['tiles']['count'], initial['tiles']['count'])
        self.assertEqual([row['id'] for row in current['native']['players']], list(range(1, 8)))

    def test_actual_viewport_and_native_geometry_remain_distinct(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        path_points = {(phase, path[-1]): value for kind, path, _, phase, space, value in entries
                       if kind == 'point' and space == VIEWPORT_SPACE}
        self.assertEqual(path_points['local-targeting', 'target_viewport_point'], [720, 312])
        self.assertEqual(path_points['far-targeting', 'reported_pointer_viewport_point'], [816, 312])
        self.assertEqual(path_points['farm-destroyed', 'source_viewport_point'], [528, 312])
        self.assertTrue(any(kind == 'point' and phase == 'farm-destroyed' and space == MAP_TILE and value == [8, 38]
                            for kind, _, _, phase, space, value in entries))

    def test_exact_original_click_and_pointer_move_locations(self):
        source = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state_trace' / 'observations' / source.name
            path.parent.mkdir(parents=True)
            path.symlink_to(source)
            entries = list(locations(Path(tmp), ('point',)))
        for field, count in (('click_viewport_point', 4), ('pointer_viewport_point', 3)):
            rows = [row for row in entries if row['pointer'].endswith(f'/input/{field}')]
            self.assertEqual(len(rows), count)
            self.assertEqual({row['space'] for row in rows}, {VIEWPORT_SPACE})
            self.assertEqual({row['checkpoint']: row['point'] for row in rows}, {
                stage['id']: stage['input'][field] for stage in self.output['trace'] if field in stage.get('input', {})
            })


if __name__ == '__main__':
    unittest.main()
