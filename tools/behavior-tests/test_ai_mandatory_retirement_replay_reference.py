"""Asset-free original mandatory retirement and score-panel replay checks."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_mandatory_retirement_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-mandatory-retirement-replay.json')


class MandatoryRetirementReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {checkpoint['id']: checkpoint for checkpoint in cls.output['trace']}

    def test_pinned_original_two_fresh_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['uninterrupted_source'], self.fixture['campaign'])
        load = self.output['load']
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2591))
        row, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertEqual((row['selected'], row['label']), (True, 'TRACE490.SAV'))
        contract.validate(self.output, self.fixture)

    def test_original_terminal_clock_and_seven_slot_roster(self):
        last, terminal = (self.trace[key] for key in ('MY2599', 'mandatory-retirement'))
        self.assertEqual((last['native_turn'], last['modal'], last['base_count'], last['unit_count']), (499, 0, 30, 84))
        self.assertEqual((terminal['native_turn'], terminal['pending_toward'], terminal['modal'], terminal['base_count']),
                         (500, 2600, 1, 30))
        self.assertEqual([row['id'] for row in terminal['factions']], list(range(1, 8)))
        self.assertEqual([row['id'] for row in terminal['factions'] if row['alive']], [1, 2, 7])
        self.assertEqual([row['id'] for row in terminal['factions'] if row['is_human']], [1])
        self.assertNotIn('unit_count', terminal)
        self.assertEqual([(city['native_slot'], city['name'], city['tile_xy'], city['population']) for city in terminal['gaian_cities']],
                         [(0, "Gaia's Landing", [19, 67], 7), (7, 'Garden of Paradise', [13, 67], 7)])
        messages = {element['id']: element['label'] for element in terminal['locations']['elements']}
        self.assertEqual((messages['caption'], messages['reason'], messages['retirement-year'], messages['ending']),
                         ('END OF GAME', 'MANDATORY RETIREMENT YEAR', 'M.Y. 2600', 'END OF GAME'))

    def test_original_support_prompt_choice_and_order(self):
        begin = list(self.trace)
        self.assertEqual(begin[begin.index('virtual-world-nearing'):begin.index('mandatory-retirement')],
                         ['virtual-world-nearing', 'MY2598', 'virtual-world-completed', 'select-proceed-1',
                          'confirm-support-warning-1', 'select-proceed-2', 'confirm-support-warning-2', 'MY2599'])
        for number in (1, 2):
            selection = self.trace[f'select-proceed-{number}']
            confirmation = self.trace[f'confirm-support-warning-{number}']
            self.assertEqual((selection['native_turn'], confirmation['native_turn']), (499, 499))
            self.assertEqual([item['id'] for item in selection['locations']['elements'] if item.get('selected')], ['zoom'])
            self.assertEqual([item['id'] for item in confirmation['locations']['elements'] if item.get('selected')], ['proceed'])
            self.assertEqual(selection['acknowledgment']['control'], 'proceed')
            self.assertEqual(confirmation['acknowledgment']['control'], 'ok')

    def test_score_and_archives_follow_the_measured_retirement_input(self):
        self.assertEqual(list(self.trace)[-4:], ['mandatory-retirement', 'score', 'archives', 'highest-score'])
        self.assertEqual(self.output['terminal_acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 452]})
        results = {item['id']: item['label'] for item in self.trace['score']['locations']['elements']}
        self.assertEqual((results['population-value'], results['commerce-value'], results['technology-value'],
                          results['rare-life-value'], results['total-value']), ('+14', '+2', '+22', '-9', '29'))
        for key in ('score', 'archives', 'highest-score'):
            record = self.trace[key]
            self.assertEqual((record['native_turn'], record['modal'], record['base_count']), (500, 1, 30))
            self.assertEqual(record['factions'], self.trace['mandatory-retirement']['factions'])
            self.assertNotIn('unit_count', record)
        archive = {item['id']: item['label'] for item in self.trace['archives']['locations']['elements']}
        self.assertEqual(archive['rating'], 'ALPHA CENTAURI RATING: 1%')
        ranks = {item['id']: item['label'] for item in self.trace['highest-score']['locations']['elements']}
        self.assertEqual((ranks['leader'], ranks['faction'], ranks['rank-date-and-rating']), ('LADY DEIRDRE', 'GAIANS', '1% M.Y.2600'))

    def test_contract_rejects_a_missed_retirement_ok(self):
        changed = deepcopy(self.output)
        changed['terminal_acknowledgment']['click_viewport_point'] = [511, 500]
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)

    def test_original_end_screen_controls_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for identity, label, bounds in (('mandatory-retirement', 'OK', [181, 442, 841, 462]),
                                        ('score', 'CLOSE', [513, 510, 759, 530]),
                                        ('archives', 'CLOSE', [768, 649, 888, 669]),
                                        ('highest-score', 'CLOSE', [667, 632, 885, 664])):
            button, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == label
                       and entry.get('bounds') == bounds]
            self.assertEqual(button['viewport_size'], [1024, 768])


if __name__ == '__main__':
    unittest.main()
