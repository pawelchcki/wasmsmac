"""Asset-free original Replay, continuation, and T500 save checks."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_retirement_continuation_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-retirement-continuation-replay.json')


class RetirementContinuationReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {checkpoint['id']: checkpoint for checkpoint in cls.output['trace']}

    def test_pinned_original_two_fresh_trace490_replays(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['retirement_reference_sha256'], self.fixture['prior_observation_sha256'])
        self.assertEqual(self.output['highest_close'], {'control': 'highest-close', 'click_viewport_point': [776, 648]})
        contract.validate(self.output, self.fixture)

    def test_replay_final_paint_and_settled_world_boundary(self):
        checkpoint = self.trace['replay-final']
        self.assertEqual(checkpoint['context'], {'turn': 500, 'modal_flag': 1, 'human_mask': 2, 'alive_mask': 135, 'base_count': 30})
        self.assertEqual(checkpoint['settled_world'], 'unknown base population')
        painted = {element['id']: element for element in checkpoint['locations']['elements']}
        self.assertEqual(painted['title']['label'], 'REPLAY: 2599')
        self.assertEqual(painted['map']['bounds'], [260, 139, 752, 600])
        self.assertEqual(checkpoint['action'], {'control': 'replay-close', 'click_viewport_point': [512, 671]})

    def test_original_wait_selection_and_confirmation(self):
        start, selected = (self.trace[key] for key in ('game-over', 'wait-selected'))
        self.assertEqual((start['selected'], selected['selected']), ('good', 'wait'))
        self.assertEqual(start['action'], {'control': 'wait', 'click_viewport_point': [350, 452]})
        self.assertEqual(selected['action'], {'control': 'ok', 'click_viewport_point': [511, 482]})
        for checkpoint in (start, selected):
            items = {item['id']: item for item in checkpoint['locations']['elements']}
            self.assertEqual(items['message']['label'], 'SO THIS GAME IS, LIKE, OVER. NO FURTHER SCORE WILL BE ENTERED.')
            self.assertEqual(items['wait-label']['label'], 'WAIT, LEMME JUST PLAY A COUPLE MORE TURNS...')
            self.assertEqual((checkpoint['native_turn'], checkpoint['modal']), (500, 1))

    def test_one_extra_turn_and_actual_trace500_save(self):
        resumed, year, saved = (self.trace[key] for key in ('resumed-MY2600', 'MY2601', 'save-T500'))
        self.assertEqual([point['native_turn'] for point in (resumed, year, saved)], [500, 501, 501])
        self.assertTrue(resumed['matches_terminal_world_except_modal'])
        self.assertTrue(saved['native_world_preserved'])
        self.assertEqual(saved['save'], {'name': 'TRACE500.SAV', 'native_turn': 501, 'year': 2601, 'completed_turns': 500})
        for point in (resumed, year, saved):
            self.assertEqual([row['id'] for row in point['factions'] if row['alive']], [1, 2, 7])
            self.assertEqual(point['base_count'], 30)

    def test_contract_rejects_an_extra_turn_or_wrong_save_year(self):
        for checkpoint, key, value in ((-2, 'native_turn', 502), (-1, 'save', {'name': 'TRACE500.SAV', 'year': 2602})):
            with self.subTest(checkpoint=checkpoint, field=key):
                changed = deepcopy(self.output)
                changed['trace'][checkpoint][key] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(changed, self.fixture)

    def test_actual_game_over_save_and_native_map_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for identity, label, bounds in (('replay-final', 'CLOSE', [115, 661, 909, 681]),
                                        ('game-over', 'WAIT,', [183, 442, 838, 462]),
                                        ('wait-selected', 'OK', [183, 472, 838, 492]),
                                        ('save-T500', 'OK', [364, 502, 510, 522])):
            button, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == label
                       and entry.get('bounds') == bounds]
            self.assertEqual(button['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2601' and row.get('point') == [13, 67] and
                            row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
