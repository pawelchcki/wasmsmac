"""Check the exact original Classic Orbital Defense Pod attack evidence without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-orbital-attack-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-orbital-attack-viewport.json'
ADAPTER = UI / 'classic_orbital_attack_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-sky-hydroponics-launch-viewport.json'
PREFIX_CASES = UI / 'cases/classic-sky-hydroponics-launch-viewport.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
BUNDLE = 'f32bb08129138264cf08eb7af4bb52d4546831fc6a92d2adca6570d7774cdc50'
ADAPTER_SHA = '71f4b7b20de611ccc765b5e475b038eb151444ddb8815c9a1b8d159ac69d3959'
PHASES = ('editor-activated', 'editor-baseline-summary', 'gaian-target-staged', 'spartan-pod-staged',
          'editor-deactivated', 'ordinary-summary-ready', 'orbital-attack-view', 'gaian-target-focused',
          'satellite-target-focused', 'orbital-attack-success', 'target-rows-cleared',
          'ordinary-summary-after-attack', 'returned-to-map')


class ClassicOrbitalAttackViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_two_fresh_runs_and_rng_input(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        source_case, = read_json(PREFIX_CASES)['cases']
        self.assertEqual(self.output['source'], {
            'case': source_case['id'], 'checkpoints': 33, 'title_steps': 7, 'saved_source_steps': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output['rng_fixtures'], {
            'launch': self.frozen['rng_fixture'],
            'attack': {'checkpoint': 'satellite-target-focused', 'seed': 1, 'readback': {'crt': 1, 'game': 1}},
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_editor_and_ordinary_seven_faction_satellite_totals(self):
        previous_summary, = (step for step in self.frozen['trace'] if step['id'] == 'satellite-summary-after-launch')
        baseline = previous_summary['locations']['satellite_rows']
        gaian = deepcopy(baseline)
        gaian[0]['satellites']['hydroponics'] = '1'
        staged = deepcopy(gaian)
        staged[4]['satellites']['defense'] = '1/1'
        attacked = deepcopy(baseline)
        attacked[4]['satellites']['defense'] = '0/1'
        self.assertEqual(self.steps['editor-activated']['locations']['scenario_editor_status'], True)
        self.assertEqual(self.steps['editor-deactivated']['locations']['scenario_editor_status'], False)
        for phase, expected in (
            ('editor-baseline-summary', baseline), ('gaian-target-staged', gaian), ('spartan-pod-staged', staged),
            ('ordinary-summary-ready', staged), ('ordinary-summary-after-attack', attacked),
        ):
            self.assertEqual(self.steps[phase]['locations']['satellite_rows'], expected, phase)
        panel = self.elements('ordinary-summary-after-attack')
        self.assertEqual((panel['faction-1-hydroponics']['label'], panel['faction-1-hydroponics']['bounds']),
                         ('0', [343, 104, 350, 113]))
        self.assertEqual((panel['faction-5-defense']['label'], panel['faction-5-defense']['bounds']),
                         ('0/1', [656, 208, 672, 217]))
        self.assertEqual(panel['faction-5-hydroponics']['label'], '1')

    def test_genuine_target_focus_attack_result_and_cleared_rows(self):
        phases = ('orbital-attack-view', 'gaian-target-focused', 'satellite-target-focused',
                  'orbital-attack-success', 'target-rows-cleared')
        expected = ((None, None, None), ('GAIANS', None, None), ('GAIANS', 'Sky Hydroponics Lab', None),
                    ('GAIANS', 'Sky Hydroponics Lab', True), (None, None, None))
        for phase, state in zip(phases, expected, strict=True):
            view = self.steps[phase]['locations']
            self.assertEqual((view['selected_faction'], view['selected_satellite'], view['attack_success']), state)
        self.assertNotIn('attack', self.elements('gaian-target-focused'))
        self.assertFalse(self.elements('gaian-target-focused')['lab-target']['selected'])
        selected = self.elements('satellite-target-focused')
        for identity, bounds in (('gaian-target', [13, 431, 236, 451]), ('lab-target', [564, 432, 787, 452])):
            self.assertEqual((selected[identity]['bounds'], selected[identity]['selected']), (bounds, True))
        self.assertEqual(selected['attack']['bounds'], [153, 309, 647, 329])
        notice = self.elements('orbital-attack-success')
        self.assertEqual(notice['notice']['bounds'], [140, 202, 657, 399])
        self.assertEqual((notice['result-line-2']['label'], notice['ok']['bounds']),
                         ('HYDROPONICS LAB.', [152, 369, 646, 389]))
        self.assertTrue(notice['globe-visible']['clipped'])
        self.assertNotIn('gaian-target', self.elements('target-rows-cleared'))
        self.assertNotIn('lab-target', self.elements('target-rows-cleared'))

    def test_all_original_ground_actors_and_indexed_positions(self):
        expected = self.frozen['trace'][-1]
        for phase, step in self.steps.items():
            for field in ('world', 'waypoints', 'tiles', 'aerospace_by_city'):
                self.assertEqual(step[field], expected[field], (phase, field))
            self.assertEqual(len(step['world']['players']), 7)
            self.assertEqual(len(step['world']['bases']), 6)
            self.assertEqual(len(step['world']['units']), 9)
        returned = self.elements('returned-to-map')
        self.assertEqual((returned['year']['label'], returned['energy']['label']),
                         ('MISSION YEAR 2170', 'ENERGY: 90'))
        self.assertEqual((returned['bunker']['bounds'], returned['minimap-camera']['bounds']),
                         ([402, 231, 463, 240], [663, 467, 735, 500]))
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        self.assertTrue(any(kind == 'point' and label == 'Bunker 118' and phase == 'returned-to-map'
                            and space == MAP_TILE and bounds == [30, 20]
                            for kind, _, label, phase, space, bounds in rows))


if __name__ == '__main__':
    unittest.main()
