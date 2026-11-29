"""Check the original compact Classic Nexus Cancel Orders evidence without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-spartan-nexus-cancels-group-rover-orders-at-800-by-600'
CASES = UI / 'cases/classic-nexus-cancel-orders-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-nexus-cancel-orders-viewport.json'
ADAPTER = UI / 'classic_nexus_cancel_orders_viewport_original.py'
GROUP_CASES = UI / 'cases/classic-group-go-viewport.json'
GROUP_RECORD = UI / 'observations/smac-gog-classic-group-go-viewport.json'
GROUP_CASE = 'classic-ironholm-rovers-group-dispatch-to-sparta-at-800-by-600'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '62e885897f872a5ec4b03fe7af05fe7457972b286f7f749df9c78aba108bddb0'
FINGERPRINT = 'a07c603eee52d3c9a67e185ef7576326016a426a102bb89a864d1399ef50deae'
PHASES = (
    'orders-pending-map', 'headquarters', 'spartan-nexus-open', 'formers-selected', 'formers-control-cancel',
    'land-filter', 'unity-rover-selected', 'unity-rover-orders-cleared', 'nexus-closed-map',
    'next-scout', 'next-bunker-rover', 'ironholm-rover-hold-guide', 'former-waiting-rover-no-orders',
)


class ClassicNexusCancelOrdersViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def view(self, phase):
        return self.steps[phase]['locations']

    def elements(self, phase):
        return {entry['id']: entry for entry in self.view(phase)['elements']}

    def test_original_and_frozen_dispatch_provenance(self):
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
            'home_prefix_case': 'classic-unspent-rover-go-to-ironholm-home-at-800-by-600', 'home_prefix_checkpoints': 8,
            'group_dispatch_case': GROUP_CASE, 'group_dispatch_checkpoints': 10,
            'group_dispatch_observation_sha256': sha256(GROUP_RECORD.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        original = validate_observations(read_json(GROUP_RECORD), read_json(GROUP_CASES))[GROUP_CASE]['trace'][-1]
        new = self.steps['orders-pending-map']
        for key in ('locations', 'world', 'waypoints', 'tiles'):
            self.assertEqual(new[key], original[key], key)
        self.assertEqual(tuple(self.steps), PHASES)

    def test_actual_report_focus_counts_and_command_locations(self):
        hq = self.view('headquarters')['child']['rows'][12]
        self.assertEqual((hq['label'], hq['bounds']), ('Military Command Nexus', [140, 378, 367, 392]))
        self.assertEqual(self.view('formers-selected'), self.view('formers-control-cancel'))
        self.assertEqual(self.view('unity-rover-selected'), self.view('unity-rover-orders-cleared'))
        designs, land = ('FORMERS', 'SCOUT PATROL', 'UNITY ROVER'), ('SCOUT PATROL', 'UNITY ROVER')
        for phase, domain, entries, selected, counts in (
            ('spartan-nexus-open', 'all', designs, None, (1, 2, 3)),
            ('formers-control-cancel', 'all', designs, 'FORMERS', (1, 2, 3)),
            ('land-filter', 'land', land, None, (2, 3)),
            ('unity-rover-orders-cleared', 'land', land, 'UNITY ROVER', (2, 3)),
        ):
            view = self.view(phase)
            e = self.elements(phase)
            self.assertEqual((view['filter'], e['title']['label']), (domain, 'SPARTAN SECURITY NEXUS'))
            self.assertTrue(e[domain]['selected'])
            self.assertEqual(tuple(row['design'] for row in view['rows']), entries)
            self.assertEqual([row['design'] for row in view['rows'] if row['selected']], [selected] if selected else [])
            self.assertEqual([(row['active'], row['production'], row['lost']) for row in view['rows']],
                             [(count, 0, 0) for count in counts])
            self.assertEqual(e['cancel-orders']['bounds'], [564, 476, 787, 496])
            self.assertEqual(e['close']['bounds'], [401, 342, 647, 362])
            self.assertTrue(view['report_icons'][5]['selected'])
        self.assertEqual(self.view('spartan-nexus-open')['rows'][2]['bounds'], [81, 129, 719, 170])
        self.assertEqual(self.view('unity-rover-selected')['rows'][1]['bounds'], [81, 86, 719, 127])

    def test_native_cancel_changes_only_two_order_fields(self):
        initial = self.steps['orders-pending-map']
        original = initial['world']
        self.assertEqual((len(original['players']), len(original['bases']), len(original['units']),
                          len(original['focus_tiles'])), (7, 6, 9, 3))
        self.assertEqual([(u['slot'], u['order']) for u in original['units'] if u['order']], [(0, 2), (6, 24), (7, 24)])
        self.assertEqual([(u['x'], u['y'], u['moves_spent']) for u in original['units'][6:8]], [(22, 24, 6), (23, 21, 0)])
        self.assertEqual([row['first_waypoint'] for row in initial['waypoints'][6:8]], [[22, 26], [22, 26]])
        canceled = deepcopy(original)
        for slot in (6, 7):
            canceled['units'][slot]['order'] = 0
        cleared = [{**row, 'order': 0} if row['slot'] in (6, 7) else row for row in initial['waypoints']]
        for phase in PHASES[:7]:
            self.assertEqual(self.steps[phase]['world'], original, phase)
            self.assertEqual(self.steps[phase]['waypoints'], initial['waypoints'], phase)
        for phase in PHASES[7:]:
            self.assertEqual(self.steps[phase]['world'], canceled, phase)
            self.assertEqual(self.steps[phase]['waypoints'], cleared, phase)
        for phase in PHASES:
            self.assertEqual(self.steps[phase]['tiles'], initial['tiles'], phase)

    def test_close_and_tab_returns_to_the_original_waiting_rover(self):
        for phase, tile in (
            ('nexus-closed-map', [24, 24]), ('next-scout', [25, 23]),
            ('next-bunker-rover', [28, 22]), ('former-waiting-rover-no-orders', [23, 21]),
        ):
            self.assertEqual(self.view(phase)['tile_xy'], tile, phase)
        self.assertEqual(self.elements('ironholm-rover-hold-guide')['close-guide']['bounds'], [226, 557, 424, 577])
        final = self.elements('former-waiting-rover-no-orders')
        self.assertEqual([final[key]['label'] for key in ('rover', 'home', 'moves', 'orders')],
                         ['UNITY ROVER', 'IRONHOLM', 'MOVES: 2', 'NO ORDERS'])

    def test_location_index_includes_report_and_native_map(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 597)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 279)
        self.assertTrue(any(kind == 'rectangle' and label == 'CANCEL ORDERS' and stage == 'unity-rover-orders-cleared'
                            and space == VIEWPORT_SPACE and value == [564, 476, 787, 496]
                            for kind, _, label, stage, space, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (23,21)' and stage == 'former-waiting-rover-no-orders'
                            and space == MAP_TILE and value == [23, 21] for kind, _, label, stage, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
