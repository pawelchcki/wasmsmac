"""Asset-free checks for the original T540 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t540_extract import ARCHIVE_SHA, MARITIME, validate

ARCHIVES = Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'


class PostRetirementT540Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (ARCHIVES / 'citizen-gaian-my2641.json').read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']
        cls.stages = {stage['id']: stage for stage in cls.route}

    def world(self, identity):
        return self.doc['worlds'][self.stages[identity]['world']]

    def test_build_road_paint_native_widgets_and_target_use_recorded_locations(self):
        source = ARCHIVES / 'citizen-gaian-my2641.json'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVES.name
            directory.mkdir(parents=True)
            (directory / source.name).symlink_to(source.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        menu = [item for item in indexed if item['checkpoint'] == 'campaign-my2632-rover-formers-terraform-menu']
        caption, = [item for item in menu if item['kind'] == 'rectangle' and
                    item['label'].startswith('BUILD ROAD (1 TURNS)')]
        hit, = [item for item in menu if item['kind'] == 'point' and item['label'] == 'Build Road']
        self.assertEqual((caption['space'], caption['bounds'], hit['point']),
                         (VIEWPORT_SPACE, [140, 101, 491, 121], [230, 111]))
        widget, = [item for item in indexed if item['checkpoint'] == 'campaign-my2632-rover-formers-road-ordered'
                   and item.get('bounds') == [0, 854, 139, 1022]]
        self.assertEqual((widget['geometry_source'], widget['space'], widget['viewport_size']),
                         ('original-native-widget', VIEWPORT_SPACE, [1024, 768]))
        target, = [item for item in indexed if item['checkpoint'] == 'MY2641' and item['label'] == 'Road target']
        self.assertEqual((target['space'], target['point'], target['fields']), (MAP_TILE, [21, 67], [1, 2]))

    def test_exact_archive_and_seams(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        prior = json.loads((ARCHIVES / 'citizen-gaian-my2631.json').read_bytes())
        self.assertEqual({k: v for k, v in self.route[0].items() if k != 'road_target'}, prior['route'][-1])
        self.assertEqual(self.world('MY2631'), prior['worlds'][prior['route'][-1]['world']])
        self.assertEqual(self.doc['save_receipts'][0], prior['save_receipts'][-1])
        self.assertEqual(self.route[-1]['native'], {'turn': 541, 'modal': 0, 'base_count': 36, 'unit_count': 97})
        self.assertEqual(self.doc['save_receipts'][-1], {
            'native_turn': 541, 'year': 2641, 'completed_turns': 540, 'byte_count': 231464,
            'filename': 'TRACE540.SAV',
            'sha256': '3b9d4488daac6244a92255dd0378ecdb99aef2e57b4c42f0118b0e4ea548dcf0',
        })

    def test_design_apply_queue_hurry_birth_and_research(self):
        draft = self.doc['draft_native']
        self.assertEqual((draft['slot'], draft['name'], draft['chassis_id'], draft['weapon_id']),
                         (67, 'Rover Formers', 1, 18))
        self.assertTrue(draft['prototyped'])
        before, applied, queued, quote, paid = [self.world(self.route[i]['id']) for i in [4, 5, 9, 10, 12]]
        self.assertFalse(any(proto['slot'] == 67 for proto in before['prototype_registry']))
        design, = [proto for proto in applied['prototype_registry'] if proto['slot'] == 67]
        self.assertEqual((design['name'], design['chassis'], design['weapon'], design['prototyped']),
                         ('Rover Formers', 1, 18, True))
        worlds = [applied, queued, quote, paid]
        self.assertTrue(all(not any(u['prototype_id'] == 67 for u in w['native']['units']) for w in worlds))
        queues = [next(q for q in w['queues'] if q['base_slot'] == 0) for w in worlds]
        self.assertEqual([(q['project'], q['minerals']) for q in queues], [(-69, 0), (67, 0), (67, 0), (67, 40)])
        self.assertEqual([w['relationships']['player:1']['energy'] for w in worlds], [487, 487, 487, 167])
        self.assertEqual([next(i for i, p in enumerate(self.route[n]['paint']) if p.get('focused'))
                          for n in (10, 11)], [0, 1])
        stages = [self.route[i]['id'] for i in (0, 14, 15, 16, 17)]
        humans = [self.world(s)['native']['players'][0] for s in stages]
        self.assertEqual([p['research_target'] for p in humans], [17, -1, -1, 7, 7])
        self.assertEqual([17 in p['owned_tech_ids'] for p in humans], [False, True, True, True, True])
        self.assertEqual(self.stages['MY2632']['research_changes']['1'],
                         {'acquired': [17], 'target_before': 17, 'target_after': 7})
        self.assertEqual([(u['runtime_id'], u['x'], u['y']) for u in self.world(stages[1])['native']['units']
                          if u['prototype_id'] == 67], [(86, 19, 67)])

    def test_same_year_road_order_and_new_turn_retention(self):
        receipts = self.doc['terrain_order_native']
        actors = [receipt['actors'][0] for receipt in receipts]
        self.assertEqual([r['year'] for r in receipts], [2632, 2632, 2632, 2633])
        self.assertEqual([(a['runtime_id'], a['owner'], a['home_base_id'], a['x'], a['y'], a['movement_spent'])
                          for a in actors], [(86, 1, 0, 19, 67, 0), (86, 1, 0, 21, 67, 3),
                                              (86, 1, 0, 21, 67, 6), (85, 1, 0, 21, 67, 0)])
        self.assertTrue(all(a['prototype_id'] == 67 for a in actors))
        items = [r['tiles']['21,67'][r['terrain_columns'].index('items')] for r in receipts]
        self.assertEqual(items[1] ^ items[2], 4)
        self.assertEqual(items[2] & 4, 4)
        self.assertEqual(items[2], items[3])
        for year in range(2633, 2642):
            self.assertEqual(self.stages[f'MY{year}']['road_target'], receipts[-1]['tiles']['21,67'])
        bounds, = [p['bounds'] for p in self.route[21]['paint'] if p['id'] == 'painted_rows/5/bounds']
        self.assertEqual(bounds, [140, 101, 491, 121])
        clicks = {a['index']: a['point'] for a in self.doc['original_inputs'] if 'point' in a}
        self.assertEqual(clicks[1583], [230, 111])

    def test_native_widget_projection_is_separate_from_paint(self):
        self.assertEqual(sum(len(s['paint']) for s in self.route), 262)
        road = self.stages['campaign-my2632-rover-formers-road-ordered']
        widget, = [w for w in road['native_widget_projections'] if w['id'] == 'hud_gui_tree/49/viewport_bounds']
        self.assertEqual((widget['bounds'], widget['local_visible'], widget['subtree_visible']),
                         ([896, 985, 1017, 1003], True, False))
        self.assertFalse(any(p['bounds'] == widget['bounds'] for p in road['paint']))
        doc = deepcopy(self.doc)
        doc['route'][22]['native_widget_projections'][0]['source_receipt_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'native widget projection'):
            validate(doc)

    def test_lal_maritime_notice_and_queue_readback(self):
        notice = self.stages[MARITIME]
        self.assertEqual((notice['year'], notice['native']['turn'], notice['native']['modal']), (2641, 540, 1))
        self.assertEqual([(p['label'], p['bounds']) for p in notice['paint']], [
            ('NETFLASH!', [473, 266, 547, 276]),
            ('BROTHER LAL OF THE PEACEKEEPERS HAS AUTHORIZED A SECRET PROJECT,', [389, 293, 836, 308]),
            ('CODENAMED "THE MARITIME CONTROL CENTER’.', [389, 313, 681, 325]),
            ('OK', [182, 422, 840, 442]),
        ])
        self.assertEqual(self.doc['original_inputs'][-1],
                         {'index': 1602, 'action': 'click', 'native_year': 2641, 'point': [511, 432]})
        for identity in (MARITIME, 'MY2641'):
            queue, = [q for q in self.world(identity)['queues'] if q['base_slot'] == 8]
            self.assertEqual((queue['owner'], queue['tile'], queue['project'], queue['minerals']),
                             (7, [4, 76], -80, 4))
