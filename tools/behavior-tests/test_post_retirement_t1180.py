"""Asset-free checks for the exact T1180 continuation."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1180_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1180Tests(unittest.TestCase):
    def typed(self):
        path = os.environ.get('T1180_TYPED_FACTS')
        if not path:
            self.skipTest('Set T1180_TYPED_FACTS for the owner typed-evidence rehearsal')
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), 2138364)
        self.assertEqual(sha256(raw).hexdigest(),
                         'bc02b3de3848e3489172e1f032e58011eae4b326e3000742083ebd36beac8a28')
        return json.loads(raw)

    def test_journal_transport_and_sources(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(len(inv), 282)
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
        self.assertEqual((len(journal), len(physical), len(transport)), (80, 46, 46))
        self.assertEqual(Counter(a['action'] for a in physical), {'click': 36, 'turn-complete': 10})
        for action in physical:
            if action['action'] == 'click':
                self.assertIn(f"action-{action['index']}-before.png", inv)
        with self.assertRaises(ValueError):
            trace.check_journal_overlap(d['proof_actions'][::-1], d['original_actions'], 10)

    def test_quantum_phases_registry_and_controls(self):
        d = self.typed()
        scoped, inv, science = d['scoped_sources'], d['sealed_inventory'], d['events']['science']
        samples = d['settled_worlds'] | scoped
        self.assertEqual(science['phase_fields'], list(trace.SCIENCE_FIELDS))
        self.assertEqual([tuple(e['values']) for e in science['phases']], list(trace.SCIENCE_VALUES))
        for phase in science['phases']:
            source = phase['native']
            self.assertEqual(source['sha256'], inv[source['name']]['sha256'])
            world = samples[source['name']]
            gaia = world['all_factions'][0]
            self.assertEqual(phase['values'], [world['native_turn'], world['modal'], gaia['research_target'],
                                               gaia['research_accumulated'], 25 in gaia['owned_tech_ids'],
                                               world['human_city_queues'][1]['minerals']])
        before, after = [samples[e['native']['name']]['prototype_registry'] for e in science['phases'][1:3]]
        trace.check_registry(science['changed_prototype_slots'], before, after)
        with self.assertRaises(ValueError):
            trace.check_registry(science['changed_prototype_slots'][:-1], before, after)
        actions = {a['index']: a for a in d['original_actions']}

        def sealed(ref, *, binary=False):
            self.assertTrue(binary)
            self.assertEqual(inv[ref['name']]['sha256'], ref['sha256'])

        for i, key, idx, point, bounds in (
            (2, 'engineer_ack', 5356, [511, 332], science['original_engineer_OK']),
            (3, 'award_ack', 5357, [512, 658], science['original_award_OK']),
            (4, 'choice', 5358, [680, 181], science['offers'][1]['original_card']),
        ):
            receipt = trace.check_activation(science[key], idx, point, 3279, actions, sealed)
            named = science['phases'][i]['native']['name'].replace('.private.json', '.png')
            self.assertEqual(receipt['before']['sha256'], inv[named]['sha256'])
            x, y = point
            self.assertTrue(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3])

    def test_sunspot_and_oak_scope(self):
        d = self.typed()
        scoped, inv, events = d['scoped_sources'], d['sealed_inventory'], d['events']
        spot = events['sunspot']
        trace.check_sunspot(spot)
        with self.assertRaises(ValueError):
            trace.check_sunspot(spot | {'native_samples': spot['native_samples'][::-1]})
        for sample in spot['native_samples']:
            ref = sample['original_world']
            self.assertEqual(inv[ref['name']]['sha256'], ref['sha256'])
        visible = spot['native_samples'][1]['original_world']['name'].replace('.private.json', '.png')
        self.assertNotEqual(inv[visible]['sha256'], spot['original_ack']['before']['sha256'])
        oak = events['oak_queue']
        self.assertEqual(oak['rollover_years'], [3275, 3279])
        self.assertEqual([e['mineral'] for e in oak['all_settled']], list(trace.STOCKS))
        for year, entry in zip(trace.YEARS, oak['all_settled'], strict=True):
            world = d['settled_worlds'][entry['world']['name']]
            self.assertEqual(entry['year'], year)
            self.assertEqual((world['base_count'], world['unit_count']), (37, 2048))
            self.assertEqual((world['actor_counts']['1'], world['actor_counts']['2']), (13, 2035))
            self.assertEqual((world['human_city_queues'][1]['project'], world['human_city_queues'][1]['minerals']),
                             (72, entry['mineral']))
            self.assertEqual(entry['gaian_slot72_count'], 0)
        for ref, year in zip(oak['native_home_observations'], (3275, 3279, 3281), strict=True):
            receipt = scoped[ref['name']]
            self.assertEqual(receipt['year'], year)
            self.assertEqual(len(receipt['route_terrain_and_occupants']), 7)
            self.assertEqual(receipt['original_trance_units'], [])

    def test_save_market_and_exact_prior_receipts(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(inv['campaign-my3271-original-four-digit-save-before.private.json']['sha256'],
                         'dd6507b237935c0b6eff5222fd803770a58b9c8d93db51527ebc9890af553024')
        for turn, values, receipt_hash in zip((1170, 1180), trace.SAVE_VALUES, trace.SAVE_HASHES, strict=True):
            saved = d['milestone_sources'][str(turn)]
            self.assertEqual(saved['save']['sha256'], values[-1])
            self.assertEqual(saved['receipt']['sha256'], receipt_hash)
            self.assertEqual(inv[f'TRACE{turn}.SAV'], {'bytes': 333600, 'sha256': values[-1]})
        self.assertEqual(d['save1180']['actual_original_confirm_action_index'], 5377)
        self.assertEqual(d['save1180']['number_of_preexisting_native_saves'], 122)
        self.assertEqual(d['original_actions'][-1]['point'], [437, 512])
        self.assertNotEqual(inv['save-1180-named.png']['sha256'], inv['action-5377-before.png']['sha256'])
        self.assertEqual(inv['my3281.private.json']['sha256'], trace.FINAL_SETTLED_SHA)
        self.assertEqual(inv[trace.FINAL + '.terminal.private.json']['sha256'], trace.TERMINAL_SHA)
        final = d['markets']['points'][-1]
        self.assertEqual(final['all_faction_market']['player:2'], {'deadline_turn': 1200, 'stake': 1701})
        self.assertEqual(final['all_faction_treasury']['player:2'], 400938)

    def test_frozen_prior_when_present(self):
        path = Path(os.environ.get('T1180_PRIOR_ARCHIVE', trace.PRIOR_PATH))
        if not path.is_file():
            self.skipTest('Set T1180_PRIOR_ARCHIVE to the exact public T1170 archive')
        frozen = json.loads(path.read_bytes())
        start, = [s for s in frozen['route'] if s['id'] == trace.START]
        named, = [s for s in frozen['route'] if s['id'] == 'save-1170-named']
        receipt = {'actual_original_confirm_action_index': 5297,
                   'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']}}
        trace.validate_world(frozen['worlds'][start['world']], start['world'])
        self.assertEqual(trace.prior_seam(path, start, receipt)['previous_confirm_point'], [437, 512])
        with self.assertRaises(ValueError):
            trace.prior_seam(path, start | {'world': 'changed'}, receipt)

    def test_exact_published_archive(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3281.json')
        encoded = path.read_bytes()
        self.assertEqual(len(encoded), 5_770_850)
        self.assertEqual(sha256(encoded).hexdigest(),
                         'bd0598cb9dddd35593e8a4a3d9a6fd2a0008f2af0d24f73e37f7355504110338')
        trace.validate(json.loads(encoded))

    def test_original_research_sunspot_save_and_oak_location_bindings(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3281.json')
        document = json.loads(path.read_bytes())
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            recording = directory / FOLLOW_ON_DIRECTORY / path.name
            recording.parent.mkdir(parents=True)
            recording.symlink_to(path.resolve())
            indexed = list(post_retirement_campaign_locations(directory, ('point', 'rectangle')))
        rows = {row['pointer']: row for row in indexed}
        clicks = {action['index']: rows[f'/original_inputs/{i}/point']
                  for i, action in enumerate(document['original_inputs'])}
        self.assertEqual(len(clicks), 46)
        self.assertTrue(all('transport_receipt_sha256' in row for row in clicks.values()))
        self.assertEqual(sum('viewport_sha256' in row for row in clicks.values()), 36)
        for index, expected in ((5356, [511,332]), (5357, [512,658]), (5358, [680,181])):
            actual = clicks[index]
            control = rows[actual['control_pointer']]
            self.assertEqual(actual['point'], expected)
            self.assertEqual(actual['viewport_sha256'], control['viewport_sha256'])
        for index, expected, bounds in ((5364, [511,432], [182,422,840,442]),
                                        (5377, [437,512], [364,502,510,522])):
            click = clicks[index]
            control = rows[click['related_control']['pointer']]
            self.assertEqual((click['point'], control['bounds']), (expected, bounds))
            self.assertEqual(click['viewport_sha256'], control['viewport_sha256'])
        sunspot = [row for row in indexed if row['pointer'].startswith('/audit/sunspot/ack_layout/')]
        self.assertEqual(len(sunspot), 4)
        self.assertTrue(all(row['viewport_sha256'] == clicks[5364]['viewport_sha256'] for row in sunspot))
        oak = [row for row in indexed if row['pointer'].startswith('/audit/oak_trance/settled/')]
        self.assertEqual([row['production_minerals'] for row in oak], list(trace.STOCKS))
        self.assertTrue(all(row['point'] == [4,38] and row['scoped_actor_count'] == 0 for row in oak))
        terrain = [row for row in indexed if row['pointer'].startswith('/audit/oak_trance/native_home_observations/')]
        self.assertEqual(len(terrain), 21)
        self.assertEqual(len({row['source_receipt_sha256'] for row in terrain}), 3)


if __name__ == '__main__':
    unittest.main()
