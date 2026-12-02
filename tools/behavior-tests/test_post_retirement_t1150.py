"""Asset-free checks for the exact T1150 projection and its typed evidence."""

from collections import Counter
import json
from hashlib import sha256
import os
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from state_trace import post_retirement_t1150_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1150Tests(unittest.TestCase):
    def test_exact_published_archive(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3251.json')
        encoded = path.read_bytes()
        self.assertEqual(len(encoded), 5_968_157)
        self.assertEqual(sha256(encoded).hexdigest(), '5bba62f1377c6b66ec778e9fab81eb927a5f157b6454e701b30d0abd17ec20e4')
        document = json.loads(encoded)
        trace.validate(document)
        self.assertEqual((len(document['route']), len(document['worlds'])), (51, 11))

    def test_original_clicks_and_measured_location_bindings(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3251.json')
        document = json.loads(path.read_bytes())
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            recording = directory / FOLLOW_ON_DIRECTORY / path.name
            recording.parent.mkdir(parents=True)
            recording.symlink_to(path.resolve())
            rows = {row['pointer']: row for row in post_retirement_campaign_locations(directory, ('point', 'rectangle'))}
        clicks = {action['index']: rows[f'/original_inputs/{i}/point']
                  for i, action in enumerate(document['original_inputs'])}
        self.assertEqual(len(clicks), 141)
        self.assertTrue(all('transport_receipt_sha256' in row for row in clicks.values()))
        self.assertEqual(sum('viewport_sha256' in row for row in clicks.values()), 131)
        for notice in document['audit']['orbital']:
            click = clicks[notice['input']['index']]
            control = rows[click['control_pointer']]
            self.assertEqual((click['point'], control['bounds']), ([511, 432], [182, 422, 840, 442]))
            self.assertEqual(click['viewport_sha256'], control['viewport_sha256'])
        counters = [row for row in rows.values() if row.get('role') == 'report-value']
        self.assertEqual(len(counters), 140)
        energy = [row for row in rows.values() if row['pointer'].startswith('/audit/storm/settled/')]
        self.assertEqual([row['intake'][2] for row in energy], [3, 2, 3, 2, 9, 6, 3, 2, 3, 2])
        history = rows['/audit/hercules/historical_observation/activation/point']
        self.assertTrue(history['historical_reference'])
        self.assertEqual((history['native_year'], history['original_action_index']), (3230, 4753))
        self.assertEqual(history['viewport_sha256'], rows[history['control_pointer']]['viewport_sha256'])
        save = clicks[5108]
        control = rows[save['related_control']['pointer']]
        self.assertEqual((save['point'], control['bounds']), ([437, 512], [364, 502, 510, 522]))
        self.assertEqual(save['viewport_sha256'], control['viewport_sha256'])

    def test_typed_owner_evidence(self):
        path = os.environ.get('T1150_TYPED_FACTS')
        if not path:
            self.skipTest('Set T1150_TYPED_FACTS for the owner typed-evidence rehearsal')
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), 1_711_711)
        self.assertEqual(sha256(raw).hexdigest(),
                         '544f91b1ecafbeacd29297467f6c17de0b9469688badbff390131d06aecf462c')
        facts = json.loads(raw)
        inv, scoped, events = (facts[k] for k in ('sealed_inventory', 'scoped_sources', 'events'))
        self.assertEqual(len(inv), 828)
        for key, digest in [('manifest', trace.MANIFEST_SHA), ('proof', trace.FOLLOW_ON_SHA),
                            ('audit', trace.AUDIT_SHA), ('transport', trace.TRANSPORT_SHA),
                            ('market_audit', trace.MARKET_AUDIT_SHA)]:
            self.assertEqual(facts['pinned_sources'][key]['sha256'], digest)
        journal, physical = trace.check_journal_overlap(facts['proof_actions'], facts['original_actions'], 10)
        transport = trace.validated_transport(facts['transport_frames'], physical)
        self.assertEqual((len(journal), len(transport)), (256, 141))
        for click in physical:
            if click['action'] == 'click':
                self.assertIn(f"action-{click['index']}-before.png", inv)

        census = events['census']
        self.assertEqual([sum(e['all_faction_actor_counts'].values()) for e in census], trace.UNITS)
        for calendar, e in zip(facts['calendar'], census, strict=True):
            world = facts['settled_worlds'][e['source']['name']]
            self.assertEqual(calendar['native_world']['sha256'], e['source']['sha256'])
            self.assertEqual(world['actor_counts'], e['all_faction_actor_counts'])
            self.assertEqual(world['all_factions'], [{k: player[k] for k in observed}
                                                    for player, observed in zip(e['all_seven_research'],
                                                                                world['all_factions'], strict=True)])
        self.assertEqual(inv['my3251.private.json']['sha256'], trace.FINAL_SETTLED_SHA)
        self.assertEqual(inv[trace.FINAL + '.terminal.private.json']['sha256'], trace.TERMINAL_SHA)
        self.assertEqual(facts['save1150']['number_of_preexisting_native_saves'], 119)
        self.assertEqual(inv['TRACE1150.SAV'], {'bytes': 333600, 'sha256': trace.SAVE_VALUES[-1][-1]})

        orbital = events['original_orbital_notices']
        self.assertEqual(Counter(e['year'] for e in orbital), trace.ORBITAL_TOTALS)
        self.assertEqual(Counter(e['project'] for e in orbital), {-67: 45, -68: 37})
        for entry in orbital:
            native = entry['typed_original_world']
            observed = scoped[entry['chosen_paint']['name']]
            pending = facts['orbital_pending_worlds'][native['name']]
            self.assertEqual(pending['modal'], 1)
            stage = {'source': {'checkpoint_sha256': native['sha256'], 'frame_sha256': observed['typed_frame_sha256']},
                     'native': {'turn': pending['native_turn']}}
            self.assertEqual(len(trace.orbital_paint(entry, observed, stage)), 2)
            self.assertEqual(inv[entry['ack']['actual_paint']['name']]['sha256'], stage['source']['frame_sha256'])
        self.assertEqual(sum(sum(row.get('role') == 'report-value'
                                 for row in trace.survey_paint(scoped[e['original_painted_counters']['name']], expected))
                             for e, expected in zip(events['original_satellite_surveys'], trace.SURVEYS, strict=True)), 140)
        self.assertEqual(events['storm_notice']['activation']['index'], 4864)
        self.assertEqual([[c[2] for c in e['intake_nutrients_minerals_energy']]
                          for e in events['ordinary_intakes']], [[3, 2], [3, 2], [9, 6], [3, 2], [3, 2]])
        self.assertEqual([e['activation']['native_year_after_input']
                          for e in events['original_Hercules_perihelion']], [3230, 3250])

    def test_frozen_seam_when_present(self):
        path = Path(os.environ.get('T1150_PRIOR_ARCHIVE', trace.PRIOR_PATH))
        if not path.is_file():
            self.skipTest('Set T1150_PRIOR_ARCHIVE to the exact public T1140 archive')
        frozen = json.loads(path.read_bytes())
        start, = [stage for stage in frozen['route'] if stage['id'] == trace.START]
        named, = [stage for stage in frozen['route'] if stage['id'] == 'save-1140-named']
        receipt = {'actual_original_confirm_action_index': 4852,
                   'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']}}
        trace.validate_world(frozen['worlds'][start['world']], start['world'])
        seam = trace.prior_seam(path, start, receipt)
        self.assertEqual(seam['previous_confirm_point'], [437, 512])
        self.assertEqual(seam['previous_named_ok_bounds'], [364, 502, 510, 522])
        with self.assertRaises(ValueError):
            trace.prior_seam(path, start | {'world': 'changed'}, receipt)

    def test_survey_rejects_missing_cells(self):
        with self.assertRaises(ValueError):
            trace.survey_paint({'size': [1024, 768], 'summary_selected': True, 'rows': []}, trace.SURVEYS[0])


if __name__ == '__main__':
    unittest.main()
