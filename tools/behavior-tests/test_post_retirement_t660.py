"""Asset-free checks for the original T650–T660 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t660_extract import (
    ACTIONS, ARCHIVE_SHA, AWARD, CHOOSER, OPERATIONS, PACT, RETURN, SELECTED, SOLAR, validate,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2761.json')


class PostRetirementT660Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.stages = {s['id']: s for s in cls.doc['route']}

    def native(self, identity):
        return self.doc['worlds'][self.stages[identity]['world']]['native']

    def test_exact_bytes_and_save_edges(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual(self.doc['save_receipts'], [
            {'completed_turns': 650, 'native_turn': 651, 'year': 2751, 'byte_count': 237092,
             'sha256': '3633b7c17377b185496065d40092fc04666f1632b6933d35333c87133044746d'},
            {'completed_turns': 660, 'native_turn': 661, 'year': 2761, 'byte_count': 236992,
             'sha256': '25bc529f101f85715018387c470ae7dfd99b9edd7e5e408c3be15ba95ae65925'},
        ])
        self.assertEqual(self.stages['MY2761']['native'],
                         {'turn': 661, 'modal': 0, 'base_count': 46, 'unit_count': 139})

    def test_pact_clocks_ocr_and_measured_hits(self):
        self.assertEqual([(self.stages[s]['year'], self.native(s)['turn']) for s in (PACT, OPERATIONS, RETURN)],
                         [(2755, 654), (2755, 654), (2755, 655)])
        self.assertEqual(self.stages[PACT]['paint'][0]['label'], 'HIVE - AMBIVALENT')
        self.assertEqual(self.stages[PACT]['paint'][2]['label'], 'BROTHERS NO MOREL”')
        self.assertEqual([self.stages[s]['bilateral_status'] for s in (PACT, OPERATIONS)],
                         [[1241513995, 1207959563], [1241513994, 1207959562]])
        for action, (_, _, _, stage, element, _) in zip(self.doc['original_inputs'], ACTIONS, strict=True):
            hit, = [p for p in self.stages[stage]['paint'] if p['id'] == element]
            x0, y0, x1, y1 = hit['bounds']
            x, y = action['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_locations_index_relocation_tiles_and_real_research_card_hit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, point in ((PACT, [511, 469]), (OPERATIONS, [511, 332]), (SOLAR, [511, 432])):
            hit, = [row for row in indexed if row['checkpoint'] == stage and row['kind'] == 'point'
                    and row['label'] == 'OK']
            self.assertEqual((hit['space'], hit['point']), (VIEWPORT_SPACE, point))
        tiles = [row for row in indexed if row['checkpoint'] == OPERATIONS and row['label'] == 'Pact relocation tile']
        self.assertEqual([(row['space'], row['point']) for row in tiles],
                         [(MAP_TILE, [10, 38]), (MAP_TILE, [39, 37]), (MAP_TILE, [12, 48]), (MAP_TILE, [32, 28])])
        choices = [row for row in indexed if row['checkpoint'] == CHOOSER]
        card, = [row for row in choices if row.get('bounds') == [513, 206, 744, 587]]
        chosen, = [row for row in choices if row['label'] == 'Pre-Sentient Algorithms']
        self.assertEqual((card['space'], chosen['space'], chosen['point']),
                         (VIEWPORT_SPACE, VIEWPORT_SPACE, [628, 270]))

    def test_children_of_earth_and_solar_witness(self):
        self.assertFalse(any(b['owner'] == 1 for b in self.native('MY2751')['bases']))
        for year in range(2752, 2762):
            city, = [b for b in self.native(f'MY{year}')['bases'] if b['owner'] == 1]
            self.assertEqual((city['runtime_id'], city['x'], city['y']), (45, 0, 38))
        solar = self.stages[SOLAR]
        self.assertEqual(solar['paint'][1]['label'],
                         'SOLAR FLARES ON ALPHA PRIME! ALL BASES PRODUCE TRIPLE ENERGY NEXT')
        self.assertEqual(solar['solar_witness']['stored_flare_word'], 1)
        self.assertEqual(len(solar['solar_witness']['city_stored_intakes']), 46)
        doc = deepcopy(self.doc)
        next(s for s in doc['route'] if s['id'] == SOLAR)['solar_witness']['city_stored_intakes'].pop()
        with self.assertRaisesRegex(ValueError, 'Direct Solar Flares witness differs'):
            validate(doc)

    def test_superstring_theory_award_and_pre_sentient_selection(self):
        phases = ('MY2760', SOLAR, AWARD, CHOOSER, SELECTED, 'MY2761')
        players = [self.native(s)['players'][0] for s in phases]
        self.assertEqual([(p['research_target'], p['research_accumulated'], 16 in p['owned_tech_ids'])
                          for p in players], [(16, 38, False)] * 2 + [(-1, 40, True)] * 2 + [(30, 0, True)] * 2)
        self.assertEqual(self.stages[AWARD]['paint'][1]['label'], 'SUPERSTRING THEORY')
        self.assertEqual(self.stages[CHOOSER]['paint'][5]['label'], 'PRE-SENTIENT ALGORITHMS')
        self.assertIsNone(self.stages[CHOOSER]['paint'][3]['label'])
        self.assertEqual(self.stages['MY2761']['research_changes']['1'],
                         {'acquired': [16], 'target_before': 16, 'target_after': 30})
