"""Verify stock original Classic Upgrade eligibility geometry without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-stock-field-and-home-upgrade-eligibility-at-800-by-600'
CASES = UI / 'cases/classic-upgrade-eligibility-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-upgrade-eligibility-viewport.json'
ADAPTER = UI / 'classic_upgrade_eligibility_viewport_original.py'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'db75b43ed51d7681087a2bdba100ecae1ed3f387eb37a5d3d147786a42402c11'
FINGERPRINT = '1fd924c37352604358791c7b608701a8933b6337affd3f5f8286c3311c1643a1'


class ClassicUpgradeEligibilityViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def layout(self, stage):
        return self.steps[stage]['locations']

    def elements(self, stage):
        return {entry['id']: entry for entry in self.layout(stage)['elements']}

    def test_pinned_original_pair_and_unmodified_source(self):
        meta = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(meta['kind'], 'original-executable')
        self.assertEqual(meta['executable_sha256'], CLASSIC)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(meta['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(list(self.steps), [
            'partly-spent-rover', 'spent-field-root', 'spent-field-action', 'spent-movement-notice',
            'unspent-field-scout', 'scout-prototype-notice', 'home-rover-hold-guide', 'unspent-home-rover',
            'owned-city-root', 'owned-city-action', 'home-rover-prototype-notice', 'unspent-field-rover',
            'field-rover-prototype-notice', 'field-notice-cleared',
        ])

    def test_original_action_shift_and_real_status_lifecycles(self):
        for phase, bounds, placed, count in (
            ('spent-field-action', [139, 461, 361, 475], False, 22),
            ('owned-city-action', [139, 475, 361, 489], True, 23),
        ):
            view = self.layout(phase)
            parts = self.elements(phase)
            key = view['upgrade_id']
            self.assertEqual(parts[key]['label'], 'UPGRADE UNIT')
            self.assertEqual(parts[key]['bounds'], bounds)
            self.assertEqual(parts[key + '-key']['label'], 'CTRL+U')
            menu = [row['label'] for row in parts.values() if row['role'] in {'menuitem', 'separator'}]
            self.assertEqual(len(menu), count)
            self.assertEqual('OBLITERATE BASE' in menu, placed)
            self.assertEqual('SET HOME BASE' in menu, placed)
            self.assertEqual('GO TO HOME BASE' in menu, not placed)
        spent = self.layout('spent-movement-notice')
        self.assertEqual((spent['notice'], spent['notice_line_count']), ('movement-already-spent', 1))
        self.assertTrue(self.elements('spent-movement-notice')['notice-0']['clipped'])
        self.assertEqual(self.elements('spent-movement-notice')['notice-0']['bounds'], [178, 361, 614, 372])
        for phase in ('scout-prototype-notice', 'home-rover-prototype-notice', 'field-rover-prototype-notice'):
            view = self.layout(phase)
            self.assertEqual((view['notice'], view['notice_line_count']), ('no-superior-prototype', 3))
            notices = [e for e in view['elements'] if e['id'].startswith('notice-')]
            self.assertEqual([entry['bounds'] for entry in notices],
                             [[169, 333, 628, 344], [168, 347, 626, 358], [307, 361, 492, 372]])
            self.assertFalse(any(entry['clipped'] for entry in notices))
        cleared = self.layout('field-notice-cleared')
        self.assertIsNone(cleared['notice'])
        self.assertEqual(cleared['notice_line_count'], 0)
        self.assertFalse(any(row['id'].startswith('notice-') for row in cleared['elements']))

    def test_four_real_actor_contexts_preserve_every_observed_player(self):
        state = self.steps['partly-spent-rover']['world']
        self.assertEqual((len(state['players']), len(state['bases']), len(state['units']), len(state['focus_tiles'])),
                         (7, 6, 9, 3))
        self.assertTrue(all(row['world'] == state for row in self.steps.values()))
        for phase, actor, tile, prototype, spent in (
            ('spent-movement-notice', 2, [28, 22], 'Unity Rover', 3),
            ('scout-prototype-notice', 1, [25, 23], 'Scout Patrol', 0),
            ('home-rover-prototype-notice', 7, [23, 21], 'Unity Rover', 0),
            ('field-rover-prototype-notice', 6, [26, 20], 'Unity Rover', 0),
        ):
            step = self.steps[phase]
            self.assertEqual(step['selected_unit_slot'], actor)
            self.assertEqual(step['locations']['tile_xy'], tile)
            unit = step['world']['units'][actor]
            self.assertEqual((unit['x'], unit['y'], unit['prototype_name'], unit['moves_spent']), (*tile, prototype, spent))
        self.assertEqual(self.steps['field-notice-cleared']['selected_unit_slot'], 6)

    def test_location_index_keeps_hud_rectangles_and_native_actors_separate(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in geometry), 452)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in geometry), 262)
        self.assertTrue(any(kind == 'rectangle' and label == 'No superior prototype notice line 1'
                            and phase == 'home-rover-prototype-notice' and space == VIEWPORT_SPACE
                            and value == [169, 333, 628, 344] for kind, _, label, phase, space, value in geometry))
        self.assertTrue(any(kind == 'point' and label == 'Unity Rover' and phase == 'field-notice-cleared'
                            and space == MAP_TILE and value == [26, 20] for kind, _, label, phase, space, value in geometry))
        for kind, _, _, phase, space, value in geometry:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
