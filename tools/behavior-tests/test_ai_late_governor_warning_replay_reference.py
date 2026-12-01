"""Asset-free original late Council, Spartan transfer and retirement warning checks."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_governor_warning_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-governor-warning-replay.json')


class LateGovernorWarningReplayTests(unittest.TestCase):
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
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2571))
        row, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertEqual((row['selected'], row['label']), (True, 'TRACE470.SAV'))
        contract.validate(self.output, self.fixture)

    def test_actual_lal_choice_and_yang_election(self):
        ballot, first_picker, chosen, result = (self.trace[name] for name in
                                                ('council-ballot', 'select-lal', 'submit-lal', 'council-result'))
        for point, modal in ((ballot, 1), (first_picker, 2), (chosen, 2), (result, 1)):
            self.assertEqual((point['native_turn'], point['pending_toward'], point['modal']), (476, 2577, modal))
        self.assertEqual([row['id'] for row in first_picker['locations']['elements'] if row.get('selected')], ['abstain'])
        self.assertEqual([row['id'] for row in chosen['locations']['elements'] if row.get('selected')], ['lal'])
        self.assertEqual(first_picker['acknowledgment'], {'control': 'lal', 'click_viewport_point': [510, 464]})
        self.assertEqual(chosen['acknowledgment'], {'control': 'ok', 'click_viewport_point': [346, 500]})
        before, after = (point['council']['session'] for point in (ballot, result))
        self.assertEqual(before['vote_weights'], after['vote_weights'])
        self.assertEqual(after['vote_weights'], [14, 112, 0, 0, 7, 0, 90])
        self.assertEqual(before['faction_votes'], [0, 2, -5, -5, 7, -5, 7])
        self.assertEqual(after['faction_votes'], [7, 2, -5, -5, 7, -5, 7])
        self.assertEqual(ballot['council']['totals'], {'yang': 112, 'lal': 97})
        self.assertEqual(result['council']['totals'], {'yang': 112, 'lal': 111})
        self.assertEqual((before['governor'], after['previous_governor'], after['governor'], after['outcome_code']), (7, 7, 2, 1))
        self.assertEqual(self.trace['MY2577']['governor'], 2)

    def test_spartan_transfer_occurs_in_the_later_replay_turn(self):
        for year in (2577, 2578, 2579):
            previous = self.trace[f'MY{year}']
            self.assertTrue(previous['spartans']['alive'])
            self.assertEqual(previous['city']['owner_slot'], 5)
        before = self.trace['MY2579']
        event = self.trace['spartans-eliminated']
        self.assertEqual((event['native_turn'], event['pending_toward'], event['modal']), (479, 2580, 1))
        self.assertEqual(before['spartans'], {'owner_slot': 5, 'alive': True, 'unit_count': 5, 'base_count': 1})
        self.assertEqual((before['city']['population'], before['city']['project'], before['city']['minerals']), (6, -6, 7))
        self.assertEqual(event['spartans'], {'owner_slot': 5, 'alive': False, 'unit_count': 0, 'base_count': 0})
        self.assertEqual(event['city'], {'name': 'Parade Ground', 'native_slot': 19, 'owner_slot': 2, 'tile_xy': [32, 28],
                                         'population': 5, 'project': 133, 'minerals': 0, 'waiting': []})

    def test_warning_is_acknowledged_on_native_my2580_and_returns_to_game(self):
        notice, settled = (self.trace[name] for name in ('retirement-warning', 'MY2580'))
        self.assertEqual((notice['native_turn'], notice['pending_toward'], notice['modal']), (480, 2580, 1))
        self.assertEqual((settled['native_turn'], settled['pending_toward'], settled['modal']), (480, None, 0))
        self.assertEqual(notice['acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 412]})
        message = {item['label'] for item in notice['locations']['elements']}
        self.assertTrue({'END OF GAME', 'MANDATORY RETIREMENT YEAR', 'GAME WILL END IN M.Y. 2600'} <= message)
        self.assertTrue(any(item['label'] == 'TURN COMPLETE' for item in settled['locations']['elements']))
        self.assertEqual(self.trace['retirement-warning']['city'], self.trace['MY2580']['city'])

    def test_actual_research_choice_and_original_interruption_order(self):
        self.assertEqual(self.trace['research-breakthrough']['native_turn'], 472)
        picker = self.trace['research-choice']
        chosen, = (item for item in picker['locations']['elements'] if item['id'] == picker['acknowledgment']['control'])
        self.assertEqual(chosen['label'], 'OPTICAL COMPUTERS')
        self.assertEqual(self.trace['MY2572']['gaian_research'], {'target_id': 72, 'accumulated': 1, 'initiative_owned': True})
        notices = [point['id'] for point in self.output['trace'] if point['pending_toward'] is not None]
        self.assertEqual(notices, ['research-breakthrough', 'research-choice', 'yang-council-convened', 'council-ballot',
                                   'select-lal', 'submit-lal', 'council-result', 'garden-nutrients-expired',
                                   'virtual-world-authorized', 'spartans-eliminated', 'retirement-warning'])

    def test_contract_rejects_an_acknowledgment_outside_the_measured_control(self):
        changed = deepcopy(self.output)
        notice, = (point for point in changed['trace'] if point['id'] == 'retirement-warning')
        notice['acknowledgment']['click_viewport_point'] = [511, 440]
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)

    def test_council_and_warning_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for identity, label, bounds in (('council-ballot', 'VOTE', [269, 656, 756, 676]),
                                        ('council-result', 'OK', [269, 656, 756, 676]),
                                        ('select-lal', 'LAL', [183, 454, 838, 474]),
                                        ('retirement-warning', 'OK', [181, 402, 841, 422])):
            rect, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == label
                     and entry.get('bounds') == bounds]
            self.assertEqual(rect['viewport_size'], [1024, 768])
        self.assertTrue(any(entry['checkpoint'] == 'spartans-eliminated' and entry.get('point') == [32, 28]
                            and entry['space'] == 'original-map-tile' for entry in index))


if __name__ == '__main__':
    unittest.main()
