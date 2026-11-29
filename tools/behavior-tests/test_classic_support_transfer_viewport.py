"""Validate the original compact Classic city support transfer evidence offline."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-bunker-stationed-rover-support-transfer-at-800-by-600'
CASES = UI / 'cases/classic-support-transfer-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-support-transfer-viewport.json'
ADAPTER = UI / 'classic_support_transfer_viewport_original.py'
MAP_SOURCE = UI / 'observations/smac-gog-classic-map-viewport.json'
MAP_CASES = UI / 'cases/classic-map-viewport.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '2e405c80a5d9c696dfae688a9003b4773aac914f3d9756fcabc11782290a5eb5'
FINGERPRINT = '1adec419213598a14580b5c66b268f5c6e337722e9ed13ad4b99a8f67bdba308'
PHASES = (
    'map-loaded', 'bunker-resource-before-arrival', 'bunker-support-before-arrival',
    'map-after-bunker-before-arrival', 'unspent-rover', 'intermediate-field', 'rover-arrival',
    'bunker-before-rehome', 'stationed-unit-home-menu', 'original-home-city',
    'map-after-original-home', 'bunker-before-confirm', 'stationed-unit-transfer-menu',
    'bunker-after-confirm', 'stationed-unit-local-menu', 'bunker-after-local-menu-close',
    'map-after-new-home', 'ironholm-after-rehome',
)


class ClassicSupportTransferViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORD)
        cls.cases = read_json(CASES)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def view(self, checkpoint):
        return self.steps[checkpoint]['locations']

    def elements(self, checkpoint):
        return {element['id']: element for element in self.view(checkpoint)['elements']}

    def test_repeat_original_provenance_and_loaded_world(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'loaded_map_observation_sha256': sha256(MAP_SOURCE.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        accepted, = validate_observations(read_json(MAP_SOURCE), read_json(MAP_CASES)).values()
        loaded = self.steps['map-loaded']
        old = next(point for point in accepted['trace'] if point['id'] == 'map-loaded')
        accepted_elements = old['locations']['elements']
        self.assertEqual(loaded['locations']['elements'][:len(accepted_elements)], accepted_elements)
        self.assertEqual(self.elements('map-loaded')['selected-tile']['label'], '(28,22)')
        self.assertEqual(loaded['world'], old['world'])
        self.assertEqual(tuple(self.steps), PHASES)

    def test_move_and_rehome_leave_other_actors_guarded(self):
        original = self.steps['map-loaded']['world']
        self.assertEqual((len(original['players']), len(original['bases']), len(original['units']),
                          len(original['focus_tiles'])), (7, 6, 9, 3))
        middle, arrived, rehomed = (deepcopy(original) for _ in range(3))
        for state, (x, y, spent) in ((middle, (28, 20, 3)), (arrived, (30, 20, 6)), (rehomed, (30, 20, 6))):
            state['units'][6].update(x=x, y=y, moves_spent=spent, tile_offset_bytes=(24 * y + x // 2) * 44)
        self.assertEqual([(original['bases'][slot]['name'], original['bases'][slot]['supported_unit_slots'])
                          for slot in (2, 3)], [('Ironholm', [1, 6, 7]), ('Bunker 118', [2])])
        rehomed['units'][6]['home_slot'] = 3
        rehomed['bases'][2]['supported_unit_slots'] = [1, 7]
        rehomed['bases'][3]['supported_unit_slots'] = [2, 6]
        states = [original] * 5 + [middle] + [arrived] * 7 + [rehomed] * 5
        for (phase, checkpoint), expected in zip(self.steps.items(), states, strict=True):
            self.assertEqual(checkpoint['world'], expected, phase)
            point = (expected['units'][6]['x'], expected['units'][6]['y'])
            self.assertEqual([(row['x'], row['y'], row['base_present'], row['unit_present'])
                              for row in checkpoint['tiles']], [
                (23, 21, True, True), (26, 20, False, point == (26, 20)), (28, 20, False, point == (28, 20)),
                (30, 20, True, point == (30, 20)),
            ], phase)
        self.assertEqual(self.view('rover-arrival')['tile_xy'], [28, 22])
        self.assertEqual(self.elements('rover-arrival')['home']['label'], 'BUNKER 118')

    def test_actual_stationed_actor_commands_and_local_menu(self):
        foreign = ('ACTIVATE UNIT', None, 'SLEEP / BOARD TRANSPORT', 'HOLD', 'DISBAND', None,
                   'SUPPORT FROM HERE', 'ZOOM TO HOME BASE')
        self.assertEqual(self.view('stationed-unit-home-menu'), self.view('stationed-unit-transfer-menu'))
        for phase, names, bounds in (
            ('stationed-unit-transfer-menu', foreign, [267, 445, 418, 559]),
            ('stationed-unit-local-menu', foreign[:5], [267, 487, 418, 559]),
        ):
            elements = self.elements(phase)
            self.assertEqual(elements['unit-context']['bounds'], bounds)
            rows = [element['label'] for element in elements.values() if element['role'] in {'menuitem', 'separator'}]
            self.assertEqual(tuple(rows), names)
        commands = self.elements('stationed-unit-transfer-menu')
        self.assertEqual(commands['context-6']['bounds'], [269, 529, 418, 543])
        self.assertEqual(commands['context-7']['bounds'], [269, 543, 418, 557])
        self.assertEqual(commands['home']['label'], 'IRONHOLM')
        self.assertEqual(commands['movement']['label'], 'ALREADY MOVED')
        self.assertEqual(self.view('original-home-city')['city'], 'IRONHOLM')
        self.assertEqual(self.view('bunker-after-confirm'), self.view('bunker-after-local-menu-close'))
        self.assertEqual(self.elements('bunker-before-confirm')['stationed-unit']['bounds'],
                         self.elements('bunker-after-confirm')['stationed-unit']['bounds'])

    def test_mineral_and_production_readbacks_of_both_cities(self):
        for phase, name, tab, supported, stationed, flow, turns in (
            ('bunker-resource-before-arrival', 'BUNKER 118', 'RESOURCE', 1, 0, (1, 0, 1), 9),
            ('bunker-support-before-arrival', 'BUNKER 118', 'SUPPORT', 1, 0, (1, 0, 1), 9),
            ('bunker-before-confirm', 'BUNKER 118', 'SUPPORT', 1, 1, (1, 0, 1), 9),
            ('bunker-after-confirm', 'BUNKER 118', 'SUPPORT', 2, 1, (1, 0, 1), 9),
            ('original-home-city', 'IRONHOLM', 'SUPPORT', 3, 1, (2, 1, 1), 3),
            ('ironholm-after-rehome', 'IRONHOLM', 'SUPPORT', 2, 1, (2, 0, 2), 2),
        ):
            view = self.view(phase)
            self.assertEqual((view['city'], view['selected_tab']), (name, tab), phase)
            self.assertEqual((view['support_icon_count'], view['stationed_icon_count']), (supported, stationed), phase)
            self.assertEqual(view['mineral_flow'], dict(zip(('intake', 'consumption', 'surplus'), flow)), phase)
            self.assertEqual(view['production_turns'], turns, phase)
            self.assertEqual(len(view['queue_rows']), 8, phase)
            self.assertEqual(self.elements(phase)['project-name']['label'], 'SCOUT PATROL')
        for phase in ('original-home-city', 'ironholm-after-rehome'):
            world = self.steps[phase]['world']
            self.assertEqual([world['bases'][slot]['minerals'] for slot in (2, 3)], [6, 0])

    def test_index_retains_measured_support_command_and_native_destination(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 519)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 403)
        self.assertEqual(sum(row[0] == 'point' and row[4] == VIEWPORT_SPACE for row in rows), 7)
        self.assertTrue(any(kind == 'rectangle' and label == 'SUPPORT FROM HERE'
                            and stage == 'stationed-unit-transfer-menu' and value == [269, 529, 418, 543]
                            for kind, _, label, stage, _, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (30,20)' and stage == 'ironholm-after-rehome'
                            and space == MAP_TILE and value == [30, 20] for kind, _, label, stage, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
