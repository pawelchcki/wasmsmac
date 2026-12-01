"""Asset-free component checks using typed original T1120 evidence."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1120_extract as capture
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1120EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        location = os.environ.get('T1120_SANITIZED_FACTS')
        if not location:
            raise unittest.SkipTest('Set T1120_SANITIZED_FACTS to rehearse with typed owner facts')
        content = Path(location).read_bytes()
        if sha256(content).hexdigest() != '2a125e1c12b653cc8e46cda0d9abe9677865d9400e8e44a042f3ce7539a070cb':
            raise ValueError('Typed original T1120 facts digest differs')
        cls.facts = json.loads(content)
        cls.files = cls.facts['sealed_inventory']
        cls.actions = capture.scoped_actions(cls.facts['actions'])
        cls.journal = {a['index']: a for a in cls.actions}

    def fixture(self):
        stages, worlds, raw = {}, {}, {}
        for identity in capture.ORDER:
            stem = capture.source_stem(identity)
            checkpoint = self.facts[stem + '.private.json']
            state_hash = self.files[stem + '.private.json']['sha256']
            world = {'native': {'bases': checkpoint['cities'], 'players': checkpoint['factions']},
                     'queues': checkpoint['queues']}
            if state_hash in worlds:
                self.assertEqual(worlds[state_hash], world)
            worlds[state_hash] = world
            raw[identity] = {'active_selection': checkpoint['native_selection']}
            stages[identity] = {'id': identity, 'world': state_hash, 'paint': [],
                                'year': 2100 + checkpoint['turn'],
                                'native': dict(zip(('turn', 'modal', 'base_count', 'unit_count'),
                                                   (checkpoint[k] for k in ('turn', 'modal', 'city_count', 'unit_count')),
                                                   strict=True)),
                                'source': {'checkpoint_sha256': state_hash,
                                           'frame_sha256': self.files[capture.frame_name(identity)]['sha256']}}
            if identity in capture.RIOT_STAGES:
                stages[identity]['paint'] = capture.riot_paint(capture.RIOT_STAGES[identity])
            if 'research_changes' in checkpoint:
                stages[identity]['research_changes'] = checkpoint['research_changes']
        return stages, worlds, raw

    def sealed(self, name, binary=False):
        self.assertIn(name, self.files)
        return None if binary else self.facts[name]

    def test_calendar_journal_workforce_and_all_seven_research(self):
        self.assertEqual(len(self.files), 172)
        self.assertEqual(capture.COORDINATES['viewport_size'], [1024, 768])
        self.assertFalse(any(name.endswith('.jsonl') for name in self.files))
        self.assertEqual(self.files['post-retirement-follow-on-1120.private.json']['sha256'], capture.FOLLOW_ON_SHA)
        self.assertEqual((len(self.actions), sum(a['action'] == 'turn-complete' for a in self.actions)), (45, 10))
        self.assertEqual((self.actions[0]['index'], self.actions[-1]['index']), (4439, 4516))
        self.assertEqual(set(capture.ORDER), set(capture.NAMED) | {f'MY{i}' for i in range(3211, 3222)})
        with self.assertRaises(ValueError):
            capture.scoped_actions(self.facts['actions'][1:])
        stages, worlds, _ = self.fixture()
        research = self.facts['research-observed-my3211-my3221.private.json']
        for point, labs, counts in zip(research['points'], capture.LABS, capture.SETTLED_COUNTS, strict=True):
            stage = stages[f"MY{point['year']}"]
            native = worlds[stage['world']]['native'] | {'turn': stage['native']['turn']}
            capture.validate_workers(native)
            capture.validate_research_point(point, stage, native)
            self.assertEqual((stage['native']['base_count'], stage['native']['unit_count']), counts)
            self.assertEqual(tuple((p['research_target'], p['research_accumulated']) for p in native['players'][:2]), labs)
            self.assertEqual({k: v['acquired'] for k, v in stage['research_changes'].items()},
                             {str(i): [] for i in range(1, 8)})
        terminal = self.facts[capture.FINAL + '.terminal.private.json']['direct_terminal']
        self.assertEqual((terminal['context']['turn'], terminal['context']['unit_count']), (1121, 2007))
        self.assertEqual(self.files[capture.FINAL + '.terminal.private.json']['sha256'], capture.TERMINAL_HASH)

    def test_cadence_checks_both_inventories_and_excludes_fork(self):
        evidence = self.facts[capture.AUDIT]
        receipt = self.facts['save-1120.private.json']
        result = capture.project_cadence(evidence, receipt, self.files, self.sealed)
        self.assertEqual(result['scheduled_primary_entries_through_confirmation'], 113)
        self.assertFalse(result['foreign_member_in_seal'])
        amended = deepcopy(evidence)
        amended['outside_original_cadence_unchanged']['bytes'] += 1
        with self.assertRaises(ValueError):
            capture.project_cadence(amended, receipt, self.files, self.sealed)

    def test_market_notices_and_terminal(self):
        stages, worlds, _ = self.fixture()
        audit = self.facts[capture.MARKET_AUDIT]
        points = {p['original_world']['name']: p for p in (*audit['points'], *audit['market_notice_stages'])}
        for identity in capture.MARKET_READS:
            stage = stages[identity]
            stem = capture.source_stem(identity)
            receipt = stem + '.market-campaign.private.json'
            data = self.facts[receipt]
            stage['source']['market-campaign_sha256'] = self.files[receipt]['sha256']
            stage['market_witness'] = {key: data[key] for key in ('faction_market_native_fields', 'faction_energy',
                                       'original_installed_headquarters', 'actual_diplomacy_context')}
            worlds[stage['world']]['relationships'] = {k: {'energy': v} for k, v in data['faction_energy'].items()}
            self.assertEqual((data['checkpoint_sha256'], data['frame_sha256']),
                             (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256']))
            if identity in capture.MARKETS:
                point = points[stem + '.private.json']
                stage['paint'] = capture.notice_paint(point['painted_headlines'], point['painted_OK'])
                stage['displayed_market_deadline_year'] = point['painted_deadline']
                ack = point['original_acknowledgment']
                self.assertEqual(ack['point'], self.journal[ack['input_index']]['point'])
                stage['source'].update(market_notice_audit_sha256=capture.MARKET_AUDIT_SHA,
                                       ack_before_frame_sha256=ack['original_before_frame']['sha256'])
        capture.validate_markets(stages, worlds, {'source_sha256': capture.MARKET_AUDIT_SHA,
                                                   'settled_stages': list(capture.SETTLED_MARKETS)})

        focal = self.facts[capture.AUDIT]
        sequence = capture.project_society(focal['society_grid'], stages, worlds, self.files, self.sealed, self.journal)
        self.assertEqual((sequence['prior_native_city_slot'], sequence['current_native_city_slot']), (26, 23))
        nutrient = focal['capital_nutrient']
        pending = self.facts[nutrient['pending_city_resources']['name']]
        worlds[stages[capture.NUTRIENT]['world']]['relationships'] = {
            k: {'energy': amount} for k, amount in pending['native_treasuries'].items()
        }
        receipt = self.facts[nutrient['native_radius']['name']]
        rows = receipt['original_gaian_cities'][0]['original_radius_tiles']
        prior_radius = {tuple(r['row'][1:3]): r['row'] for r in rows}
        # Only the previous radius and measured center sequence exist in the typed inputs.
        # The owner projection independently checks the complete later native grids.
        grids = [prior_radius | {tuple(capture.CAPITAL): entry['tile']}
                 for entry in nutrient['observed_worlds_and_site_rows']]
        result = capture.project_nutrient_metadata(nutrient, stages, worlds, grids, self.files, self.sealed, self.journal)
        self.assertEqual(result['lost_bit_1024_sites_in_radius'], [[0, 38]])
        self.assertEqual(result['settled_intakes'][1]['actual_intake']['Children of Earth'], [40, 2, 4])
        self.assertEqual(len(capture.action_links(stages, self.actions)), 34)
        bad = deepcopy(result)
        bad['lost_bit_1024_sites_in_radius'] = [[0, 38], [1, 37]]
        with self.assertRaises(ValueError):
            capture.validate_nutrient(bad, stages, worlds)

    def test_save_evidence_and_unmeasured_current_caret(self):
        stages, _, raw = self.fixture()
        receipt = self.facts['save-1120.private.json']
        paint, audit = capture.read_save_geometry(
            stages, raw, receipt, self.files, self.sealed, lambda name, _: self.facts[name],
            self.actions, capture.CAMPAIGN_PROVENANCE['executable_sha256'])
        stages[capture.NAMED_SAVE_STAGE]['paint'] = paint
        capture.validate_save(stages, audit, self.actions)
        self.assertEqual(audit['original_confirm_action_index'], 4519)
        self.assertNotIn('filename-caret', {p['id'] for p in paint})

    def test_frozen_prior_save_witness(self):
        location = Path(os.environ.get('T1120_PRIOR_ARCHIVE', capture.PRIOR_PATH))
        if not location.is_file():
            self.skipTest('Set T1120_PRIOR_ARCHIVE to the accepted T1110 archive')
        prior = json.loads(location.read_text())
        start, = [s for s in prior['route'] if s['id'] == capture.START]
        typed, _, _ = self.fixture()
        self.assertEqual(start['source']['checkpoint_sha256'], typed[capture.START]['source']['checkpoint_sha256'])
        receipt = self.facts['save-1110.private.json']
        witness = capture.seam_frame(location, receipt, start, self.actions[0])
        self.assertEqual(witness['source']['frame_sha256'], capture.PRIOR_FRAME_SHA)
        self.assertEqual([p['bounds'] for p in witness['paint'] if p['id'] == 'ok'], [[364, 502, 510, 522]])
        with self.assertRaises(ValueError):
            capture.seam_frame(location, receipt, start, self.actions[1])


class T1120PublishedArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = capture.PRIOR_PATH.with_name('citizen-gaian-my3221.json')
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
                         'b44ac96c384ad94f90b4f656b8dba0b5fa7bd483b251ec56bada88682d43a07d')
        capture.validate(self.document)
        self.assertEqual((len(self.document['route']), len(self.document['worlds'])), (49, 35))
        self.assertEqual(len([s for s in self.document['route'] if s['id'].startswith('MY')]), 11)
        self.assertEqual(self.document['audit']['save_cadence']['scheduled_primary_entries_through_confirmation'], 113)

    def test_all_twenty_riot_inputs_have_original_same_frame_controls(self):
        journal = self.document['original_inputs']
        self.assertEqual(len(journal), 45)
        riot_inputs = {index for index, _, _ in capture.RIOT_LINKS}
        links = [self.by_pointer[f'/original_inputs/{i}/point'] for i, action in enumerate(journal)
                 if action['index'] in riot_inputs]
        self.assertEqual(len(links), 20)
        for action in links:
            control = self.by_pointer[action['control_pointer']]
            self.assertEqual(action['viewport_sha256'], control['viewport_sha256'])
            self.assertEqual(action['checkpoint'], control['checkpoint'])
            expected = {'PROCEED': ([511, 452], [183, 442, 838, 462]),
                        'OK': ([675, 482], [514, 472, 838, 492])}
            self.assertEqual((action['point'], control['bounds']), expected[action['label']])
        riot_rects = [entry for entry in self.locations if entry['kind'] == 'rectangle'
                      and entry['checkpoint'] in capture.RIOT_STAGES]
        self.assertEqual(len(riot_rects), 260)
        self.assertEqual([r['label'] for r in riot_rects if r.get('element_state', {}).get('selected')],
                         ['ZOOM TO BASE CONTROL', 'PROCEED'] * 10)

    def test_capital_radius_and_all_hive_queue_boundaries(self):
        prefix = '/audit/capital_nutrient/'
        radius = [entry for entry in self.locations if entry['pointer'].startswith(prefix + 'previous_radius_rows/')]
        self.assertEqual(len(radius), 21)
        self.assertEqual((radius[0]['point'], radius[0]['worked']), ([0, 38], True))
        self.assertEqual([r['point'] for r in self.locations
                          if r['pointer'].startswith(prefix + 'lost_bit_1024_sites_in_radius/')], [[0, 38]])
        society = [r for r in self.locations if r['pointer'].startswith('/audit/society_grid/observations/')]
        self.assertEqual(len(society), 9)
        self.assertTrue(all(r['point'] == [17, 13] and r['actor']['native_slot'] == 23 for r in society))
        self.assertEqual([r['production_project'] for r in society],
                         [-65, -65, -66, -66, -66, -67, -67, -67, 131])


if __name__ == '__main__':
    unittest.main()
