"""Verify the paired original Classic Survey Pod deposit without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-survey-deposit-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-survey-deposit-viewport.json'
ADAPTER = UI / 'classic_survey_deposit_viewport_original.py'
PREFIX_CASES = UI / 'cases/classic-explore-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
PHASES = ('explore-command', 'survey-deposit-reported', 'deposit-tile-reselected')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '88274882faa969eceb1c36c18acbf9acae2801f4423df423f42a91b082aea40b'
BUNDLE = '181c9ebadb168561930a3645240f2b8f0f573ede47f9111245fb2c5d597c3729'


class ClassicSurveyDepositViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.trace = cls.output['trace']
        cls.steps = {step['id']: step for step in cls.trace}

    def elements(self, phase):
        return {row['id']: row for row in self.steps[phase]['locations']['elements']}

    def test_pinned_original_provenance(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True, 'same_explore_checkpoints': 4,
            'explore_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output['rng_fixture'],
                         {'seed': 43, 'checkpoint': 'explore-command', 'readback': {'crt': 43, 'game': 43}})
        self.assertEqual(tuple(self.steps), PHASES)
        prior, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        first = self.trace[0]
        self.assertEqual(first['world'], prior['trace'][3]['world'])
        self.assertEqual(first['waypoints'], prior['trace'][3]['waypoints'])
        self.assertEqual([{k: v for k, v in tile.items() if k != 'items_word'} for tile in first['tiles'][:3]],
                         prior['trace'][3]['tiles'])

    def test_actual_survey_message_and_terrain_selection(self):
        command = self.elements('explore-command')
        command_row, = (entry for entry in command.values() if entry['role'] == 'menuitem')
        self.assertEqual((command_row['label'], command_row['bounds']), ('EXPLORE AUTOMATICALLY', [139, 321, 362, 335]))
        self.assertEqual(command['explore-shortcut-glyph']['label'], '/')
        report = self.elements('survey-deposit-reported')
        self.assertEqual(report['survey-notice']['bounds'], [167, 347, 626, 358])
        self.assertEqual(report['explorer-markings']['bounds'], [417, 105, 458, 121])
        self.assertEqual(report['credits-digits']['label'], '91')
        selected = self.elements('deposit-tile-reselected')
        self.assertEqual(selected['bonus']['label'], 'MINERALS BONUS')
        self.assertEqual(selected['bonus']['bounds'], [147, 479, 217, 486])
        self.assertEqual(selected['minerals-icon']['bounds'], [169, 415, 210, 439])
        self.assertEqual(selected['tile']['label'], '(28,18)')
        self.assertEqual(selected['energy']['label'], 'ENERGY: 91')
        self.assertTrue(selected['selected-card']['selected'])
        self.assertEqual(selected['explorer-markings']['bounds'], [417, 201, 458, 217])
        self.assertEqual(self.trace[-1]['input_viewport_point'], [432, 110])

    def test_all_faction_world_and_native_deposit_delta(self):
        stock = self.trace[0]['world']
        self.assertEqual([p['slot'] for p in stock['players']], list(range(1, 8)))
        self.assertEqual((len(stock['bases']), len(stock['units'])), (6, 9))
        expected = deepcopy(stock)
        expected['units'][6].update(x=28, y=18, tile_offset_bytes=19624, moves_spent=6)
        for step in self.trace[1:]:
            self.assertEqual(step['world'], expected)
            self.assertEqual(step['waypoints'][6], {'slot': 6, 'order': 0, 'first_waypoint': [28, 18]})
            self.assertEqual(step['waypoints'][:6] + step['waypoints'][7:],
                             self.trace[0]['waypoints'][:6] + self.trace[0]['waypoints'][7:])
        self.assertEqual(self.steps['survey-deposit-reported']['observed_route'], [
            {'tile_xy': [26, 20], 'moves_spent': 0}, {'tile_xy': [26, 18], 'moves_spent': 3},
            {'tile_xy': [28, 18], 'moves_spent': 6},
        ])
        self.assertEqual([[r['slot'] for r in p['exploration_flags'] if r['explore_flag_0x4000']] for p in self.trace],
                         [[], [6], []])
        for stage, word, occupied in zip(self.trace, (0x10001000, 0x10101402, 0x10101402), (False, True, True),
                                         strict=True):
            target = stage['tiles'][2]
            self.assertEqual(target, {'x': 28, 'y': 18, 'address_offset_bytes': 19624,
                                      'base_present': False, 'unit_present': occupied, 'items_word': word})

    def test_index_has_tile_preview_and_native_coordinates(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(sum(kind == 'rectangle' and space == VIEWPORT_SPACE for kind, _, _, _, space, _ in rows), 58)
        self.assertEqual(sum(kind == 'point' and space == MAP_TILE for kind, _, _, _, space, _ in rows), 73)
        self.assertEqual(sum(kind == 'point' and space == VIEWPORT_SPACE for kind, _, _, _, space, _ in rows), 1)
        for kind, path, _, phase, space, value in rows:
            if kind == 'rectangle':
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [800, 600])
                left, top, right, bottom = value
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))
        self.assertTrue(any(kind == 'rectangle' and label == 'Mineral bonus tile-preview icon'
                            and phase == PHASES[2] and value == [169, 415, 210, 439]
                            for kind, _, label, phase, _, value in rows))
        self.assertEqual([phase for kind, _, label, phase, space, value in rows
                          if kind == 'point' and label == 'Tile (28,18)' and space == MAP_TILE and value == [28, 18]],
                         list(PHASES))


if __name__ == '__main__':
    unittest.main()
