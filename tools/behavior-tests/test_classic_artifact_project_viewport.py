"""Check repeated original compact Artifact contribution evidence without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-artifact-project-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-artifact-project-viewport.json'
ADAPTER = UI / 'classic_artifact_project_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-artifact-link-viewport.json'
PREFIX_CASES = UI / 'cases/classic-artifact-link-viewport.json'
PHASES = ('editor-reactivated', 'project-restriction-active', 'allow-projects-draft', 'bunker-before-project',
          'projects-available', 'human-genome-focused', 'human-genome-active', 'artifact-approach-selected',
          'artifact-design-focused', 'artifact-owner-focused', 'editor-deactivated', 'artifact-ready',
          'contribution-offered', 'contribution-focused', 'artifact-contributed', 'funded-project-in-city')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '0b25da330b0fb467aed1845e7096f7f1f43ba5faa280281d545bffb74c3d1cad'
BUNDLE = '77a5fc5eaf435d0e7616c606b32eb5dd072dfdc437e5002db0e112cdfadb632f'


class ClassicArtifactProjectViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_and_repeated_frozen_first_use(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': read_json(PREFIX_CASES)['cases'][0]['id'], 'checkpoints': 17,
            'rng_fixture': self.frozen['rng_fixture'], 'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
            'bytes_preserved': True,
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_one_scenario_rule_and_actual_production_picker_focus(self):
        before = self.steps['project-restriction-active']['locations']
        draft = self.steps['allow-projects-draft']['locations']
        self.assertEqual(before['checked_indices'], [0, 3, 4, 5, 6, 11, 12, 13])
        self.assertEqual(draft['checked_indices'], [0, 3, 4, 6, 11, 12, 13])
        self.assertTrue(before['title_clipped_at_top'])
        changed = self.elements('allow-projects-draft')['rule-5']
        self.assertEqual((changed['label'], changed['bounds'], changed['checked']),
                         ('NO SECRET PROJECTS CAN BE BUILT.', [183, 110, 201, 128], False))
        self.assertEqual(self.steps['projects-available']['locations']['selected_project'], 'SCOUT PATROL')
        available = self.elements('projects-available')
        self.assertEqual([available[key]['label'] for key in ('card-10', 'card-11')],
                         ['THE HUMAN GENOME PROJECT', 'THE MERCHANT EXCHANGE'])
        focused = self.elements('human-genome-focused')
        self.assertEqual((focused['card-10']['bounds'], focused['card-focus']['parent']),
                         ([64, 221, 196, 325], 'card-10'))
        self.assertTrue(focused['card-10']['selected'])

    def test_original_contribution_menu_and_city_corroboration(self):
        offered = self.elements('contribution-offered')
        focused = self.elements('contribution-focused')
        self.assertEqual([(offered[k]['selected'], focused[k]['selected']) for k in ('ordinary', 'link', 'contribute')],
                         [(True, False), (False, False), (False, True)])
        self.assertEqual(focused['contribute']['bounds'], [139, 294, 658, 313])
        self.assertEqual(focused['ok']['bounds'], [139, 322, 658, 342])
        self.assertEqual(self.steps['contribution-focused']['locations']['announced_minerals'], {'amount': 0, 'cost': 180})
        before = self.steps['human-genome-active']['locations']
        final = self.steps['funded-project-in-city']['locations']
        self.assertEqual((before['forecast_turns'], final['forecast_turns']), (180, 130))
        self.assertGreater(final['filled_stock_pixels'], before['filled_stock_pixels'])
        funded = self.elements('funded-project-in-city')
        self.assertEqual(funded['filled-stock']['bounds'], [20, 512, 120, 524])
        self.assertEqual((funded['linked-node']['label'], funded['linked-node']['bounds']),
                         ('NETWORK NODE (LINKED)', [608, 61, 710, 70]))
        self.assertEqual([funded[f'queue-{index}']['label'] for index in range(8)], ['Empty production queue row'] * 8)

    def test_native_world_project_stock_artifact_consumption_and_index(self):
        source = self.frozen['trace'][-1]
        initial = source['world']
        planned = deepcopy(initial)
        planned['bases'][3].update(project=-39, project_name='The Human Genome Project')
        placed = deepcopy(planned)
        placed['units'].append({'slot': 9, 'owner': 5, 'prototype_name': 'Alien Artifact', 'design': 7,
                                'home_slot': -1, 'damage': 0, 'order': 0, 'moves_spent': 0,
                                'x': 29, 'y': 21, 'tile_offset_bytes': 22792})
        placed['players'][4]['unit_slots'].append(9)
        funded = deepcopy(planned)
        funded['bases'][3]['minerals'] = 50
        expected = [initial] * 6 + [planned] * 4 + [placed] * 4 + [funded] * 2
        self.assertEqual([s['world'] for s in self.output['trace']], expected)
        for index, phase in enumerate(PHASES):
            step = self.steps[phase]
            approach, bunker = step['tiles'][:2]
            self.assertEqual(step['node_bit_by_city'], source['node_bit_by_city'], phase)
            self.assertEqual((approach['x'], approach['y'], approach['unit_present']), (29, 21, 10 <= index < 14), phase)
            self.assertEqual((bunker['x'], bunker['y'], bunker['base_present'], bunker['unit_present']),
                             (30, 20, True, False), phase)
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        self.assertTrue(any(kind == 'point' and label == 'Alien Artifact' and phase == 'contribution-focused'
                            and space == MAP_TILE and bounds == [29, 21] for kind, _, label, phase, space, bounds in rows))


if __name__ == '__main__':
    unittest.main()
