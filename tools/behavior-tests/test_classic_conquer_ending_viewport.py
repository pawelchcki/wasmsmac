"""Verify original compact Classic Conquer ending evidence without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

UI = Path(__file__).with_name('ui')
CASE = 'classic-conquer-defeat-score-datalinks-replay-and-done-at-800-by-600'
CASES = UI / 'cases/classic-conquer-ending-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-conquer-ending-viewport.json'
ADAPTER = UI / 'classic_conquer_ending_viewport_original.py'
PRIOR = UI / 'observations/smac-gog-classic-conquer-time-limit.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA256 = '0ab9ecb6f1725e1c12246596e182a4fbb8ba08a427062f032c2409e9432eaac9'
FINGERPRINT = 'f46dcd2ad7af96457996d052eb5ed8c62f626343e6c53fcff7d77618d709541e'


class ClassicConquerEndingViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {entry['id']: entry for entry in cls.output['trace']}

    def layout(self, phase):
        return self.steps[phase]['locations']

    def elements(self, phase):
        return {entry['id']: entry for entry in self.layout(phase)['elements']}

    def test_original_repeat_and_provenance(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['kind'], 'original-executable')
        self.assertEqual(metadata['executable_sha256'], CLASSIC)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(metadata['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual(self.output['wide_reference_sha256'], sha256(PRIOR.read_bytes()).hexdigest())
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'bytes_preserved': True, 'executable_sha256': CLASSIC,
        })
        self.assertEqual(list(self.steps), [
            'map-loaded', 'main-menu', 'scenario-disabled', 'editor-warning', 'editor-warning-yes',
            'editor-active', 'scenario-enabled', 'stock-parameters', 'deadline-draft', 'menu-after-commit',
            'scenario-parameters-reopen', 'deadline-reread', 'editor-off', 'objectives-before-turn',
            'deadline-ready', 'turn-warning', 'turn-confirm-yes', 'end-of-scenario', 'defeat-score',
            'scoring-datalinks', 'victory-scenario-datalinks', 'scoring-back', 'defeat-score-returned',
            'terminal-replay', 'game-over', 'continue-focused', 'done-focused', 'title-returned',
        ])

    def test_real_deadline_edit_and_normal_turn_warning(self):
        for phase, year, selected in (
            ('stock-parameters', 2500, True), ('deadline-draft', 2170, False), ('deadline-reread', 2170, True),
        ):
            fields = self.layout(phase)['fields']
            self.assertEqual([field['rendered_value'] for field in fields], [3, 3, 100, 100, 2100, year, -2])
            self.assertEqual([field['selected_text'] for field in fields], [True] * 5 + [selected, True])
        self.assertIn('editor-notice', self.elements('editor-off'))
        self.assertEqual(self.layout('objectives-before-turn')['objectives'], {
            'achieved': 1, 'victory': 3, 'sudden_death': 3,
        })
        self.assertTrue(self.elements('turn-warning')['cancel-turn']['selected'])
        self.assertFalse(self.elements('turn-warning')['yes']['selected'])
        self.assertTrue(self.elements('turn-confirm-yes')['yes']['selected'])
        self.assertEqual(self.elements('end-of-scenario')['mission-year']['label'], 'MISSION YEAR 2170')
        self.assertEqual(self.elements('end-of-scenario')['end-year']['label'], 'M.Y. 2170')

    def test_true_score_help_scenario_article_back_and_exit(self):
        heading = self.layout('defeat-score')
        self.assertEqual(heading['score'], {'objectives': 1, 'objective_points': 100, 'total': 100, 'ending': 'Defeat'})
        score = self.elements('defeat-score')
        self.assertEqual(score['editor-marker']['label'], 'CHEATED!')
        self.assertEqual(score['datalinks']['bounds'], [153, 342, 399, 362])
        tabs = [row for row in score.values() if row['role'] == 'tab']
        self.assertEqual(len(tabs), 7)
        self.assertEqual([row['id'] for row in tabs if row['selected']], ['report-tab-6'])
        for phase, title, selected, lines, refs, bounds in (
            ('scoring-datalinks', 'SCORING', 7, 11, 7, [33, 130, 227, 144]),
            ('victory-scenario-datalinks', 'VICTORY (SCENARIO)', 12, 3, 0, [33, 200, 227, 214]),
        ):
            help_view = self.layout(phase)
            self.assertEqual(len(help_view['category_controls']), 16)
            self.assertEqual([row['label'] for row in help_view['category_controls'] if row['selected']],
                             ['ADVANCED CONCEPTS'])
            self.assertEqual(len(help_view['library']['rows']), 14)
            self.assertEqual([(row['index'], row['label'], row['bounds'])
                              for row in help_view['library']['rows'] if row['selected']], [(selected, title, bounds)])
            self.assertEqual(help_view['article']['title']['label'], title)
            self.assertEqual(len(help_view['article']['text_lines']), lines)
            self.assertEqual(len(help_view['article']['highlighted_reference_lines']), refs)
            self.assertEqual(help_view['footer']['back']['bounds'], [152, 334, 398, 354])
            self.assertEqual(help_view['footer']['exit']['bounds'], [402, 334, 648, 354])
        self.assertEqual(self.layout('scoring-back'), self.layout('scoring-datalinks'))
        self.assertEqual(self.layout('defeat-score-returned'), heading)

    def test_terminal_replay_and_confirmed_done_restore_title(self):
        replay = self.layout('terminal-replay')
        self.assertEqual(replay['terminal_year'], 2169)
        self.assertEqual(self.steps['terminal-replay']['replay_runtime'], {
            'map_dimensions': [48, 48], 'base_count': 13, 'unit_count': 9,
        })
        self.assertNotIn('world', self.steps['terminal-replay'])
        self.assertEqual([row['pixels'] for row in replay['layers']], [272615, 5376, 2295])
        self.assertEqual(self.elements('terminal-replay')['close']['bounds'], [3, 577, 797, 597])
        for phase, choice in (('game-over', 'done'), ('continue-focused', 'continue'), ('done-focused', 'done')):
            options = [row for row in self.elements(phase).values() if row['role'] == 'option']
            self.assertEqual([row['id'] for row in options], ['done', 'continue'])
            self.assertEqual([row['id'] for row in options if row['selected']], [choice])
            self.assertEqual(self.elements(phase)['ok']['bounds'], [153, 300, 644, 320])
        title = self.steps['title-returned']
        self.assertTrue(title['original_process_running'])
        self.assertNotIn('world', title)
        buttons = title['locations']['buttons']
        self.assertEqual([row['label'] for row in buttons], [
            'START GAME', 'QUICK START', 'SCENARIO', 'LOAD GAME', 'MULTIPLAYER', 'VIEW CREDITS', 'EXIT GAME',
        ])
        self.assertEqual([row['label'] for row in buttons if row['selected']], ['LOAD GAME'])

    def test_all_seven_live_player_actors_and_viewport_locations(self):
        before = self.steps['map-loaded']['world']
        self.assertEqual((len(before['players']), len(before['bases']), len(before['units']),
                          len(before['focus_tiles'])), (7, 6, 9, 3))
        expected = deepcopy(before)
        base, = (row for row in expected['bases'] if row['name'] == 'U.N. Health Authority')
        self.assertEqual(base['project_name'], 'Scout Patrol')
        base.update(project=0, project_name='Colony Pod')
        after_turn = False
        for phase, entry in self.steps.items():
            after_turn |= phase == 'end-of-scenario'
            if 'world' in entry:
                self.assertEqual(entry['world'], expected if after_turn else before, phase)
        world = self.steps['game-over']['world']
        self.assertEqual([(row['name'], row['x'], row['y']) for row in world['bases'] if row['owner'] == 1],
                         [("Gaia's High Garden", 28, 12), ('Virgin Soil', 23, 13)])
        self.assertEqual(sum('world' in step for step in self.steps.values()), 26)
        locations = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in locations), 1124)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in locations), 468)
        self.assertTrue(any(kind == 'rectangle' and label == 'Replay map layer 1' and phase == 'terminal-replay'
                            and space == VIEWPORT_SPACE and bounds == [3, 117, 784, 508]
                            for kind, _, label, phase, space, bounds in locations))
        self.assertTrue(any(kind == 'point' and label == 'Unity Rover' and phase == 'game-over'
                            and space == MAP_TILE and point == [28, 22]
                            for kind, _, label, phase, space, point in locations))
        for kind, _, _, phase, space, bounds in locations:
            if kind == 'rectangle':
                left, top, right, bottom = bounds
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))


if __name__ == '__main__':
    unittest.main()
