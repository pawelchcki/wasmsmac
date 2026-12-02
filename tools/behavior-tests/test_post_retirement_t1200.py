"""Asset-free checks for the exact T1200 continuation."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest
from shutil import copyfile
from tempfile import TemporaryDirectory

from state_trace import post_retirement_t1200_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1200Tests(unittest.TestCase):
    def typed(self):
        path = os.environ.get('T1200_TYPED_FACTS')
        if not path:
            self.skipTest('Set T1200_TYPED_FACTS for the owner typed-evidence rehearsal')
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), 571453)
        self.assertEqual(sha256(raw).hexdigest(),
                         '0870c10b44e68556a626bb9b782798648bdb909d4b202da9fce154c6735a7c55')
        return json.loads(raw)

    def test_journal_transport_and_sources(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(len(inv), 255)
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
        self.assertEqual((len(journal), len(physical), len(transport)), (72, 41, 41))
        self.assertEqual(Counter(a['action'] for a in physical), {'click': 31, 'turn-complete': 10})
        trace.check_original_action_scope(physical)
        with self.assertRaises(ValueError):
            trace.check_original_action_scope([a for a in physical if a['point'] != [511, 452]])
        with self.assertRaises(ValueError):
            trace.check_journal_overlap(d['proof_actions'][::-1], d['original_actions'], 10)

    def test_market_and_disorder_frame_sources(self):
        d = self.typed()
        inv = d['sealed_inventory']
        indexed = {a['index']: a for a in d['original_actions']}
        mismatch = []
        for record in d['markets']['market_notice_stages']:
            ack = record['original_acknowledgment']
            idx = ack['input_index']
            self.assertEqual(indexed[idx]['point'], ack['point'])
            self.assertEqual(inv[f'action-{idx}-before.png']['sha256'], ack['original_before_frame']['sha256'])
            self.assertEqual(record['painted_OK'], trace.OK)
            if record['original_frame']['sha256'] != ack['original_before_frame']['sha256']:
                mismatch.append(idx)
        self.assertEqual(mismatch, [5464])
        for year in trace.YEARS[1:]:
            for phase, point in (('offer', [511, 452]), ('selected', [675, 482])):
                action, = [a for a in indexed.values() if a.get('native_year') == year and a.get('point') == point]
                named = f'campaign-my{year}-capital-riot-proceed-{phase}-t1200.png'
                self.assertEqual(inv[named]['sha256'], inv[f"action-{action['index']}-before.png"]['sha256'])

    def test_settled_science_diplomacy_and_oak(self):
        d = self.typed()
        scoped, inv, event = d['scoped_sources'], d['sealed_inventory'], d['events']
        self.assertEqual(event['last_original_sunspot_menu'], trace.HISTORICAL_AUDIT)
        historical = scoped[trace.HISTORICAL_AUDIT['name']]
        self.assertEqual([e['year'] for e in historical['commlink']], [3281, 3290])
        for year, stock, labs, sample in zip(trace.YEARS, trace.STOCKS, trace.LABS, event['settled_worlds'], strict=True):
            trace.check_settled_receipt(sample, year, stock, labs)
            original = d['settled_worlds'][sample['native']['name']]
            self.assertEqual((original['base_count'], original['unit_count'], original['actor_counts']), (37, 2048, trace.ROSTER))
            source = sample['market_source']
            market = scoped[source['name']]
            self.assertEqual(source['sha256'], inv[source['name']]['sha256'])
            self.assertEqual(market['actual_diplomacy_context'], trace.DIPLOMACY)
            self.assertEqual(market['checkpoint_sha256'], sample['native']['sha256'])
        for year, episode in zip(trace.ROLLOVERS, event['trance_rollovers'], strict=True):
            self.assertEqual(episode['year'], year)
            market, riot = episode['paused']
            self.assertIn(market['name'], inv)
            self.assertNotEqual(market['sha256'], riot['sha256'])
            self.assertEqual(scoped[riot['name']]['oak_queue']['minerals'], 7)
            self.assertEqual(scoped[riot['name']]['trance_actors'], [])
            direct = scoped[episode['settled']['name']]
            self.assertEqual(len(direct['route_terrain_and_occupants']), 7)
            self.assertEqual(direct['gaian_city_queues'][1]['minerals'], 1)
            self.assertEqual(direct['original_trance_units'], [])

    def test_installation_save_and_terminal_receipts(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(d['events']['persistent_original_ascetic'], trace.ASCETIC)
        project = d['scoped_sources'][trace.ASCETIC['name']]
        self.assertEqual((project['project_id'], project['project_location_slot']), (83, 8))
        city, = [r for r in project['city_queues_and_names'] if r['tile'] == [1, 53]]
        self.assertEqual((city['city_name'], city['owner'], city['base_slot'], city['project'], city['minerals']),
                         ('Morgan Collections', 2, 8, 131, 20197))
        for turn, values, receipt_hash in zip((1190, 1200), trace.SAVE_VALUES, trace.SAVE_HASHES, strict=True):
            saved = d['milestone_sources'][str(turn)]
            self.assertEqual(saved['save']['sha256'], values[-1])
            self.assertEqual(saved['receipt']['sha256'], receipt_hash)
            self.assertEqual(inv[f'TRACE{turn}.SAV'], {'bytes': 333600, 'sha256': values[-1]})
        self.assertEqual(d['save1200']['actual_original_confirm_action_index'], 5533)
        self.assertEqual(d['save1200']['number_of_preexisting_native_saves'], 124)
        self.assertEqual(d['original_actions'][-1]['point'], [437, 512])
        self.assertNotEqual(inv['save-1200-named.png']['sha256'], inv['action-5533-before.png']['sha256'])
        self.assertEqual(inv['my3301.private.json']['sha256'], trace.FINAL_SETTLED_SHA)
        self.assertEqual(inv[trace.FINAL + '.terminal.private.json']['sha256'], trace.TERMINAL_SHA)
        final = d['markets']['points'][-1]
        self.assertEqual(final['all_faction_market']['player:2'], {'deadline_turn': 1220, 'stake': 1701})
        self.assertEqual(final['all_faction_treasury']['player:2'], 440251)

    def test_frozen_prior_when_present(self):
        path = Path(os.environ.get('T1200_PRIOR_ARCHIVE', trace.PRIOR_PATH))
        if not path.is_file():
            self.skipTest('Set T1200_PRIOR_ARCHIVE to the exact public T1190 archive')
        frozen = json.loads(path.read_bytes())
        start, = [s for s in frozen['route'] if s['id'] == trace.START]
        named, = [s for s in frozen['route'] if s['id'] == 'save-1190-named']
        receipt = {'actual_original_confirm_action_index': 5461,
                   'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']}}
        trace.validate_world(frozen['worlds'][start['world']], start['world'])
        seam = trace.prior_seam(path, start, receipt)
        self.assertEqual(seam['previous_confirm_point'], [437, 512])
        self.assertEqual(seam['historical_commlink']['stage'], 'campaign-my3290-original-restored-commlink-open-t1190')
        with self.assertRaises(ValueError):
            trace.prior_seam(path, start | {'world': 'changed'}, receipt)

    def test_published_archive(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3301.json')
        raw = path.read_bytes()
        self.assertEqual(len(raw), 5_792_092)
        self.assertEqual(sha256(raw).hexdigest(),
                         '4b87553c570a6d6d7dca0dcff86ee67af15f8d037827b780eb197d0791e7d90c')
        trace.validate(json.loads(raw))


    def test_native_tiles_and_original_notice_inputs_remain_distinct(self):
        archive = trace.PRIOR_PATH.with_name('citizen-gaian-my3301.json')
        doc = json.loads(archive.read_bytes())
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / FOLLOW_ON_DIRECTORY / archive.name
            destination.parent.mkdir(parents=True)
            copyfile(archive, destination)
            found = list(post_retirement_campaign_locations(root, ('rectangle', 'point')))
        inputs = {row['pointer']: row for row in found if row['pointer'].startswith('/original_inputs/')}
        receipts = {item['journal_index']: item['sha256'] for item in doc['audit']['transport']}
        frames = {item['index']: item['before_frame']['sha256'] for item in doc['audit']['click_frames']}
        controls = {item['index'] for item in doc['input_control_links']}
        self.assertEqual(len(inputs), 41)
        for i, action in enumerate(doc['original_inputs']):
            row = inputs[f'/original_inputs/{i}/point']
            index = action['index']
            self.assertEqual(row['point'], action['point'])
            self.assertEqual(row['transport_receipt_sha256'], receipts[index])
            if index in frames:
                self.assertEqual(row['viewport_sha256'], frames[index])
            if index in controls:
                self.assertIn('control_pointer', row)
        market = inputs['/original_inputs/1/point']
        self.assertNotEqual(market['control_viewport_sha256'], market['viewport_sha256'])
        self.assertEqual(market['control_measurement_frame_sha256'], frames[5464])
        self.assertEqual(market['control_region_rgb_sha256'], doc['input_control_links'][0]['region_rgb_sha256'])
        save = next(row for row in inputs.values() if row['point'] == [437, 512])
        self.assertEqual(save['related_control']['viewport_sha256'], frames[5533])
        layout = doc['audit']['save_game']['confirmation_layout']['paint']
        ok, = [i for i, element in enumerate(layout) if element['label'] == 'OK' and element['role'] == 'button']
        self.assertEqual(save['related_control']['pointer'], f'/audit/save_game/confirmation_layout/paint/{ok}/bounds')
        x0, y0, x1, y1 = layout[ok]['bounds']
        self.assertTrue(x0 <= save['point'][0] < x1 and y0 <= save['point'][1] < y1)
        pending = [row for row in found if row['label'] == 'Resplendent Oak pending production']
        centers = [row for row in found if row['label'] == 'Oak tile canvas projection']
        self.assertEqual(len(pending), 4)
        self.assertEqual(len(centers), 14)
        self.assertTrue(all(row['point'] == [4, 38] and row['production_minerals'] == 7 for row in pending))
        self.assertTrue(all(row['geometry_source'] == 'original-native-map-projection' for row in centers))


if __name__ == '__main__':
    unittest.main()
