"""Verify the observed extension of the original Gaian campaign."""

from pathlib import Path
import unittest

from original_locations import campaign_locations
from state_trace.original_campaign_extract import read, validate


ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
CASE = 'citizen-gaian-farm-turn-280'


class OriginalCampaignExtendedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extended = read(RECORDS / f'{CASE}.json')

    def test_calendar_preserves_the_original_first_seventy_completed_turns(self):
        baseline = read(RECORDS / 'citizen-gaian-farm-turn-070.json')
        validate(self.extended)
        self.assertEqual(self.extended['completed_turns'], 280)
        self.assertEqual(len(self.extended['settled_turns']), 281)
        self.assertEqual(self.extended['settled_turns'][:71], baseline['settled_turns'])
        self.assertEqual(self.extended['save_receipts'][:8], baseline['save_receipts'])
        self.assertEqual(len(self.extended['save_receipts']), 29)
        self.assertEqual(self.extended['save_receipts'][-1]['sha256'],
                         '91cb3e60b601564d783cc3eee091924a3134f6293201df036c2ff00dec06aa69')
        self.assertEqual(self.extended['provenance']['session_receipt_sha256'],
                         baseline['provenance']['session_receipt_sha256'])

    def test_believer_settled_city_project_and_specialist_checkpoints(self):
        expected = [(-17, 6, 1, [1], 27), (-24, 7, 0, [], 27), (-17, 6, 1, [1], 34),
                    (-24, 7, 0, [], 34), (-17, 6, 1, [1], 41)]
        for turn, observed in zip(self.extended['settled_turns'][-5:], expected, strict=True):
            believers = turn['all_factions'][5]
            self.assertEqual((believers['id'], believers['faction_filename']), (6, 'BELIEVE'))
            city, = [row for row in believers['cities'] if row['runtime_id'] == 5]
            self.assertEqual((city['owner'], city['tile'], city['population']), (6, [9, 13], 7))
            self.assertEqual(tuple(city[k] for k in ('project_id', 'workers', 'specialists', 'doctor_codes',
                                                    'raw_minerals')), observed)

    def test_original_late_campaign_city_and_hud_have_distinct_locations(self):
        entries = [r for r in campaign_locations(ROOT, ('rectangle', 'point'))
                   if r['case'] == CASE and r['checkpoint'] == 'MY2381']
        units = [r for r in entries if r.get('actor', {}).get('kind') == 'unit']
        bases = [r for r in entries if r.get('actor', {}).get('kind') == 'base']
        self.assertEqual((len(units), len(bases)), (47, 8))
        city, = [r for r in bases if r['actor']['native_slot'] == 5]
        self.assertEqual((city['actor']['owner_slot'], city['space'], city['point']),
                         (6, 'original-map-tile', [9, 13]))
        viewport = [r for r in entries if r['kind'] == 'rectangle']
        self.assertEqual(len(viewport), 2)
        self.assertTrue(all(r['space'] == 'viewport-pixels-top-left' and r['viewport_size'] == [1024, 768]
                            for r in viewport))

    def test_separate_original_reload_restores_the_persisted_world_and_measures_controls(self):
        directory = ROOT / 'state_trace' / 'original-campaign-reload-observations'
        reload = read(directory / 'citizen-gaian-farm-reload-280.json')
        final = self.extended['settled_turns'][-1]
        self.assertEqual((reload['fresh_native_turn'], reload['native_turn'], reload['year']), (1, 281, 2381))
        self.assertTrue(reload['fresh_process'])
        self.assertEqual(reload['save_sha256'], self.extended['save_receipts'][-1]['sha256'])
        self.assertEqual(reload['provenance']['primary_checkpoint_sha256'], final['provenance']['checkpoint_sha256'])
        self.assertTrue(all(reload['exact_native_fields'].values()))
        self.assertEqual(reload['exact_extended_fields'], {'queues': True, 'prototype_registry': True,
                         'world_tiles': True, 'entity_locations': True, 'all_faction_diplomacy': False})
        self.assertEqual({key for key, equal in reload['exact_diplomacy_fields'].items() if not equal}, {'peer_slot'})
        self.assertEqual(reload['dialog_peer_slot_before_after'], [7, 0])
        self.assertEqual(reload['original_summary_year'], 'MISSION YEAR 2381')
        controls = [r for r in campaign_locations(ROOT, ('rectangle',))
                    if r['case'] == 'citizen-gaian-farm-reload-280']
        self.assertEqual(len(controls), 8)
        self.assertEqual([r['bounds'] for r in controls if r['label'] == 'OK'],
                         [[364, 502, 510, 522], [427, 508, 446, 518], [206, 459, 508, 479], [347, 463, 366, 475]])
        self.assertTrue(all(r['observation_mode'] == 'fresh-save-replay' and r['viewport_size'] == [1024, 768]
                            for r in controls))
