"""Check the paired original compact Classic Group Go To trace without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-ironholm-rovers-group-dispatch-to-sparta-at-800-by-600'
CASES = UI / 'cases/classic-group-go-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-group-go-viewport.json'
ADAPTER = UI / 'classic_group_go_viewport_original.py'
HOME_SOURCE = UI / 'observations/smac-gog-classic-go-home-viewport.json'
HOME_CASES = UI / 'cases/classic-go-home-viewport.json'
HOME_CASE = 'classic-unspent-rover-go-to-ironholm-home-at-800-by-600'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'ebbf536c3dba345a8e7714f512042ccc2d721758b14afb437616164ad8bd8d1f'
FINGERPRINT = '84b0a877d7b730f50bb23e2500725c3bbf9a87dc58ec13100f3d004baebf6bc0'
PHASES = (
    'source-ironholm-stack', 'stack-action-headings', 'group-command', 'group-picker-open',
    'sparta-focused-for-cancel', 'group-canceled', 'group-command-reopened', 'group-picker-reopened',
    'sparta-focused-for-dispatch', 'group-dispatched',
)


class ClassicGroupGoViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {element['id']: element for element in self.steps[phase]['locations']['elements']}

    def test_exact_original_chain(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((reference['kind'], reference['engine_version'], reference['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(reference['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(reference['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'home_prefix_case': HOME_CASE, 'home_prefix_checkpoints': 8,
            'home_prefix_observation_sha256': sha256(HOME_SOURCE.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        home = validate_observations(read_json(HOME_SOURCE), read_json(HOME_CASES))[HOME_CASE]['trace'][-1]
        initial = self.steps['source-ironholm-stack']
        self.assertEqual((initial['world'], initial['locations']), (home['world'], home['locations']))
        self.assertEqual(tuple(self.steps), PHASES)

    def test_actual_action_and_picker_rows_focus_and_footers(self):
        first, selected, reopened, confirmed = (
            self.steps[phase]['locations'] for phase in (
                'group-picker-open', 'sparta-focused-for-cancel', 'group-picker-reopened',
                'sparta-focused-for-dispatch',
            )
        )
        self.assertEqual(first, reopened)
        self.assertEqual(selected, confirmed)
        self.assertEqual((first['selected_base'], selected['selected_base']), ('IRONHOLM', 'SPARTA COMMAND'))
        for phase in ('group-command', 'group-command-reopened'):
            view = self.steps[phase]['locations']
            elements = self.elements(phase)
            self.assertEqual(elements[view['group_command']]['label'], 'GROUP GO TO...')
            self.assertEqual(elements[view['group_command']]['bounds'], [139, 391, 361, 405])
            self.assertEqual(elements['group-command-key']['label'], 'J')
        for phase, focus in (('group-picker-open', 1), ('sparta-focused-for-dispatch', 2)):
            rows = self.steps[phase]['locations']['destinations']
            self.assertEqual([(row['city'], row['distance'], row['selected']) for row in rows], [
                ('BUNKER 118', 4, False), ('IRONHOLM', 0, focus == 1), ('SPARTA COMMAND', 3, focus == 2),
            ])
            self.assertEqual([row['bounds'] for row in rows],
                             [[159, 125, 639, 141], [159, 144, 639, 160], [159, 163, 639, 179]])
            elements = self.elements(phase)
            self.assertEqual([(elements[key]['label'], elements[key]['bounds'])
                              for key in ('sort-name', 'sort-size', 'sort-dist', 'ok', 'cancel')], [
                ('SORT: NAME', [163, 190, 255, 210]), ('SORT: SIZE', [259, 190, 351, 210]),
                ('SORT: DIST', [355, 190, 447, 210]), ('OK', [451, 190, 543, 210]),
                ('CANCEL', [547, 190, 639, 210]),
            ])
        self.assertNotIn('preview-marker', self.elements('group-picker-open'))
        self.assertEqual(self.elements('sparta-focused-for-dispatch')['preview-marker']['bounds'],
                         [744, 434, 753, 442])
        self.assertNotIn('picker', self.elements('group-canceled'))

    def test_dispatch_and_cancel_account_for_all_actors(self):
        initial = self.steps['source-ironholm-stack']
        world = initial['world']
        self.assertEqual((len(world['players']), len(world['bases']), len(world['units']),
                          len(world['focus_tiles'])), (7, 6, 9, 3))
        self.assertEqual([world['bases'][slot]['name'] for slot in (2, 0)], ['Ironholm', 'Sparta Command'])
        for phase in PHASES[:-1]:
            self.assertEqual(self.steps[phase]['world'], world, phase)
            self.assertEqual(self.steps[phase]['waypoints'], initial['waypoints'], phase)
            self.assertEqual(self.steps[phase]['tiles'], initial['tiles'], phase)
        changed = deepcopy(world)
        self.assertEqual([(unit['x'], unit['y'], unit['home_slot'], unit['moves_spent'], unit['order'])
                          for unit in changed['units'][6:8]], [(23, 21, 2, 4, 0), (23, 21, 2, 0, 0)])
        changed['units'][6].update(x=22, y=24, order=24, moves_spent=6, tile_offset_bytes=(24 * 24 + 11) * 44)
        changed['units'][7]['order'] = 24
        after = self.steps['group-dispatched']
        self.assertEqual(after['world'], changed)
        self.assertEqual(after['waypoints'], [
            {**row, 'order': 24, 'first_waypoint': [22, 26]} if row['slot'] in (6, 7) else row
            for row in initial['waypoints']
        ])
        self.assertEqual([row['first_waypoint'] for row in initial['waypoints'][6:8]], [[23, 21], [-1, -1]])
        self.assertEqual([(row['x'], row['y'], row['base_present'], row['unit_present'])
                          for row in after['tiles']], [(23, 21, True, True), (22, 24, False, True),
                                                       (22, 26, True, True)])
        self.assertFalse(initial['tiles'][1]['unit_present'])
        self.assertEqual(after['locations']['tile_xy'], [24, 24])
        elements = self.elements('group-dispatched')
        self.assertEqual([(key, elements[key]['label']) for key in ('unit', 'home', 'moves', 'orders')], [
            ('unit', 'FORMERS'), ('home', 'SPARTA COMMAND'), ('moves', 'MOVES: 1'), ('orders', 'NO ORDERS'),
        ])
        self.assertNotIn('picker', elements)

    def test_location_index_keeps_visible_markers_and_native_tiles(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 477)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 213)
        self.assertTrue(any(kind == 'rectangle' and label == 'Sparta Command view preview marker'
                            and phase == 'sparta-focused-for-dispatch' and value == [744, 434, 753, 442]
                            for kind, _, label, phase, _, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (22,24)' and phase == 'group-dispatched'
                            and space == MAP_TILE and value == [22, 24]
                            for kind, _, label, phase, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
