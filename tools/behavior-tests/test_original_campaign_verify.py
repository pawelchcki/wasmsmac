"""Asset-free checks for the longitudinal original campaign receipt validator."""

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import CAMERA_PIXEL, MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import validate
from state_trace.original_campaign_verify import verify


class OriginalCampaignVerificationTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.campaign = Path(scratch.name) / 'campaign'
        self.saves = Path(scratch.name) / 'saves'
        self.campaign.mkdir(mode=0o700)
        self.saves.mkdir(mode=0o700)
        self.original = self.make_turn(1)
        self.write_turn(self.original)
        saved = self.saves / 'TRACE.SAV'
        saved.write_bytes(b'asset-free simulated receipt bytes')
        saved.chmod(0o600)
        self.write_json('save-000.private.json', dict(native_turn=1, year=2101, completed_turns=0,
                        path=str(saved), byte_count=saved.stat().st_size, sha256=hashlib.sha256(saved.read_bytes()).hexdigest()))

    def make_turn(self, turn):
        players = [dict(id=owner, is_human=owner == 1, owned_tech_ids=[], research_target=0) for owner in range(1, 8)]
        tile_grid = [[0, 2 * x + y % 2, y, 0, 0, 0, 127] for y in range(80) for x in range(20)]
        return dict(year=2100 + turn, native_turn=turn, completed_turns=turn - 1, research_changes={}, state={
            'native': {'turn': turn, 'players': players, 'units': [], 'bases': []},
            'world_tiles': {'tiles': tile_grid}, 'prototype_registry': [], 'queues': [],
            'entity_locations': {'units': [], 'bases': []}})

    def write_json(self, filename, data):
        (self.campaign / filename).write_text(json.dumps(data))

    def write_turn(self, entry):
        self.write_json(f"my{entry['year']}.private.json", entry)

    def test_initial_save_and_complete_native_grid(self):
        result = verify(self.campaign, self.saves, 2101)
        self.assertEqual(result['years'], [2101])
        self.assertEqual(result['save_receipts'][0]['filename'], 'TRACE.SAV')
        self.assertEqual(result['faction_slots'], 7)

    def test_requested_turn_must_exist(self):
        with self.assertRaisesRegex(ValueError, 'has not reached'):
            verify(self.campaign, self.saves, 2102)

    def test_native_clock_gap_fails(self):
        self.write_turn(self.make_turn(3))
        with self.assertRaisesRegex(ValueError, 'missed a native year'):
            verify(self.campaign, self.saves)

    def test_research_targets_guarded_alongside_acquisition(self):
        following = self.make_turn(2)
        following['state']['native']['players'][3].update(owned_tech_ids=[0], research_target=1)
        following['research_changes'] = {str(owner): dict(acquired=[], target_before=0, target_after=0)
                                         for owner in range(1, 8)}
        following['research_changes']['4'].update(acquired=[0], target_after=1)
        self.write_turn(following)
        self.assertEqual(verify(self.campaign, self.saves)['acquisitions'],
                         [dict(year=2102, owner=4, technology_ids=[0])])
        wrong = copy.deepcopy(following)
        wrong['research_changes']['4']['target_after'] = 2
        self.write_turn(wrong)
        with self.assertRaisesRegex(ValueError, 'research projection differs'):
            verify(self.campaign, self.saves)

    def test_save_byte_changes_are_rejected(self):
        path = self.saves / 'TRACE.SAV'
        path.write_bytes(b'asset-free simulated receipt byteS')
        with self.assertRaisesRegex(ValueError, 'Save Game bytes differ'):
            verify(self.campaign, self.saves)


class OriginalCampaignExtractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = (Path(__file__).with_name('state_trace') / 'original-campaign-observations'
                / 'citizen-gaian-farm-turn-070.json')
        cls.record = json.loads(path.read_bytes())

    def test_asset_free_seventy_turn_extract(self):
        validate(self.record)
        self.assertEqual(self.record['completed_turns'], 70)
        self.assertEqual(len(self.record['settled_turns']), 71)
        self.assertEqual(self.record['save_receipts'][-1]['year'], 2171)

    def test_normalized_turn_count_must_match_native_clock(self):
        record = copy.deepcopy(self.record)
        record['completed_turns'] -= 1
        with self.assertRaisesRegex(ValueError, 'native turn sequence has a gap'):
            validate(record)

    def test_normalized_source_is_the_exact_observed_original(self):
        record = copy.deepcopy(self.record)
        record['provenance']['source_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'source provenance differs'):
            validate(record)

    def test_normalized_faction_rows_cannot_omit_a_rival(self):
        record = copy.deepcopy(self.record)
        record['settled_turns'][-1]['all_factions'].pop()
        with self.assertRaisesRegex(ValueError, 'faction roster mismatch'):
            validate(record)

    def test_normalized_actor_requires_observed_tile(self):
        record = copy.deepcopy(self.record)
        record['settled_turns'][-1]['all_factions'][0]['units'][0].pop('tile')
        with self.assertRaisesRegex(ValueError, 'actor ownership or tile mismatch'):
            validate(record)

    def test_normalized_actor_position_matches_source_coordinates(self):
        record = copy.deepcopy(self.record)
        record['settled_turns'][-1]['all_factions'][0]['units'][0]['tile'][0] += 2
        with self.assertRaisesRegex(ValueError, 'actor ownership or tile mismatch'):
            validate(record)

    def test_normalized_neutral_actor_requires_observed_tile(self):
        record = copy.deepcopy(self.record)
        turn = record['settled_turns'][-1]
        row = dict(turn['all_factions'][0]['units'][0], owner=0, runtime_id=999, tile=[0, 0])
        turn['neutral_units'].append(row)
        with self.assertRaisesRegex(ValueError, 'actor ownership or tile mismatch'):
            validate(record)

    def test_normalized_painted_hud_bounds_use_client_pixels(self):
        record = copy.deepcopy(self.record)
        record['settled_turns'][-1]['settled_hud'][0]['bounds'][2] = 1025
        with self.assertRaisesRegex(ValueError, 'HUD bounds outside the viewport'):
            validate(record)

    def test_location_catalogue_exposes_native_actor_viewport_and_camera(self):
        entries = [entry for entry in campaign_locations(Path(__file__).parent, ('rectangle', 'point'))
                   if entry['case'] == 'citizen-gaian-farm-turn-070']
        rover, = [entry for entry in entries if entry['checkpoint'] == 'MY2156' and entry['label'] == 'Recon Rover']
        self.assertEqual((rover['space'], rover['point'], rover['actor']['owner_slot']), (MAP_TILE, [19, 67], 1))
        hud, = [entry for entry in entries if entry['checkpoint'] == 'MY2151' and entry['label'] == 'turn-complete']
        self.assertEqual((hud['space'], hud['viewport_size'], hud['bounds']),
                         (VIEWPORT_SPACE, [1024, 768], [839, 579, 957, 589]))
        camera, = [entry for entry in entries if entry['checkpoint'] == 'campaign-fifty-map'
                   and entry['space'] == CAMERA_PIXEL]
        self.assertEqual(camera['point'], [0, 0])
        self.assertTrue(all(entry['observation_mode'] == 'one-consecutive-original-campaign' for entry in entries))
        for entry in (rover, hud, camera):
            field = self.record
            for part in entry['pointer'].split('/')[1:]:
                field = field[int(part) if isinstance(field, list) else part]
            self.assertEqual(field, entry.get('point', entry.get('bounds')))

    def test_action_cannot_occur_after_the_observed_turn_settles(self):
        record = copy.deepcopy(self.record)
        receipt = record['settled_turns'][-1]['provenance']
        receipt['turn_complete_action']['journal_index'] = receipt['journal_settled_index']
        with self.assertRaisesRegex(ValueError, 'Turn Complete order differs'):
            validate(record)

    def test_save_receipts_must_follow_original_boundary_order(self):
        record = copy.deepcopy(self.record)
        record['save_receipts'][-2:] = reversed(record['save_receipts'][-2:])
        with self.assertRaisesRegex(ValueError, 'Save Game calendar differs'):
            validate(record)

    def test_research_awards_cannot_be_attributed_to_a_different_faction(self):
        record = copy.deepcopy(self.record)
        factions = next(turn['all_factions'] for turn in record['settled_turns'][1:]
                        if turn['all_factions'][1]['settled_activity']['acquired_technology_ids'])
        award = 'acquired_technology_ids'
        hive, other = (factions[index]['settled_activity'] for index in (1, 2))
        other[award].extend(hive[award])
        hive[award] = []
        with self.assertRaisesRegex(ValueError, 'faction activity differs'):
            validate(record)


if __name__ == '__main__':
    unittest.main()
