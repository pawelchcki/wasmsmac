"""Check repeat-backed original Classic Secret Project capture without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-conquer-project-capture.json'
RECORD = UI / 'observations/smac-gog-classic-conquer-project-capture.json'
ADAPTER = UI / 'classic_conquer_project_capture_original.py'
PREFIX = UI / 'observations/smac-gog-classic-conquer-capture.json'
PREFIX_CASES = UI / 'cases/classic-conquer-capture.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '1699f31cbf3da32d0ab108ccbc5e1013ad001a09c8002e3efcdab1346ba73924'
BUNDLE = 'b3afbfdda7509321065260a9039683e239fc4f409cdf11655477506627fc47c1'
PHASES = ('editor-active', 'foreign-city-before-project', 'foreign-city-edit-base', 'project-picker',
          'weather-paradigm-focused', 'project-location-picker', 'high-garden-focused',
          'gaian-city-project-installed', 'editor-deactivated', 'gaian-project-before-combat',
          'gaian-project-focused', 'restored-combat-ready', 'defender-defeated', 'rover-still-outside',
          'gaian-project-after-defeat', 'project-seizure-notice', 'city-seizure-notice',
          'spartan-captured-map', 'spartan-project-after-capture', 'spartan-project-focused',
          'captured-resource-project', 'captured-support-project', 'captured-city-closed')


class ClassicConquerProjectCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.frozen = {point['id']: point for point in frozen['trace']}
        cls.steps = {point['id']: point for point in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_two_fresh_runs_and_entire_combat_prefix(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        frozen_case, = read_json(PREFIX_CASES)['cases']
        self.assertEqual(self.output['source'], {
            'case': frozen_case['id'], 'checkpoints': 20, 'boundary': 'before-attack',
            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
            'shipped_scenario_sha256': frozen_case['input']['asset_sha256'],
            'scenario_bytes_preserved': True,
        })
        self.assertEqual(self.output['rng_fixture'], {
            'checkpoint': 'restored-combat-ready', 'seed': 1, 'readback': {'crt': 1, 'game': 1},
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_project_is_staged_through_measured_controls(self):
        before = self.elements('foreign-city-before-project')
        self.assertNotIn('project-entry', before)
        picker = self.elements('weather-paradigm-focused')
        self.assertEqual((picker['project-2']['label'], picker['project-2']['selected'],
                          picker['project-2-status']['label']), ('THE WEATHER PARADIGM', True, 'AVAILABLE'))
        self.assertEqual(len([v for v in picker.values() if v['role'] == 'option']), 12)
        self.assertEqual(picker['edit-base-tooltip']['bounds'], [654, 282, 905, 296])
        self.assertEqual([picker[f'project-{index}-status'].get('clipped', False) for index in range(3)],
                         [True, True, False])
        destination = self.elements('high-garden-focused')
        self.assertEqual((destination['destination-2']['label'], destination['destination-2']['selected'],
                          destination['destination-2-owner']['label'], destination['destination-2']['tile_xy']),
                         ("GAIA'S HIGH GARDEN", True, 'GAIANS', [28, 12]))
        self.assertEqual(len([v for v in destination.values() if v['role'] == 'option']), 8)
        entry = self.elements('gaian-city-project-installed')['project-entry']
        self.assertEqual((entry['label'], entry['bounds']), ('THE WEATHER', [719, 126, 789, 135]))
        self.assertTrue(self.steps['editor-active']['locations']['editor_tools_visible'])
        self.assertEqual(self.elements('editor-active')['editor-tool']['label'], 'EDITING: ELEVATIONS')
        self.assertFalse(self.steps['editor-deactivated']['locations']['editor_tools_visible'])

    def test_defender_defeat_project_notice_and_land_occupation_are_distinct(self):
        phases = ('restored-combat-ready', 'defender-defeated', 'project-seizure-notice', 'city-seizure-notice',
                  'spartan-captured-map')
        worlds = [self.steps[phase]['world'] for phase in phases]
        self.assertEqual([world['bases'][1]['owner'] for world in worlds], [1, 1, 1, 5, 5])
        self.assertEqual([world['units'][-1]['xy'] for world in worlds],
                         [[28, 14], [28, 14], [28, 12], [28, 12], [28, 12]])
        self.assertEqual([world['units'][-1]['raw_damage'] for world in worlds], [0, 3, 0, 0, 0])
        self.assertEqual([len(world['units']) for world in worlds], [10, 9, 9, 9, 9])
        self.assertEqual([world['units'][-1]['home_slot'] for world in worlds], [-1] * 5)
        project = self.elements('project-seizure-notice')
        self.assertEqual(project['message']['bounds'], [389, 293, 784, 308])
        self.assertEqual(project['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(self.steps['project-seizure-notice']['locations']['campaign']['energy']['amount'], 91)
        notice = self.steps['city-seizure-notice']['locations']
        self.assertEqual((notice['diverted_credits'], notice['campaign']['energy']['amount']), (87, 178))
        self.assertEqual([world['bases'][1]['population'] for world in worlds], [2] * 5)
        self.assertEqual([world['bases'][1]['supported_unit_slots'] for world in worlds], [[4], [], [], [], []])

    def test_original_reports_transfer_the_same_project_at_the_same_city(self):
        stages = (
            ('gaian-project-before-combat', 'GAIANS', [253, 64, 292, 75], False),
            ('gaian-project-focused', 'GAIANS', [253, 64, 292, 75], True),
            ('gaian-project-after-defeat', 'GAIANS', [253, 64, 292, 75], False),
            ('spartan-project-after-capture', 'SPARTANS', [253, 64, 303, 77], False),
            ('spartan-project-focused', 'SPARTANS', [253, 64, 303, 77], True),
        )
        for stage, owner, bounds, focused in stages:
            view = self.steps[stage]['locations']
            elements = self.elements(stage)
            self.assertEqual((view['owner'], view['base_slot'], view['tile_xy']), (owner, 1, [28, 12]))
            self.assertEqual(elements['project-row']['selected'], focused)
            self.assertEqual((elements['project-owner']['label'], elements['project-owner']['bounds']), (owner, bounds))
            self.assertEqual(elements['project-name']['label'], 'THE WEATHER PARADIGM')
        for tab in ('resource', 'support'):
            stage = f'captured-{tab}-project'
            view = self.steps[stage]['locations']
            self.assertEqual((view['selected_tab'], view['faction_slot'], view['project_installed']), (tab, 5, True))
            self.assertEqual(self.elements(stage)['project-entry']['label'], 'THE WEATHER')
            self.assertEqual(view['city']['support']['units'], [])

    def test_all_original_world_and_location_coordinates(self):
        for stage in PHASES[:12]:
            self.assertEqual(self.steps[stage]['world'], self.frozen['before-attack']['world'])
        for stage in PHASES[12:15]:
            self.assertEqual(self.steps[stage]['world'], self.frozen['defender-defeated']['world'])
        staged = deepcopy(self.frozen['ordinary-entry-captures-base']['world'])
        staged['bases'][1]['owner'] = 1
        staged['players'] = self.frozen['defender-defeated']['world']['players']
        self.assertEqual(self.steps['project-seizure-notice']['world'], staged)
        self.assertEqual(self.steps['city-seizure-notice']['world'], self.frozen['ordinary-entry-captures-base']['world'])
        for stage in PHASES[17:]:
            self.assertEqual(self.steps[stage]['world'], self.frozen['captured-map']['world'])
        for step in self.steps.values():
            self.assertEqual(len(step['world']['players']), 7)
            self.assertEqual(len(step['world']['bases']), 6)
        before = self.elements('editor-active')['target-map-anchor']
        after = self.elements('spartan-captured-map')['target-map-anchor']
        self.assertEqual((before['bounds'], after['bounds']), ([519, 245, 551, 271], [527, 293, 551, 318]))
        self.assertTrue(after['clipped'])
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [1024, 768]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768, (phase, bounds))
        self.assertTrue(any(kind == 'point' and name == "Gaia's High Garden" and step == 'city-seizure-notice'
                            and space == MAP_TILE and bounds == [28, 12] for kind, _, name, step, space, bounds in rows))


if __name__ == '__main__':
    unittest.main()
