"""Verify the paired original compact Classic Unity Foil recovery offline."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-explore-foil-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-explore-foil-viewport.json'
ADAPTER = UI / 'classic_explore_foil_viewport_original.py'
PREFIX_CASES = UI / 'cases/classic-explore-viewport.json'
PREFIX_RECORD = UI / 'observations/smac-gog-classic-explore-viewport.json'
PHASES = ('loaded-map', 'unspent-field-rover', 'action-headings', 'explore-command',
          'unity-foil-notice', 'nutrient-guide', 'foil-selected')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '26c8b9cdfc61f6ba5175d7f2ae6addac275310e383bf5255dc3216bd837b096f'
FINGERPRINT = '70e889022636879cce0ea7bfbe92541d9d5886521ad75df07de5e7ac01d331aa'


class ClassicExploreFoilViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.trace = cls.output['trace']
        cls.steps = {step['id']: step for step in cls.trace}

    def elements(self, phase):
        return {element['id']: element for element in self.steps[phase]['locations']['elements']}

    def test_provenance_and_live_prefix(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
            'explore_observation_sha256': sha256(PREFIX_RECORD.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.cases['cases'][0]['input']['rng_seed_before_explore'], 7937)
        self.assertEqual(self.output['rng_fixture'], {
            'seed': 7937, 'checkpoint': 'explore-command', 'readback': {'crt': 7937, 'game': 7937},
        })
        self.assertEqual(tuple(self.steps), PHASES)
        old, = validate_observations(read_json(PREFIX_RECORD), read_json(PREFIX_CASES)).values()
        for actual, previous in zip(self.trace[:4], old['trace'][:4], strict=True):
            self.assertEqual({**actual, 'tiles': actual['tiles'][:3]}, previous, actual['id'])

    def test_actual_notice_guide_and_selected_foil(self):
        notice = self.elements('unity-foil-notice')
        self.assertEqual(self.steps['unity-foil-notice']['locations']['announced_actor'], 'Unity Foil')
        self.assertEqual(notice['title']['label'], 'OPERATIONS DIRECTOR')
        self.assertEqual(notice['Unity Foil recovery-line-2']['bounds'], [357, 142, 605, 156])
        self.assertEqual(notice['ok']['bounds'], [152, 252, 646, 272])
        guide = self.elements('nutrient-guide')
        self.assertEqual(guide['guide']['bounds'], [10, 468, 540, 591])
        self.assertEqual(guide['close-guide']['bounds'], [24, 557, 518, 577])
        final = self.elements('foil-selected')
        details = ('unit', 'home', 'moves', 'cargo', 'orders', 'sea-terrain', 'depth', 'tile', 'year', 'energy')
        self.assertEqual([final[item]['label'] for item in details],
                         ['UNITY FOIL', 'BUNKER 118', 'MOVES: 2', 'CARGO: 0/1', 'NO ORDERS', 'OCEAN SHELF',
                          'DEPTH: 884M', '(29,17)', 'MISSION YEAR 2169', 'ENERGY: 91'])
        self.assertEqual(final['foil-card']['bounds'], [143, 539, 208, 587])
        self.assertTrue(final['foil-card']['selected'])
        self.assertEqual(final['foil-map-bar']['bounds'], [359, 198, 361, 219])

    def test_complete_native_rosters_and_birth(self):
        start = self.trace[0]['world']
        self.assertEqual([p['slot'] for p in start['players']], list(range(1, 8)))
        self.assertEqual((len(start['bases']), len(start['units'])), (6, 9))
        changed = deepcopy(start)
        changed['units'][6].update(x=28, y=18, tile_offset_bytes=19624, moves_spent=6, order=24)
        changed['units'].append({'slot': 9, 'x': 29, 'y': 17, 'tile_offset_bytes': 18568, 'owner': 5,
                                 'prototype_name': 'Unity Foil', 'design': 13, 'home_slot': 3,
                                 'damage': 0, 'order': 0, 'moves_spent': 0})
        changed['players'][4]['unit_slots'].append(9)
        changed['bases'][3]['supported_unit_slots'].append(9)
        for step in self.trace[:4]:
            self.assertEqual(step['world'], start, step['id'])
        for phase in PHASES[4:]:
            step = self.steps[phase]
            self.assertEqual(step['world'], changed, phase)
            self.assertEqual(step['waypoints'][6], {'slot': 6, 'order': 24, 'first_waypoint': [28, 18]})
            self.assertEqual(step['waypoints'][9], {'slot': 9, 'order': 0, 'first_waypoint': [-1, -1]})
            self.assertEqual(step['exploration_flags'][6], {'slot': 6, 'explore_flag_0x4000': True})
            self.assertEqual(step['exploration_flags'][9], {'slot': 9, 'explore_flag_0x4000': False})
            for slot in (0, 1, 2, 3, 4, 5, 7, 8):
                self.assertEqual(step['waypoints'][slot], self.trace[0]['waypoints'][slot], phase)
                self.assertEqual(step['exploration_flags'][slot], self.trace[0]['exploration_flags'][slot], phase)
        for step in self.trace:
            after = step['id'] in PHASES[4:]
            occupied = {(28, 18), (29, 17)} if after else {(26, 20)}
            self.assertEqual([(t['x'], t['y'], t['base_present'], t['unit_present']) for t in step['tiles']],
                             [(x, y, False, (x, y) in occupied) for x, y in
                              ((26, 20), (26, 18), (28, 18), (29, 17))], step['id'])
        self.assertEqual(self.steps['unity-foil-notice']['observed_route'], [
            {'tile_xy': [26, 20], 'moves_spent': 0}, {'tile_xy': [26, 18], 'moves_spent': 3},
            {'tile_xy': [28, 18], 'moves_spent': 6},
        ])

    def test_position_index_reports_physical_card_and_native_actor(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(sum(kind == 'rectangle' and space == VIEWPORT_SPACE for kind, _, _, _, space, _ in rows), 185)
        self.assertEqual(sum(kind == 'point' and space == MAP_TILE for kind, _, _, _, space, _ in rows), 163)
        for kind, path, _, phase, space, value in rows:
            if kind == 'rectangle':
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                left, top, right, bottom = value
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [800, 600])
        self.assertTrue(any(kind == 'rectangle' and label == 'Selected Unity Foil card'
                            and phase == 'foil-selected' and value == [143, 539, 208, 587]
                            for kind, _, label, phase, _, value in rows))
        self.assertEqual([phase for kind, _, label, phase, space, value in rows
                          if kind == 'point' and label == 'Unity Foil' and space == MAP_TILE and value == [29, 17]],
                         list(PHASES[4:]))


if __name__ == '__main__':
    unittest.main()
