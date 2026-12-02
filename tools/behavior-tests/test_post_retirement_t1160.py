"""Asset-free checks for the exact T1160 continuation."""

from collections import Counter
import json
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1160_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1160Tests(unittest.TestCase):
    def typed(self):
        path = os.environ.get('T1160_TYPED_FACTS')
        if not path:
            self.skipTest('Set T1160_TYPED_FACTS for the owner typed-evidence rehearsal')
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), 923262)
        self.assertEqual(sha256(raw).hexdigest(),
                         '1549f38621d34a4321a28fbb3798b3720797aa338ededb988e0d1b8571d7168b')
        return json.loads(raw)

    def test_journal_transport_and_manifest(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(len(inv), 425)
        for key, name, digest in [
            ('manifest', None, trace.MANIFEST_SHA), ('proof', trace.PROOF, trace.FOLLOW_ON_SHA),
            ('audit', trace.AUDIT, trace.AUDIT_SHA), ('transport', trace.TRANSPORT, trace.TRANSPORT_SHA),
            ('market_audit', trace.MARKET_AUDIT, trace.MARKET_AUDIT_SHA),
        ]:
            self.assertEqual(d['pinned_sources'][key]['sha256'], digest)
            if name:
                self.assertEqual(inv[name], d['pinned_sources'][key])
        journal, physical = trace.check_journal_overlap(d['proof_actions'], d['original_actions'], 10)
        transport = trace.validated_transport(d['transport_frames'], physical)
        self.assertEqual((len(journal), len(physical), len(transport)), (113, 77, 73))
        self.assertEqual(Counter(a['action'] for a in physical),
                         {'click': 63, 'double-click': 3, 'key': 1, 'turn-complete': 10})
        with self.assertRaises(ValueError):
            trace.check_journal_overlap(d['proof_actions'][::-1], d['original_actions'], 10)

    def test_workshop_and_rollover_source_shapes(self):
        d = self.typed()
        s, inv, design = d['scoped_sources'], d['sealed_inventory'], d['events']['design']
        workshop = [s[r['name']] for r in design['measured_prior_and_draft_workshop']]
        picker = [s[e['source']['name']] for e in design['actual_picker']]
        trace.check_design(design, workshop, picker)
        with self.assertRaises(ValueError):
            trace.check_design(design, workshop[:-1] + [workshop[-2]], picker)
        verified = []

        def sealed(ref, *, binary=False):
            self.assertTrue(binary)
            self.assertEqual(inv[ref['name']]['sha256'], ref['sha256'])
            verified.append(ref['name'])

        journal = {entry['index']: entry for entry in d['original_actions']}
        for step in design['actual_ui_steps'].values():
            trace.check_action_receipt(step, journal, sealed)
        self.assertEqual(len(set(verified)), 56)
        for idx, source, bounds in [
            ('5129', workshop[-2], workshop[-2]['measured_controls']['apply']['painted_bounds']),
            ('5134', picker[1], picker[1]['measured_controls']['card']),
            ('5135', picker[2], picker[2]['measured_controls']['ok']),
        ]:
            step = design['actual_ui_steps'][idx]
            self.assertEqual(step['before']['sha256'], source['frame_sha256'])
            x, y = step['action']['point']
            self.assertTrue(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3])
        for event, y in zip(design['rollovers'], (3255, 3259), strict=True):
            for ref in event['pending']:
                self.assertEqual(s[ref['name']]['oak_queue']['minerals'], 7)
                self.assertEqual(s[ref['name']]['trance_actors'], [])
            direct = s[event['independent_native_home_and_camera']['name']]
            self.assertEqual((direct['native_turn'], direct['source_checkpoint_sha256']),
                             (y - 2100, event['settled']['sha256']))
            self.assertEqual(len(direct['route_terrain_and_occupants']), 7)
            self.assertEqual(direct['gaian_city_queues'][1]['minerals'], 1)
            self.assertEqual(direct['original_trance_units'], [])

    def test_research_project_save_and_terminal_typed(self):
        d = self.typed()
        events, inv, scoped = d['events'], d['sealed_inventory'], d['scoped_sources']
        science = events['science']
        trace.check_science([scoped[r['name']]['all_factions'][0] for r in science['native']])
        self.assertEqual([x['visible_title']['text'] for x in science['offered']], list(trace.TITLES))
        self.assertEqual([w['unit_count'] for w in d['settled_worlds'].values()], list(trace.CENSUS))
        first = d['settled_worlds']['my3252.private.json']['all_factions'][0]
        self.assertEqual((first['research_target'], first['research_accumulated']), (25, 0))
        project = events['original_hive_project']
        self.assertEqual(tuple((e['native_turn'], e['registry'], e['queue']['project'], e['queue']['minerals'])
                               for e in project['actual_sequence']), trace.PROJECT_PHASES)
        self.assertEqual(scoped[project['terminal_project_location']['name']]['project_location_slot'], 8)
        self.assertEqual(d['save1160']['actual_original_confirm_action_index'], 5221)
        self.assertEqual(events['actual_save_confirm']['action']['point'], [437, 512])
        self.assertNotEqual(events['actual_save_confirm']['before']['sha256'], inv['save-1160-named.png']['sha256'])
        self.assertEqual(inv['my3261.private.json']['sha256'], trace.FINAL_SETTLED_SHA)
        self.assertEqual(inv[trace.FINAL + '.terminal.private.json']['sha256'], trace.TERMINAL_SHA)
        self.assertEqual(inv['TRACE1160.SAV'], {'bytes': 333600, 'sha256': trace.SAVE_VALUES[-1][-1]})
        self.assertEqual(d['markets']['points'][-1]['all_faction_market']['player:2'],
                         {'deadline_turn': 1180, 'stake': 1701})

    def test_frozen_prior_when_present(self):
        path = Path(os.environ.get('T1160_PRIOR_ARCHIVE', trace.PRIOR_PATH))
        if not path.is_file():
            self.skipTest('Set T1160_PRIOR_ARCHIVE to the exact public T1150 archive')
        frozen = json.loads(path.read_bytes())
        start, = [s for s in frozen['route'] if s['id'] == trace.START]
        named, = [s for s in frozen['route'] if s['id'] == 'save-1150-named']
        receipt = {'actual_original_confirm_action_index': 5108,
                   'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']}}
        trace.validate_world(frozen['worlds'][start['world']], start['world'])
        self.assertEqual(trace.prior_seam(path, start, receipt)['previous_confirm_point'], [437, 512])
        with self.assertRaises(ValueError):
            trace.prior_seam(path, start | {'world': 'changed'}, receipt)

    def test_exact_published_archive(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3261.json')
        encoded = path.read_bytes()
        self.assertEqual(len(encoded), 5_825_279)
        self.assertEqual(sha256(encoded).hexdigest(),
                         '7e24bb5fc847468e7efad87e3b1e243046fb31ee6a3897ac92441dc0767b1c14')
        trace.validate(json.loads(encoded))

    def test_public_original_input_controls_and_production_locations(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3261.json')
        document = json.loads(path.read_bytes())
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            recording = directory / FOLLOW_ON_DIRECTORY / path.name
            recording.parent.mkdir(parents=True)
            recording.symlink_to(path.resolve())
            rows = {row['pointer']: row for row in post_retirement_campaign_locations(directory, ('point', 'rectangle'))}
        clicks = {action['index']: rows[f'/original_inputs/{i}/point']
                  for i, action in enumerate(document['original_inputs']) if 'point' in action}
        self.assertEqual(len(clicks), 76)
        self.assertNotIn(5111, clicks)
        self.assertEqual(sum('transport_receipt_sha256' in row for row in clicks.values()), 73)
        self.assertEqual(sum('viewport_sha256' in row for row in clicks.values()), 66)
        for index, expected in ((5129, [295,498]), (5134, [377,126]), (5135, [562,515]),
                                (5146, [512,658]), (5147, [390,244]), (5162, [511,498])):
            actual = clicks[index]
            control = rows[actual['control_pointer']]
            self.assertEqual(actual['point'], expected)
            self.assertEqual(actual['viewport_sha256'], control['viewport_sha256'])
        save = clicks[5221]
        control = rows[save['related_control']['pointer']]
        self.assertEqual((save['point'], control['bounds']), ([437,512], [364,502,510,522]))
        self.assertEqual(save['viewport_sha256'], control['viewport_sha256'])
        oak = [row for row in rows.values() if row['pointer'].startswith('/audit/workshop/settled_build/')]
        self.assertEqual([row['production_minerals'] for row in oak], list(trace.STOCKS))
        self.assertTrue(all(row['point'] == [4,38] and row['scoped_actor_count'] == 0 for row in oak))
        terrain = [row for row in rows.values() if row['pointer'].startswith('/audit/workshop/rollovers/')]
        self.assertEqual(len(terrain), 14)
        self.assertEqual(len({row['source_receipt_sha256'] for row in terrain}), 2)
        project = [row for row in rows.values() if row['pointer'].startswith('/audit/ascetic_virtues/stages/')]
        self.assertEqual([row['production_project'] for row in project], [-83,-83,-83,-26,131])
        self.assertEqual([row['original_project_registry_slot'] for row in project], [-1,-1,8,8,8])


if __name__ == '__main__':
    unittest.main()
