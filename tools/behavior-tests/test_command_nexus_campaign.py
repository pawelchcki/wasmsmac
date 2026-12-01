"""Asset-free checks for the original Command Nexus episode."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.command_nexus_campaign_extract import ARCHIVE_SHA, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'command-nexus-campaign-observations'
           / 'citizen-gaian-command-nexus.json')


class CommandNexusCampaignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']

    def test_exact_bytes_native_scopes_and_save_receipts(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual([s['native']['turn'] for s in self.route], [593, 593, 594, 597, 597, 598, 601])
        self.assertEqual([s['native']['modal'] for s in self.route], [0, 1, 0, 0, 1, 0, 0])
        self.assertEqual([(r['completed_turns'], r['byte_count'], r['sha256']) for r in self.doc['save_receipts']], [
            (590, 233880, '1be7e667bd53414932ca79e33682b9314421b3531faff9444c41ed08e0dc5c74'),
            (600, 234876, 'a53eaf07cc61a9885d63d19ad75fd5ec2ae416d8d1333acec94a1f0bb8f37402'),
        ])

    def test_distinct_notice_paint_and_acknowledgment_hits(self):
        authorization, completion = self.route[1], self.route[4]
        self.assertEqual(authorization['paint'][0], {
            'id': 'notice',
            'label': 'NEIFLAOH: BROTHER LAL OF THE PEACEKEEPERS HAS AUTHORIZED A SECRET PROJECT, '
                     'CODENAMED "THE COMMAND NEXUS".',
            'bounds': [382, 267, 857, 414],
        })
        self.assertEqual(completion['paint'][0], {
            'id': 'notice', 'label': 'NEW JERUSALEM (HIVE) BUILDS THE COMMAND NEXUS.',
            'bounds': [382, 428, 855, 484],
        })
        for stage in (authorization, completion):
            x0, y0, x1, y1 = stage['paint'][1]['bounds']
            x, y = stage['original_acknowledgment']['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_notice_locations_index_distinct_hits_and_both_rival_cities(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, bounds, hit in (
            ('peacekeeper-authorization', [182, 422, 840, 442], [511, 432]),
            ('hive-completion', [182, 488, 840, 508], [511, 498]),
        ):
            with self.subTest(stage=stage):
                locations = [row for row in indexed if row['checkpoint'] == stage]
                control, = [row for row in locations if row['label'] == 'OK' and row['kind'] == 'rectangle']
                acknowledgment, = [row for row in locations if row['label'] == 'OK' and row['kind'] == 'point']
                self.assertEqual((control['space'], control['bounds'], acknowledgment['space'],
                                  acknowledgment['point']), (VIEWPORT_SPACE, bounds, VIEWPORT_SPACE, hit))
                cities = {(row['actor']['owner_slot'], row['actor']['native_slot']): (row['space'], row['point'])
                          for row in locations if row.get('actor', {}).get('kind') == 'base'}
                self.assertEqual(cities[7, 2], (MAP_TILE, [37, 53]))
                self.assertEqual(cities[2, 4], (MAP_TILE, [9, 13]))

    def test_queue_race_and_only_measured_registry_witnesses(self):
        expected = [
            ((478, 69), (-71, 90)), ((-71, 9), (-71, 132)), ((-71, 9), (-71, 132)),
            ((-71, 38), (-71, 197)), ((-71, 38), (-71, 8)), ((478, 54), (128, 8)),
            ((-22, 24), (-17, 45)),
        ]
        for stage, projects in zip(self.route, expected, strict=True):
            queues = self.doc['worlds'][stage['world']]['queues']
            for slot, owner, tile, project in zip((2, 4), (7, 2), ([37, 53], [9, 13]), projects, strict=True):
                queue, = [q for q in queues if q['base_slot'] == slot]
                self.assertEqual((queue['owner'], queue['tile']), (owner, tile))
                self.assertEqual((queue['project'], queue['minerals']), project)
        self.assertTrue(all(s['project_registry'] is None for s in self.route[:4]))
        self.assertEqual([s['project_registry']['raw_location_slots'][1] for s in self.route[4:]], [4] * 3)
        self.assertEqual(len({s['source']['registry_source_sha256'] for s in self.route[4:]}), 3)

    def test_rejects_unmeasured_registry_and_changed_ack(self):
        doc = deepcopy(self.doc)
        doc['route'][3]['project_registry'] = doc['route'][4]['project_registry']
        with self.assertRaisesRegex(ValueError, 'Unmeasured registry'):
            validate(doc)
        doc = deepcopy(self.doc)
        doc['route'][4]['original_acknowledgment']['point'] = [511, 432]
        with self.assertRaisesRegex(ValueError, 'acknowledgment or control differs'):
            validate(doc)
