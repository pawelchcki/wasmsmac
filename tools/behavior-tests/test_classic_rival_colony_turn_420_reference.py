"""Verify the protected original Classic T410 cold Load and distinct T420 trajectory."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS, cities
from test_classic_rival_colony_turn_410_reference import ContinuingRoverBirthCadence
from ui.classic_menu_locations_original import CLASSIC_SHA256


class ClassicRivalColonyTurn420Tests(ContinuingRoverBirthCadence, unittest.TestCase):
    end_turn = 420
    file = 'RIVALOAK.SAV'
    file_sha256 = '1044601468c87431d166b60158d3563f74c646263f124a04abcaec3f4c6fa02d'
    expected_minerals = [0]*11

    def test_exact_native_source_and_same_live_process(self):
        handoff=self.record['source_load_handoff']
        self.assertEqual(self.record['epoch'],'fresh-original-load')
        self.assertFalse(handoff['same_process_as_continuous_source'])
        self.assertEqual(handoff['source_save_sha256'],self.parent['original_save_receipts'][0]['sha256'])
        self.assertEqual(handoff['source_world_sha256'],self.parent['original_save_receipts'][0]['before_native_sha256'])
        self.assertEqual(handoff['embedded_path_offset_bytes'],457)
        for field in ('embedded_dest_absent_before_shadow','embedded_parent_resolves_to_new_private_game',
                      'owner_private_directory','different_source_destination_inode','all_41_cadence_copies_verified_in_new_game'):
            self.assertTrue(handoff[field],field)
        self.assertEqual(self.record['provenance']['executable_sha256'],CLASSIC_SHA256)
        self.assertEqual(self.record['provenance']['viewport'],[1024,768])
        self.assertTrue(digest(self.record['provenance']['independent_final_live_readback_sha256']))
        for field in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(self.turns[2511][field],self.parent['settled_turns'][-1][field])
        self.assertEqual(self.turns[2511]['provenance']['native_world_sha256'],handoff['source_world_sha256'])
        self.assertEqual(self.turns[2511]['checkpoint'],handoff['original_loaded_checkpoint'])

    def test_real_original_load_geometry(self):
        order=['reload-title','reload-selector','reload-confirm-year','my2511-reloaded-map']
        self.assertEqual([self.actions[p]['to'] for p in order[:-1]],order[1:])
        self.assertEqual([self.actions[p]['bounds'] for p in order[:-1]],
                         [[684,494,971,528],[373,511,519,531],[206,468,508,488]])
        selector=self.checkpoints[order[1]]['observed_elements']
        self.assertEqual([r['label'] for r in selector['rows'] if r['selected']],['RIVALNET.SAV'])
        self.assertEqual(selector['filename_field']['label'],'RIVALNET.SAV')
        confirmation=self.checkpoints[order[2]]['observed_elements']
        self.assertEqual(confirmation['mission_year']['label'],'MISSION YEAR 2511')
        indexed=[r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==order[1] and r['bounds']==[373,511,519,531]
                            for r in indexed))

    def test_compares_prior_strict_worlds_and_preserves_pending_scope(self):
        stopped=read_json(RECORDS/'classic-rival-colony-cadence-stop-turn-417.json')
        proof=self.record['continuous_original_comparison']
        self.assertEqual(proof['first_strict_native_divergence_year'],2512)
        self.assertFalse(proof['morgan_urgent_popup_observed_in_fresh_run'])
        rows=proof['strict_year_comparisons']
        self.assertEqual([r['year'] for r in rows],list(range(2511,2519)))
        self.assertEqual([r['native_record_match'] for r in rows],[True]+[False]*7)
        self.assertEqual(rows[1]['differing_fields'],['tile_sample_sha256','units'])
        self.assertEqual((rows[-1]['continuous_city_and_actor_count'],rows[-1]['fresh_city_and_actor_count']),([39,192],[39,179]))
        for original,row in zip(stopped['settled_turns'],rows,strict=True):
            self.assertEqual(row['continuous_native_world_sha256'],original['provenance']['native_world_sha256'])
            self.assertEqual(row['fresh_native_world_sha256'],self.turns[row['year']]['provenance']['native_world_sha256'])
        self.assertEqual(proof['continuous_stopped_pending_sha256'],stopped['pending_morgan_urgent_message']['native_world_sha256'])
        new=self.turns[2519]
        self.assertEqual(proof['fresh_settled_checkpoint_in_same_year'],new['checkpoint'])
        self.assertEqual(proof['fresh_settled_native_sha256'],new['provenance']['native_world_sha256'])
        self.assertNotEqual(proof['fresh_settled_native_sha256'],proof['continuous_stopped_pending_sha256'])
        self.assertEqual(self.checkpoints[new['checkpoint']]['observed_elements']['view'],'map')

    def test_fresh_rival_growth_and_gaian_actors_at_t420(self):
        data=self.record['measured_rival_city_phases']
        belly={r['year']:r['city'] for r in data['belly_of_the_whale']}
        self.assertEqual([(belly[y]['owner'],belly[y]['population'],belly[y]['project'],belly[y]['minerals'])
                          for y in (2511,2517,2521)],[(6,1,403,5),(6,2,403,23),(6,2,403,35)])
        society=data['society_grid'][-1]['city']
        self.assertEqual((society['tile'],society['owner'],society['project'],society['minerals']),([2,42],6,-43,125))
        last=self.turns[2521]
        self.assertEqual(len(cities(last)),39)
        self.assertEqual(sum(len(x['units']) for x in last['all_factions'])+len(last['neutral_units']),178)
        self.assertEqual(self.record['new_rival_sites'],[])
        self.assertEqual(self.record['original_informational_notices'],[])
        self.assertEqual(sorted((r['tile'],r['order'],r['home']) for r in self.record['rover_formers_native_samples'][-1]['gaian_rover_formers']),
                         [([67,57],0,0),([67,59],4,0),([68,58],7,0)])


    def test_public_original_load_and_stalled_inputs_have_distinct_sources(self):
        stopped_case = 'classic-rival-colony-cadence-stop-turn-417'
        points = [r for r in campaign_locations(ROOT, ('point',)) if r['case'] in (self.case, stopped_case)
                  and r['space'] == VIEWPORT_SPACE and 'control_pointer' in r]
        load = [r for r in points if r['case'] == self.case and r['checkpoint'].startswith('reload-')]
        self.assertEqual([r['point'] for r in load], [[827,511],[446,521],[357,478]])
        self.assertEqual({r['original_epoch'] for r in load}, {'fresh-original-load'})
        handoff = self.record['source_load_handoff']
        self.assertEqual({r['original_source_save_sha256'] for r in load}, {handoff['source_save_sha256']})
        self.assertEqual({r['original_load_preamble_sha256'] for r in load}, {handoff['load_preamble_sha256']})
        stalled = [r for r in points if r['case'] == stopped_case and r['checkpoint'].startswith('my2519-')]
        self.assertEqual([(r['checkpoint'], r['point']) for r in stalled],
                         [('my2519-advance',[511,469]),('my2519-verified-original-client-focus',[511,469])])
        self.assertEqual(len({r['source'] for r in load + stalled}), 2)
