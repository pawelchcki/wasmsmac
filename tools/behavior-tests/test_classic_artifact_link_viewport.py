"""Verify the repeated original Classic Alien Artifact link without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-artifact-link-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-artifact-link-viewport.json'
ADAPTER = UI / 'classic_artifact_link_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
PREFIX_CASES = UI / 'cases/classic-explore-viewport.json'
PHASES = ('editor-warning', 'editor-consent', 'node-available', 'node-present', 'bunker-node-visible',
          'adjacent-editor-tile', 'artifact-design-focused', 'spartan-owner-focused', 'editor-deactivated', 'artifact-ready',
          'artifact-guide', 'link-offered', 'link-focused', 'link-consumed-artifact',
          'technology-awarded', 'new-unit-proposal', 'map-restored')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'fcb8ad697b146a4fb0580807d25231e89cda16cce26cdb5148abc043902dd7aa'
BUNDLE = 'c1d7784fb965193f24802c16639a541c296a91d35f861a2e88318f103e5e53b1'


class ClassicArtifactLinkViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.trace = cls.output['trace']
        cls.steps = {step['id']: step for step in cls.trace}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_provenance(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
            'loaded_map_source_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output['rng_fixture'], {
            'seed': 2, 'checkpoint': 'link-focused', 'readback': {'crt': 2, 'game': 2},
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_editor_fixture_and_link_dialog(self):
        for phase, status in (('node-available', 'AVAILABLE'), ('node-present', 'PRESENT')):
            inventory = self.steps[phase]['locations']['inventory']
            node = inventory['rows'][7]
            self.assertEqual((node['label'], node['status']['label'], node['selected']), ('NETWORK NODE', status, True))
            self.assertEqual(len(inventory['rows']), 12)
        self.assertEqual(self.elements('bunker-node-visible')['network-node']['label'], 'NETWORK NODE')
        design = self.elements('artifact-design-focused')
        self.assertEqual(design['design-7']['label'], 'ALIEN ARTIFACT')
        self.assertTrue(design['design-7']['selected'])
        self.assertTrue(self.elements('spartan-owner-focused')['owner-5']['selected'])
        self.assertEqual(self.elements('editor-deactivated')['editor-deactivated']['label'],
                         'SCENARIO EDITOR DEACTIVATED.')
        self.assertEqual(self.steps['adjacent-editor-tile']['locations']['tile_xy'], [29, 21])
        artifact = self.elements('artifact-ready')
        self.assertEqual((artifact['unit']['label'], artifact['home']['label']), ('ALIEN ARTIFACT', 'INDEPENDENT'))
        self.assertEqual(artifact['artifact-card']['bounds'], [143, 539, 208, 587])
        self.assertEqual(self.steps['artifact-guide']['input_viewport_point'], [172, 565])
        offer = self.elements('link-offered')
        self.assertEqual((offer['ordinary']['label'], offer['ordinary']['selected']), ('TAKE NO SPECIAL ACTION.', True))
        self.assertEqual(offer['link']['bounds'], [153, 272, 644, 291])
        self.assertTrue(self.elements('link-focused')['link']['selected'])
        self.assertEqual(offer['ok']['bounds'], [153, 300, 644, 320])
        self.assertEqual(self.elements('link-consumed-artifact')['title']['label'], 'SCIENCE OFFICER')
        award = self.steps['technology-awarded']['locations']
        self.assertEqual(award['awarded_technology'], 'High Energy Chemistry')
        self.assertEqual(self.elements('technology-awarded')['technology']['bounds'], [225, 52, 577, 91])
        self.assertTrue(self.elements('new-unit-proposal')['no']['selected'])
        self.assertEqual(self.elements('map-restored')['energy']['label'], 'ENERGY: 91')

    def test_all_faction_world_and_artifact_consumption(self):
        frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        initial = frozen['trace'][0]['world']
        self.assertEqual(([p['slot'] for p in initial['players']], len(initial['bases']), len(initial['units'])),
                         (list(range(1, 8)), 6, 9))
        expected_artifact = {'slot': 9, 'owner': 5, 'prototype_name': 'Alien Artifact', 'design': 7,
                             'home_slot': -1, 'damage': 0, 'order': 0, 'moves_spent': 0,
                             'x': 29, 'y': 21, 'tile_offset_bytes': 22792}
        staged = deepcopy(initial)
        staged['units'].append(expected_artifact)
        staged['players'][4]['unit_slots'].append(9)
        researched = deepcopy(initial)
        self.assertIsNone(researched['bases'][0]['project_name'])
        self.assertEqual(researched['bases'][0]['project'], 321)
        researched['bases'][0]['project_name'] = 'Impact Squad'
        prior_nodes = self.trace[0]['node_bit_by_city']
        self.assertFalse(prior_nodes[3])
        for step in self.trace:
            phase = step['id']
            added = phase in ('editor-deactivated', 'artifact-ready', 'artifact-guide', 'link-offered', 'link-focused')
            expected = staged if added else initial
            if PHASES.index(phase) >= PHASES.index('technology-awarded'):
                expected = researched
            self.assertEqual(step['world'], expected, phase)
            target = step['tiles'][0]
            self.assertEqual((target['x'], target['y'], target['unit_present']), (29, 21, added))
            self.assertEqual(step['tiles'][1]['x'], 30)
            self.assertEqual(step['tiles'][1]['y'], 20)
            nodes = prior_nodes[:]
            if PHASES.index(phase) >= PHASES.index('node-present'):
                nodes[3] = True
            self.assertEqual(step['node_bit_by_city'], nodes)

    def test_original_index_links_pending_artifact_and_panel(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        for kind, path, _, phase, space, value in rows:
            if kind == 'rectangle':
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [800, 600])
                left, top, right, bottom = value
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))
        self.assertTrue(any(kind == 'point' and label == 'Alien Artifact' and phase == 'link-focused'
                            and space == MAP_TILE and value == [29, 21]
                            for kind, _, label, phase, space, value in rows))
        self.assertTrue(any(kind == 'rectangle' and label == 'HIGH ENERGY CHEMISTRY'
                            and phase == 'technology-awarded' and value == [225, 52, 577, 91]
                            for kind, _, label, phase, _, value in rows))


if __name__ == '__main__':
    unittest.main()
