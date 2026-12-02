"""Verify original Classic rival project authorization and citizen-order continuity."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, cities
from test_classic_rival_colony_turn_350_reference import CitizenCadenceSlice


class ClassicRivalColonyTurn360Tests(CitizenCadenceSlice, unittest.TestCase):
    end_turn = 360
    file = 'RIVALHAZ.SAV'
    file_sha256 = '354054c7cd04d9fecc98b3ad0e922a09e3b7369a6c8d8747304d1c0faea45209'
    expected_minerals = [19]*11

    def test_authentic_breakthrough_and_citizens_defense_force_authorization(self):
        award = self.checkpoints['my2458-advance']['observed_elements']
        self.assertEqual(award['technology'],{'label':'INTELLECTUAL INTEGRITY','bounds':[365,136,662,175]})
        self.assertEqual(self.actions['my2458-advance']['bounds'],[252,649,772,669])
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['view'],notice['reviewed_year'],notice['painted_mission_year']['label']),
                         ('netflash-morgan-citizens-defense-force',2459,'MISSION YEAR 2458'))
        frame = self.checkpoints[notice['checkpoint']]['observed_elements']
        self.assertTrue(any('CEO MORGAN OF THE MORGANITES HAS AUTHORIZED' in line['label'] for line in frame['message']))
        self.assertTrue(any('DEFENSE FORCE' in line['label'] for line in frame['message']))
        self.assertEqual(self.actions[notice['checkpoint']]['bounds'],[182,422,840,442])
        phases = self.record['measured_rival_city_phases']['morgan_distribution']
        self.assertEqual([(p['city']['tile'],p['city']['project'],p['city']['minerals']) for p in phases],
                         [([57,41],-29,97),([57,41],-44,3),([57,41],-44,3),([57,41],-44,12),([57,41],-44,29)])
        self.assertEqual(notice['checkpoint'],phases[1]['checkpoint'])
        self.assertEqual(self.actions[notice['checkpoint']]['to'],phases[2]['checkpoint'])
        self.assertNotEqual(phases[1]['native_world_sha256'],phases[2]['native_world_sha256'])
        index = [r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==notice['checkpoint'] and
                            r['bounds']==[182,422,840,442] for r in index))

    def test_distinct_native_rival_queues_and_home_sample(self):
        sources = self.record['measured_rival_city_phases']
        before, after, end = sources['morgan_construction']
        self.assertEqual([(r['city']['project'],r['city']['minerals']) for r in (before,after,end)],[(260,37),(-3,0),(273,9)])
        self.assertFalse(any(u['prototype']==260 for u in before['measured_home_actors']))
        defender, = [u for u in after['measured_home_actors'] if u['prototype']==260]
        self.assertEqual((defender['owner'],defender['tile'],defender['home'],defender['order']),(4,[49,45],36,2))
        self.assertEqual([(r['city']['project'],r['city']['minerals']) for r in sources['the_hand_of_god']],
                         [(-4,56),(386,1),(390,36),(390,41)])
        self.assertEqual(self.record['new_rival_sites'],[])
        last = self.turns[2461]
        self.assertEqual(len(cities(last)),37)
        self.assertEqual(sum(len(x['units']) for x in last['all_factions'])+len(last['neutral_units']),142)


    def test_public_rival_city_and_homed_actor_locations(self):
        rows = [r for r in campaign_locations(ROOT, ('point',)) if r['case'] == self.case
                and r['pointer'].startswith('/measured_rival_city_phases/')]
        self.assertTrue(all(r['space'] == MAP_TILE for r in rows))
        morgan = [r for r in rows if r['label'] == 'Morgan Distribution']
        self.assertEqual([(r['point'], r['production_project'], r['production_minerals']) for r in morgan],
                         [([57, 41], -29, 97), *[([57, 41], -44, n) for n in (3, 3, 12, 29)]])
        self.assertNotEqual(morgan[1]['source_receipt_sha256'], morgan[2]['source_receipt_sha256'])
        defender = [r for r in rows if r['checkpoint'] == 'my2453-advance'
                    and r.get('home_base_id') == 36 and r.get('native_design_id') == 260]
        self.assertEqual([(r['point'], r['actor']['owner_slot'], r['order_code']) for r in defender], [([49, 45], 4, 2)])
