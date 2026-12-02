"""Asset-free checks for the exact T1520 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1520_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_XENOEMPATHY_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1520_TYPED_FACTS', 'T1520_RECOVERY_FACTS', 'T1520_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror, frozen archive paths')
        source, mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        cls.output = trace.serialize(source, cls.prior)
        cls.mirror = trace.serialize(mirror, cls.prior)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3621.json'
            path.write_bytes(cls.output)
            cls.doc = json.loads(path.read_bytes())

    def event(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, self.mirror)
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5221298, 'cfad9511fbbda95b39f66b5afddfb5e05718e610b4098c06135ed69f63791362'))
        trace.validate(self.doc)

    def test_seam_save_and_census(self):
        self.assertEqual(self.doc['route'][0], trace.pinned_json(self.prior, trace.PRIOR_SHA)['route'][-1])
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))
        self.assertEqual([a['index'] for a in self.doc['original_journal']], list(range(2854, 2939)))
        self.assertEqual(sum(a['action'] == 'turn-complete' for a in self.doc['original_journal']), 10)
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['byte_count'], save['number_of_preexisting_native_saves']),
                         (2938, [437, 512], 333600, 157))

    def test_research_story_and_project_phases(self):
        story = self.event('book-story.measured-control')['physical_input']
        self.assertEqual(story['point'], [314, 326])
        self.assertEqual(story['body_bounds'], [25, 204, 640, 556])
        self.assertEqual((story['original_primary_preceding_action'],
                          story['original_primary_following_action']), (2906, 2907))
        self.assertNotIn('index', story)
        cards = self.event('final-chooser.actual-cards')
        self.assertEqual(cards['acknowledgment']['index'], 2907)
        self.assertEqual([e['card_bounds'] for e in cards['measurement']['first_card_row']],
                         [[173, 143, 507, 651], [513, 143, 849, 651]])
        self.assertEqual(self.event('authorization.measured-control')['acknowledgment']['native_year'], 3618)
        completed = self.event('completion.measured-control')
        self.assertEqual(completed['acknowledgment']['index'], 2922)
        self.assertEqual(completed['named_project_readback']['installed_at']['state']['runtime_id'], 8)
        self.assertEqual(len([e for e in self.doc['audit']['episodes'] if '-orbital-build-' in e['source_id']]), 2)

    def test_crop_and_market_boundaries(self):
        chain = self.doc['audit']['market_notice_chain']
        self.assertEqual([r['gaian_reserves'] for r in chain[-3:]],
                         [[0, 0, 10], [10, 10, 20], [20, 20, 30]])
        calendar = self.event('capital-crops-settled-calendar')['measurement']['original_settlements']
        self.assertEqual([r['cities'][0]['raw_city_byte_292'] for r in calendar[-2:]], [1, 0])
        self.assertEqual([r['cities'][0]['stored_intakes'][0] for r in calendar[-2:]], [53, 40])
        bad = deepcopy(self.doc)
        notice = next(e for e in bad['audit']['ui_measurements'] if e['id'].endswith(':market'))
        notice['measurement']['native_market_before_ack']['all_faction_reserves']['player:2'] += 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class XenoempathyPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_XENOEMPATHY_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        cls.clicks = {row['original_action_index']: row for row in cls.rows
                      if row['space'] == VIEWPORT_SPACE and row['kind'] == 'point' and 'original_action_index' in row}
        cls.regions = {(row['source'], row['pointer']): row for row in cls.rows if row['kind'] == 'rectangle'}

    def related_region(self, click):
        control = click['related_control']
        return self.regions[control['source'], control['pointer']]

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual(sha256(self.raw).hexdigest(),
                         'cfad9511fbbda95b39f66b5afddfb5e05718e610b4098c06135ed69f63791362')
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (89_322, '05978437ac0f32ce39024ccca78f1eb7f6980b99dd201b4c79f62678ab1933b1'))
        trace.validate(json.loads(self.raw))

    def test_science_and_actual_external_story_location(self):
        expected = ((2905, [512, 658], [252, 649, 772, 669]), (2906, [511, 492], [211, 482, 811, 502]),
                    (2907, [340, 190], [173, 143, 507, 651]))
        for index, point, bounds in expected:
            click = self.clicks[index]
            region = self.related_region(click)
            self.assertEqual((click['point'], region['bounds']), (point, bounds))
            self.assertEqual(click['viewport_sha256'], region['viewport_sha256'])
        options = [row for row in self.regions.values() if row.get('role') == 'option'
                   and row.get('original_action_index') == 2907]
        self.assertEqual([(row['native_id'], row['bounds']) for row in options],
                         [(76, [173, 143, 507, 651]), (82, [513, 143, 849, 651])])
        story, = (row for row in self.rows if row['label'] == 'Original story dismissal')
        self.assertNotIn('original_action_index', story)
        self.assertEqual(story['point'], [314, 326])
        self.assertEqual(self.regions[story['source'], story['control_pointer']]['bounds'], [25, 204, 640, 556])
        self.assertEqual((story['preceding_original_action'], story['following_original_action']), (2906, 2907))
        self.assertEqual(story['window_geometry_receipt_sha256'],
                         '215930557ec0ce103f76d4c3389a92be4facd0e2b124519b999f775657507a1f')

    def test_original_project_registry_orbital_market_and_crop_locations(self):
        for action, bounds in ((2898, [182, 422, 840, 442]), (2911, [182, 422, 840, 442]),
                               (2913, [182, 422, 840, 442]), (2922, [182, 488, 840, 508])):
            self.assertEqual(self.related_region(self.clicks[action])['bounds'], bounds)
        registry = [row for row in self.rows if row.get('project') == 78]
        self.assertEqual([(row['point'], row['project_location_slot'], row['production_project'],
                           row['production_minerals']) for row in registry],
                         [([1, 53], -1, -78, 75996), ([1, 53], 8, -78, 75957), ([1, 53], 8, 131, 76158)])
        orbital = [row for row in self.rows if row['space'] == MAP_TILE and '-orbital-build-' in row['checkpoint']]
        self.assertEqual([(row['point'], row['production_project']) for row in orbital], [([1, 53], -65), ([1, 53], -67)])
        city = [row for row in self.rows if row['space'] == MAP_TILE and 'native_city_effect_byte' in row]
        cap = [row for row in city if row['point'] == [0, 38]]
        self.assertEqual([row['native_city_effect_byte'] for row in cap], list(range(10, -1, -1)))
        self.assertEqual([row['stored_intakes'] for row in cap[-2:]], [[53, 2, 3], [40, 2, 3]])
        self.assertEqual([row['stored_intakes'] for row in city if row['point'] == [4, 38]], [[31, 2, 2]] * 11)
        market = [r for r in self.clicks.values() if 'related_native_market' in r]
        self.assertEqual(len(market), 10)
        self.assertTrue(self.clicks[2856]['control_region_rgb_sha256'])
