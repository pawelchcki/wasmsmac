"""Verify the original Classic Commlink, Morgan project and Great Collective transitions."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import ROOT, cities
from test_classic_rival_colony_turn_370_reference import ContinuingReportCadence


class ClassicRivalColonyTurn390Tests(ContinuingReportCadence, unittest.TestCase):
    end_turn = 390
    file = 'RIVALLOG.SAV'
    file_sha256 = '7c28049923174ad7be46b780a49480f7a9b97d48946f1e6c18ac309516eb0a5c'
    expected_minerals = list(range(28,39))

    def test_commlink_status_and_reopens_without_hailing(self):
        report = self.record['pre_advance_commlink']
        for field in ('native_world_preserved', 'native_camera_preserved', 'native_all_city_allocation_preserved',
                      'native_target_tiles_preserved','roster_reopens_pixel_exact','unknown_native_relationship_bits'):
            self.assertTrue(report[field],field)
        self.assertEqual(report['protected_save_count'],38)
        self.assertEqual(report['same_camera']['target_tile_xy'],[67,59])
        rows = report['native_faction_counts']
        self.assertEqual([(r['slot'],r['city_count'],r['actor_count']) for r in rows],
                         [(1,1,8),(2,0,0),(3,5,21),(4,6,26),(5,0,0),(6,26,101),(7,0,0)])
        checks = report['source_checks']
        self.assertEqual(len(checks),5)
        for field in ('allocation_sha256','native_world_sha256','native_tiles_sha256','camera_sha256'):
            self.assertEqual(len({r[field] for r in checks}),1,field)
        stages = [f"pre390-{r['stage']}" for r in checks]
        paint = [self.checkpoints[s]['observed_elements'] for s in stages]
        self.assertEqual([r['commlink_toggle']['list_visible'] for r in paint],[False,True,False,True,False])
        self.assertEqual(paint[1],paint[3])
        self.assertEqual({paint[i]['original_contact_region_sha256'] for i in (0,2,4)},
                         {paint[0]['original_contact_region_sha256']})
        row, = paint[1]['visible_contacts']
        self.assertEqual((row['name']['label'],row['status']['label'],row['native_faction_slot']), ('1. MIRIAM','TRUCE',6))
        self.assertEqual(paint[1]['contact_panel']['bounds'],[886,357,1024,513])
        self.assertEqual(paint[1]['votes']['painted_value'],6)
        self.assertEqual([self.actions[s]['label'] for s in stages[:-1]], ['COMMLINK']*4)
        self.assertEqual([self.actions[s]['input_viewport_point'] for s in stages[:-1]], [[961,540]]*4)
        indexed = [p for p in campaign_locations(ROOT,('rectangle',)) if p['case']==self.case]
        self.assertTrue(any(p['checkpoint']=='pre390-commlink-open' and p['space']==VIEWPORT_SPACE and
                            p['bounds']==[896,474,1017,492] for p in indexed))

    def test_production_notice_and_pending_city_stock(self):
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['view'],notice['reviewed_year'],notice['painted_mission_year']['label']),
                         ('operations-morgan-citizens-defense-force-complete',2488,'MISSION YEAR 2487'))
        pending = notice['checkpoint']
        view = self.checkpoints[pending]['observed_elements']
        self.assertEqual(view['title'],{'label':'OPERATIONS DIRECTOR','bounds':[428,132,592,142]})
        self.assertEqual([r['label'] for r in view['message']],
                         ['MORGAN DISTRIBUTION','BUILDS THE CITIZENS’ DEFENSE','FORCE.'])
        self.assertEqual(self.actions[pending]['bounds'],[182,488,840,508])
        phases = {r['checkpoint']:r for r in self.record['measured_rival_city_phases']['morgan_distribution']}
        before, during, after = [phases[s] for s in ('my2487-advance',pending,notice['settled_checkpoint'])]
        self.assertEqual([(r['city']['tile'],r['city']['project'],r['city']['minerals']) for r in (before,during,after)],
                         [([57,41],-44,464),([57,41],-44,1),([57,41],-34,1)])
        self.assertNotEqual(during['native_world_sha256'],after['native_world_sha256'])

    def test_native_great_collective_ownership_transitions(self):
        changes = self.record['observed_city_ownership_changes']
        self.assertEqual([(x['from_checkpoint'],x['to_checkpoint'],x['to_city']['tile']) for x in changes],
                         [('my2485-advance','my2486-advance',[66,34]),
                          ('my2488-advance','my2488-advance-after-operations-morgan-citizens-defense-force-complete',[66,34])])
        first, second = changes
        self.assertEqual([(r['owner'],r['population'],r['project'],r['minerals'])
                          for r in (first['from_city'],first['to_city'],second['from_city'],second['to_city'])],
                         [(6,4,-6,15),(3,4,203,0),(3,4,-6,16),(6,3,391,0)])
        self.assertEqual(sorted((r['owner'],r['prototype'],r['home']) for r in second['to_site_actors']),
                         [(6,390,13),(6,396,15),(6,396,34)])
        sol = cities(self.turns[2491])[(44,56)]
        self.assertEqual((sol['population'],sol['project'],sol['minerals']),(2,265,77))
        self.assertEqual(self.record['new_rival_sites'],[])

    def test_original_miriam_incoming_default_focus_and_no_confirmation(self):
        first, second = self.record['incoming_channel_checkpoints']
        before, after = [self.checkpoints[s] for s in (first,second)]
        self.assertEqual(before['native_world_sha256'],after['native_world_sha256'])
        views = [point['observed_elements'] for point in (before,after)]
        self.assertIn('SISTER MIRIAM OF THE BELIEVERS ON CHANNEL 4.',views[0]['prompt']['label'])
        self.assertEqual([next(c['label'] for c in point['choices'] if c['selected']) for point in views],
                         ['YES, SWITCH TO MAIN VIEWSCREEN.','NO, CLOSE THE CHANNEL.'])
        self.assertEqual((self.actions[first]['bounds'],self.actions[second]['bounds']),
                         ([183,436,838,456],[183,488,838,508]))
        self.assertEqual(self.actions[second]['to'],'my2489-advance-after-one-line-incoming-communications')
        witness = self.record['original_incoming_default_witness']
        self.assertTrue(witness['same_original_modal_pixels_for_default'])
        self.assertTrue(digest(witness['original_immutable_waiting_frame_sha256']))
        self.assertEqual((witness['original_default_frame_sha256'],witness['original_no_focused_frame_sha256']),
                         (before['frame_sha256'], after['frame_sha256']))


    def test_public_commlink_and_ownership_changes(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        rectangles = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        commlink = [r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE
                    and r['checkpoint'].startswith('pre390-')]
        self.assertEqual(len(commlink), 4)
        for action in commlink:
            control = rectangles[action['control_pointer']]
            self.assertEqual((action['point'], control['bounds']), ([961,540], [896,530,1014,552]))
            self.assertEqual(action['viewport_sha256'], control['viewport_sha256'])
        for checkpoint in ('pre390-commlink-open', 'pre390-commlink-reopened'):
            contacts = [r for r in rectangles.values() if r['checkpoint'] == checkpoint
                        and 'observed_contact_faction_slot' in r]
            self.assertEqual({r['observed_contact_faction_slot'] for r in contacts}, {6})
            self.assertTrue(any(r['label'] == 'TRUCE' for r in contacts))
            self.assertEqual(len(contacts), 3)
            for contact in contacts:
                self.assertEqual(contact['related_native_faction'], {
                    'source': contact['source'], 'pointer': '/pre_advance_commlink/native_faction_counts/5',
                    'source_receipt_sha256': self.checkpoints[checkpoint]['native_world_sha256'],
                })
        self.assertEqual(sum('related_native_faction' in r for r in rows), 6)
        changes = [r for r in rows if r['space'] == MAP_TILE and
                   r['pointer'].startswith('/observed_city_ownership_changes/')]
        bases = [r for r in changes if r['actor']['kind'] == 'base']
        self.assertEqual([(r['point'],r['actor']['owner_slot']) for r in bases],
                         [([66,34],owner) for owner in (6,3,3,6)])
        recapture = [r for r in changes if r['pointer'].startswith('/observed_city_ownership_changes/1/to_site_actors/')]
        self.assertEqual(sorted(r['home_base_id'] for r in recapture), [13,15,34])
