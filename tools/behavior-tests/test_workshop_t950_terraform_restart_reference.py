"""Check the original TRACE950 Soil Enricher restart and ordinary completion."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t950-terraform-restart'
CANCEL, SOIL = 'workshop-t950-terraform-cancel', 'workshop-t950-soil-enricher'
PHASES = ('next-year-after-cancel', 'restart-root-menu', 'restart-terraform-menu', 'restart-issued', '957-society-power',
          'my3058-restarted', '958-uhq-power', '958-society-power', 'restart-completed')
VIEWPORT, SITE = [1024, 768], [5, 37]


def reference(slug):
    suite = read_json(ROOT / f'cases/{slug}.json')
    path = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
    archive = read_json(path)
    return suite['cases'][0], archive, validate_observations(archive, suite)[slug], sha256(path.read_bytes()).hexdigest()


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT950TerraformRestartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = reference(SLUG)
        cls.phases = {point['id']: point for point in cls.output['trace']}

    def test_exact_copied_original_preserves_prior_cancellation_branch(self):
        _, accepted, cancelled, digest = reference(CANCEL)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], accepted['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['cancellation_archive_sha256'])
        self.assertEqual(self.output['load'], cancelled['load'])
        self.assertEqual(self.output['replayed_birth_checkpoints'], cancelled['replayed_birth_checkpoints'])
        self.assertEqual(self.output['replayed_soil_checkpoints'], cancelled['replayed_field_checkpoints'])
        self.assertEqual(self.output['replayed_cancellation_checkpoints'], [point['id'] for point in cancelled['trace']])
        self.assertEqual(tuple(self.phases), PHASES)
        initial = self.phases['next-year-after-cancel']
        self.assertEqual({key: value for key, value in initial.items() if key != 'input'}, cancelled['trace'][-1])
        self.assertEqual(initial['world']['selection'], {'mode': 1, 'selected_native_slot': 384})

    def test_reopened_original_menu_quotes_three_and_selected_order_increases_work(self):
        before, root, picker, result = (self.phases[name] for name in PHASES[:4])
        self.assertEqual(root['world'], before['world'])
        self.assertEqual(picker['world'], {**before['world'], 'diplomacy': {**before['world']['diplomacy'], 'modal': 1}})
        options = elements(picker)
        self.assertEqual(options['terrain-submenu']['bounds'], [140, 1, 491, 681])
        self.assertEqual(len(picker['terrain_options']), 28)
        self.assertEqual((options['soil-enricher']['bounds'], options['soil-enricher']['label'], options['soil-enricher']['enabled']),
                         ([140, 21, 491, 41], 'CONSTRUCT SOIL ENRICHER (3 TURNS)', True))
        self.assertEqual((options['condenser']['bounds'], options['condenser']['label'], options['condenser']['enabled']),
                         ([140, 261, 491, 281], 'CONSTRUCT CONDENSER (5 TURNS)', True))
        self.assertEqual(picker['input'], {'control': 'soil-enricher', 'click_viewport_point': [254, 31]})
        self.assertEqual((before['worker']['order_code'], before['worker']['movement_spent'], before['worker']['work']), (0, 0, 4))
        self.assertEqual(result['worker'], {**before['worker'], 'order_code': 5, 'movement_spent': 3, 'work': 8})
        self.assertEqual(result['world']['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual(result['work_tile'], before['work_tile'])
        self.assertEqual(elements(result)['unit-moves']['label'], 'ALREADY MOVED')

    def test_restarted_native_worlds_converge_and_hud_tracks_progress(self):
        _, _, original, digest = reference(SOIL)
        self.assertEqual(digest, self.case['input']['soil_archive_sha256'])
        continuous = {point['id']: point for point in original['trace']}
        self.assertEqual(elements(continuous['terraform-menu'])['soil-enricher']['label'], 'CONSTRUCT SOIL ENRICHER (4 TURNS)')
        expected = ({'restart_checkpoint': 'restart-issued', 'uninterrupted_checkpoint': 'my3057'},
                    {'restart_checkpoint': 'my3058-restarted', 'uninterrupted_checkpoint': 'my3058'},
                    {'restart_checkpoint': 'restart-completed', 'uninterrupted_checkpoint': 'soil-enricher-completed'})
        outcome = self.output['outcome']
        self.assertEqual(outcome['native_world_matches'], list(expected))
        for pair in expected:
            self.assertEqual(self.phases[pair['restart_checkpoint']]['world'], continuous[pair['uninterrupted_checkpoint']]['world'])
        issued, progress, completed = (self.phases[pair['restart_checkpoint']] for pair in expected)
        for point, remaining in ((issued, 3), (progress, 2)):
            counter = elements(point)['turns-to-go']
            self.assertEqual((counter['label'], counter['bounds'], counter['ink_rgb']),
                             (f'TURNS TO GO: {remaining}', [14, 726, 108, 735], [104, 140, 196]))
        self.assertEqual((progress['worker']['runtime_id'], progress['worker']['work']), (382, 12))
        self.assertEqual((completed['worker']['runtime_id'], completed['worker']['order_code'], completed['worker']['work']), (379, 0, 0))
        self.assertEqual((outcome['ordinary_turn_advances_after_restart'], completed['native_turn']), (2, 959))
        self.assertEqual((issued['work_tile']['items'], completed['work_tile']['items']), (537957378, 538481666))
        self.assertEqual(elements(completed)['tile-improvement']['label'], 'SOIL ENRICHER')
        for point in self.phases.values():
            self.assertEqual([row['id'] for row in point['world']['native']['players']], list(range(1, 8)))
            self.assertEqual((point['all_faction_energy']['player:1'], point['oak_native_minerals']['mineral_surplus'],
                              point['oak']['project'], point['oak']['waiting']), (0, 1, 72, []))
        self.assertEqual([point['oak']['minerals'] for point in (issued, progress, completed)], [4, 5, 6])

    def test_viewport_and_native_site_bindings(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and phase == 'restart-completed' and space == MAP_TILE and value == SITE
                            for kind, _, _, phase, space, value in geometry))
        self.assertEqual(self.phases['restart-completed']['work_site_viewport_point'], [576, 288])
        for point in self.phases.values():
            click = point.get('input')
            if click:
                x, y = click['click_viewport_point']
                left, top, right, bottom = elements(point)[click['control']]['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom, point['id'])


if __name__ == '__main__':
    unittest.main()
