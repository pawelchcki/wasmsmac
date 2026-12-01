"""Verify original Classic Unity-funded Scout Patrol completion offline."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-mineral-completion-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-mineral-completion-viewport.json'
ADAPTER = UI / 'classic_mineral_completion_viewport_original.py'
CACHE_CASES = UI / 'cases/classic-mineral-cache-viewport.json'
CACHE_RECORD = UI / 'observations/smac-gog-classic-mineral-cache-viewport.json'
PHASES = ('funded-project-before-turn', 'end-turn-warning', 'end-turn-confirmation',
          'gaian-incoming', 'gaian-close-focused', 'gaian-hostility-notice',
          'new-scout-hints', 'new-scout-selected', 'bunker-next-project')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_HASH = '21bad6c3db156bd0bda1bb3c0961fca2163f515c0af6f0ace0b1a9b8c7abdbd1'
FINGERPRINT = '008f94734159ef08510f8e6daec1081141b31ac084fb3cb8a009b39cbdad1bba'


class ClassicMineralCompletionViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.suite).values()
        cls.trace = cls.output['trace']
        cls.steps = {step['id']: step for step in cls.trace}
        cls.cache, = validate_observations(read_json(CACHE_RECORD), read_json(CACHE_CASES)).values()

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_original_provenance_and_cache_prefix(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.suite['cases'][0]['algorithm'], FINGERPRINT))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_HASH)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True, 'cache_checkpoints': 12,
            'cache_observation_sha256': sha256(CACHE_RECORD.read_bytes()).hexdigest(),
            'cache_rng_fixture': self.cache['rng_fixture'],
        })
        self.assertEqual(self.output['rng_fixture'],
                         {'seed': 1, 'checkpoint': 'end-turn-confirmation', 'readback': {'crt': 1, 'game': 1}})
        self.assertEqual(tuple(self.steps), PHASES)
        self.assertEqual(self.trace[0]['locations']['elements'][:-2], self.cache['trace'][-1]['locations']['elements'])

    def test_original_turn_prompts_and_production_readback(self):
        self.assertEqual(self.steps['end-turn-warning']['locations']['selected'], 'cancel')
        self.assertEqual(self.steps['end-turn-confirmation']['locations']['selected'], 'yes')
        call = self.elements('gaian-incoming')
        self.assertEqual(self.steps['gaian-incoming']['locations']['channel'], 6)
        self.assertTrue(call['yes']['selected'])
        self.assertEqual(call['close']['bounds'], [153, 290, 644, 309])
        self.assertEqual(call['ok']['bounds'], [153, 340, 644, 360])
        self.assertTrue(self.elements('gaian-close-focused')['close']['selected'])
        notice = self.elements('gaian-hostility-notice')
        self.assertEqual(notice['title']['label'], 'GAIANS - OBSTINATE')
        self.assertEqual(notice['ok']['bounds'], [152, 289, 646, 309])
        self.assertEqual(self.elements('new-scout-hints')['close-hints']['bounds'], [24, 557, 424, 577])
        scout = self.elements('new-scout-selected')
        self.assertEqual([scout[key]['label'] for key in ('build-line1', 'build-line2', 'unit', 'home', 'tile',
                                                         'moves', 'orders', 'year', 'energy')],
                         ['GOVERNOR OF BUNKER 118 BUILDS SCOUT', 'PATROL.', 'SCOUT PATROL', 'BUNKER 118', '(30,20)',
                          'MOVES: 1', 'NO ORDERS', 'MISSION YEAR 2170', 'ENERGY: 92'])
        self.assertEqual(scout['scout-card']['bounds'], [209, 539, 274, 587])
        self.assertTrue(scout['scout-card']['selected'])
        city = self.steps['bunker-next-project']['locations']
        self.assertEqual((city['selected_tab'], city['production_forecast'], len(city['queue_rows'])), ('RESOURCE', 13, 8))
        self.assertEqual(self.elements('bunker-next-project')['project']['label'], 'COLONY POD')
        self.assertEqual(self.steps['bunker-next-project']['input_viewport_point'], [432, 211])

    def test_all_factions_world_and_native_birth(self):
        initial = self.cache['trace'][-1]['world']
        self.assertEqual([player['slot'] for player in initial['players']], list(range(1, 8)))
        self.assertEqual((len(initial['bases']), len(initial['units'])), (6, 9))
        for step in self.trace[:3]:
            self.assertEqual(step['world'], initial)
        partial = deepcopy(initial)
        partial['bases'][1]['minerals'] = 2
        partial['bases'][4].update(minerals=2, project=0, project_name='Colony Pod')
        partial['bases'][5].update(project=0, project_name='Colony Pod')
        partial['units'][5].update(x=27, y=17, moves_spent=9, tile_offset_bytes=18524)
        partial['focus_tiles'][2]['has_unit'] = False
        for step in self.trace[3:6]:
            self.assertEqual(step['world'], partial)
            paint = self.elements(step['id'])
            self.assertEqual((paint['year']['label'], paint['energy']['label']), ('MISSION YEAR 2170', 'ENERGY: 91'))
        complete = deepcopy(partial)
        complete['bases'][0]['minerals'] = 25
        complete['bases'][2]['minerals'] = 7
        complete['bases'][3].update(minerals=1, project=0, project_name='Colony Pod', supported_unit_slots=[2, 9])
        complete['units'][2]['moves_spent'] = 0
        for slot in (3, 4):
            complete['units'][slot].update(moves_spent=3, order=2)
        complete['units'].append({'slot': 9, 'x': 30, 'y': 20, 'tile_offset_bytes': 21780,
                                  'owner': 5, 'design': 2, 'prototype_name': 'Scout Patrol', 'home_slot': 3,
                                  'damage': 0, 'order': 0, 'moves_spent': 0})
        complete['players'][4]['unit_slots'].append(9)
        for step in self.trace[6:]:
            self.assertEqual(step['world'], complete)
            self.assertEqual(step['waypoints'][9], {'slot': 9, 'first_waypoint': [-1, -1], 'order': 0})
        for index, step in enumerate(self.trace):
            tile, = (row for row in step['tiles'] if (row['x'], row['y']) == (30, 20))
            self.assertEqual(tile, {'x': 30, 'y': 20, 'address_offset_bytes': 21780,
                                    'base_present': True, 'unit_present': index >= 6})

    def test_indexed_scout_card_and_tile(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(sum(kind == 'rectangle' and space == VIEWPORT_SPACE for kind, _, _, _, space, _ in rows), 159)
        self.assertEqual(sum(kind == 'point' and space == MAP_TILE for kind, _, _, _, space, _ in rows), 230)
        self.assertEqual(sum(kind == 'point' and space == VIEWPORT_SPACE for kind, _, _, _, space, _ in rows), 1)
        for kind, path, _, phase, space, value in rows:
            if kind == 'rectangle':
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [800, 600])
                left, top, right, bottom = value
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))
        for phase in PHASES[6:]:
            self.assertTrue(any(kind == 'point' and label == 'Scout Patrol' and stage == phase
                                and space == MAP_TILE and value == [30, 20]
                                for kind, _, label, stage, space, value in rows))
        self.assertTrue(any(kind == 'rectangle' and label == 'New Scout Patrol tile card'
                            and phase == 'new-scout-selected' and value == [209, 539, 274, 587]
                            for kind, _, label, phase, _, value in rows))


if __name__ == '__main__':
    unittest.main()
