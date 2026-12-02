"""Asset-free checks for the original T1140 tranche."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1140_extract as capture
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1140EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        location = os.environ.get('T1140_SANITIZED_FACTS')
        if not location:
            raise unittest.SkipTest('Set T1140_SANITIZED_FACTS for the owner typed rehearsal')
        content = Path(location).read_bytes()
        if len(content) != 700077 or sha256(content).hexdigest() != (
            'c226bbb766aed0626c8484131f831c8acbcb97db581c20be6a9b174b25561ddc'
        ):
            raise ValueError('Typed original T1140 facts size or digest differs')
        cls.facts = json.loads(content)
        cls.files = cls.facts['sealed_inventory']
        cls.events = cls.facts['events']

    def test_exact_journal_overlap_and_transport(self):
        proof, actual = self.facts['proof_actions'], self.facts['original_actions']
        journal, physical = capture.check_journal_overlap(proof, actual, 10)
        transport = capture.validated_transport(self.facts['transport_frames'], physical)
        self.assertEqual((len(journal), len(transport)), (80, 45))
        self.assertEqual((transport[0]['journal_index'], transport[-1]['journal_index']), (4773, 4852))
        self.assertEqual(transport[-1]['point'], [437, 512])
        changed = deepcopy(proof)
        changed[2]['year'] += 1
        with self.assertRaises(ValueError):
            capture.check_journal_overlap(changed, actual, 10)
        # Rehearse the known raw envelope using the typed readbacks and dummy private target identifiers.
        target = {'hwnd': 1, 'pid': 2, 'title': "Sid Meier's Alpha Centauri", 'origin': [0, 0]}
        wrapped = {'transport': [
            {k: entry[k] for k in ('filename', 'sha256')} | {
                'lifetime_original_control_readback': {k: entry[k] for k in ('ok', 'point', 'messages')} | {'target': target}}
            for entry in self.facts['transport_frames']
        ]}
        self.assertEqual(capture.source_transport(wrapped), self.facts['transport_frames'])
        changed = deepcopy(wrapped)
        changed['transport'][1]['lifetime_original_control_readback']['target'] = target | {'pid': 3}
        with self.assertRaises(ValueError):
            capture.source_transport(changed)

    def test_oak_18_phases_equal_radius_and_pending_zero(self):
        events = self.events['collapse_sequence']
        self.assertEqual(tuple(e['turn'] for e in events), capture.COLLAPSE_TURNS)
        self.assertEqual(tuple(e['observed_city_byte_292'] for e in events), capture.COLLAPSE_BYTES)
        self.assertEqual(tuple(e['oak_stored_minerals'] for e in events), capture.COLLAPSE_MINERALS)
        radii = []
        readings = []
        for entry in events:
            ref = entry['prior_reference']
            self.assertEqual(ref['sha256'], self.files[ref['name']]['sha256'])
            evidence = self.facts['scoped_sources'][ref['name']]
            reading, radius = capture.collapse_readback(evidence, ref, entry, lambda c: c['observed_byte_at_offset_292'])
            self.assertNotIn('raw_native_row_hex', reading)
            radii.append(radius)
            readings.append(reading)
        self.assertTrue(all(radius == radii[0] for radius in radii))
        self.assertEqual([(r['native_turn'], r['stored_intake'][1]) for r in readings[12:14]], [(1137, 1), (1137, 2)])
        city = {'raw_native_row_hex': '00', 'raw_native_row_sha256': '0' * 64}
        with self.assertRaises(ValueError):
            capture.checked_city_byte(city)

    def test_creche_morgan_and_terminal_typed_sources(self):
        pending = self.events['actual_creche_protest']
        definition = self.facts['scoped_sources'][pending['native_facility_definition']['name']]
        self.assertEqual((definition['facility_id'], definition['definition']), (2, "Children's Creche"))
        oak, = [c for c in definition['cities'] if c['tile'] == [4, 38]]
        self.assertFalse(oak['installed_creche'])
        self.assertEqual(definition['source_sha256'], self.files['my3241.private.json']['sha256'])
        for entry, projects in zip(self.events['orbital_launches'], ((131, -65, -66), (-66, -66, 131)), strict=True):
            r = self.facts['scoped_sources'][entry['source']['name']]
            builder, = r['current_original_cities']
            city = builder['city']
            self.assertEqual((builder['city_name'], city['runtime_id'], [city['x'], city['y']]), ('Morgan Collections', 8, [1, 53]))
            self.assertEqual((r['previous_queue']['project'], city['project_id'], entry['settled_queue']['project']), projects)
            self.assertEqual(entry['before_frame']['sha256'],
                             self.files[f"action-{entry['original_ack']}-before.png"]['sha256'])
        final = self.facts['settled_worlds']['my3241.private.json']
        self.assertEqual((final['native_turn'], final['base_count'], final['unit_count']), (1141, 37, 2048))
        self.assertEqual(self.facts['save1140']['number_of_preexisting_native_saves'], 118)

    def test_frozen_prior_seam(self):
        location = Path(os.environ.get('T1140_PRIOR_ARCHIVE', capture.PRIOR_PATH))
        if not location.is_file():
            self.skipTest('Set T1140_PRIOR_ARCHIVE to the accepted T1130 archive')
        prior = json.loads(location.read_text())
        previous, = [s for s in prior['route'] if s['id'] == capture.START]
        named, = [s for s in prior['route'] if s['id'] == 'save-1130-named']
        result = capture.prior_seam(location, previous, {
            'actual_original_confirm_action_index': 4772,
            'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']},
        })
        self.assertEqual(result['previous_confirm_ordinal'], 4772)
        self.assertEqual(result['previous_receipt_sha256'], capture.SAVE_HASHES[0])


class T1140PublishedArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = capture.PRIOR_PATH.with_name('citizen-gaian-my3241.json')
        cls.encoded = archive.read_bytes()
        cls.document = json.loads(cls.encoded)
        record = Path('state_trace/post-retirement-location-evidence/citizen-gaian-my3231-save-confirmation.json')
        cls.older_layout = Path(__file__).parent / record
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            for relative, original in ((FOLLOW_ON_DIRECTORY / archive.name, archive),
                                       (FOLLOW_ON_DIRECTORY / capture.PRIOR_PATH.name, capture.PRIOR_PATH),
                                       (record, cls.older_layout)):
                output = directory / relative
                output.parent.mkdir(parents=True, exist_ok=True)
                output.symlink_to(original.resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))
        cls.by_source_pointer = {(entry['source'], entry['pointer']): entry for entry in cls.locations}

    def test_exact_published_original(self):
        self.assertEqual(sha256(self.encoded).hexdigest(),
                         'da46865ac038c2ddd8c48083aeabac49dab28267433467bef8bd3a485f1e7b0b')
        capture.validate(self.document)
        self.assertEqual((len(self.document['route']), len(self.document['worlds'])), (48, 34))
        self.assertEqual(len(self.document['original_journal']), 80)

    def test_exact_original_save_frames_and_prior_storm_sites(self):
        self.assertEqual(sha256(self.older_layout.read_bytes()).hexdigest(),
                         '031a5664ae645c750c32d4e0c602340a15e35a90a5323032f2c8be8f8bcc0f14')
        saves = [entry for entry in self.locations if entry.get('save_confirmation')]
        self.assertEqual(len(saves), 8)
        actions = [entry for entry in self.locations if entry.get('related_control') and entry['point'] == [437, 512]]
        self.assertEqual([entry['case'] for entry in actions], ['citizen-gaian-my3231', 'citizen-gaian-my3241'])
        for action in actions:
            link = action['related_control']
            button = self.by_source_pointer[link['source'], link['pointer']]
            self.assertEqual((button['bounds'], button['viewport_sha256']),
                             ([364, 502, 510, 522], action['viewport_sha256']))
        paused = [entry for entry in self.locations if entry['case'] == 'citizen-gaian-my3231'
                  and entry['pointer'].startswith('/audit/storm/paused_gaian_intakes/')]
        self.assertEqual([(entry['point'], entry['intake']['energy']) for entry in paused],
                         [([0, 38], 4), ([4, 38], 3)])

    def test_oak_collapse_radius_and_morgan_queue_locations(self):
        collapse = [entry for entry in self.locations if entry['pointer'].startswith('/audit/collapse/observations/')]
        self.assertEqual(len(collapse), 18)
        self.assertTrue(all(entry['point'] == [4, 38] and entry['actor']['native_slot'] == 36 for entry in collapse))
        event = [entry for entry in collapse if entry['native_turn'] == 1137]
        self.assertEqual([(entry['observed_byte_at_offset_292'], entry['intake'][1]) for entry in event], [(0, 1), (0, 2)])
        radius = [entry for entry in self.locations if entry['pointer'].startswith('/audit/collapse/equal_radius_rows/')]
        self.assertEqual(len(radius), 21)
        self.assertEqual(radius[0]['point'], [4, 38])
        morgan = [entry for entry in self.locations if entry['case'] == 'citizen-gaian-my3241'
                  and entry['kind'] == 'point' and entry['pointer'].startswith('/audit/orbital/')]
        self.assertEqual(len(morgan), 6)
        self.assertTrue(all(entry['point'] == [1, 53] and entry['actor']['native_slot'] == 8 for entry in morgan))
        audit = self.document['audit']['creche']
        site, = [entry for entry in self.locations if entry['pointer'] == '/audit/creche/same_site_queue/tile']
        self.assertEqual((site['point'], site['facility_id'], site['installed_at_site'], site['checkpoint']),
                         ([4, 38], 2, False, audit['stage']))
        self.assertEqual(site['facility_definition_sha256'], audit['native_definition_source']['sha256'])
        self.assertEqual(site['source_receipt_sha256'], audit['pending_city_source']['sha256'])

    def test_original_riot_and_morgan_acknowledgment_geometry(self):
        local = [entry for entry in self.locations if entry['case'] == 'citizen-gaian-my3241']
        physical = [entry for entry in local if entry['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(physical), 45)
        self.assertTrue(all('transport_receipt_sha256' in entry for entry in physical))
        self.assertEqual(sum('viewport_sha256' in entry for entry in physical), 35)
        riots = [entry for entry in physical if 'capital-riot' in entry['checkpoint']]
        self.assertEqual(len(riots), 20)
        orbital, = [entry for entry in self.document['audit']['orbital'] if entry['index'] == 4791]
        acks = [entry for entry in physical if entry['checkpoint'] in
                {notice['stage'] for notice in self.document['audit']['orbital']}]
        self.assertEqual(len(acks), 2)
        self.assertEqual(acks[0]['checkpoint'], orbital['stage'])
        for action in (*riots, *acks):
            control = self.by_source_pointer[action['source'], action['control_pointer']]
            self.assertEqual(control['viewport_sha256'], action['viewport_sha256'])


if __name__ == '__main__':
    unittest.main()
