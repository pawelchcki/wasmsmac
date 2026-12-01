"""Check original TRACE930 same-turn activation and renewed artillery."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t930-shard-battery-recovery'
TARGETING = 'workshop-t930-shard-battery-targeting'
PRODUCTION = 'workshop-t930-paradrop-artillery-presets'
PHASES = ('spent-origin', 'spent-menu', 'spent-action', 'activation-picker', 'activation-focused', 'reactivated',
          'reactivated-map', 'same-turn-refusal', 'next-turn-ready', 'ready-menu', 'ready-action', 'ready-targeting',
          'cleared-targeting', 'cleared-shot-failed')
ALREADY = 'THAT UNIT HAS ALREADY MOVED THIS TURN.'
FAILED = 'ARTILLERY BOMBARDMENT FAILED.'
IDLE = {'mode': 0, 'selected_native_slot': -1}


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    archive = read_json(ROOT / f'observations/smacx-gog-2.0-{slug}.json')
    case, = suite['cases']
    return case, archive, validate_observations(archive, suite)[case['id']]


def items(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT930ShardBatteryRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output = reference(SLUG)
        cls.phases = {row['id']: row for row in cls.output['trace']}

    def test_exact_load_and_both_original_prefixes(self):
        _, _, source = reference(TARGETING)
        _, _, production = reference(PRODUCTION)
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['source_save_sha256'])
        self.assertEqual(self.output['load'], source['load'])
        self.assertEqual(self.output['replayed_production_checkpoints'], [point['id'] for point in production['trace']])
        self.assertEqual(self.output['replayed_targeting_checkpoints'], [point['id'] for point in source['trace']])
        self.assertEqual(tuple(self.phases), PHASES)
        self.assertEqual(self.phases['spent-origin'], {**source['trace'][-1], 'id': 'spent-origin',
                         'input': {'control': 'map-menu', 'click_viewport_point': [51, 538]}})
        self.assertEqual(self.output['outcome']['spent_actor'], source['outcome']['after_actor'])

    def test_original_disabled_fire_and_three_actor_activation_picker(self):
        action, picker, focused, active = (self.phases[name] for name in PHASES[2:6])
        orders = items(action)
        self.assertEqual(orders['action-row-1']['label'], 'LONG RANGE FIRE')
        self.assertFalse(orders['action-row-1']['enabled'])
        self.assertEqual(orders['action-row-17']['label'], 'ACTIVATE (MOVE NOW)')
        self.assertTrue(orders['action-row-17']['enabled'])
        self.assertEqual(action['input'], {'control': 'action-row-17', 'click_viewport_point': [209, 351]})
        for point in (picker, focused):
            selection = items(point)
            self.assertEqual([(selection[name]['label'], selection[name]['selected']) for name in ('battery', 'speeder', 'probe')],
                             [('GREEN SHARD BATTERY', True), ('VERY GREEN (+) RECON SPEEDER', False),
                              ('HARDENED FUSION SPEEDER PROBE TEAM', False)])
            self.assertEqual(point['world']['selection'], IDLE)
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [360, 469]})
        self.assertEqual(active['world']['selection'], {'mode': 1, 'selected_native_slot': 313})
        self.assertEqual(items(active)['unit-moves']['label'], 'ALREADY MOVED')

    def test_same_turn_shortcut_refusal_preserves_selected_spent_actor(self):
        before, refused = (self.phases[name] for name in ('reactivated-map', 'same-turn-refusal'))
        self.assertEqual(before['input'], {'control': 'long-range-fire', 'key': 'f'})
        self.assertEqual(items(refused)['field-notice']['label'], ALREADY)
        self.assertEqual(items(refused)['field-notice']['bounds'], [405, 528, 616, 539])
        self.assertEqual(refused['world'], before['world'])
        self.assertEqual(refused['sampled_tiles'], before['sampled_tiles'])
        actor, = [unit for unit in refused['world']['native']['units'] if unit['owner'] == 1 and unit['prototype_id'] == 72]
        self.assertEqual(actor, self.output['outcome']['spent_actor'])
        self.assertEqual(actor['movement_spent'], 6)
        self.assertEqual(refused['input'], {'control': 'turn-complete', 'click_viewport_point': [888, 584]})

    def test_ordinary_turn_selects_sole_design_at_new_native_slot_with_full_moves(self):
        old, ready, action = (self.phases[name] for name in ('same-turn-refusal', 'next-turn-ready', 'ready-action'))
        outcome = self.output['outcome']
        self.assertEqual((old['native_turn'], ready['native_turn'], ready['modal']), (932, 933, 0))
        self.assertEqual(ready['world']['selection'], {'mode': 1, 'selected_native_slot': 308})
        self.assertEqual(outcome['renewed_actor'], {**outcome['spent_actor'], 'runtime_id': 308, 'movement_spent': 0})
        self.assertEqual(items(ready)['unit-moves']['label'], 'MOVES: 2')
        self.assertEqual(len(old['world']['native']['units']), 314)
        self.assertEqual(len(ready['world']['native']['units']), 309)
        self.assertEqual([row for row in ready['world']['queues'] if row['owner'] == 1],
                         [row for row in old['world']['queues'] if row['owner'] == 1])
        self.assertEqual(ready['world']['diplomacy']['relationships']['player:1']['energy'], 305)
        self.assertEqual(ready['world']['diplomacy']['relationships']['player:2']['energy'], 492)
        self.assertEqual([row['id'] for row in ready['world']['native']['players']], list(range(1, 8)))
        self.assertTrue(items(action)['action-row-1']['enabled'])
        self.assertEqual(action['input'], {'control': 'action-row-1', 'click_viewport_point': [200, 31]})

    def test_cleared_tile_is_targetable_and_actual_failed_shot_spends_movement_only(self):
        aim, result = (self.phases[name] for name in PHASES[-2:])
        outcome = self.output['outcome']
        self.assertEqual((aim['target_tile_xy'], aim['target_viewport_point']), ([8, 38], [720, 312]))
        self.assertTrue(items(aim)['aiming-cursor']['enabled'])
        self.assertEqual(aim['input'], {'control': 'aiming-cursor', 'click_viewport_point': [720, 312]})
        self.assertEqual(items(result)['field-notice']['label'], FAILED)
        self.assertEqual(items(result)['field-notice']['bounds'], [429, 528, 592, 539])
        self.assertEqual(items(result)['unit-moves']['label'], 'ALREADY MOVED')
        tile = outcome['cleared_tile']
        self.assertEqual((tile['items'], tile['occupant_slot'], tile['native_unit_slots'], tile['native_base_slots']),
                         (537920512, 2, [], []))
        self.assertEqual(aim['sampled_tiles'], result['sampled_tiles'])
        self.assertEqual(outcome['after_second_shot'], {**outcome['renewed_actor'], 'movement_spent': 6})
        native = aim['world']['native']
        units = [outcome['after_second_shot'] if row['runtime_id'] == 308 else row for row in native['units']]
        self.assertEqual(result['world'], {**aim['world'], 'selection': IDLE, 'native': {**native, 'units': units}})

    def test_original_measurement_spaces_and_native_target_points(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        picker = items(self.phases['activation-picker'])
        self.assertEqual(picker['activate-dialog']['bounds'], [199, 281, 825, 489])
        self.assertEqual(picker['selected-actor-outline']['bounds'], [211, 324, 261, 362])
        motions = {(phase, path[-1]): value for kind, path, _, phase, space, value in entries
                   if kind == 'point' and space == VIEWPORT_SPACE}
        self.assertEqual(motions['cleared-targeting', 'target_viewport_point'], [720, 312])
        self.assertEqual(motions['next-turn-ready', 'source_viewport_point'], [528, 312])
        self.assertTrue(any(kind == 'point' and phase == 'cleared-shot-failed' and space == MAP_TILE and value == [8, 38]
                            for kind, _, _, phase, space, value in entries))

    def test_exact_original_activation_and_target_pointer_locations(self):
        source = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state_trace' / 'observations' / source.name
            path.parent.mkdir(parents=True)
            path.symlink_to(source)
            entries = list(locations(Path(tmp), ('point',)))
        for field, count in (('click_viewport_point', 11), ('pointer_viewport_point', 1)):
            rows = [row for row in entries if row['pointer'].endswith(f'/input/{field}')]
            self.assertEqual(len(rows), count)
            self.assertEqual({row['space'] for row in rows}, {VIEWPORT_SPACE})
            self.assertEqual({row['checkpoint']: row['point'] for row in rows}, {
                stage['id']: stage['input'][field] for stage in self.output['trace'] if field in stage.get('input', {})
            })
        origins = [row for row in entries if row['pointer'].endswith('/source_tile_xy')]
        self.assertEqual([(row['checkpoint'], row['space'], row['point']) for row in origins],
                         [(phase, MAP_TILE, [4, 38]) for phase in PHASES])


if __name__ == '__main__':
    unittest.main()
