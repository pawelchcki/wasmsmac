"""Asset-free checks for the original T610–T620 continuation."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import world_hash
from state_trace.post_retirement_t620_extract import ARCHIVE_SHA, AWARD, CHOOSER, SELECTED, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2721.json')


class PostRetirementT620Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.stages = {stage['id']: stage for stage in cls.doc['route']}

    def world(self, identity):
        return self.doc['worlds'][self.stages[identity]['world']]

    def test_award_and_cyberethics_hits_are_indexed_in_the_original_viewport(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, label, bounds, hit in (
            (AWARD, 'OK', [252, 649, 772, 669], [512, 658]),
            (CHOOSER, 'Cyberethics', [513, 143, 849, 651], [671, 210]),
        ):
            with self.subTest(stage=stage):
                locations = [row for row in indexed if row['checkpoint'] == stage]
                control, = [row for row in locations if row.get('bounds') == bounds]
                click, = [row for row in locations if row['kind'] == 'point' and row['label'] == label]
                self.assertEqual((control['space'], click['space'], click['point']),
                                 (VIEWPORT_SPACE, VIEWPORT_SPACE, hit))

    def test_exact_archive_counts_and_save_receipts(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual(self.stages['MY2711']['native'],
                         {'turn': 611, 'modal': 0, 'base_count': 43, 'unit_count': 147})
        self.assertEqual(self.stages['MY2721']['native'],
                         {'turn': 621, 'modal': 0, 'base_count': 47, 'unit_count': 131})
        self.assertEqual(self.doc['save_receipts'], [
            {'completed_turns': 610, 'native_turn': 611, 'year': 2711, 'byte_count': 236340,
             'sha256': '26b2dbf42603127c577fb279b018e211509b57a1a22fcef1dbfa03fc06625e38'},
            {'completed_turns': 620, 'native_turn': 621, 'year': 2721, 'byte_count': 236772,
             'sha256': '21cd7063dcd09682c1f398c69a2b21bad361a9fe0defdfef0a8c5cefeb681330'},
        ])

    def test_intellectual_integrity_award_and_measured_cyberethics_choice(self):
        phases = ('MY2716', AWARD, CHOOSER, SELECTED, 'MY2717')
        players = [self.world(s)['native']['players'][0] for s in phases]
        self.assertEqual([(p['research_target'], p['research_accumulated'], 37 in p['owned_tech_ids'])
                          for p in players], [(37, 139, False), (-1, 143, True), (-1, 143, True),
                                              (53, 1, True), (53, 1, True)])
        self.assertEqual(self.stages[AWARD]['world'], self.stages[CHOOSER]['world'])
        self.assertEqual(self.stages[SELECTED]['world'], self.stages['MY2717']['world'])
        award, chooser = [{p['id']: p for p in self.stages[s]['paint']} for s in (AWARD, CHOOSER)]
        self.assertEqual(award['technology']['label'], 'INTELLECTUAL INTEGRITY')
        self.assertEqual((chooser['card-0']['label'], chooser['card-1']['label']),
                         ('PROGENITOR PSYCH', 'CYBERETHICS'))
        self.assertEqual(chooser['card-1']['bounds'], [513, 143, 849, 651])
        for action, element in zip(self.doc['original_inputs'], (award['ok'], chooser['card-1']), strict=True):
            x0, y0, x1, y1 = element['bounds']
            x, y = action['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_original_ai_research_changes(self):
        expected = {
            'MY2714': {'2': ([10], 10, 68)},
            'MY2716': {'7': ([15], 15, 18)},
            'MY2717': {'1': ([37], 37, 53)},
            'MY2719': {'2': ([68], 68, 66)},
        }
        changed = {}
        for stage in self.doc['route']:
            findings = {owner: (row['acquired'], row['target_before'], row['target_after'])
                        for owner, row in stage.get('research_changes', {}).items()
                        if row['acquired'] or row['target_before'] != row['target_after']}
            if findings:
                changed[stage['id']] = findings
        self.assertEqual(changed, expected)

    def test_hive_unit_census_and_stable_other_owners(self):
        for year, hive in zip(range(2718, 2722), (129, 117, 107, 102), strict=True):
            units = self.world(f'MY{year}')['native']['units']
            owners = Counter(actor['owner'] for actor in units)
            self.assertEqual([owners[i] for i in range(8)], [1, 8, hive, 0, 0, 0, 0, 20])
            self.assertEqual(sum(owners.values()), self.stages[f'MY{year}']['native']['unit_count'])

    def test_rejects_rehashed_actor_location_and_duplicate_frame(self):
        doc = deepcopy(self.doc)
        stage = doc['route'][-1]
        world = doc['worlds'].pop(stage['world'])
        world['entity_locations']['units'][0]['tile'][0] ^= 2
        stage['world'] = world_hash(world)
        doc['worlds'][stage['world']] = world
        with self.assertRaisesRegex(ValueError, 'Native actor location'):
            validate(doc)
        doc = deepcopy(self.doc)
        doc['route'][1]['source']['frame_sha256'] = doc['route'][0]['source']['frame_sha256']
        with self.assertRaisesRegex(ValueError, 'stage or evidence inventory'):
            validate(doc)
