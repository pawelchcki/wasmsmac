"""Verify compact original Classic Conquer victory evidence without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-conquer-victory-from-verified-reload-at-800-by-600'
SOURCE_CASE = 'classic-conquer-virgin-soil-and-gaian-eradication'
CASES = UI / 'cases/classic-conquer-victory-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-conquer-victory-viewport.json'
WIDE = UI / 'observations/smac-gog-classic-conquer-eradication.json'
WIDE_CASES = UI / 'cases/classic-conquer-eradication.json'
ADAPTER = UI / 'classic_conquer_victory_viewport_original.py'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'ad2b153c1f6a2bad3d0fc744465818359645ffd94e4afb1495816ab88b205385'
FINGERPRINT = '716455bb2a181fc9a4e5d689c71b531d0951ff3b01e23168664441f127afd1fc'


class ClassicConquerVictoryViewportTests(unittest.TestCase):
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

    def test_fresh_original_repeats_and_verified_pre_victory_source(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['kind'], 'original-executable')
        self.assertEqual(reference['executable_sha256'], CLASSIC)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(reference['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': SOURCE_CASE, 'first_capture_checkpoints': 27, 'last_capture_checkpoints': 30,
            'end_boundary': 'final-objectives-acknowledged', 'save_steps': 4, 'bytes_preserved': True,
            'wide_support_map_left_edges': [463, 469],
            'executable_sha256': CLASSIC, 'record_sha256': sha256(WIDE.read_bytes()).hexdigest(),
        })
        self.assertEqual(list(self.steps), [
            'loaded-hold-guide', 'preferences-open', 'loaded-presentation-flags', 'preferences-closed',
            'objectives-before-turn', 'ready-for-victory-turn', 'turn-warning', 'turn-yes', 'victory',
            'spartan-victory-score', 'terminal-replay', 'game-over', 'continue-focused', 'continued-hold-guide',
            'continued-map', 'continued-objectives', 'returned-to-scenario',
        ])

    def test_loaded_settings_objectives_and_victory_confirmation(self):
        preferences = self.layout('loaded-presentation-flags')
        self.assertEqual(preferences['selected_tab'], 'AUDIO/VISUAL PREFERENCES')
        rows = {row['label']: row for row in preferences['rows']}
        self.assertEqual(len(rows), 8)
        self.assertFalse(rows['SECRET PROJECT MOVIES.']['checked'])
        self.assertFalse(rows['INTERLUDES.']['checked'])
        self.assertEqual(self.layout('objectives-before-turn')['objectives'], {
            'achieved': 3, 'victory': 3, 'sudden_death': 3,
        })
        self.assertTrue(self.elements('turn-warning')['cancel-turn']['selected'])
        self.assertTrue(self.elements('turn-yes')['yes']['selected'])
        win = self.elements('victory')
        self.assertEqual(win['leader']['label'], 'COLONEL SANTIAGO OF THE SPARTANS')
        self.assertEqual(win['outcome']['label'], 'YOU HAVE WON THE SCENARIO!')
        self.assertEqual(win['year']['label'], 'MISSION YEAR 2170')
        self.assertEqual(win['ok']['bounds'], [179, 251, 619, 271])

    def test_actual_score_and_terminal_replay_layers(self):
        self.assertEqual(self.layout('spartan-victory-score')['score'], {
            'objectives': 3, 'objective_points': 300, 'victory_bonus': 100, 'total': 400, 'ending': 'Victory',
        })
        report = self.elements('spartan-victory-score')
        self.assertEqual(report['ending']['label'], 'VICTORY!')
        self.assertEqual(report['editor-marker']['label'], 'CHEATED!')
        self.assertEqual(report['close']['bounds'], [401, 342, 647, 362])
        self.assertEqual(report['datalinks']['bounds'], [153, 342, 399, 362])
        tabs = [entry for entry in report.values() if entry['role'] == 'tab']
        self.assertEqual(len(tabs), 7)
        self.assertEqual([entry['id'] for entry in tabs if entry['selected']], ['report-tab-6'])
        replay = self.layout('terminal-replay')
        self.assertEqual(replay['terminal_year'], 2169)
        self.assertEqual([(layer['rgb'], layer['pixels']) for layer in replay['layers']], [
            ([68, 133, 145], 272605), ([164, 176, 232], 2304),
        ])
        self.assertEqual(self.steps['terminal-replay']['replay_runtime'], {
            'base_count': 13, 'unit_count': 8, 'map_dimensions': [48, 48],
        })
        self.assertNotIn('world', self.steps['terminal-replay'])
        self.assertEqual(self.elements('terminal-replay')['close']['bounds'], [3, 577, 797, 597])
        self.assertEqual(self.elements('terminal-replay')['map-layer-2']['bounds'], [80, 237, 176, 284])

    def test_confirming_continue_restores_real_map_and_hold_guide(self):
        self.assertTrue(self.elements('game-over')['done']['selected'])
        self.assertTrue(self.elements('continue-focused')['continue']['selected'])
        self.assertEqual(self.elements('continue-focused')['ok']['bounds'], [153, 300, 644, 320])
        for stage in ('loaded-hold-guide', 'continued-hold-guide'):
            guide = self.elements(stage)
            self.assertTrue(self.layout(stage)['guide_visible'])
            self.assertEqual(guide['close-guide']['bounds'], [226, 557, 424, 577])
            self.assertEqual(guide['pointer']['bounds'], [224, 215, 433, 473])
        for stage in ('continued-map', 'returned-to-scenario'):
            self.assertFalse(self.layout(stage)['guide_visible'])
            contents = self.elements(stage)
            self.assertEqual(contents['selected-unit']['label'], 'UNITY ROVER')
            self.assertEqual(contents['home']['label'], 'INDEPENDENT')
            self.assertEqual(contents['energy']['label'], 'ENERGY: 178')
            self.assertEqual(contents['year']['label'], 'MISSION YEAR 2170')
            self.assertEqual(self.layout(stage)['tile_xy'], [23, 13])
        self.assertEqual(self.layout('continued-objectives')['objectives'],
                         self.layout('objectives-before-turn')['objectives'])

    def test_all_seven_live_slots_match_wider_original_with_own_locations(self):
        accepted = validate_observations(read_json(WIDE), read_json(WIDE_CASES))[SOURCE_CASE]
        older = {p['id']: p for p in accepted['trace']}
        before = older['final-objectives-acknowledged']['world']
        victory = older['scenario-victory']['world']
        self.assertEqual((len(victory['players']), len(victory['bases']), len(victory['units'])), (7, 6, 8))
        self.assertEqual((victory['players'][0]['base_slots'], victory['players'][0]['unit_slots']), ([], []))
        self.assertEqual([(p['name'], p['owner'], p['x'], p['y']) for p in victory['bases'] if p['slot'] in (1, 4)],
                         [("Gaia's High Garden", 5, 28, 12), ('Virgin Soil', 5, 23, 13)])
        ended = False
        for stage, point in self.steps.items():
            ended |= stage == 'victory'
            if stage != 'terminal-replay':
                self.assertEqual(point['world'], victory if ended else before, stage)
        self.assertEqual(sum('world' in row for row in self.steps.values()), 16)
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in geometry), 289)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in geometry), 278)
        self.assertEqual(sum(row[0] == 'point' and row[4] == VIEWPORT_SPACE for row in geometry), 3)
        self.assertTrue(any(kind == 'rectangle' and label == 'Hold guide pointer to Virgin Soil'
                            and stage == 'continued-hold-guide' and space == VIEWPORT_SPACE
                            and bounds == [224, 215, 433, 473] for kind, _, label, stage, space, bounds in geometry))
        self.assertTrue(any(kind == 'point' and label == 'Unity Rover' and stage == 'returned-to-scenario'
                            and space == MAP_TILE and bounds == [23, 13]
                            for kind, _, label, stage, space, bounds in geometry))
        for kind, _, _, stage, space, bounds in geometry:
            if kind == 'rectangle':
                left, top, right, bottom = bounds
                self.assertEqual(space, VIEWPORT_SPACE, stage)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (stage, bounds))


if __name__ == '__main__':
    unittest.main()
