"""Asset-free checks for the original T1130 journal, sources and published archive."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1130_extract as capture
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1130EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        location = os.environ.get('T1130_SANITIZED_FACTS')
        if not location:
            raise unittest.SkipTest('Set T1130_SANITIZED_FACTS for the owner typed rehearsal')
        content = Path(location).read_bytes()
        if len(content) != 1102802 or sha256(content).hexdigest() != (
            '80846678d8339ee35f5eb7fe71e702c51e94242917c0ff57f9f6ca05bd4f62dd'
        ):
            raise ValueError('Typed original T1130 facts size or digest differs')
        cls.facts = json.loads(content)
        cls.files = cls.facts['sealed_inventory']
        cls.events = cls.facts['events']

    def test_journal_and_ordered_transport(self):
        journal, physical = capture.journal_rows(self.facts['original_actions'])
        result = capture.validated_transport(self.facts['transport_frames'], physical)
        self.assertEqual((len(journal), len(result)), (253, 140))
        self.assertEqual((result[0]['journal_index'], result[-1]['journal_index']), (4520, 4772))
        self.assertEqual(result[-1]['point'], [437, 512])
        replay = deepcopy(self.facts['transport_frames'])
        replay[1]['point'] = [511, 452]
        with self.assertRaises(ValueError):
            capture.validated_transport(replay, physical)

    def test_78_notice_refs_and_12_native_city_bindings(self):
        _, actions = capture.journal_rows(self.facts['original_actions'])
        physical = {a['index']: a for a in actions}
        notices = self.events['original_orbital_notices']
        self.assertEqual(Counter((e['year'], e['project']) for e in notices), capture.ORBITAL_COUNTS)
        self.assertEqual(len(notices), 78)
        self.assertEqual(sum('current_observed_original_city' in e for e in notices), 12)
        for e in notices:
            receipt = e.get('direct_original_native_source', e.get('measured_original_prefix_and_control'))
            for ref in (e['pending_native_world'], e['paint'], e['original_input']['paint_before'], receipt):
                self.assertEqual(ref['sha256'], self.files[ref['name']]['sha256'])
            ack = e['original_input']
            self.assertEqual((physical[ack['index']]['point'], physical[ack['index']]['native_year']),
                             (ack['original_point'], ack['native_year_after_input']))
            pending = self.facts['orbital_pending_worlds'][e['pending_native_world']['name']]
            self.assertEqual(len(pending['all_factions']), 7)
            if 'current_observed_original_city' in e:
                c = e['current_observed_original_city']
                self.assertEqual((c['owner'], c['project_id'], [c['x'], c['y']]),
                                 (2, e['project'], pending['named_city_queue']['tile']))
            else:
                self.assertIsNone(e['independent_named_city_binding'])

    def test_weather_reports_science_and_final_census(self):
        self.assertEqual(len(self.files), 826)
        storm = self.events['solar_storm']
        self.assertEqual(tuple(tuple(r['hive_painted_order']) for r in storm['original_painted_reports']), capture.REPORTS)
        self.assertEqual(tuple(tuple(row[2] for row in r['intake_nutrient_mineral_energy'])
                               for r in storm['native_settled_cities']), capture.ENERGIES)
        science = self.events['science']
        self.assertEqual(len(science['offers']), 4)
        self.assertEqual(science['offers'][1]['visible_title']['text'], 'PLANETARY ECONOMICS')
        self.assertEqual((science['stages'][2]['n'], science['stages'][2]['labs']), (1123, 281))
        self.assertEqual((science['stages'][4]['research_target'], science['stages'][4]['labs']), (61, 6))
        final = self.facts['settled_worlds']['my3231.private.json']
        self.assertEqual((final['native_turn'], final['base_count'], final['unit_count']), (1131, 37, 2048))
        self.assertEqual((final['actor_counts']['1'], final['actor_counts']['2']), (13, 2035))
        self.assertEqual(self.facts['save1130']['number_of_preexisting_native_saves'], 117)

    def test_exact_frozen_prior_has_older_confirmation(self):
        location = Path(os.environ.get('T1130_PRIOR_ARCHIVE', capture.PRIOR_PATH))
        if not location.is_file():
            self.skipTest('Set T1130_PRIOR_ARCHIVE to the accepted T1120 archive')
        prior = json.loads(location.read_text())
        previous, = [s for s in prior['route'] if s['id'] == capture.START]
        named, = [s for s in prior['route'] if s['id'] == 'save-1120-named']
        result = capture.prior_seam(location, previous, {
            'actual_original_confirm_action_index': 4519,
            'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']},
        })
        self.assertEqual(result['previous_confirm_ordinal'], 4519)
        self.assertEqual(result['previous_receipt_sha256'], capture.SAVE_HASHES[0])


class T1130PublishedArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = capture.PRIOR_PATH.with_name('citizen-gaian-my3231.json')
        cls.encoded = archive.read_bytes()
        cls.document = json.loads(cls.encoded)
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / FOLLOW_ON_DIRECTORY / archive.name
            output.parent.mkdir(parents=True)
            output.symlink_to(archive.resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))
        cls.by_pointer = {entry['pointer']: entry for entry in cls.locations}

    def test_exact_published_original(self):
        self.assertEqual(sha256(self.encoded).hexdigest(),
                         '60a9e2fe92c188ef40de0fedb447a6b46d55d49b27a2e43a511691e95f4aca7e')
        capture.validate(self.document)
        self.assertEqual((len(self.document['route']), len(self.document['worlds'])), (66, 46))
        self.assertEqual(len(self.document['original_journal']), 253)

    def test_original_orbital_acks_keep_their_own_measured_frames(self):
        notices = self.document['audit']['orbital']
        by_index = {action['index']: i for i, action in enumerate(self.document['original_inputs'])}
        self.assertEqual(len(by_index), 140)
        for notice in notices:
            action = self.by_pointer[f"/original_inputs/{by_index[notice['input']['index']]}/point"]
            face = self.by_pointer[action['control_pointer']]
            self.assertEqual((action['point'], face['bounds']), ([511, 432], [182, 422, 840, 442]))
            self.assertEqual(face['viewport_sha256'], action['viewport_sha256'])
            self.assertEqual(face['checkpoint'], notice['id'])
        rectangles = [entry for entry in self.locations if entry['kind'] == 'rectangle'
                      and entry['checkpoint'] in {notice['id'] for notice in notices}]
        self.assertEqual(len(rectangles), 468)
        original_clicks = [entry for entry in self.locations if entry['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(original_clicks), 140)
        self.assertTrue(all('transport_receipt_sha256' in entry for entry in original_clicks))
        self.assertEqual(sum('viewport_sha256' in entry for entry in original_clicks), 130)

    def test_original_survey_cells_and_native_energy_phases(self):
        report_ids = {row['stage'] for row in self.document['audit']['storm']['original_painted_reports']}
        counters = [entry for entry in self.locations if entry.get('role') == 'report-value'
                    and entry['checkpoint'] in report_ids]
        self.assertEqual(len(counters), 140)
        self.assertEqual({entry['owner_slot'] for entry in counters}, set(range(1, 8)))
        hive = [entry for entry in counters if entry['owner_slot'] == 2 and entry['column'] == 'Orbital Power Transmitter']
        self.assertEqual([entry['original_ocr'] for entry in hive], ['0', '6', '37', '37'])
        energy = [entry for entry in self.locations if entry['pointer'].startswith('/audit/storm/settled/')]
        self.assertEqual([(entry['point'], entry['intake'][2]) for entry in energy],
                         [([0, 38], 4), ([4, 38], 3), ([0, 38], 3), ([4, 38], 2),
                          ([0, 38], 9), ([4, 38], 6), ([0, 38], 3), ([4, 38], 2),
                          ([0, 38], 3), ([4, 38], 2)])
        queues = [entry for entry in self.locations if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/audit/orbital/')]
        self.assertEqual(len(queues), 36)
        self.assertTrue(all(entry['actor']['owner_slot'] == 2 for entry in queues))


if __name__ == '__main__':
    unittest.main()
