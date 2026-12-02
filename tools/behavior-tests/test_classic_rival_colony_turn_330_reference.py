"""Verify original Classic Gaia's Landing support and real upkeep transitions."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT


class ClassicRivalColonyTurn330Tests(CadenceSlice, unittest.TestCase):
    end_turn = 330
    file = 'RIVALELM.SAV'
    file_sha256 = '367db0e5885a62bc56f792f10ce6bc9225cc201b8ca3159425d35912e20fd69e'
    expected_minerals = [19]*11
    first_actor = 2307

    def test_read_only_support_roster_and_resource_values(self):
        survey = self.record['pre_advance_city_readback']
        self.assertTrue(survey['same_original_process'])
        self.assertTrue(survey['opening_and_final_camera_equal'])
        self.assertEqual(survey['protected_saves'],self.parent['original_save_receipts'][0]['prior_saves_preserved']|
                         {self.parent['original_save_receipts'][0]['file']:self.parent['original_save_receipts'][0]['sha256']})
        self.assertEqual(survey['native_world_sha256'],self.parent['original_save_receipts'][0]['before_native_sha256'])
        self.assertEqual(survey['original_manual_sha256'],'21d2e5f602ecce969456b0281c017686772002d219d1648ba1b66ffcda640ec8')
        homed = survey['native_homed_units']
        self.assertEqual([u['prototype'] for u in homed],[1,0,0,64,64,68,68])
        self.assertTrue(all(u['owner']==1 and u['home']==0 for u in homed))
        self.assertEqual([(a['tile'],a['order'],a['spent']) for a in homed[-2:]], [([67,59],4,0),([68,58],7,0)])
        self.assertEqual(survey['native_city']['minerals'],19)
        self.assertEqual((survey['painted_support_entries'],survey['painted_support_mineral_markers']),(7,5))
        label = 'my2421-city-readback-'
        points = [self.checkpoints[label+x] for x in ('map','city-resource','city-support','city-resource-restored',
                                                      'map-returned','map-restore-context','map-camera-restored')]
        self.assertEqual({p['native_world_sha256'] for p in points},{survey['native_world_sha256']})
        self.assertEqual(len({p['native_tiles_sha256'] for p in points}),1)
        before, resource, support, again, returned, context, final = [p['observed_elements'] for p in points]
        self.assertEqual([resource['selected_tab'],support['selected_tab'],again['selected_tab']],['RESOURCE','SUPPORT','RESOURCE'])
        self.assertEqual(resource['forces_supported'],support['forces_supported'])
        self.assertEqual(resource['resources'],support['resources'])
        self.assertEqual([r['display_slot'] for r in support['forces_supported']['rows'] if r['mineral_marker']],[2,3,4,5,6])
        self.assertEqual([(r['intake_consumption']['label'],r['net']['label']) for r in resource['resources']],
                         [('013−014','−001'),('007−005','+002'),('004−000','+004')])
        self.assertEqual(resource['production']['project']['label'],'ROVER FORMERS')
        self.assertEqual(resource['production']['estimate']['label'],'TURNS: 16')
        self.assertEqual(len(resource['production']['queue_rows']),8)
        self.assertEqual([r['label'] for r in resource['base_facilities']['rows']],
                         ['HEADQUARTERS',"CHILDREN'S CRECHE",'RECYCLING TANKS','RECREATION COMMONS','COMMAND CENTER'])
        self.assertEqual(before['native_camera'],final['native_camera'])
        self.assertEqual(returned['native_camera']['target_tile_xy'],[67,57])
        self.assertEqual(final['native_camera']['target_tile_xy'],[67,59])
        self.assertEqual(survey['opening_unit_hud']['selected_unit']['label'],'SCOUTPATROL')
        self.assertEqual(survey['restored_view_unit_hud']['selected_unit']['label'],'ROVERFORMERS')
        self.assertEqual(self.actions[points[-2]['checkpoint']]['bounds'],context['rows'][0]['bounds'])
        index = [r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==points[2]['checkpoint'] and
                            r['bounds']==support['forces_supported']['rows'][2]['mineral_marker']['bounds'] for r in index))

    def test_authentic_starvation_focus_and_command_nexus_build(self):
        starving = self.record['gaia_starvation_phases']
        self.assertEqual([r['year'] for r in starving],[2422,2423])
        for row, counts in zip(starving,((7,6),(6,5)),strict=True):
            clock = [self.checkpoints[r] for r in (row['focus_checkpoint'],row['pending_checkpoint'])]
            self.assertEqual(clock[0]['native_world_sha256'],clock[1]['native_world_sha256'])
            selected = [[o['label'] for o in p['observed_elements']['choices'] if o['selected']] for p in clock]
            self.assertEqual(selected,[['ZOOM TO BASE CONTROL'],['PROCEED']])
            self.assertEqual(self.actions[row['focus_checkpoint']]['bounds'],[183,442,838,462])
            self.assertEqual(self.actions[row['pending_checkpoint']]['bounds'],[514,472,838,492])
            for phase, population in zip(('pending','settled'),counts,strict=True):
                values = row[phase]
                self.assertEqual((values['city']['population'],values['city']['project'],values['city']['minerals']), (population,68,19))
                self.assertEqual([(a['tile'],a['order']) for a in values['gaian_rover_formers']], [([67,59],4),([68,58],7)])
        outcome = self.record['observed_command_nexus_build']
        phases = outcome['measured_city_phases']
        self.assertEqual([(p['city']['tile'],p['city']['project'],p['city']['minerals']) for p in phases],
                         [([78,60],-40,238),([78,60],-40,3),([78,60],390,3),([78,60],390,8)])
        stage = outcome['painted_build_checkpoint']
        notice = self.checkpoints[stage]['observed_elements']
        self.assertTrue(any('THE HAND OF GOD (BELIEVING) BUILDS THE COMMAND NEXUS' in line['label'] for line in notice['message']))
        self.assertEqual(notice['painted_mission_year']['label'],'MISSION YEAR 2427')
        self.assertEqual(self.actions[stage]['bounds'],[182,488,840,508])
        self.assertEqual(self.actions[stage]['to'],phases[2]['checkpoint'])
        self.assertEqual([x['view'] for x in self.record['original_informational_notices']],
                         ['planetologist-flare-announcement','operations-command-nexus-built','planetologist-perihelion'])

    def test_morgan_interstellar_present_only_before_my2430_settlement(self):
        pending, settled, saved_year = self.record['morgan_site_phases']
        self.assertEqual(pending['checkpoint'],'my2430-advance')
        (site,) = pending['cities_here']
        self.assertEqual((site['tile'],site['name'],site['owner'],site['project'],site['minerals']),
                         ([49,45],'Morgan Interstellar',4,260,15))
        self.assertEqual(settled['cities_here'],[])
        self.assertEqual(saved_year['cities_here'],[])
