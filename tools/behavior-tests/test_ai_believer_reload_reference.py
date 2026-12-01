"""Asset-free verification of the original New Jerusalem fresh-load replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_believer_reload_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-believer-reload-oscillation.json')


class BelieverReloadReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {point['year']: point for point in cls.output['trace']}

    def test_exact_fresh_original_and_sealed_primary_source(self):
        info = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(info['engine_version'], 'wine-11.20')
        self.assertEqual(info['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(info['replay_source'], self.fixture['save'])
        self.assertEqual(info['uninterrupted_source'], self.fixture['campaign'])
        self.assertEqual(info['primary_receipt_sha256'], self.fixture['primary_receipt_sha256'])
        self.assertEqual(self.output['original_save']['filename'], 'TRACE270.SAV')
        self.assertTrue(self.output['load']['fresh_process'])
        self.assertEqual(self.output['load']['fresh_native_turn'], 1)
        self.assertEqual(list(self.trace), list(range(2371, 2382)))
        contract.validate(self.output, self.fixture)

    def test_initial_native_equality_and_repeat_backed_different_first_turn(self):
        reload, advance = (self.trace[year] for year in (2371, 2372))
        self.assertEqual(reload['uninterrupted']['native'], reload['replay']['native'])
        self.assertEqual(reload['uninterrupted']['queues'], reload['replay']['queues'])
        self.assertEqual([reload[key]['diplomacy']['peer_slot'] for key in ('uninterrupted', 'replay')], [7, 0])
        self.assertEqual(advance['comparison']['units']['changed'], [6, 28, 29, 31, 32, 38, 39])
        self.assertEqual(advance['comparison']['units']['replay_only'], [])
        self.assertEqual(len(advance['changed_tiles']), 14)
        self.assertFalse(advance['comparison']['diplomacy_exact']['relationships'])
        for year in self.trace:
            for source in ('uninterrupted', 'replay'):
                state = self.trace[year][source]
                self.assertEqual(len(state['native']['players']), 7)
                self.assertEqual(len(state['native']['bases']), 8)
                self.assertEqual(state['tiles']['count'], 1600)

    def test_recorded_neutral_actors_have_native_positions_at_both_late_checkpoints(self):
        for year, count, slots, xy in ((2380, 48, [46, 47], [16, 56]),
                                       (2381, 47, [45, 46], [17, 57])):
            units = self.trace[year]['replay']['native']['units']
            self.assertEqual(len(units), count)
            observed = {row['runtime_id']: row for row in units}
            for slot in slots:
                unit = observed[slot]
                self.assertEqual((unit['owner'], unit['prototype_name'], [unit['x'], unit['y']]),
                                 (0, 'Mind Worms', xy))

    def test_original_project_alternation_and_assignment_without_a_switch(self):
        target = self.output['target']
        self.assertEqual((target['name'], target['owner'], target['native_slot'], target['tile']),
                         ('New Jerusalem', 6, 5, [9, 13]))
        self.assertEqual(self.output['project_names']['390'], 'gatling-squad')
        self.assertEqual(self.output['project_names']['-24'], 'hab-complex')
        self.assertEqual(self.output['project_names']['-17'], 'research-hospital')
        observed = {year: self.trace[year]['new_jerusalem'] for year in range(2377, 2382)}
        for year, expected in ((2377, -17), (2378, -24), (2379, -17), (2381, -17)):
            self.assertEqual([branch['project'] for branch in observed[year].values()], [expected, expected])
        self.assertEqual([observed[2380][branch]['project'] for branch in ('uninterrupted', 'replay')], [-24, -17])
        self.assertEqual([observed[year]['replay']['workers'] for year in (2379, 2380, 2381)], [6, 7, 6])
        self.assertEqual([observed[year]['replay']['specialist_codes'] for year in (2379, 2380, 2381)], [[1], [], [1]])
        for point in self.trace.values():
            a, b = point['new_jerusalem'].values()
            self.assertEqual(a['waiting'], b['waiting'])
            self.assertEqual(a['minerals'], b['minerals'])

    def test_original_load_controls_and_both_worlds_native_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            copied = directory / 'state_trace/observations' / OBSERVATION.name
            copied.parent.mkdir(parents=True)
            copyfile(OBSERVATION, copied)
            index = list(locations(directory, ('rectangle', 'point')))
        row, = [entry for entry in index if entry['checkpoint'] == 'load-selected' and entry['label'] == 'TRACE270.SAV'
                and entry.get('element_state', {}).get('selected') and '/selector/locations/elements/' in entry['pointer']
                and entry['bounds'][1] == 230]
        self.assertEqual(row['viewport_size'], [1024, 768])
        glyph, = [entry for entry in index if entry['checkpoint'] == 'load-selected' and entry['label'] == 'TRACE270.SAV'
                  and entry['bounds'] == [384, 234, 470, 243]]
        self.assertEqual(glyph['space'], 'viewport-pixels-top-left')
        capital = [entry for entry in index if entry['checkpoint'] == 'MY2380' and entry.get('actor', {}).get('kind') == 'base'
                   and entry['actor']['owner_slot'] == 6 and entry['actor']['native_slot'] == 5]
        self.assertEqual([entry['point'] for entry in capital], [[9, 13], [9, 13]])
        self.assertTrue(any('/uninterrupted/' in entry['pointer'] for entry in capital))
        self.assertTrue(any('/replay/' in entry['pointer'] for entry in capital))

    def test_validator_rejects_missing_rival_and_misreported_project(self):
        changed = deepcopy(self.output)
        changed['trace'][0]['replay']['native']['players'].pop()
        with self.assertRaisesRegex(ProtocolError, 'missing a faction'):
            contract.validate(changed, self.fixture)
        changed = deepcopy(self.output)
        changed['trace'][-2]['new_jerusalem']['replay']['project'] = -24
        with self.assertRaisesRegex(ProtocolError, 'New Jerusalem trace differs'):
            contract.validate(changed, self.fixture)


if __name__ == '__main__':
    unittest.main()
