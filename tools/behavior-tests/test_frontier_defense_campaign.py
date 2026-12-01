"""Asset-free checks for the original MY2751–2752 frontier defense."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.frontier_defense_campaign_extract import ARCHIVE_SHA, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2752.json')


class FrontierDefenseCampaignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']
        cls.actions = {a['index']: a for a in cls.doc['original_inputs']}

    def world(self, index):
        return self.doc['worlds'][self.route[index]['world']]

    def paint(self, index, identity):
        element, = [p for p in self.route[index]['paint'] if p['id'] == identity]
        return element

    def assert_hit(self, action, stage, element, point, bounds):
        self.assertEqual(self.actions[action]['point'], point)
        self.assertEqual(self.paint(stage, element)['bounds'], bounds)
        x, y = point
        x0, y0, x1, y1 = bounds
        self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_exact_bytes_and_scope(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual(sum(len(s['paint']) for s in self.route), 29)
        self.assertEqual([self.route[i]['native']['unit_count'] for i in (0, 6, 14, 15)], [147, 146, 152, 152])

    def test_camera_stack_activation_and_founding(self):
        self.assertEqual(self.route[0]['native_camera']['target_tile'], [0, 38])
        self.assertEqual(self.actions[1935]['point'], [240, 456])
        rows = [self.paint(2, f'actor-{i}') for i in range(9)]
        self.assertEqual([p['label'] for p in rows], ['VERY GREEN COLONY POD'] * 3 +
                         ['VERY GREEN (+) RECON ROVER'] * 5 + ['VERY GREEN FORMERS'])
        self.assertTrue(self.paint(2, 'actor-0-icon-focus')['focused'])
        self.assert_hit(1936, 2, 'actor-0', [348, 221], [265, 216, 429, 231])
        self.assert_hit(1937, 2, 'ok', [360, 589], [211, 579, 508, 599])
        self.assertEqual(self.route[4]['active_selection'], {'mode': 1, 'selected_native_slot': 133})
        stack = [u for u in self.world(4)['native']['units'] if (u['owner'], u['x'], u['y']) == (1, 0, 38)]
        self.assertEqual(len(stack), 9)
        self.assertEqual(next(u['prototype_name'] for u in stack if u['runtime_id'] == 133), 'Colony Pod')
        self.assertEqual(self.actions[1938]['key'], 'b')
        self.assertEqual(self.paint(5, 'edit_selected')['label'], 'CHILDREN OF EARTH')
        self.assert_hit(1939, 5, 'ok', [390, 344], [272, 334, 508, 354])
        city = self.route[6]['city_witness']['base']
        self.assertEqual(tuple(city[k] for k in ('runtime_id', 'owner', 'x', 'y', 'population', 'workers',
                                                 'doctor_codes', 'project_id')),
                         (45, 1, 0, 38, 5, 3, [1, 1], 65))

    def test_locations_index_stack_focus_camera_and_production_picker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        stack = [row for row in indexed if row['checkpoint'] == self.route[2]['id']]
        pod, = [row for row in stack if row.get('element_state') == {'focused': True}]
        click, = [row for row in stack if row['label'] == 'First Colony Pod']
        self.assertEqual((pod['space'], pod['bounds'], click['space'], click['point']),
                         (VIEWPORT_SPACE, [211, 208, 261, 242], VIEWPORT_SPACE, [348, 221]))
        target, = [row for row in indexed if row['pointer'] == '/route/0/native_camera/target_tile']
        self.assertEqual((target['space'], target['point']), (MAP_TILE, [0, 38]))
        widgets = [row for row in indexed if row.get('geometry_source') == 'original-native-widget']
        self.assertEqual(len(widgets), 426)
        picker = [row for row in indexed if row['checkpoint'] == self.route[7]['id']]
        card, = [row for row in picker if row.get('bounds') == [311, 285, 443, 390]]
        choice, = [row for row in picker if row['label'] == 'Perimeter Defense']
        self.assertEqual((card['element_state'], choice['space'], choice['point']),
                         ({'selected': False}, VIEWPORT_SPACE, [377, 336]))

    def test_picker_payment_and_installed_city_readback(self):
        self.assertEqual([self.route[i]['chooser']['selected_index'] for i in (7, 8)], [2, 11])
        self.assertEqual(self.route[8]['chooser']['registered_options'][11], [4, 'Perimeter Defense'])
        self.assert_hit(1942, 7, 'perimeter-card', [377, 336], [311, 285, 443, 390])
        self.assert_hit(1943, 8, 'production-ok', [561, 515], [512, 505, 612, 525])
        self.assertEqual(self.paint(10, 'spend')['label'], 'SPEND 160 ENERGY CREDITS.')
        self.assert_hit(1945, 10, 'spend', [510, 408], [212, 400, 809, 421])
        self.assert_hit(1946, 10, 'ok', [510, 460], [347, 450, 676, 470])
        phases = (6, 9, 10, 12, 14, 15)
        queues = [next(q for q in self.world(i)['queues'] if q['base_slot'] == 45) for i in phases]
        self.assertEqual([(q['project'], q['minerals']) for q in queues],
                         [(65, 0), (-4, 0), (-4, 0), (-4, 40), (-4, 2), (-69, 2)])
        witnesses = [self.route[i]['city_witness'] for i in (6, 10, 12, 14)]
        self.assertEqual([w['faction_energy']['player:1'] for w in witnesses], [365, 365, 205, 205])
        self.assertEqual([w['installed_facility_ids'] for w in witnesses], [[1, 3, 6, 7]] * 3 + [[1, 3, 4, 6, 7]])
        self.assert_hit(1950, 14, 'modal-control-0', [510, 431], [183, 421, 838, 444])
        self.assert_hit(1951, 14, 'modal-control-2', [676, 482], [184, 472, 838, 492])
        self.assertEqual(self.paint(15, 'installed-facility')['bounds'], [720, 154, 822, 163])

    def test_native_widget_pairs_are_separate_from_paint(self):
        native = self.route[0]['native_widget_projections']
        self.assertEqual(Counter(w['coordinate_space'] for w in native),
                         {'original-element-local': 213, 'viewport-pixels-top-left': 213})
        self.assertEqual(sum(w['bounds'][3] > 768 for w in native
                             if w['coordinate_space'] == 'viewport-pixels-top-left'), 3)
        self.assertEqual(self.route[0]['paint'], [])
        doc = deepcopy(self.doc)
        doc['route'][0]['native_widget_projections'][0]['source_receipt_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Invalid native widget projection'):
            validate(doc)
