"""Verify compact original Classic in-game Load evidence without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-conquer-live-load-cancel-restore-and-expansion-refusal-at-800-by-600'
CASES = UI / 'cases/classic-live-load-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-live-load-viewport.json'
ADAPTER = UI / 'classic_live_load_viewport_original.py'
WIDE = UI / 'observations/smac-gog-classic-crossfire-to-classic-load.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
ADAPTER_SHA = '2afa7ce373b4ac8508b4f6e5ca67e7ed96854e0f0798642b40b5e072769f9979'
FINGERPRINT = '3e13a93edb52a35506f7f10511a1bac44730d908873700e0806044f7d596b458'


class ClassicLiveLoadViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def layout(self, stage):
        return self.steps[stage]['locations']

    def elements(self, stage):
        return {row['id']: row for row in self.layout(stage)['elements']}

    def test_pinned_repeats_and_both_genuine_sources(self):
        meta = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(meta['kind'], 'original-executable')
        self.assertEqual(meta['executable_sha256'], CLASSIC)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(meta['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['wide_rejection_sha256'], sha256(WIDE.read_bytes()).hexdigest())
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['classic_source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'private_filename': 'TRACE.SAV', 'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(self.output['expansion_source'], {
            'case': 'first-city-save-cancel-hold-and-restore', 'checkpoints': 6,
            'private_filename': 'XTRACE.SAV', 'executable_sha256': CROSSFIRE, 'bytes_preserved': True,
            'observation_sha256': '21319581995b1e2db32576f247d078dc1eb3ac19db0972353f219fb4e9f043b2',
        })
        self.assertEqual(list(self.steps), [
            'map-loaded', 'rover-moved', 'game-root', 'game-load-command', 'in-game-load-open',
            'expansion-selected-for-cancel', 'load-canceled', 'classic-load-reopened', 'classic-reloaded',
            'rover-moved-again', 'in-game-load-before-refusal', 'expansion-selected-for-load',
            'incompatible-load-error',
        ])

    def test_in_game_selector_clipping_painted_focus_cancel_and_reopen(self):
        commands = self.elements('game-load-command')
        self.assertEqual(commands['game-row-10']['label'], 'LOAD GAME...')
        self.assertEqual(commands['game-row-10-shortcut']['label'], 'CTRL+L')
        for phase, selected, width in (
            ('in-game-load-open', 'TRACE.SAV', 322), ('expansion-selected-for-cancel', 'XTRACE.SAV', 330),
            ('classic-load-reopened', 'TRACE.SAV', 322), ('in-game-load-before-refusal', 'TRACE.SAV', 322),
            ('expansion-selected-for-load', 'XTRACE.SAV', 330),
        ):
            rows = self.elements(phase)
            self.assertEqual(rows['load']['bounds'], [242, 0, 558, 374])
            self.assertTrue(rows['load']['clipped'])
            self.assertEqual(self.layout(phase)['selected_filename'], selected)
            choices = [item for item in rows.values() if item['role'] == 'row']
            self.assertEqual([item['label'] for item in choices], ['..', 'AUTO', 'TRACE.SAV', 'XTRACE.SAV'])
            self.assertEqual([item['label'] for item in choices if item['selected']], [selected])
            self.assertEqual([item['row_type'] for item in choices], ['directory', 'directory', 'save', 'save'])
            self.assertEqual(rows['filename-text']['label'], selected)
            self.assertEqual(rows['filename-highlight']['bounds'], [254, 297, width, 311])
            self.assertEqual(rows['ok']['bounds'], [252, 320, 398, 340])
            self.assertEqual(rows['cancel']['bounds'], [401, 320, 548, 340])
        self.assertEqual(self.layout('classic-load-reopened'), self.layout('in-game-load-before-refusal'))
        self.assertEqual(self.layout('load-canceled')['tile_xy'], [25, 23])

    def test_real_successful_reload_restores_all_player_slots_in_same_process(self):
        initial = self.steps['map-loaded']['world']
        self.assertEqual((len(initial['players']), len(initial['bases']), len(initial['units']),
                          len(initial['focus_tiles'])), (7, 6, 9, 3))
        moved = deepcopy(initial)
        rover, = (row for row in moved['units'] if row['slot'] == 2)
        self.assertEqual((rover['prototype_name'], rover['x'], rover['y'], rover['moves_spent']),
                         ('Unity Rover', 28, 22, 3))
        rover.update(x=26, moves_spent=9, tile_offset_bytes=(24 * 22 + 26 // 2) * 44)
        for phase, step in self.steps.items():
            if phase == 'incompatible-load-error':
                self.assertNotIn('world', step)
                continue
            self.assertEqual(step['world'], initial if phase in {'map-loaded', 'classic-reloaded'} else moved, phase)
        self.assertTrue(self.steps['classic-reloaded']['original_process_running'])
        self.assertEqual(self.layout('classic-reloaded')['tile_xy'], [28, 22])
        self.assertEqual(self.elements('classic-reloaded')['moves']['label'], 'MOVES: 1')
        self.assertEqual(self.elements('classic-reloaded')['unit']['label'], 'UNITY ROVER')
        self.assertEqual(self.elements('load-canceled')['unit']['label'], 'SCOUT PATROL')

    def test_real_refusal_ends_live_world_and_measures_bounded_error(self):
        step = self.steps['incompatible-load-error']
        self.assertEqual(step['native_header'], {'map_dimensions': [0, 0], 'observed_live_world_available': False})
        self.assertEqual(self.layout('incompatible-load-error')['path_line'], {
            'basename': 'XTRACE.SAV', 'top': 176, 'bottom': 190,
        })
        error = self.elements('incompatible-load-error')
        self.assertEqual(error['title']['label'], 'LOAD ERROR')
        self.assertEqual(error['error-reading']['label'], 'ERROR READING FILE')
        self.assertEqual(error['ok']['bounds'], [179, 217, 619, 237])
        self.assertEqual(next(reversed(self.steps)), 'incompatible-load-error')
        self.assertEqual(sum('world' in phase for phase in self.steps.values()), 12)
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in geometry), 412)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in geometry), 221)
        self.assertTrue(any(kind == 'rectangle' and label == 'Original in-game Load selector'
                            and phase == 'classic-load-reopened' and space == VIEWPORT_SPACE
                            and point == [242, 0, 558, 374] for kind, _, label, phase, space, point in geometry))
        self.assertTrue(any(kind == 'point' and label == 'Unity Rover' and phase == 'classic-reloaded'
                            and space == MAP_TILE and point == [28, 22]
                            for kind, _, label, phase, space, point in geometry))
        for kind, _, _, phase, space, point in geometry:
            if kind == 'rectangle':
                left, top, right, bottom = point
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, point))


if __name__ == '__main__':
    unittest.main()
