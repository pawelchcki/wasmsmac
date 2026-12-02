"""Verify original Classic continuation after two home-0 Rover Formers coexist."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, cities
from test_classic_rival_colony_turn_290_reference import FarmCarryForward


class ClassicRivalColonyTurn300Tests(FarmCarryForward, unittest.TestCase):
    end_turn = 300
    file = 'RIVALBAY.SAV'
    file_sha256 = '56cc7227ea3f337ccb2180bc0f127b90045f9fab9e4462d63d8e2ec81df48038'
    expected_minerals = [0]*11

    def test_both_original_homed_workers_persist(self):
        for row in self.record['rover_formers_native_samples']:
            with self.subTest(year=row['year']):
                self.assertEqual([(r['tile'],r['home'],r['order'],r['spent']) for r in row['gaian_rover_formers']],
                                 [([67,59],0,4,0),([67,57],0,0,0)])
        self.assertEqual([r['runtime_id'] for r in self.record['rover_formers_native_samples'][-1]['gaian_rover_formers']],
                         [25,107])

    def test_actual_incoming_focus_and_morgan_mines_progress(self):
        initial, focused = self.record['incoming_channel_checkpoints']
        stages = [self.checkpoints[s] for s in (initial,focused)]
        self.assertEqual(stages[0]['native_world_sha256'],stages[1]['native_world_sha256'])
        for branch,chosen in zip(stages,('YES, SWITCH TO MAIN VIEWSCREEN.','NO, CLOSE THE CHANNEL.'),strict=True):
            frame = branch['observed_elements']
            self.assertIn('SISTER MIRIAM OF THE BELIEVERS ON CHANNEL 10.',frame['prompt']['label'])
            self.assertEqual(frame['painted_mission_year']['label'],'MISSION YEAR 2392')
            self.assertEqual([c['label'] for c in frame['choices'] if c['selected']],[chosen])
        self.assertEqual(self.actions[initial]['bounds'],[183,436,838,456])
        self.assertEqual(self.actions[focused]['bounds'],[183,488,838,508])
        point, = self.record['new_rival_sites']
        site = point['site']
        self.assertEqual((point['year'],site['name'],site['owner'],site['population'],site['project'],site['minerals']),
                         (2396,'Morgan Mines',4,1,260,0))
        self.assertEqual(site['tile'],[44,56])
        self.assertNotIn((44,56),cities(self.turns[2395]))
        trace = [cities(self.turns[year])[(44,56)] for year in range(2396,2402)]
        self.assertEqual([c['project'] for c in trace],[260]*6)
        self.assertEqual([c['minerals'] for c in trace],[0,8,16,23,29,33])
        final = self.turns[2401]
        self.assertEqual(len(cities(final)),37)
        self.assertEqual(sum(len(x['units']) for x in final['all_factions'])+len(final['neutral_units']),140)
        indexed = [r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==focused and r['bounds']==[183,488,838,508]
                            for r in indexed))
