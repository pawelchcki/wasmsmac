"""Asset-free checks for the exact T1190 continuation."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1190_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1190Tests(unittest.TestCase):
    def typed(self):
        path = os.environ.get('T1190_TYPED_FACTS')
        if not path:
            self.skipTest('Set T1190_TYPED_FACTS for the owner typed-evidence rehearsal')
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), 551758)
        self.assertEqual(sha256(raw).hexdigest(),
                         'ea077ee45887f43c2a24345514be4efda0d1d58c724ed0253251a6b81ee3a531')
        return json.loads(raw)

    def test_journal_transport_and_sources(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(len(inv), 302)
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
        self.assertEqual((len(journal), len(physical), len(transport)), (84, 49, 49))
        self.assertEqual(Counter(a['action'] for a in physical), {'click': 39, 'turn-complete': 10})
        with self.assertRaises(ValueError):
            trace.check_journal_overlap(d['proof_actions'][::-1], d['original_actions'], 10)

    def test_sunspot_and_commlink_sources(self):
        d = self.typed()
        inv, scoped, event = d['sealed_inventory'], d['scoped_sources'], d['events']
        journal = {entry['index']: entry for entry in d['original_actions']}

        def sealed(ref, *, binary=False):
            self.assertTrue(binary)
            self.assertEqual(inv[ref['name']]['sha256'], ref['sha256'])

        self.assertEqual(trace.check_elapsed(event['sunspot_notices']), 10)
        self.assertNotIn(5364, journal)
        old, current = event['sunspot_notices']
        self.assertEqual([scoped[n['original_world']['name']]['modal'] for n in (old, current)], [1, 1])
        trace.activation(current['action'], 5446, [511, 432], 3290, journal, sealed)
        with self.assertRaises(ValueError):
            trace.check_elapsed([current, old])
        self.assertTrue(event['matching_commlink_paint_bytes'])
        for year, entry in zip((3281, 3290), event['commlink'], strict=True):
            indices = trace.check_commlink(entry, year)
            for ref in (*entry['original_frames'], *entry['original_worlds']):
                self.assertEqual(inv[ref['name']]['sha256'], ref['sha256'])
            for ref in entry['original_worlds']:
                self.assertEqual(scoped[ref['name']]['modal'], 0)
            for step, idx in zip(entry['actual_toggle'], indices, strict=True):
                trace.activation(step, idx, [961, 539], year, journal, sealed)
            with self.assertRaises(ValueError):
                trace.check_commlink(entry | {'original_commlink_bounds': [884, 356, 1024, 520]}, year)

    def test_orbital_and_oak_typed_phases(self):
        d = self.typed()
        scoped, inv, event = d['scoped_sources'], d['sealed_inventory'], d['events']
        for entry, (year, idx, old_id, old_stock, project, new_stock) in zip(event['rival_launches'], trace.ORBITS, strict=True):
            source = scoped[entry['native']['name']]
            city, = source['current_original_cities']
            self.assertEqual((entry['year'], entry['ack']['actual']['index'], entry['project']), (year, idx, project))
            self.assertEqual(city['city_name'], 'Morgan Collections')
            self.assertEqual((city['city']['runtime_id'], city['city']['x'], city['city']['y']), (8, 1, 53))
            self.assertEqual((source['previous_queue']['project'], source['previous_queue']['minerals']), (old_id, old_stock))
            self.assertEqual((city['city']['project_id'], city['city']['raw_minerals']), (project, new_stock))
            self.assertEqual(inv[f'action-{idx}-before.png']['sha256'], entry['original_frame']['sha256'])
        for year, entry, stock in zip(trace.YEARS, event['logs'], trace.STOCKS, strict=True):
            original = d['settled_worlds'][entry['native']['name']]
            self.assertEqual((entry['year'], entry['oak_minerals'], entry['gaian_slot72_count']), (year, stock, 0))
            self.assertEqual((original['base_count'], original['unit_count'], original['actor_counts']), (37, 2048, trace.ROSTER))
        for year, episode in zip(trace.ROLLOVERS, event['trance_rollovers'], strict=True):
            self.assertEqual(episode['year'], year)
            paused = [scoped[r['name']] for r in episode['paused']]
            self.assertEqual([p['native_turn'] for p in paused], [year - 2101, year - 2100])
            self.assertEqual([p['oak_queue']['minerals'] for p in paused], [7, 7])
            self.assertEqual([p['trance_actors'] for p in paused], [[], []])
            direct = scoped[episode['settled']['name']]
            self.assertEqual(len(direct['route_terrain_and_occupants']), 7)
            self.assertEqual(direct['gaian_city_queues'][1]['minerals'], 1)
            self.assertEqual(direct['original_trance_units'], [])

    def test_save_market_and_prior_receipts(self):
        d = self.typed()
        inv = d['sealed_inventory']
        for turn, values, receipt_hash in zip((1180, 1190), trace.SAVE_VALUES, trace.SAVE_HASHES, strict=True):
            saved = d['milestone_sources'][str(turn)]
            self.assertEqual(saved['save']['sha256'], values[-1])
            self.assertEqual(saved['receipt']['sha256'], receipt_hash)
            self.assertEqual(inv[f'TRACE{turn}.SAV'], {'bytes': 333600, 'sha256': values[-1]})
        self.assertEqual(d['save1190']['actual_original_confirm_action_index'], 5461)
        self.assertEqual(d['save1190']['number_of_preexisting_native_saves'], 123)
        self.assertEqual(d['original_actions'][-1]['point'], [437, 512])
        self.assertNotEqual(inv['save-1190-named.png']['sha256'], inv['action-5461-before.png']['sha256'])
        self.assertEqual(inv['my3291.private.json']['sha256'], trace.FINAL_SETTLED_SHA)
        self.assertEqual(inv[trace.FINAL + '.terminal.private.json']['sha256'], trace.TERMINAL_SHA)
        final = d['markets']['points'][-1]
        self.assertEqual(final['all_faction_market']['player:2'], {'deadline_turn': 1210, 'stake': 1701})
        self.assertEqual(final['all_faction_treasury']['player:2'], 420951)

    def test_frozen_prior_when_present(self):
        path = Path(os.environ.get('T1190_PRIOR_ARCHIVE', trace.PRIOR_PATH))
        if not path.is_file():
            self.skipTest('Set T1190_PRIOR_ARCHIVE to the exact public T1180 archive')
        frozen = json.loads(path.read_bytes())
        start, = [s for s in frozen['route'] if s['id'] == trace.START]
        named, = [s for s in frozen['route'] if s['id'] == 'save-1180-named']
        receipt = {'actual_original_confirm_action_index': 5377,
                   'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']}}
        trace.validate_world(frozen['worlds'][start['world']], start['world'])
        seam = trace.prior_seam(path, start, receipt)
        self.assertEqual(seam['previous_confirm_point'], [437, 512])
        self.assertEqual(seam['historical_sunspot']['ack']['real_action']['index'], 5364)
        self.assertEqual(seam['historical_sunspot']['native']['turn'], 1180)
        with self.assertRaises(ValueError):
            trace.prior_seam(path, start | {'world': 'changed'}, receipt)

    def test_exact_published_archive(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3291.json')
        encoded = path.read_bytes()
        self.assertEqual(len(encoded), 5_785_260)
        self.assertEqual(sha256(encoded).hexdigest(),
                         'dcad00e09e5503f65ee5cbd80a7d6a6932381b63eb59ecd857a6d562ddfc7e93')
        trace.validate(json.loads(encoded))

    def test_actual_sunspot_commlink_orbital_and_save_locations(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3291.json')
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
        self.assertEqual(len(clicks), 49)
        self.assertTrue(all('transport_receipt_sha256' in row for row in clicks.values()))
        self.assertEqual(sum('viewport_sha256' in row for row in clicks.values()), 39)
        for index in (5417, 5426, 5435):
            ack = clicks[index]
            control = rows[ack['control_pointer']]
            self.assertEqual((ack['point'], control['bounds']), ([511,432], [182,422,840,442]))
            self.assertEqual(ack['viewport_sha256'], control['viewport_sha256'])
        for index, expected, bounds in ((5378, [961,539], [908,533,1014,547]), (5379, [961,539], [908,533,1014,547]),
                                        (5451, [961,539], [908,533,1014,547]), (5452, [961,539], [908,533,1014,547]),
                                        (5446, [511,432], [182,422,840,442]), (5461, [437,512], [364,502,510,522])):
            click = clicks[index]
            control = rows[click['related_control']['pointer']]
            self.assertEqual((click['point'], control['bounds']), (expected, bounds))
            self.assertEqual(click['viewport_sha256'], control['viewport_sha256'])
        oak = [row for row in indexed if row['pointer'].startswith('/audit/oak_trance/settled/')]
        self.assertEqual([row['production_minerals'] for row in oak], list(trace.STOCKS))
        self.assertTrue(all(row['point'] == [4,38] and row['scoped_actor_count'] == 0 for row in oak))
        terrain = [row for row in indexed if row['pointer'].startswith('/audit/oak_trance/rollovers/')]
        self.assertEqual(len(terrain), 21)
        self.assertEqual(len({row['source_receipt_sha256'] for row in terrain}), 3)


if __name__ == '__main__':
    unittest.main()
