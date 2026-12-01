"""Verify the paired original Classic Unity minerals cache offline."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-mineral-cache-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-mineral-cache-viewport.json'
ADAPTER = UI / 'classic_mineral_cache_viewport_original.py'
PREFIX_CASES = UI / 'cases/classic-explore-viewport.json'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
CITY = UI / 'observations/smac-gog-classic-city-viewport.json'
PHASES = ('loaded-map', 'recipient-before-cache', 'map-after-baseline-city', 'source-save-reselected',
          'map-before-explore', 'unspent-field-rover', 'action-headings', 'explore-command',
          'minerals-cache-notice', 'minerals-cache-applied', 'recipient-after-cache', 'map-restored')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '66aae590c4fbec876c0eabe933775fe98b04c44d62533913ae31852f20f942ca'
FINGERPRINT = '3a8a1ccb1735f59e646a152552bf127bddb7be2af3cdb56047f3cfdaed56a568'


class ClassicMineralCacheViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.suite).values()
        cls.trace = cls.output['trace']
        cls.steps = {step['id']: step for step in cls.trace}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_source_and_original_repeat(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['adapter_sha256'], ref['contract']), (FINGERPRINT, self.suite['cases'][0]['algorithm']))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
            'explore_observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
            'compact_city_observation_sha256': sha256(CITY.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output['rng_fixture'],
                         {'seed': 2, 'checkpoint': 'explore-command', 'readback': {'crt': 2, 'game': 2}})
        self.assertEqual(tuple(self.steps), PHASES)
        original, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        for expected in original['trace'][:4]:
            actual = self.steps[expected['id']]
            self.assertEqual({**actual, 'tiles': actual['tiles'][:3]}, expected)
        for key in ('world', 'locations', 'waypoints', 'tiles'):
            self.assertEqual(self.steps['loaded-map'][key], self.steps['map-before-explore'][key])

    def test_original_notice_and_city_forecast(self):
        modal = self.elements('minerals-cache-notice')
        location = self.steps['minerals-cache-notice']['locations']
        self.assertEqual((location['recipient'], location['announced_project']), ('Bunker 118', 'Scout Patrol'))
        self.assertEqual((modal['title']['label'], modal['ok']['bounds']),
                         ('OPERATIONS DIRECTOR', [152, 252, 646, 272]))
        self.assertEqual(modal['Minerals cache-line-3']['bounds'], [355, 159, 628, 173])
        for phase, turns, fill, bounds in (
            ('recipient-before-cache', 9, 0, [20, 494, 120, 557]),
            ('recipient-after-cache', 0, 2688, [20, 493, 120, 556]),
        ):
            step = self.steps[phase]
            location = step['locations']
            paint = self.elements(phase)
            self.assertEqual((location['forecast_turns'], location['production_fill_pixels']), (turns, fill))
            self.assertEqual(paint['production-progress']['bounds'], bounds)
            self.assertEqual(step['input_viewport_point'], [528, 163])
            self.assertEqual([paint[key]['label'] for key in ('city-name', 'project-name', 'mineral-intake',
                                                            'mineral-surplus', 'turns')],
                             ['BUNKER 118', 'SCOUT PATROL', '001 - 000', '+001', f'TURNS: {turns}'])
        reload = self.elements('source-save-reselected')
        self.assertTrue(reload['load']['clipped'])
        self.assertTrue(reload['row-2']['selected'])
        self.assertEqual(self.steps['source-save-reselected']['locations']['selected_filename'], 'TRACE.SAV')
        for phase in ('minerals-cache-notice', 'minerals-cache-applied', 'map-restored'):
            self.assertEqual(self.elements(phase)['energy']['label'], 'ENERGY: 91')

    def test_complete_native_recipient_and_actors(self):
        start = self.trace[0]['world']
        self.assertEqual(([p['slot'] for p in start['players']], len(start['bases']), len(start['units'])),
                         (list(range(1, 8)), 6, 9))
        bunker = start['bases'][3]
        self.assertEqual([bunker[key] for key in ('name', 'x', 'y', 'project', 'minerals', 'supported_unit_slots')],
                         ['Bunker 118', 30, 20, 2, 0, [2]])
        for step in self.trace[:8]:
            self.assertEqual(step['world'], start)
        for step in self.trace[8:]:
            expected = deepcopy(start)
            expected['bases'][3]['minerals'] = 9
            order = 24 if step['id'] == 'minerals-cache-notice' else 0
            expected['units'][6].update(x=28, y=18, tile_offset_bytes=19624, moves_spent=6, order=order)
            self.assertEqual(step['world'], expected)
            self.assertEqual(step['waypoints'][6], {'slot': 6, 'order': order, 'first_waypoint': [28, 18]})
            self.assertEqual([u['slot'] for u in step['exploration_flags'] if u['explore_flag_0x4000']], [6])
            for key in ('waypoints', 'exploration_flags'):
                self.assertEqual(step[key][:6] + step[key][7:], self.trace[0][key][:6] + self.trace[0][key][7:])
        self.assertEqual(self.steps['minerals-cache-notice']['observed_route'], [
            {'tile_xy': [26, 20], 'moves_spent': 0}, {'tile_xy': [26, 18], 'moves_spent': 3},
            {'tile_xy': [28, 18], 'moves_spent': 6},
        ])
        for step in self.trace:
            self.assertEqual(step['tiles'][-1], {'x': 30, 'y': 20, 'address_offset_bytes': 21780,
                                                 'base_present': True, 'unit_present': False})

    def test_indexed_locations(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(sum(kind == 'rectangle' and space == VIEWPORT_SPACE for kind, _, _, _, space, _ in rows), 353)
        self.assertEqual(sum(kind == 'point' and space == MAP_TILE for kind, _, _, _, space, _ in rows), 273)
        self.assertEqual(sum(kind == 'point' and space == VIEWPORT_SPACE and value == [528, 163]
                             for kind, _, _, _, space, value in rows), 2)
        for kind, path, _, phase, space, value in rows:
            if kind == 'rectangle':
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [800, 600])
                left, top, right, bottom = value
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))
        self.assertTrue(any(kind == 'point' and label == 'Bunker 118' and phase == 'recipient-after-cache'
                            and space == MAP_TILE and value == [30, 20]
                            for kind, _, label, phase, space, value in rows))
        self.assertTrue(any(kind == 'rectangle' and label == 'Filled production grid'
                            and phase == 'recipient-after-cache' and value == [20, 493, 120, 556]
                            for kind, _, label, phase, _, value in rows))


if __name__ == '__main__':
    unittest.main()
