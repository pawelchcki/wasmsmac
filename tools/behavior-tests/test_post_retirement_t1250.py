"""Asset-free checks for the exact T1250 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import post_retirement_t1250_extract as trace
from state_trace.original_route_locations import RECOVERED_OAK_ROLLOVER_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1250Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1250_TYPED_FACTS', 'T1250_RECOVERY_FACTS', 'T1250_PRIOR_ARCHIVE', 'T1250_WORKSHOP_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior_path, cls.workshop_path = (Path(os.environ[k]) for k in keys)
        cls.typed = trace.pinned_json(cls.source, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.output = trace.serialize(cls.source, cls.prior_path, cls.workshop_path)
        cls.doc = json.loads(cls.output)

    def test_exact_pins_output_and_counts(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior_path, self.workshop_path))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5597175, '56f8d9f0775f6b43391cd23dd039e55ee2a57ea8ea40aa27077bfa39fe421201'))
        self.assertEqual([len(self.doc[k]) for k in ('route', 'worlds', 'original_journal', 'original_inputs')],
                         [11, 12, 73, 42])
        with self.assertRaises(ValueError):
            trace.pinned_json(self.source, trace.TYPED_SHA, trace.TYPED_BYTES - 1)

    def test_distinct_workshop_endpoint_and_original_ordinary_start(self):
        prior = trace.pinned_json(self.prior_path, trace.PRIOR_SHA)
        workshop = trace.pinned_json(self.workshop_path, trace.WORKSHOP_SHA)
        extension = self.doc['audit']['same_year_workshop_extension']
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        self.assertEqual(extension['post_queue_stage'], workshop['route'][-1])
        self.assertEqual(extension['historical_input_range'], [278, 301])
        self.assertEqual(self.doc['audit']['seam']['prior_save_action']['index'], 277)
        self.assertEqual(self.doc['original_journal'][0]['index'], 302)
        stocks = [trace.oak_queue(self.doc['worlds'][stage['world']]) for stage in
                  (self.doc['route'][0], extension['post_queue_stage'])]
        self.assertEqual([(q['project'], q['minerals']) for q in stocks], [(72, 5), (74, 5)])
        modified = deepcopy(self.typed['same_year_workshop_extension'])
        modified['queues'][36]['project'] = 72
        with self.assertRaises(ValueError):
            trace.check_workshop_seam(modified, workshop, prior['route'][-1], {},
                                      self.doc['original_journal'], prior)

    def test_original_five_stage_rollover_and_no_actors(self):
        audit = self.doc['audit']
        rollover = audit['oak_rollover']
        phases = rollover['measurement']['actual_stages']
        self.assertEqual([(p['observed_native_turn'], p['observed_modal']) for p in phases],
                         [(1246, 0), (1246, 1), (1247, 1), (1247, 1), (1247, 0)])
        self.assertEqual([r['observed_city']['minerals'] for r in phases], [15, 15, 15, 15, 1])
        self.assertTrue(all(r['all_native_actor_count'] == 2048 and r['gaian_slot74_actor_count'] == 0 for r in phases))
        self.assertEqual(rollover['input']['index'], 342)
        bad = deepcopy(self.typed['special_events'])
        bad[trace.ROLLOVER]['measurement']['actual_stages'][2]['gaian_slot74_actor_count'] = 1
        with self.assertRaises(ValueError):
            trace.project_rollover(bad, self.doc['original_journal'], self.doc['route'],
                                   self.doc['worlds'], audit['ui_measurements'])

    def test_notice_frames_and_terminal_save(self):
        audit = self.doc['audit']
        journal = self.doc['original_journal']
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        self.assertEqual([e['year'] for e in audit['ui_measurements'][::2] if e['input'] is None], [3342])
        self.assertTrue(all(p['input'] for e in audit['ui_measurements'][1::2] for p in e['phases']))
        save = audit['save_game']
        self.assertEqual((save['original_actual_point'], save['actual_original_confirm_action_index'],
                          save['number_of_preexisting_native_saves']), ([437, 512], 374, 130))
        self.assertEqual(save['actual_before_frame'], journal[-1]['actual_frame'])
        self.assertNotEqual(save['actual_before_frame'], save['observed_named_frame'])
        self.assertEqual(self.doc['route'][-1]['market_witness']['faction_energy']['player:2'], 63569)


class T1250PublishedTests(unittest.TestCase):
    def test_exact_published_original_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_OAK_ROLLOVER_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_597_175, '56f8d9f0775f6b43391cd23dd039e55ee2a57ea8ea40aa27077bfa39fe421201'))
        document = json.loads(raw)
        trace.validate(document)
        geometry_source = source.with_name('citizen-gaian-my3351-geometry.json')
        geometry = (root / geometry_source).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         '8eb22d85a7099b29b375ba8aacec798317647b7a32f8aeb9714b1306ae97e6ec')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (41, 317, 22_962))
        self.assertEqual(sum(name == geometry_source.as_posix() for name, _ in regions), 260)
        linked = [row for row in clicks.values() if 'related_control' in row]
        self.assertEqual(len(linked), 29)
        for click in linked:
            link = click['related_control']
            target = regions[link['source'], link['pointer']]
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        first_market = document['audit']['ui_measurements'][0]
        first_market_regions = [row for row in regions.values() if row['checkpoint'] == first_market['id']]
        self.assertTrue(first_market_regions)
        self.assertTrue(all('original_action_index' not in row for row in first_market_regions))
        self.assertEqual({row['viewport_sha256'] for row in first_market_regions},
                         {first_market['measurement']['measured_paint']['sha256']})
        save = clicks[374]
        self.assertEqual(save['point'], [437, 512])
        self.assertEqual(save['viewport_sha256'], save['control_measurement_frame_sha256'])
        self.assertNotEqual(save['viewport_sha256'], save['control_viewport_sha256'])
        self.assertEqual(save['transport_receipt_sha256'],
                         document['audit']['save_game']['original_transport']['sha256'])

    def test_oak_rollover_uses_five_original_map_tile_witnesses(self):
        root = Path(__file__).parent
        rows = recovered_save_campaign_locations(root, ('point',), source=RECOVERED_OAK_ROLLOVER_SOURCE)
        oak = [row for row in rows if row['label'] == 'Oak Workshop design production']
        self.assertEqual([(row['native_turn'], row['modal'], row['production_minerals']) for row in oak],
                         [(1246, 0, 15), (1246, 1, 15), (1247, 1, 15), (1247, 1, 15), (1247, 0, 1)])
        self.assertTrue(all(row['point'] == [4, 38] and row['production_project'] == 74 for row in oak))
        self.assertTrue(all(row['space'] == 'original-map-tile' and row['actor']['native_slot'] == 36 for row in oak))
        document = json.loads((root / RECOVERED_OAK_ROLLOVER_SOURCE).read_bytes())
        stages = document['audit']['oak_rollover']['measurement']['actual_stages']
        self.assertEqual(len({r['pointer'] for r in oak}), 5)
        self.assertEqual([r['source_receipt_sha256'] for r in oak], [stage['sha256'] for stage in stages])
        self.assertEqual([r['viewport_sha256'] for r in oak], [stage['frame_sha256'] for stage in stages])


if __name__ == '__main__':
    unittest.main()
