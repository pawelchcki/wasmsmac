"""Verify first original Classic Rover Formers production and actual status inspection."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn210Tests(CadenceSlice,unittest.TestCase):
    end_turn=210
    file='RIVALORC.SAV'
    file_sha256='0b2bbd4f89071730b65993fa5e421a3bbbbb4590518d83f221d51091599d7492'
    expected_minerals=[40,41,42,44,46,48,0,1,2,3,4]
    first_actor=2307

    def test_first_native_design68_and_actual_original_production_notice(self):
        previous,first=self.record['first_design68_observed_boundary']
        self.assertEqual((previous['checkpoint'],previous['view'],previous['city']['minerals']),
                         ('my2306-yes-focused','turn-warning',48))
        self.assertEqual(previous['gaian_rover_formers'],[])
        self.assertEqual((first['checkpoint'],first['view'],first['city']['minerals']),('my2307-advance','map',0))
        self.assertEqual(self.actions[previous['checkpoint']]['to'],first['checkpoint'])
        for state in (previous,first):
            self.assertEqual(state['city']['project'],68)
            self.assertEqual(state['city']['waiting'],[])
            self.assertEqual(state['native_world_sha256'],self.checkpoints[state['checkpoint']]['native_world_sha256'])
        born,=first['gaian_rover_formers']
        self.assertEqual((born['runtime_id'],born['owner'],born['prototype'],born['home'],born['tile'],born['spent'],born['order']),
                         (96,1,68,0,[67,57],0,0))
        self.assertEqual(born['prototype_name'],'Rover Formers')
        self.assertEqual(self.record['first_sampled_gaian_design68']['year'],2307)
        self.assertEqual(self.record['entering_gaian_design68'],[])
        geo=self.checkpoints[first['checkpoint']]['observed_elements']
        self.assertEqual(geo['production_notice'],{'label':"GAIA'S LANDING BUILDS ROVER FORMERS.",'bounds':[294,589,500,599]})
        self.assertEqual(geo['production_notice_marker']['bounds'],[273,587,289,599])
        index=[row for row in campaign_locations(ROOT,('point','rectangle')) if row['case']==self.case]
        self.assertTrue(any(row['space']==MAP_TILE and row['checkpoint']=='MY2307' and row['point']==[67,57] and
                            row['actor']['native_slot']==96 and row['actor']['prototype_name']=='Rover Formers' for row in index))
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row['checkpoint']=='my2307-advance' and
                            row['bounds']==[294,589,500,599] for row in index))

    def test_original_workshop_activity_selected_actor_and_source_preservation(self):
        stage='my2311-post-save-'
        inspection=self.record['post_save_workshop']
        save=self.record['original_save_receipts'][0]
        self.assertEqual(inspection['native_world_sha256'],save['before_native_sha256'])
        self.assertEqual(inspection['selection_restored'],'Scout Patrol')
        self.assertEqual(inspection['protected_saves'],save['prior_saves_preserved']|{save['file']:save['sha256']})
        self.assertEqual((inspection['checkpoints'],inspection['inputs']), (6,5))
        self.assertEqual(inspection['native_original_design']['id'],68)
        actor=inspection['native_original_actor']
        self.assertEqual((actor['runtime_id'],actor['prototype'],actor['home'],actor['tile']), (86,68,0,[67,57]))
        workshop=self.checkpoints[stage+'workshop-rover-selected']['observed_elements']
        status={row['id']:row['label'] for row in workshop['elements']}
        self.assertEqual((status['design'],status['prototype'],status['cost']),('ROVER FORMERS','PROTOTYPE COMPLETE','COST: 50'))
        self.assertEqual(workshop['activity_counts']['active']['label'],'1 ACTIVE')
        self.assertEqual(workshop['activity_counts']['in_production']['label'],'1 IN PRODUCTION')
        unit=self.checkpoints[stage+'map-actor-selected']['observed_elements']
        self.assertEqual((unit['selected_actor_label']['label'],unit['selected_home_label']['label'],
                         unit['selected_moves_label']['label'],unit['selected_order_label']['label']),
                         ('ROVER FORMERS',"GAIA'S LANDING",'MOVES: 2','NO ORDERS'))
        for suffix, bounds in (('workshop-entry',[315,706,385,756]),('workshop-rover-selected',[243,515,348,535]),
                               ('map-return',[369,717,398,740]),('map-actor-selected',[702,712,713,733])):
            self.assertEqual(self.actions[stage+suffix]['bounds'],bounds)
        for key,row in self.checkpoints.items():
            if key.startswith(stage):
                self.assertEqual(row['native_world_sha256'],save['before_native_sha256'])

    def test_actual_spartan_elimination_and_last_base_transfer(self):
        actual=self.checkpoints['my2311-advance']['observed_elements']
        self.assertEqual(actual['view'],'security-chief-spartans-eradicated')
        self.assertTrue(any('THE BELIEVERS HAVE ERADICATED THE SPARTANS' in row['label'] for row in actual['message']))
        self.assertEqual(self.actions['my2311-advance']['bounds'],[182,422,840,442])
        phases=self.record['spartan_elimination_native_phases']
        self.assertEqual([len(x['spartan_actors']) for x in phases],[1,0,0])
        self.assertEqual([(x['city']['tile'],x['city']['owner'],x['city']['population'],x['city']['project'],x['city']['minerals'])
                          for x in phases],[([16,62],5,4,324,3),([16,62],6,3,391,0),([16,62],6,3,391,0)])
        self.assertEqual(cities(self.turns[2302])[(11,65)]['owner'],6)
        self.assertEqual(self.turns[2311]['all_factions'][4],{'slot':5,'units':[],'cities':[]})
