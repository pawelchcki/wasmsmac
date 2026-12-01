"""Asset-free checks for the original MY2742 Gaian relocation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.gaian_second_relocation_campaign_extract import ARCHIVE_SHA, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'gaian-relocation-campaign-observations'
           / 'citizen-gaian-my2742-relocation.json')


class GaianSecondRelocationCampaignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']

    def native(self, index):
        return self.doc['worlds'][self.route[index]['world']]['native']

    def test_exact_bytes_and_native_scopes(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual([(s['native']['turn'], s['native']['modal'], s['native']['base_count'],
                           s['native']['unit_count']) for s in self.route],
                         [(641, 0, 46, 147)] + [(642, 0, 45, 145)] * 3 +
                         [(642, 1, 45, 145), (642, 1, 46, 144)] + [(642, 0, 46, 144)] * 2)
        self.assertEqual(sum(len(s['paint']) for s in self.route), 6)

    def test_ordinary_loss_edge_and_unchanged_recovery_save(self):
        old = [b for b in self.native(0)['bases'] if b['owner'] == 1]
        self.assertEqual([(b['x'], b['y']) for b in old], [(5, 29)])
        self.assertFalse(any((b['x'], b['y']) in ((5, 29), (39, 37)) for b in self.native(1)['bases']))
        self.assertEqual([[r[7] for r in s['scoped_tiles']] for s in self.route[:2]], [[1, 1], [-1, -1]])
        for i in (1, 2, 3, 4):
            self.assertEqual([(u['runtime_id'], u['x'], u['y']) for u in self.native(i)['units'] if u['owner'] == 1],
                             [(slot, 39, 37) for slot in range(136, 145)])
        self.assertEqual(self.route[1]['active_selection']['selected_native_slot'], 136)
        self.assertEqual(self.route[2]['active_selection']['selected_native_slot'], 144)
        self.assertEqual(self.route[2]['source']['checkpoint_sha256'], self.route[3]['source']['checkpoint_sha256'])
        self.assertNotEqual(self.route[2]['source']['frame_sha256'], self.route[3]['source']['frame_sha256'])
        self.assertEqual(self.doc['recovery_save'], {
            'completed_turns': 641, 'native_turn': 642, 'year': 2742, 'byte_count': 236932,
            'sha256': '768446142aa41ef917b67c0fa07c5fb245bc5614298d8a53c7644730fb0e50f6',
        })

    def test_measured_founding_inputs_and_native_witness(self):
        self.assertEqual(self.route[4]['paint'], [
            {'id': 'selected-name', 'label': 'THORNY VINEYARD', 'bounds': [323, 294, 433, 314]},
            {'id': 'name-ok', 'label': 'OK', 'bounds': [272, 334, 508, 354]},
            {'id': 'name-cancel', 'label': 'CANCEL', 'bounds': [515, 334, 751, 354]},
        ])
        self.assertEqual(self.route[5]['paint'], [
            {'id': 'founding-ok', 'label': 'OK', 'bounds': [182, 422, 840, 442]},
        ])
        for i, bounds in ((4, self.route[4]['paint'][1]['bounds']), (5, self.route[5]['paint'][0]['bounds'])):
            x, y = self.doc['original_inputs'][i]['point']
            self.assertTrue(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3])
        pod, = [u for u in self.native(4)['units'] if u['runtime_id'] == 144]
        self.assertEqual((pod['owner'], pod['prototype_name'], pod['x'], pod['y']), (1, 'Colony Pod', 39, 37))
        self.assertEqual([u for u in self.native(4)['units'] if u['runtime_id'] != 144],
                         self.native(5)['units'])
        self.assertEqual([tile[7] for tile in self.route[5]['scoped_tiles']], [1, 1])
        self.assertEqual(self.native(5), self.native(6))
        self.assertEqual(self.native(6), self.native(7))
        witness = self.doc['original_founding_witness']
        self.assertEqual(witness['original_rules_word'], 6158)
        self.assertEqual([u['home_base_id'] for u in witness['same_owner_locations_and_homes']], [-1] * 8)
        self.assertTrue(all('home_base_id' not in u for u in self.native(5)['units']))

    def test_locations_index_the_new_original_city_and_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        controls = [row for row in indexed if row['checkpoint'] == 'original-name-dialog' and row['label'] == 'OK']
        face, = [row for row in controls if row['kind'] == 'rectangle']
        hit, = [row for row in controls if row['kind'] == 'point']
        self.assertEqual((face['space'], face['bounds'], hit['space'], hit['point']),
                         (VIEWPORT_SPACE, [272, 334, 508, 354], VIEWPORT_SPACE, [390, 344]))
        for stage, owner in (('last-chiron-preserve-map', 1), ('first-new-stack', -1), ('original-founding-notice', 1)):
            tiles = [row for row in indexed if row['checkpoint'] == stage and '/scoped_tiles/' in row['pointer']]
            self.assertEqual([(row['space'], row['point'], row['territory_owner_slot']) for row in tiles],
                             [(MAP_TILE, [5, 29], owner), (MAP_TILE, [39, 37], owner)])
        city, = [row for row in indexed if row['checkpoint'] == 'original-founding-notice'
                 and row.get('actor') == {'kind': 'base', 'owner_slot': 1, 'native_slot': 45}]
        self.assertEqual((city['space'], city['point']), (MAP_TILE, [39, 37]))

    def test_rejects_replaced_tile_or_home_observation(self):
        doc = deepcopy(self.doc)
        doc['route'][0]['scoped_tiles'][0][7] = 7
        with self.assertRaisesRegex(ValueError, 'territory differs'):
            validate(doc)
        doc = deepcopy(self.doc)
        doc['original_founding_witness']['same_owner_locations_and_homes'][0]['home_base_id'] = 45
        with self.assertRaisesRegex(ValueError, 'founding witness differs'):
            validate(doc)
