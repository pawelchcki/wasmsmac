"""Check independent compact original captures of a refused Artifact link."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-artifact-reuse-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-artifact-reuse-viewport.json'
ADAPTER = UI / 'classic_artifact_reuse_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-artifact-link-viewport.json'
PREFIX_CASES = UI / 'cases/classic-artifact-link-viewport.json'
PHASES = ('editor-reactivated', 'editor-approach-selected', 'second-design-focused', 'second-owner-focused',
          'editor-deactivated', 'second-artifact-ready', 'bunker-view-preview', 'second-artifact-reselected',
          'link-offered-again', 'second-link-focused', 'second-link-refused', 'notice-dismissed',
          'surviving-artifact-at-bunker')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'db59e68f9e5f841f1eabd92f8ec7bc45e3fa16fbca27cf0586918251aedc8893'
BUNDLE = '6f0753f5b8adae833388179cd082af7b2eb8c0a2da6fe6188600d864ab0b0b7f'


class ClassicArtifactReuseViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_and_frozen_first_use(self):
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

    def test_actual_offer_focus_refusal_and_survivor(self):
        self.assertTrue(self.elements('second-design-focused')['design-7']['selected'])
        self.assertTrue(self.elements('second-owner-focused')['owner-5']['selected'])
        before = self.elements('link-offered-again')
        actual = self.elements('second-link-focused')
        self.assertEqual([(before[k]['bounds'], before[k]['selected'], actual[k]['selected'])
                          for k in ('ordinary', 'link')],
                         [([153, 250, 644, 269], True, False), ([153, 272, 644, 291], False, True)])
        self.assertEqual(before['ok']['bounds'], [153, 300, 644, 320])
        refused = self.elements('second-link-refused')
        self.assertEqual(refused['title']['label'], 'SCIENCE OFFICER')
        self.assertEqual(refused['ok']['bounds'], [152, 252, 646, 272])
        self.assertEqual(self.steps['second-link-refused']['locations']['result'], 'node-already-linked')
        self.assertFalse(self.steps['bunker-view-preview']['locations']['resident_artifact'])
        self.assertEqual(self.steps['second-artifact-reselected']['input_viewport_point'], [172, 565])
        survivor = self.elements('surviving-artifact-at-bunker')
        self.assertEqual(survivor['resident-artifact']['bounds'], [209, 539, 274, 587])
        self.assertEqual([survivor[k]['label'] for k in ('unit', 'home', 'movement', 'orders')],
                         ['ALIEN ARTIFACT', 'INDEPENDENT', 'ALREADY MOVED', 'NO ORDERS'])

    def test_all_faction_world_and_real_same_turn_arrival(self):
        source = self.frozen['trace'][-1]
        start = source['world']
        self.assertEqual(([p['slot'] for p in start['players']], len(start['bases']), len(start['units'])),
                         (list(range(1, 8)), 6, 9))
        self.assertTrue(source['node_bit_by_city'][3])
        self.assertEqual((start['bases'][3]['x'], start['bases'][3]['y']), (30, 20))
        placed = deepcopy(start)
        placed['units'].append({'slot': 9, 'owner': 5, 'prototype_name': 'Alien Artifact', 'design': 7,
                                'home_slot': -1, 'damage': 0, 'order': 0, 'moves_spent': 0,
                                'x': 29, 'y': 21, 'tile_offset_bytes': 22792})
        placed['players'][4]['unit_slots'].append(9)
        resident = deepcopy(placed)
        resident['units'][9].update(x=30, y=20, moves_spent=3, tile_offset_bytes=21780)
        for index, phase in enumerate(PHASES):
            step = self.steps[phase]
            after_placement = index >= PHASES.index('editor-deactivated')
            after_refusal = index >= PHASES.index('second-link-refused')
            self.assertEqual(step['world'], resident if after_refusal else placed if after_placement else start, phase)
            self.assertEqual(step['node_bit_by_city'], source['node_bit_by_city'], phase)
            approach, bunker = step['tiles'][:2]
            self.assertEqual((approach['x'], approach['y'], approach['unit_present']),
                             (29, 21, after_placement and not after_refusal), phase)
            self.assertEqual((bunker['x'], bunker['y'], bunker['base_present'], bunker['unit_present']),
                             (30, 20, True, after_refusal), phase)

    def test_location_index_splits_actor_and_painted_option(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, coords in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = coords
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, coords))
        locations = {(kind, space, label, phase, tuple(coords)) for kind, _, label, phase, space, coords in rows}
        self.assertIn(('point', MAP_TILE, 'Alien Artifact', 'second-link-focused', (29, 21)), locations)
        self.assertIn(('point', MAP_TILE, 'Alien Artifact', 'second-link-refused', (30, 20)), locations)
        self.assertIn(('rectangle', VIEWPORT_SPACE, 'Original used Network Node notice', 'second-link-refused',
                       (146, 91, 654, 227)), locations)


if __name__ == '__main__':
    unittest.main()
