"""Asset-free checks for the original T520 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t520_extract import ARCHIVE_SHA, validate

ARCHIVES = Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'


class PostRetirementT520Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (ARCHIVES / 'citizen-gaian-my2621.json').read_bytes()
        cls.doc = json.loads(cls.data)
        cls.stages = {stage['id']: stage for stage in cls.doc['route']}

    def world(self, stage):
        return self.doc['worlds'][self.stages[stage]['world']]

    def test_locations_keep_support_controls_and_native_aircraft_separate(self):
        source = ARCHIVES / 'citizen-gaian-my2621.json'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVES.name
            directory.mkdir(parents=True)
            (directory / source.name).symlink_to(source.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        pending = [row for row in rows if row['checkpoint'] == 'gaia-laser-penatrator-support']
        proceed, = [row for row in pending if row['label'] == 'PROCEED' and row['kind'] == 'rectangle']
        hits = [row['point'] for row in pending if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE]
        self.assertEqual((proceed['bounds'], proceed['space'], proceed['viewport_size']),
                         ([183, 442, 838, 462], VIEWPORT_SPACE, [1024, 768]))
        self.assertEqual(hits, [[510, 452], [795, 481]])
        before, = [row for row in pending if row.get('actor', {}).get('prototype_name') == 'Laser Penetrator']
        self.assertEqual((before['space'], before['point'], before['actor']['native_slot']),
                         (MAP_TILE, [19, 67], 13))
        after = [row for row in rows if row['checkpoint'] == 'MY2616' and
                 row.get('actor', {}).get('prototype_name') == 'Laser Penetrator']
        self.assertEqual(after, [])

    def test_exact_archive_and_t510_overlap(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        prior = json.loads((ARCHIVES / 'citizen-gaian-my2611.json').read_bytes())
        self.assertEqual(prior['route'][-1], self.doc['route'][0])
        self.assertEqual(prior['worlds'][prior['route'][-1]['world']], self.world('MY2611'))
        self.assertEqual(prior['save_receipts'][-1], self.doc['save_receipts'][0])
        self.assertEqual(self.doc['save_receipts'][-1], {
            'native_turn': 521, 'year': 2621, 'completed_turns': 520, 'byte_count': 230000,
            'filename': 'TRACE520.SAV',
            'sha256': 'fdaf593bf81396cfcf4725b01a5622dfe920af593852f11cbb7763b516bdc88c',
        })

    def test_controls_and_recorded_hits(self):
        collapse, pod, laser = self.doc['route'][5:8]
        self.assertIn('INDUSTRIAL COLLAPSE', collapse['paint'][1]['label'])
        self.assertEqual(pod['paint'][2]['label'], 'COLONY POD UNIT. THE UNIT HAS BEEN DISBANDED.')
        self.assertEqual(laser['paint'][2]['label'], 'LASER PENETRATOR UNIT. THE UNIT HAS BEEN DISBANDED.')
        hits = [(collapse, 'OK'), (pod, 'PROCEED'), (pod, 'OK'), (laser, 'PROCEED'), (laser, 'OK')]
        for action, (stage, label) in zip(self.doc['original_inputs'], hits, strict=True):
            control, = [item for item in stage['paint'] if item['role'] == 'button' and item['label'] == label]
            x0, y0, x1, y1 = control['bounds']
            x, y = action['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_gaian_native_roster_changes_across_observed_boundaries(self):
        phases = self.doc['route'][4:9]
        self.assertEqual([r['native']['unit_count'] for r in phases], [74, 78, 78, 77, 76])
        self.assertEqual([r['native']['modal'] for r in phases], [0, 1, 1, 1, 0])
        tracked = []
        for phase in phases:
            units = self.world(phase['id'])['native']['units']
            tracked.append([(u['runtime_id'], u['prototype_id'], u['prototype_name'], u['x'], u['y'])
                            for u in units if u['owner'] == 1 and u['prototype_id'] in (0, 66)])
        both = [(4, 0, 'Colony Pod', 19, 67), (14, 66, 'Laser Penetrator', 19, 67)]
        self.assertEqual(tracked, [both, both, both, [(13, 66, 'Laser Penetrator', 19, 67)], []])

    def test_peacekeeper_research_and_drone_mound_stock(self):
        before, after = [self.world(year)['native']['players'][6] for year in ('MY2617', 'MY2618')]
        self.assertEqual((before['faction_filename'], after['faction_filename']), ('PEACE', 'PEACE'))
        self.assertEqual(sorted(set(after['owned_tech_ids']) - set(before['owned_tech_ids'])), [41])
        self.assertEqual(self.stages['MY2618']['research_changes']['7'],
                         {'acquired': [41], 'target_before': 41, 'target_after': 50})
        opening = next(d for d in self.world('MY2611')['prototype_registry'] if d['slot'] == 140)
        self.assertEqual(opening['name'], 'Trained Tachyon Speeder')
        for stage in self.doc['route']:
            world = self.world(stage['id'])
            self.assertEqual(next(d for d in world['prototype_registry'] if d['slot'] == 140), opening)
            queue = next(q for q in world['queues'] if q['base_slot'] == 26)
            self.assertEqual((queue['owner'], queue['tile'], queue['project'], queue['waiting'], queue['minerals']),
                             (2, [23, 5], 140, [], 22 + 2 * (stage['year'] - 2611)))

    def test_duplicate_source_and_changed_controls_fail(self):
        doc = deepcopy(self.doc)
        doc['route'][1]['source']['frame_sha256'] = doc['route'][0]['source']['frame_sha256']
        with self.assertRaisesRegex(ValueError, 'Duplicate stage source digest'):
            validate(doc)
        doc = deepcopy(self.doc)
        doc['route'][5]['paint'][-1]['bounds'][0] += 1
        with self.assertRaisesRegex(ValueError, 'Unexpected measured modal geometry'):
            validate(doc)
