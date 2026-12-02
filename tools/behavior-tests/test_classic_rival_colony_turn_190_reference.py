"""Verify original Classic turn-190 production, research and two incoming call surfaces."""

import unittest

from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities
from original_locations import VIEWPORT_SPACE, campaign_locations


class ClassicRivalColonyTurn190Tests(CadenceSlice,unittest.TestCase):
    end_turn=190
    file='RIVALHOG.SAV'
    file_sha256='106c61df3e7267da91cb455d0decf3e4cb2cbdc67ee7fa3a5119fab2bcbf2391'
    expected_minerals=list(range(20,31))
    first_actor=None

    def test_original_research_award_and_climate_notice(self):
        award='my2283-advance'
        self.assertEqual(self.checkpoints[award]['observed_elements']['technology']['label'],'ECOLOGICAL ENGINEERING')
        self.assertEqual(self.actions[award]['bounds'],[252,649,772,669])
        climate='my2290-advance'
        view=self.checkpoints[climate]['observed_elements']
        self.assertEqual(view['view'],'planetologist-hercules-receded')
        self.assertTrue(any('HERCULES HAS RECEDED FROM PERIHELION' in line['label'] for line in view['message']))
        self.assertEqual(self.actions[climate]['bounds'],[182,422,840,442])

    def test_separate_believer_single_line_and_spartan_wrapped_incoming_calls(self):
        checkpoints=self.record['incoming_channel_checkpoints']
        self.assertEqual(checkpoints,['my2286-one-line-incoming-default','my2286-advance','my2287-advance',
                                      'my2287-communications-no-focused'])
        for start,end,year,leader,layout in (
            (*checkpoints[:2],2286,'SISTER MIRIAM OF THE BELIEVERS','one-line-incoming-communications'),
            (*checkpoints[2:],2287,'COLONEL SANTIAGO OF THE SPARTANS','incoming-communications'),
        ):
            a,b=(self.checkpoints[id] for id in (start,end))
            self.assertEqual(a['native_world_sha256'],b['native_world_sha256'])
            for point,selected in ((a,'YES, SWITCH TO MAIN VIEWSCREEN.'),(b,'NO, CLOSE THE CHANNEL.')):
                observed=point['observed_elements']
                self.assertEqual(observed['view'],layout)
                self.assertIn(f'{leader} ON CHANNEL 6',observed['prompt']['label'])
                self.assertEqual(observed['painted_mission_year']['label'],f'MISSION YEAR {year-1}')
                self.assertEqual([row['label'] for row in observed['choices'] if row['selected']],[selected])
            self.assertEqual(self.actions[start]['bounds'],[183,436,838,456])
            self.assertEqual(self.actions[start]['to'],end)
            self.assertEqual(self.actions[end]['bounds'],[183,488,838,508])
        self.assertNotIn('prompt_continuation',self.checkpoints[checkpoints[0]]['observed_elements'])
        self.assertEqual(self.checkpoints[checkpoints[2]]['observed_elements']['prompt_continuation']['label'],'THROUGH?')
        indexed=[row for row in campaign_locations(ROOT,('rectangle',)) if row['case']==self.case]
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row['checkpoint']==checkpoints[0] and
                            row['bounds']==[183,436,838,456] for row in indexed))

    def test_previous_rival_city_production_and_growth(self):
        self.assertEqual(self.record['new_rival_sites'],[])
        zarya, fire = (45,9),(24,44)
        for pos,year,project,stock,pop in ((zarya,2281,192,22,1),(zarya,2282,201,0,1),(zarya,2291,201,2,2),
                                            (fire,2281,395,11,1),(fire,2282,395,13,2),(fire,2291,391,17,2)):
            city=cities(self.turns[year])[pos]
            self.assertEqual((city['project'],city['minerals'],city['population']),(project,stock,pop))
