"""Asset-free checks for the exact T1240 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import post_retirement_t1240_extract as trace
from state_trace.original_route_locations import RECOVERED_RESEARCH_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions

NORMALIZED_SHA = '1c4570edf6430efb1f7583cd3b2261e3237bd3ebe0b1ec985f4957fda9a0173b'


class T1240Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1240_TYPED_FACTS', 'T1240_RECOVERY_FACTS', 'T1240_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and prior archive paths')
        cls.source, cls.mirror, cls.prior_path = (Path(os.environ[k]) for k in keys)
        cls.typed = trace.pinned_json(cls.source, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.prior = trace.pinned_json(cls.prior_path, trace.PRIOR_SHA)
        cls.output = trace.serialize(cls.source, cls.prior_path)
        cls.doc = json.loads(cls.output)

    def test_exact_pins_output_and_counts(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior_path))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5_145_724, NORMALIZED_SHA))
        self.assertEqual([len(self.doc[k]) for k in ('route', 'worlds', 'original_journal', 'original_inputs')],
                         [11, 11, 81, 46])
        with self.assertRaises(ValueError):
            trace.pinned_json(self.source, trace.TYPED_SHA, trace.TYPED_BYTES - 1)

    def test_seam_journal_and_save(self):
        self.assertEqual(self.doc['route'][0], self.prior['route'][-1])
        self.assertEqual(self.doc['audit']['seam']['prior_save_action'], {'epoch': 'recovery', 'index': 196})
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(197, 278)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        self.assertNotIn('point', journal[-3])
        save = self.doc['audit']['save_game']
        self.assertEqual((save['original_actual_point'], save['actual_original_confirm_action_index'],
                          save['number_of_preexisting_native_saves']), ([437, 512], 277, 129))
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])
        self.assertEqual(save['actual_before_frame'], journal[-1]['actual_frame'])
        with self.assertRaises(ValueError):
            trace.project_save(self.typed['save'] | {'actual_original_confirm_action_index': 275}, journal)

    def test_neural_grafting_and_field_modulation(self):
        events = self.doc['audit']['episodes']
        award, panel, cards, directed, choice = events[:5]
        self.assertEqual((award['measurement']['actual_labs_before'], award['measurement']['award_native_labs']), (292, 303))
        self.assertEqual([e['label'] for e in cards['paint'] if e['id'].startswith('card-')],
                         ['CENTAURI EMPATHY', 'FIELD MODULATION'])
        self.assertEqual((panel['input']['index'], cards['input']['index']), (211, 213))
        self.assertEqual(directed['measurement']['next_actual_point'], [681, 182])
        self.assertTrue(choice['measurement']['unchanged_world_actor_locations_and_queue_registry'])
        changed = deepcopy(self.typed['special_events'])
        changed[trace.EVENT_IDS[4]]['measurement']['actual_labs_after_choice'] = 1
        with self.assertRaises(ValueError):
            trace.project_special(changed, self.doc['original_journal'], self.doc['route'], self.doc['worlds'])

    def test_independent_project_phases_and_frame_links(self):
        audit = self.doc['audit']
        authorized, completed = audit['episodes'][-2:]
        self.assertEqual((authorized['input']['index'], completed['input']['index']), (224, 233))
        self.assertEqual(completed['measurement']['installed_placement'], [1, 3])
        self.assertEqual(completed['measurement']['completion_installed_location_slot'], 0)
        self.assertEqual(completed['first_settled']['queue']['project'], 162)
        events = audit['ui_measurements']
        self.assertEqual(len(events), 20)
        self.assertTrue(all(e['input'] for e in events[::2]))
        self.assertTrue(all(p['input'] for e in events[1::2] for p in e['phases']))
        mismatched = deepcopy(self.typed['market_notice_measurements'])
        mismatched[0]['measurement']['measured_paint']['sha256'] = '0' * 64
        self.assertIsNone(trace.project_measurements(mismatched, self.typed['riot_notice_measurements'],
                                                    self.doc['original_journal'])[0]['input'])


class T1240PublishedTests(unittest.TestCase):
    def test_exact_published_original_research_hive_and_market_locations(self):
        root = Path(__file__).parent
        raw = (root / RECOVERED_RESEARCH_SOURCE).read_bytes()
        self.assertEqual(len(raw), 5_145_724)
        self.assertEqual(sha256(raw).hexdigest(), NORMALIZED_SHA)
        document = json.loads(raw)
        trace.validate(document)
        base = RECOVERED_RESEARCH_SOURCE.with_name('citizen-gaian-my3341-geometry.json')
        geometry = (root / base).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         '38b127c85d31241ebd2390270a72a07f0f074b24870c19b88cebea3bbc3610be')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=RECOVERED_RESEARCH_SOURCE))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        rects = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), RECOVERED_RESEARCH_SOURCE)
        self.assertEqual((len(clicks), len(rects), sum(bool(row.get('actor')) for row in rows)), (45, 342, 22_962))
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 34)
        for ordinal, label in ((211, 'OK'), (213, 'FIELD MODULATION'), (224, 'OK'), (233, 'OK')):
            clicked = clicks[ordinal]
            link = clicked['related_control']
            target = rects[link['source'], link['pointer']]
            self.assertEqual((clicked['label'], clicked['viewport_sha256']), (label, target['viewport_sha256']))
        observed = [row for row in rows if row['label'] == 'The Hive Neural Amplifier queue']
        self.assertEqual([(row['production_project'], row['production_minerals']) for row in observed],
                         [(162, 9142), (-79, 9182), (-79, 9182), (-79, 9062), (162, 9062)])
        self.assertTrue(all(row['point'] == [1, 3] and row['actor']['native_slot'] == 0 for row in observed))
        self.assertEqual(observed[-1]['checkpoint'], 'recovery:MY3336')
        reserve = json.loads(geometry)['hive_pending_reserve']
        self.assertEqual([reserve[k]['reserve'] for k in ('strict_before', 'original_pending', 'strict_after')],
                         [162678, 163693, 40923])
        self.assertEqual(reserve['pending_floor_quarter'], 40923)
        self.assertEqual(reserve['original_pending']['actual_market_ack_action'], 270)
        self.assertEqual(clicks[270]['point'], [511, 432])


if __name__ == '__main__':
    unittest.main()
