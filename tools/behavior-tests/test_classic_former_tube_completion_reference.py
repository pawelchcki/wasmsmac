"""Asset-free integrity checks for the Classic original Tube To continuation."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from protocol import fingerprint

HERE = Path(__file__).with_name('state_trace')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'


class ClassicFormerTubeCompletionReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(HERE / 'cases/classic-former-tube-completion.json')
        record = read_json(HERE / 'observations/smac-gog-classic-former-tube-completion.json')
        cls.input = suite['cases'][0]['input']
        cls.record = record
        cls.actual, = validate_observations(record, suite).values()
        cls.trace = {point['phase']: point for point in cls.actual['trace']}

    def test_exact_fresh_prefix_and_all_faction_states(self):
        suite = read_json(HERE / 'cases/classic-former-automation.json')
        record = read_json(HERE / 'observations/smac-gog-classic-former-automation.json')
        case, = [case for case in suite['cases'] if case['id'] == self.input['prefix_case']]
        prefix = validate_observations(record, suite)[case['id']]['trace']
        self.assertEqual(self.record['reference']['executable_sha256'], CLASSIC)
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(fingerprint(case), self.input['prefix_case_sha256'])
        self.assertEqual(fingerprint(prefix), self.actual['matched_prefix_trace_sha256'])
        self.assertEqual(len(prefix), self.actual['matched_prefix_checkpoints'])
        self.assertEqual(list(self.trace), ['year-2107', 'year-2108', 'new-former-held', 'year-2109',
                                           'year-2110', 'year-2111'])
        for stage in self.trace.values():
            self.assertEqual(stage['mission_year'], 2100 + stage['world']['turn'])
            self.assertEqual(len(stage['world']['players']), 7)
            self.assertEqual(set(stage['energy']), set(map(str, range(1, 8))))
            self.assertEqual(stage['painted_energy_reserves'], stage['energy']['1'])

    def test_original_selected_new_former_is_held_without_interrupting_field_former(self):
        born, held = (self.trace[phase] for phase in ('year-2108', 'new-former-held'))
        self.assertEqual(born['selection'], [1, 8])
        self.assertEqual(held['action'], {'key': 'h', 'actor_slot': 8})
        old, new = born['world']['units'][8], held['world']['units'][8]
        self.assertEqual([old[key] for key in ('owner', 'prototype_id', 'home_slot', 'x', 'y')],
                         [1, 1, 0, 36, 52])
        self.assertEqual([old['order'], new['order']], [0, 2])
        self.assertEqual(born['worker'], held['worker'])
        self.assertEqual(held['worker']['slot'], 1)
        self.assertEqual(born['tile_census_sha256'], held['tile_census_sha256'])

    def test_tube_builds_destination_before_original_reactivation(self):
        observations = [self.trace[key] for key in ('year-2107', 'year-2108', 'year-2109',
                                                    'year-2110', 'year-2111')]
        self.assertEqual([point['worker']['order'] for point in observations], [28, 28, 28, 28, 0])
        self.assertEqual([point['worker']['work'] for point in observations], [0, 2, 4, 0, 0])
        for stage in observations:
            self.assertEqual(stage['worker']['waypoint'], [39, 53])
            self.assertEqual([stage['worker']['x'], stage['worker']['y']], [39, 53])
            tiles = {(row['x'], row['y']): row['items'] for row in stage['scoped_tiles']}
            self.assertEqual(tiles[(37, 53)] & 0xC, 0xC)
            self.assertEqual(tiles[(39, 53)] & 0xC, 0xC if stage['mission_year'] >= 2110 else 4)
        final = observations[-1]
        self.assertEqual(final['selection'], [1, 1])
        self.assertEqual(final['worker']['spent'], 0)
        self.assertEqual(final['world']['units'][8]['order'], 2)


if __name__ == '__main__':
    unittest.main()
