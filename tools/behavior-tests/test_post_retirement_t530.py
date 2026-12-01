"""Asset-free checks for the original T530 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t530_extract import ARCHIVE_SHA, validate

ARCHIVES = Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'


class PostRetirementT530Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (ARCHIVES / 'citizen-gaian-my2631.json').read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']
        cls.stages = {stage['id']: stage for stage in cls.route}

    def world(self, stage):
        return self.doc['worlds'][self.stages[stage]['world']]

    def test_purchase_controls_and_capital_readout_are_locatable(self):
        source = ARCHIVES / 'citizen-gaian-my2631.json'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVES.name
            directory.mkdir(parents=True)
            (directory / source.name).symlink_to(source.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        purchase, = [item for item in indexed if item['checkpoint'] == 'campaign-520-collapse-tanks-hurry-selected'
                     and item['kind'] == 'point' and item['space'] == VIEWPORT_SPACE]
        self.assertEqual((purchase['point'], purchase['label']), ([510, 460], 'OK'))
        installed = [item for item in indexed if item['checkpoint'] == 'campaign-my2622-tanks-installed-capital']
        surplus, = [item for item in installed if item['label'] == '+001']
        capital, = [item for item in installed if item.get('actor') ==
                    {'kind': 'base', 'owner_slot': 1, 'native_slot': 0}]
        self.assertEqual((surplus['space'], surplus['bounds'], surplus['viewport_size']),
                         (VIEWPORT_SPACE, [728, 355, 755, 364], [1024, 768]))
        self.assertEqual((capital['space'], capital['point']), (MAP_TILE, [19, 67]))

    def test_exact_archive_and_seams(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        prior = json.loads((ARCHIVES / 'citizen-gaian-my2621.json').read_bytes())
        self.assertEqual(self.route[0], prior['route'][-1])
        self.assertEqual(self.world('MY2621'), prior['worlds'][prior['route'][-1]['world']])
        self.assertEqual(self.doc['save_receipts'][0], prior['save_receipts'][-1])
        self.assertEqual(self.route[-1]['native'], {'turn': 531, 'modal': 0, 'base_count': 35, 'unit_count': 86})
        self.assertEqual(self.doc['save_receipts'][-1], {
            'native_turn': 531, 'year': 2631, 'completed_turns': 530, 'byte_count': 230576,
            'filename': 'TRACE530.SAV',
            'sha256': '7a6dbbe68c08c49b2f149ee8568bfcb8a447cc98ff9e0e4a297298fd8a67eab3',
        })

    def test_recycling_tanks_queue_payment_install_and_surplus(self):
        stages = self.route[1:12]
        queues = [next(q for q in self.world(s['id'])['queues'] if q['base_slot'] == 0) for s in stages]
        self.assertTrue(all((q['tile'], q['owner'], q['waiting']) == ([19, 67], 1, []) for q in queues))
        self.assertEqual([(q['project'], q['minerals']) for q in queues],
                         [(66, 0)] * 4 + [(-3, 0)] * 3 + [(-3, 32)] * 2 + [(-3, 0), (-69, 0)])
        proofs = [p for s in stages for p in s['native_capital_proofs'].values()]
        self.assertEqual([p['installed_facility_ids'] for p in proofs], [[1]] * 3 + [[1, 3]] * 2)
        self.assertTrue(all(p['labels']['3'] == 'Recycling Tanks' for p in proofs))
        self.assertEqual([p['faction_energy']['player:1'] for p in proofs], [569, 569, 441, 441, 445])
        quote, selected = (self.route[i]['paint'] for i in (6, 7))
        self.assertEqual(quote[1]['label'], 'SPEND 128 ENERAY CREDITS.')
        self.assertEqual(quote[1]['bounds'], [212, 398, 809, 418])
        self.assertEqual(([p['selected'] for p in quote], [p['selected'] for p in selected]),
                         ([True, False, False, False], [False, True, False, False]))
        before, installed = ({p['id']: p for p in self.route[i]['paint']} for i in (2, 11))
        for key, old, new, bounds in [
            ('mineral-intake-and-use', '000 - 000', '001 - 000', [456, 355, 507, 364]),
            ('mineral-surplus', '+000', '+001', [728, 355, 755, 364]),
        ]:
            self.assertEqual((before[key]['label'], installed[key]['label']), (old, new))
            self.assertEqual((before[key]['bounds'], installed[key]['bounds']), (bounds, bounds))

    def test_unrest_paint_and_observed_control_hits(self):
        protest, riot = self.route[17:19]
        self.assertEqual([(p['label'], p['bounds']) for p in protest['paint']], [
            ('OPERATIONS DIRECTOR', [428, 266, 592, 276]),
            ('CITIZENS OF GAIA’S LANDING PROTEST LACK OF CHILDREN’S CRECHE!', [389, 293, 803, 308]),
            ('DRONE ACTIVITY INCREASED.', [389, 313, 558, 328]),
            ('OK', [182, 422, 840, 442]),
        ])
        self.assertEqual([(p['label'], p['bounds']) for p in riot['paint']], [
            ('PSYCH CHAPLAIN', [451, 266, 570, 276]),
            ('DRONE RIOTS AT GAIA’S LANDING! NON-ESSENTIAL BASE FUNCTIONS', [390, 293, 801, 308]),
            ('SUSPENDED.', [390, 313, 469, 328]),
            ('ZOOM TO BASE CONTROL', [183, 420, 838, 440]),
            ('PROCEED', [183, 442, 838, 462]),
            ("DON'T SHOW AS POPUP", [184, 472, 508, 492]),
            ('OK', [514, 472, 838, 492]),
        ])
        hits = {1514: (2, 'change'), 1515: (3, 'catalogue_card'), 1517: (5, 'hurry'),
                1518: (6, 'hurry-option-1'), 1519: (7, 'hurry-option-3'), 1523: (10, 'notice-option-3'),
                1536: (17, 'control-0'), 1538: (18, 'control-1'), 1539: (18, 'control-3')}
        self.assertEqual(len(self.doc['original_inputs']), 16)
        actions = {a['index']: a for a in self.doc['original_inputs']}
        for index, (stage, element) in hits.items():
            measured, = [p for p in self.route[stage]['paint'] if p['id'] == element]
            x0, y0, x1, y1 = measured['bounds']
            x, y = actions[index]['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_separate_ai_research_and_queue_observations(self):
        changes = self.stages['MY2627']['research_changes']
        self.assertEqual(changes['2'], {'acquired': [40], 'target_before': 40, 'target_after': 36})
        self.assertEqual(changes['7'], {'acquired': [50], 'target_before': 50, 'target_after': 76})
        stages = ['MY2626', self.route[17]['id'], self.route[18]['id'], 'MY2627', 'MY2631']
        queues = [next(q for q in self.world(s)['queues'] if q['base_slot'] == 26) for s in stages]
        self.assertTrue(all((q['owner'], q['tile'], q['waiting']) == (2, [23, 5], []) for q in queues))
        self.assertEqual([(q['project'], q['minerals']) for q in queues],
                         [(140, 52), (-24, 22), (-24, 22), (-24, 22), (-24, 30)])

    def test_duplicate_source_and_detached_capital_proof_fail(self):
        doc = deepcopy(self.doc)
        doc['route'][1]['source']['frame_sha256'] = doc['route'][0]['source']['frame_sha256']
        with self.assertRaisesRegex(ValueError, 'projection inventory'):
            validate(doc)
        doc = deepcopy(self.doc)
        proof, = doc['route'][1]['native_capital_proofs'].values()
        proof['faction_energy']['player:1'] += 1
        with self.assertRaisesRegex(ValueError, 'Capital proof differs'):
            validate(doc)
