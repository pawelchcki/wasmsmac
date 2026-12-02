"""Verify original Classic turn-220 Rover Formers continuity and upkeep transitions."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn220Tests(CadenceSlice,unittest.TestCase):
    end_turn=220
    file='RIVALPUP.SAV'
    file_sha256='372928e97c3bf77a6f42f22c2984ab7024d4d637df25e34192517055d826d309'
    expected_minerals=[4,5,6,7,8,9,10,11,11,11,11]
    first_actor=2307

    def test_existing_rover_and_repeated_project_survive(self):
        self.assertIsNone(self.record['first_sampled_gaian_design68'])
        for row in self.record['rover_formers_native_samples']:
            with self.subTest(year=row['year']):
                city=row['city']
                self.assertEqual((city['project'],city['project_design'],city['waiting']), (68,'Rover Formers',[]))
                unit,=row['gaian_rover_formers']
                self.assertEqual((unit['prototype'],unit['owner'],unit['home'],unit['tile'],unit['order'],unit['spent']),
                                 (68,1,0,[67,57],0,0))
        self.assertEqual(self.record['entering_gaian_design68'][0]['runtime_id'],86)
        self.assertEqual(self.record['rover_formers_native_samples'][-1]['gaian_rover_formers'][0]['runtime_id'],70)

    def test_starvation_and_homed_scout_automatic_support_removal(self):
        starve, support=self.record['gaia_upkeep_notice_phases']
        for stage,year,view,before_pop,after_pop,after_scout_homes in (
                (starve,2319,'psych-chaplain-gaia-starvation',6,5,[-1,0]),
                (support,2320,'operations-gaia-support-disband',5,5,[-1])):
            self.assertEqual((stage['year'],stage['view']),(year,view))
            before,after=stage['native_samples']
            self.assertEqual([x['phase'] for x in (before,after)],['pending','settled'])
            for sample,pop,homes in ((before,before_pop,[-1,0]),(after,after_pop,after_scout_homes)):
                c=sample['city']
                self.assertEqual((c['population'],c['project'],c['minerals'],c['tile']),(pop,68,11,[67,57]))
                self.assertEqual(sorted(row['home'] for row in sample['Gaian_scout_patrols']),homes)
                (retained,)=sample['gaian_rover_formers']
                self.assertEqual((retained['prototype'],retained['home'],retained['tile']),(68,0,[67,57]))
            first=f'my{year}-'+('starvation' if year==2319 else 'support-disband')+'-default'
            initial,chosen=self.checkpoints[first],self.checkpoints[before['checkpoint']]
            self.assertEqual(initial['native_world_sha256'],chosen['native_world_sha256'])
            for point,selected in ((initial,'ZOOM TO BASE CONTROL'),(chosen,'PROCEED')):
                self.assertEqual([o['label'] for o in point['observed_elements']['choices'] if o['selected']],[selected])
            self.assertEqual((self.actions[first]['bounds'],self.actions[first]['to']),([183,442,838,462],before['checkpoint']))
            self.assertEqual((self.actions[before['checkpoint']]['bounds'],self.actions[before['checkpoint']]['to']),
                             ([514,472,838,492],after['checkpoint']))
        caption=self.checkpoints['my2320-advance']['observed_elements']['message']
        self.assertTrue(any('THE UNIT HAS BEEN DISBANDED' in row['label'] for row in caption))

    def test_sunspots_and_actual_rival_queue_progress(self):
        phase='my2316-advance'
        notice=self.checkpoints[phase]['observed_elements']
        self.assertEqual(notice['view'],'operations-sunspot-notice')
        self.assertTrue(any('DIPLOMATIC COMMLINKS MAY BE DISABLED FOR UP TO 20 TURNS' in r['label'] for r in notice['message']))
        self.assertEqual(self.actions[phase]['bounds'],[182,422,840,442])
        index=[row for row in campaign_locations(ROOT,('rectangle',)) if row['case']==self.case]
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row['checkpoint']==phase and
                            row['bounds']==self.actions[phase]['bounds'] for row in index))
        (site,)=self.record['new_rival_sites']
        self.assertEqual((site['year'],site['site']['name'],site['site']['tile'],site['site']['owner']),
                         (2315,'He Walked on Water',[73,45],6))
        first=cities(self.turns[2315])[(73,45)]
        last=cities(self.turns[2321])[(73,45)]
        self.assertEqual((first['project'],first['project_design'],first['minerals']),(391,'Plasma Garrison',10))
        self.assertEqual((last['project'],last['project_design'],last['minerals']),(3,'Transport Foil',1))
