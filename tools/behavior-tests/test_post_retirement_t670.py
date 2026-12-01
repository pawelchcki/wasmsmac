"""Asset-free checks for the original T660–T670 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t670_extract import ACKNOWLEDGED, ARCHIVE_SHA, PERIHELION, SOLAR, validate

ARCHIVES = Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'


class PostRetirementT670Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (ARCHIVES / 'citizen-gaian-my2771.json').read_bytes()
        cls.doc = json.loads(cls.data)
        cls.stages = {s['id']: s for s in cls.doc['route']}

    def test_exact_bytes_and_save_edges(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual([(r['completed_turns'], r['native_turn'], r['year'], r['byte_count'], r['sha256'])
                          for r in self.doc['save_receipts']], [
            (660, 661, 2761, 236992, '25bc529f101f85715018387c470ae7dfd99b9edd7e5e408c3be15ba95ae65925'),
            (670, 671, 2771, 237416, 'f9de7dbe5e478f61185779c1a2562f2d1dee3406947ab172fe02a7926c3c2be7'),
        ])

    def test_t660_overlap_keeps_distinct_settled_paint_provenance(self):
        prior = json.loads((ARCHIVES / 'citizen-gaian-my2761.json').read_bytes())
        old = {stage['id']: stage for stage in prior['route']}
        self.assertEqual(self.doc['save_receipts'][0], prior['save_receipts'][-1])
        for identity in (SOLAR, 'MY2761'):
            before, after = old[identity], self.stages[identity]
            self.assertEqual(prior['worlds'][before['world']], self.doc['worlds'][after['world']])
            for key in ('checkpoint_sha256', 'frame_sha256'):
                self.assertEqual(before['source'][key], after['source'][key])
        self.assertNotEqual(old['MY2761']['source']['paint_source_sha256'],
                            self.stages['MY2761']['source']['paint_source_sha256'])

    def test_solar_flare_scope_and_observed_intakes(self):
        stages = [self.stages[key] for key in (SOLAR, 'MY2762', 'MY2763')]
        self.assertEqual([(s['native']['turn'], s['native']['modal']) for s in stages],
                         [(661, 1), (662, 0), (663, 0)])
        self.assertEqual([s['solar_witness']['stored_flare_word'] for s in stages], [1, 2, 0])
        rows = [s['solar_witness']['city_stored_intakes'] for s in stages]
        self.assertEqual([next(r['intake']['energy'] for r in group
                               if (r['owner'], r['tile']) == (1, [0, 38])) for group in rows], [3, 9, 3])
        self.assertEqual([[sum(r['intake']['energy'] for r in group if r['owner'] == owner) for group in rows]
                          for owner in (2, 7)], [[118, 118, 369], [41, 41, 132]])
        doc = deepcopy(self.doc)
        doc['route'][2]['solar_witness']['city_stored_intakes'][0]['tile'][0] ^= 2
        with self.assertRaisesRegex(ValueError, 'city identity or energy'):
            validate(doc)

    def test_perihelion_paint_acknowledgment_and_settlement(self):
        notice, returned, settled = [self.stages[key] for key in (PERIHELION, ACKNOWLEDGED, 'MY2770')]
        self.assertEqual([(s['native']['turn'], s['native']['modal'], s['native']['unit_count'])
                          for s in (notice, returned, settled)], [(670, 1, 142), (670, 0, 141), (670, 0, 141)])
        self.assertEqual([(p['label'], p['bounds']) for p in notice['paint']], [
            ('CHIEF PLANETOLOGIST', [430, 266, 590, 276]),
            ('HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD', [389, 293, 832, 308]),
            ('RETURN TO NORMAL LEVELS.', [389, 313, 546, 325]),
            ('OK', [182, 422, 840, 442]),
        ])
        self.assertEqual(self.doc['original_inputs'],
                         [{'index': 2000, 'action': 'click', 'native_year': 2770, 'point': [511, 432]}])
        self.assertEqual(returned['world'], settled['world'])
        self.assertNotEqual(returned['source']['frame_sha256'], settled['source']['frame_sha256'])

    def test_location_index_includes_measured_perihelion_hit(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVES.name
            directory.mkdir(parents=True)
            name = 'citizen-gaian-my2771.json'
            (directory / name).symlink_to((ARCHIVES / name).resolve())
            rows = [row for row in campaign_locations(root, ('rectangle', 'point'))
                    if row['checkpoint'] == PERIHELION and row['label'] == 'OK']
        control, = [row for row in rows if row['kind'] == 'rectangle']
        hit, = [row for row in rows if row['kind'] == 'point']
        self.assertEqual((control['space'], control['bounds']), (VIEWPORT_SPACE, [182, 422, 840, 442]))
        self.assertEqual((hit['space'], hit['point']), (VIEWPORT_SPACE, [511, 432]))

    def test_settled_rival_research_and_fortified_city(self):
        actual = {}
        for stage in self.doc['route']:
            for owner, row in stage.get('research_changes', {}).items():
                if owner != '1' and row['acquired']:
                    actual[(stage['year'], owner)] = (row['acquired'], row['target_before'], row['target_after'])
        self.assertEqual(actual, {
            (2762, '2'): ([15], 15, 19), (2764, '7'): ([42], 42, 73),
            (2766, '2'): ([19], 19, 33), (2771, '2'): ([33], 33, 31),
        })
        final = self.stages['MY2771']
        self.assertEqual(final['native'], {'turn': 671, 'modal': 0, 'base_count': 46, 'unit_count': 147})
        witness = final['fortified_city']
        city = witness['base']
        self.assertEqual((city['runtime_id'], city['owner'], city['x'], city['y'], city['population']),
                         (45, 1, 0, 38, 6))
        self.assertIn(4, witness['installed_facility_ids'])
