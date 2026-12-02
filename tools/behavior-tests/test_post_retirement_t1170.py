"""Asset-free checks for the exact T1170 continuation."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1170_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1170Tests(unittest.TestCase):
    def typed(self):
        path = os.environ.get('T1170_TYPED_FACTS')
        if not path:
            self.skipTest('Set T1170_TYPED_FACTS for the owner typed-evidence rehearsal')
        raw = Path(path).read_bytes()
        self.assertEqual(len(raw), 521771)
        self.assertEqual(sha256(raw).hexdigest(),
                         'f7b4c16261bdb6a539157bc921892a9481a190eaadc310d3967f929d51702d44')
        return json.loads(raw)

    def test_journal_transport_and_sources(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(len(inv), 268)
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
        self.assertEqual((len(journal), len(physical), len(transport)), (76, 43, 43))
        self.assertEqual(Counter(a['action'] for a in physical), {'click': 33, 'turn-complete': 10})
        for action in physical:
            if action['action'] == 'click':
                self.assertIn(f"action-{action['index']}-before.png", inv)
        with self.assertRaises(ValueError):
            trace.check_journal_overlap(d['proof_actions'][::-1], d['original_actions'], 10)

    def test_oak_rollovers_and_census(self):
        d = self.typed()
        scoped, inv, events = d['scoped_sources'], d['sealed_inventory'], d['events']
        for calendar, sample, stock in zip(d['calendar'], events['ordinary_settlements'], trace.STOCKS, strict=True):
            world = d['settled_worlds'][sample['world']['name']]
            self.assertEqual(calendar['native_world']['sha256'], sample['world']['sha256'])
            self.assertEqual((world['base_count'], world['unit_count']), (37, 2048))
            self.assertEqual(list(world['actor_counts'].values()), sample['actor_counts'])
            self.assertEqual(sample['actor_counts'], trace.OWNER_COUNTS)
            self.assertEqual([p['id'] for p in world['all_factions']], list(range(1, 8)))
            self.assertEqual(world['human_city_queues'][1], sample['native_oak'])
            trace.check_oak(sample['native_oak'], stock)

        for event, year in zip(events['oak_rollovers'], trace.ROLLOVER_YEARS, strict=True):
            stages = {}
            for entry in event['pending']:
                ref, frame = entry['source'], entry['paint']
                world = scoped[ref['name']]
                self.assertEqual(ref['sha256'], inv[ref['name']]['sha256'])
                self.assertEqual(frame['sha256'], inv[frame['name']]['sha256'])
                stages[trace.identifier(ref)] = {
                    'source': {'checkpoint_sha256': ref['sha256'], 'frame_sha256': frame['sha256']},
                    'native': {'turn': world['native_turn'], **{k: world[k] for k in ('modal', 'base_count', 'unit_count')}},
                }
                trace.check_oak(world['oak_queue'], 7)
                self.assertEqual(world['trance_actors'], [])
                self.assertEqual(world['observed_design_72'], trace.DESIGN)
            trace.check_pending(event['pending'], year, stages)
            with self.assertRaises(ValueError):
                trace.check_pending(event['pending'][::-1], year, stages)
            direct = scoped[event['actor_home_camera_source']['name']]
            self.assertEqual(direct['source_checkpoint_sha256'], event['first_settled']['sha256'])
            self.assertEqual(len(direct['route_terrain_and_occupants']), 7)
            trace.check_oak(direct['gaian_city_queues'][1], 1)
            self.assertEqual(direct['original_trance_units'], [])
            oak, = [r for r in direct['route_terrain_and_occupants'] if r['tile'] == trace.OAK]
            self.assertEqual(oak['calculated_canvas_center'], [528, 312])
            self.assertEqual([a['runtime_id'] for a in oak['actors']], [41, 150])

    def test_orbital_pending_and_installation(self):
        d = self.typed()
        scoped, inv, events = d['scoped_sources'], d['sealed_inventory'], d['events']
        notices = events['actual_Morgan_orbits']
        builders = [scoped[e['native']['name']] for e in notices]
        installed = scoped[events['persisted_ascetic_virtues']['name']]
        self.assertEqual((installed['project_id'], installed['project_location_slot']), (83, 8))
        next_queues = [builders[1]['previous_queue'], next(
            e for e in installed['city_queues_and_names'] if e['tile'] == trace.MORGAN and e['owner'] == 2)]
        actions = {a['index']: a for a in d['original_actions']}
        for phase, event, receipt, settled in zip(trace.ORBITAL_PHASES, notices, builders, next_queues, strict=True):
            current, = receipt['current_original_cities']
            city = current['city']
            self.assertEqual(current['city_name'], 'Morgan Collections')
            pending = {'base_slot': city['runtime_id'], 'owner': city['owner'], 'tile': [city['x'], city['y']],
                       'project': city['project_id'], 'minerals': city['raw_minerals']}
            trace.check_orbital_phases(phase, event, receipt['previous_queue'], pending, settled)
            idx = event['actual_action']['index']
            self.assertEqual(actions[idx], event['actual_action'])
            self.assertEqual(event['original_frame']['sha256'], inv[f'action-{idx}-before.png']['sha256'])
            self.assertEqual(inv[receipt['source']]['sha256'], receipt['source_sha256'])
            with self.assertRaises(ValueError):
                trace.check_orbital_phases(phase, event, pending, receipt['previous_queue'], settled)

    def test_save_and_market_endpoints(self):
        d = self.typed()
        inv = d['sealed_inventory']
        self.assertEqual(d['save1170']['actual_original_confirm_action_index'], 5297)
        self.assertEqual(d['save1170']['number_of_preexisting_native_saves'], 121)
        self.assertEqual(d['original_actions'][-1]['point'], [437, 512])
        self.assertNotEqual(inv['save-1170-named.png']['sha256'], inv['action-5297-before.png']['sha256'])
        self.assertEqual(inv['my3271.private.json']['sha256'], trace.FINAL_SETTLED_SHA)
        self.assertEqual(inv[trace.FINAL + '.terminal.private.json']['sha256'], trace.TERMINAL_SHA)
        self.assertEqual(inv['TRACE1170.SAV'], {'bytes': 333600, 'sha256': trace.SAVE_VALUES[-1][-1]})
        final = d['markets']['points'][-1]
        self.assertEqual(final['all_faction_market']['player:2'], {'deadline_turn': 1190, 'stake': 1701})
        self.assertEqual(final['all_faction_treasury']['player:2'], 378025)

    def test_frozen_prior_when_present(self):
        path = Path(os.environ.get('T1170_PRIOR_ARCHIVE', trace.PRIOR_PATH))
        if not path.is_file():
            self.skipTest('Set T1170_PRIOR_ARCHIVE to the exact public T1160 archive')
        frozen = json.loads(path.read_bytes())
        start, = [s for s in frozen['route'] if s['id'] == trace.START]
        named, = [s for s in frozen['route'] if s['id'] == 'save-1160-named']
        receipt = {'actual_original_confirm_action_index': 5221,
                   'original_named_proof': {'sha256': named['source']['save_named_proof_sha256']}}
        trace.validate_world(frozen['worlds'][start['world']], start['world'])
        self.assertEqual(trace.prior_seam(path, start, receipt)['previous_confirm_point'], [437, 512])
        with self.assertRaises(ValueError):
            trace.prior_seam(path, start | {'world': 'changed'}, receipt)

    def test_exact_published_archive(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3271.json')
        encoded = path.read_bytes()
        self.assertEqual(len(encoded), 5_762_143)
        self.assertEqual(sha256(encoded).hexdigest(),
                         '9a864c87cf4a8e791fddb782e3e899bd65bd1ac52c22ea2d7f54ca538a1eeb1d')
        trace.validate(json.loads(encoded))

    def test_original_actions_orbital_queues_and_oak_sites(self):
        path = trace.PRIOR_PATH.with_name('citizen-gaian-my3271.json')
        document = json.loads(path.read_bytes())
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            recording = directory / FOLLOW_ON_DIRECTORY / path.name
            recording.parent.mkdir(parents=True)
            recording.symlink_to(path.resolve())
            rows = {row['pointer']: row for row in post_retirement_campaign_locations(directory, ('point', 'rectangle'))}
        clicks = {action['index']: rows[f'/original_inputs/{i}/point']
                  for i, action in enumerate(document['original_inputs'])}
        self.assertEqual(len(clicks), 43)
        self.assertTrue(all('transport_receipt_sha256' in row for row in clicks.values()))
        self.assertEqual(sum('viewport_sha256' in row for row in clicks.values()), 33)
        for index in (5280, 5289):
            ack = clicks[index]
            control = rows[ack['control_pointer']]
            self.assertEqual(ack['viewport_sha256'], control['viewport_sha256'])
            x, y = ack['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        orbits = [row for row in rows.values() if row['pointer'].startswith('/audit/orbital/')]
        self.assertEqual(len(orbits), 6)
        self.assertTrue(all(row['point'] == [1,53] and row['actor']['native_slot'] == 8 for row in orbits))
        self.assertEqual([row['production_project'] for row in orbits[:3]], [-65, -65, -66])
        terrain = [row for row in rows.values() if row['pointer'].startswith('/audit/oak_trance/rollovers/')]
        self.assertEqual(len(terrain), 21)
        self.assertEqual(len({row['source_receipt_sha256'] for row in terrain}), 3)
        oak = [row for row in rows.values() if row['pointer'].startswith('/audit/oak_trance/settlements/')]
        self.assertEqual(len(oak), 11)
        self.assertTrue(all(row['point'] == [4,38] and row['production_project'] == 72 for row in oak))
        save = clicks[5297]
        control = rows[save['related_control']['pointer']]
        self.assertEqual((save['point'], control['bounds']), ([437,512], [364,502,510,522]))
        self.assertEqual(save['viewport_sha256'], control['viewport_sha256'])


if __name__ == '__main__':
    unittest.main()
