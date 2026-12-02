"""Asset-free checks for the exact T1490 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1490_extract as trace
from state_trace.original_route_locations import MAP_TILE, VIEWPORT_SPACE, RECOVERED_CENTAURI_EMPATHY_SOURCE
from state_trace.original_route_locations import recovered_save_campaign_locations


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1490_TYPED_FACTS', 'T1490_RECOVERY_FACTS', 'T1490_PRIOR_ARCHIVE', 'T1490_STORY_PROOF')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror, frozen archive and independent proof paths')
        source, mirror, cls.prior, cls.proof = (Path(os.environ[k]) for k in keys)
        cls.output = trace.serialize(source, cls.prior)
        cls.mirror = trace.serialize(mirror, cls.prior)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3591.json'
            path.write_bytes(cls.output)
            cls.doc = json.loads(path.read_bytes())

    def event(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, self.mirror)
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5269538, '9e4fc32a2321c47e2b05958c1e6f0d32e6643495cec6cb45d3841733ad177154'))
        trace.validate(self.doc)

    def test_seam_save_and_census(self):
        self.assertEqual(self.doc['route'][0], trace.pinned_json(self.prior, trace.PRIOR_SHA)['route'][-1])
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))
        self.assertEqual([a['index'] for a in self.doc['original_journal']], list(range(2489, 2630)))
        self.assertEqual(sum(a['action'] == 'turn-complete' for a in self.doc['original_journal']), 10)
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['byte_count'], save['number_of_preexisting_native_saves']),
                         (2629, [437, 512], 330064, 154))

    def test_independent_story_transport_and_exact_input_links(self):
        proof = trace.pinned_json(self.proof,
                                  '3dac3ec8a50766866bb8d41b7bee02e5ef5409b4ac855cd6b61023c18e6583de', 984)
        actual = self.event('story.measured-control')['physical_input']
        self.assertEqual(actual, {k: v for k, v in proof.items()
                                  if k != 'original_transport_window_geometry_sha256'})
        self.assertEqual([self.event(s)['input']['index'] for s in (
            'award.native-and-unlock', 'title.measured-control', 'final-chooser.actual-cards',
            'authorization.measured-control', 'completion.measured-control')], [2538, 2539, 2540, 2544, 2555])
        self.assertEqual(self.event('completion.measured-control')['measurement']['actual_project_location_slots'],
                         [-1, 0])

    def test_orbital_and_market_boundaries(self):
        orbital = [e for e in self.doc['audit']['episodes'] if '-orbital-build-' in e['source_id']]
        self.assertEqual([sum(e['year'] == y for e in orbital) for y in (3590, 3591)], [1, 28])
        self.assertTrue(all(e['input'] is not None for e in orbital))
        self.assertEqual(self.event('nessus-strike.measured-control')['acknowledgment']['index'], 2548)
        self.assertIsNone(self.event('nessus-strike.measured-control')['input'])
        self.assertEqual(self.event('notice-chain')['my3582_hive_reserves'], [510577, 512963, 128240])
        bad = deepcopy(self.doc)
        notice = next(e for e in bad['audit']['ui_measurements'] if e['id'].endswith(':market'))
        notice['measurement']['native_market_before_ack']['all_faction_reserves']['player:2'] += 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class EmpathyPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_CENTAURI_EMPATHY_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_269_538, '9e4fc32a2321c47e2b05958c1e6f0d32e6643495cec6cb45d3841733ad177154'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (118_347, '89f4d4544d9fbc0efedb8d3b52482b155e2b4284aa3375df815ab3333c77671a'))
        trace.validate(json.loads(self.raw))

    def test_three_original_journal_controls_and_separate_book_story_click(self):
        journal = {r['original_action_index']:r for r in self.rows if r['space'] == VIEWPORT_SPACE
                   and r['kind'] == 'point' and 'original_action_index' in r}
        regions = {r['pointer']:r for r in self.rows if r['kind'] == 'rectangle'}
        for index, point, bounds in ((2538,[512,658],[252,649,772,669]), (2539,[511,492],[211,482,811,502]),
                                     (2540,[190,205],[34,158,346,636])):
            click = journal[index]
            region = regions[click['related_control']['pointer']]
            self.assertEqual((click['point'], region['bounds']), (point, bounds))
            self.assertEqual(click['viewport_sha256'], region['viewport_sha256'])
        self.assertEqual([r['native_id'] for r in regions.values() if r.get('original_action_index') == 2540
                          and r.get('role') == 'option'], [47,76,82])
        story, = (r for r in self.rows if r['kind'] == 'point' and r['label'] == 'Original story dismissal')
        self.assertNotIn('original_action_index', story)
        self.assertEqual((story['point'], regions[story['control_pointer']]['bounds']), ([314,326],[25,194,640,569]))
        self.assertEqual((story['preceding_original_action'],story['following_original_action']), (2539,2540))
        self.assertEqual(story['window_geometry_receipt_sha256'],
                         '310db8b71aedc6c59e074459acefab95d6230ca9225fd2f5ef3f40dea2ed46a4')

    def test_project_and_orbital_locations_and_all_market_readbacks(self):
        native = [r for r in self.rows if r['space'] == MAP_TILE]
        guild = [r for r in native if r['label'] == 'The Hive Empath Guild production']
        self.assertEqual([(r['point'],r['production_project'],r['production_minerals']) for r in guild],
                         [([1,3],162,19429),([1,3],-74,19475),([1,3],-74,19475),([1,3],-74,19356)])
        installed, = (r for r in native if r.get('installed_project') == 74)
        self.assertEqual((installed['point'],installed['project_location_slot']),([1,3],0))
        orbital = [r for r in native if '-orbital-build-' in r['checkpoint']]
        self.assertEqual(len(orbital), 29)
        self.assertEqual(sum(r['production_project'] == -66 for r in orbital), 28)
        market = [r for r in self.rows if 'related_native_market' in r]
        self.assertEqual(len(market), 10)
        quarter = next(r for r in market if r['original_action_index'] == 2491)
        self.assertEqual(set(quarter['related_native_market']), {'prior','pending','following'})
        self.assertTrue(quarter['control_region_rgb_sha256'])
