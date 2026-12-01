"""Asset-free checks for the original MY2738 Hive Pact episode."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import world_hash
from state_trace.pact_break_campaign_extract import ARCHIVE_SHA, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'pact-break-campaign-observations'
           / 'citizen-gaian-my2738-pact-break.json')


class PactBreakCampaignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']

    def native(self, index):
        return self.doc['worlds'][self.route[index]['world']]['native']

    def test_exact_bytes_and_measured_scope(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual([s['native']['unit_count'] for s in self.route], [139, 145, 145, 144, 144, 144, 144])
        self.assertEqual(sum(len(s['paint']) for s in self.route), 23)

    def test_dialog_clocks_ocr_and_measured_hits(self):
        self.assertEqual([(s['year'], s['native']['turn'], s['original_input']['native_year'])
                          for s in self.route[1:3]], [(2738, 637, 2737), (2738, 637, 2738)])
        self.assertEqual(self.route[1]['paint'][2]['label'], 'BROTHERS NO MOREL”')
        self.assertEqual(self.route[2]['paint'][1]['label'],
                         'OUR PACT OF BROTHERHOOD WITH THE HIVE HAS ENDED. '
                         'ALL HIVE UNITS HAVE BEEN REMOVED FROM OUR TERRITORY.')
        self.assertIsNone(self.route[4]['paint'][3]['label'])
        self.assertEqual(self.route[4]['paint'][5]['label'], 'PRE-SENTIENT ALNNRITHME')
        self.assertEqual(self.route[4]['paint'][9]['label'], 'SUPERSTRING THEORY')
        for stage, name in zip(self.route[1:5], ('ok', 'ok', 'ok', 'card-4'), strict=True):
            element, = [p for p in stage['paint'] if p['id'] == name]
            x0, y0, x1, y1 = element['bounds']
            x, y = stage['original_input']['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_bilateral_flags_and_actor_changes(self):
        self.assertEqual([s['bilateral_status'] for s in self.route[1:3]],
                         [[1241513995, 1207959563], [1241513994, 1207959562]])
        original, changed = (self.native(index)['units'] for index in (1, 2))
        diffs = [(a['runtime_id'], a['prototype_name'], [a['x'], a['y']], [b['x'], b['y']],
                  a['order_code'], b['order_code'], a['movement_spent'], b['movement_spent'])
                 for a, b in zip(original, changed, strict=True) if a != b]
        self.assertEqual(diffs, [
            (20, 'Tachyon Artillery', [6, 28], [14, 24], 24, 0, 3, 3),
            (109, 'Tachyon Squad Mk2', [12, 32], [14, 24], 24, 0, 0, 0),
        ])
        self.assertEqual([tile[7] for tile in self.route[2]['scoped_tiles']], [1, 1, 2])

    def test_locations_index_measured_inputs_and_both_hive_relocations(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, label, expected in (
            ('hive-pact-break', 'OK', [511, 469]),
            ('territory-removal-notice', 'OK', [511, 332]),
            ('post-cyberethics-chooser', 'Superstring Theory', [879, 268]),
        ):
            hit, = [row for row in indexed if row['checkpoint'] == stage and row['kind'] == 'point'
                    and row['label'] == label]
            self.assertEqual((hit['space'], hit['point']), (VIEWPORT_SPACE, expected))
        units = {(row['checkpoint'], row['actor']['native_slot']): (row['space'], row['point'])
                 for row in indexed if row.get('actor', {}).get('kind') == 'unit'
                 and row['actor']['owner_slot'] == 2}
        self.assertEqual(units['hive-pact-break', 20], (MAP_TILE, [6, 28]))
        self.assertEqual(units['hive-pact-break', 109], (MAP_TILE, [12, 32]))
        self.assertEqual(units['territory-removal-notice', 20], (MAP_TILE, [14, 24]))
        self.assertEqual(units['territory-removal-notice', 109], (MAP_TILE, [14, 24]))

    def test_later_research_boundaries(self):
        self.assertEqual([s['native']['turn'] for s in self.route[3:]], [638] * 4)
        players = [self.native(i)['players'][0] for i in range(2, 7)]
        self.assertEqual([(p['research_target'], p['research_accumulated'], 53 in p['owned_tech_ids'])
                          for p in players], [(53, 87, False), (-1, 89, True), (-1, 89, True),
                                              (16, 0, True), (16, 0, True)])

    def test_validator_rejects_an_extra_changed_unit_even_after_rehash(self):
        doc = deepcopy(self.doc)
        stage = doc['route'][2]
        world = doc['worlds'].pop(stage['world'])
        world['native']['units'][0]['movement_spent'] += 1
        stage['world'] = world_hash(world)
        doc['worlds'][stage['world']] = world
        with self.assertRaisesRegex(ValueError, 'Unexpected changed actors'):
            validate(doc)
