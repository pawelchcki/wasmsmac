"""Verify genuine Classic research, exploration notices and a Rover Formers build."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ContinuingRoverBirthCadence(CadenceSlice):
    first_actor = 2307

    def test_native_allocation_and_existing_unit_orders(self):
        rows = {r['checkpoint']: r for r in self.record['ordinary_capital_allocation_samples']}
        for turn in self.turns.values():
            record = rows[turn['checkpoint']]
            self.assertEqual(record['native_world_sha256'], turn['provenance']['native_world_sha256'])
            self.assertEqual(record['all_faction_city_allocation_counts'], [len(f['cities']) for f in turn['all_factions']])
            self.assertTrue(digest(record['all_city_allocation_sha256']))
            city = record['capital']
            holdover_surplus = 1 if turn['year'] < 2503 else 0
            self.assertEqual((city['worked_tile_mask'], city['specialist_count'], city['nutrients_intake'],
                              city['nutrients_surplus'], city['minerals_intake'], city['minerals_surplus']),
                             (16605, 0, 12, 0, 6, holdover_surplus))
        farm = self.record['farm_target_native_samples']
        solar = self.record['new_improvement_native_samples']
        for a,b in zip(farm,solar,strict=True):
            self.assertEqual((a['checkpoint'],a['native_world_sha256']),(b['checkpoint'],b['native_world_sha256']))
            self.assertEqual((a['target']['tile'],a['target']['items'],a['target']['road'],a['target']['farm']),
                             ([67,59],1052678,True,False))
            self.assertEqual((b['target']['tile'],b['target']['items'],b['target']['solar']),([68,58],1052674,False))
            older, = [u for u in a['gaian_rover_formers'] if u['tile']==[67,59]]
            newer, = b['rover_on_target']
            self.assertEqual([(u['owner'],u['prototype'],u['home'],u['order']) for u in (older,newer)],
                             [(1,68,0,4),(1,68,0,7)])


class ClassicRivalColonyTurn410Tests(ContinuingRoverBirthCadence, unittest.TestCase):
    end_turn = 410
    file = 'RIVALNET.SAV'
    file_sha256 = '89996fb4ffb3976a3f228c8880c37899dea8a720b8bfe4d988e345d4e0f5b3c7'
    expected_minerals = [48,49]+[0]*9

    def test_original_centauri_empathy_award_and_interlude_return(self):
        report=self.record['measured_research_transition']
        self.assertEqual((report['original_award_year'],report['prior_painted_forecast_year']), (2504,2506))
        self.assertTrue(digest(report['forecast_source_observation_sha256']))
        self.assertEqual(report['research_selection_inputs'],0)
        self.assertEqual(report['choice_cards_observed_in_route'],[])
        self.assertFalse(report['native_technology_and_target_measured'])
        award,cover,body,settled=report['checkpoints']
        self.assertEqual(self.checkpoints[award]['observed_elements']['technology'],
                         {'label':'CENTAURI EMPATHY','bounds':[376,136,650,175]})
        self.assertEqual(self.checkpoints[cover]['observed_elements']['view'],'book-of-planet-centauri-empathy-cover')
        self.assertEqual(self.checkpoints[body]['observed_elements']['story_ink']['bounds'],[25,194,640,569])
        self.assertEqual(self.checkpoints[settled]['observed_elements']['view'],'map')
        self.assertEqual([(self.actions[stage]['to'],self.actions[stage]['bounds']) for stage in (award,cover,body)],
                         [(cover,[252,649,772,669]),(body,[211,482,811,502]),(settled,[25,194,640,569])])
        self.assertEqual(self.actions[body]['input_viewport_point'],[314,326])
        census=report['native_census_by_stage']
        self.assertEqual([r['checkpoint'] for r in census],report['checkpoints'])
        for row in census:
            self.assertEqual(row['native_world_sha256'],self.checkpoints[row['checkpoint']]['native_world_sha256'])
            self.assertEqual(len(row['city_counts']),7)
            self.assertEqual(len(row['actor_counts']),7)
        index=[p for p in campaign_locations(ROOT,('rectangle',)) if p['case']==self.case]
        self.assertTrue(any(p['checkpoint']==body and p['space']==VIEWPORT_SPACE and p['bounds']==[25,194,640,569] for p in index))

    def test_solar_flare_notice_and_typed_energy_hud_scope(self):
        solar=next(p for p in self.record['original_informational_notices'] if p['view']=='planetologist-alpha-prime-solar-flares')
        self.assertEqual(solar['reviewed_year'],2503)
        self.assertEqual(self.actions[solar['checkpoint']]['bounds'],[182,422,840,442])
        notice=self.checkpoints[solar['checkpoint']]['observed_elements']
        self.assertIn('BASES PRODUCE TRIPLE ENERGY NEXT',notice['message'][1]['label'])
        energy=self.record['solar_flares_painted_energy_hud']
        self.assertEqual([r['painted_energy_hud']['painted_gaian_reserves']['amount'] for r in energy], [36,36,36,36,36,40,40])
        self.assertEqual([r['painted_energy_hud']['label']['bounds'] for r in energy],[[789,743,828,754]]*7)
        for row in energy:
            self.assertEqual(row['native_world_sha256'],self.checkpoints[row['checkpoint']]['native_world_sha256'])

    def test_genuine_third_rover_production_line_and_native_actor(self):
        phases=self.record['rover_birth_pending_and_strict']
        self.assertEqual([p['city']['minerals'] for p in phases],[49,49,0,0,0,0])
        self.assertEqual([len(p['gaian_rover_formers']) for p in phases],[2,2,3,3,3,3])
        production=self.checkpoints[phases[2]['checkpoint']]['observed_elements']['original_rover_production_line']
        self.assertEqual(production,{'label':"GAIA'S LANDING BUILDS ROVER FORMERS.",'bounds':[294,607,500,617]})
        born,=[r for r in phases[2]['gaian_rover_formers'] if r['tile']==[67,57]]
        self.assertEqual((born['runtime_id'],born['owner'],born['prototype'],born['home'],born['order'],born['spent']),
                         (171,1,68,0,0,0))
        self.assertEqual(phases[2]['city']['project'],68)
        self.assertEqual(self.actions[phases[1]['checkpoint']]['to'],phases[2]['checkpoint'])

    def test_late_rival_build_authorization_and_first_new_colony(self):
        notices={r['view']:r for r in self.record['original_informational_notices']}
        hydro=notices['operations-morgan-sky-hydroponics-lab']
        guild=notices['netflash-believers-empath-guild']
        self.assertEqual((hydro['reviewed_year'],guild['reviewed_year']), (2505,2507))
        self.assertEqual([self.actions[x['checkpoint']]['bounds'] for x in (hydro,guild)],[[182,422,840,442]]*2)
        phases=self.record['measured_rival_city_phases']
        morgan={r['checkpoint']:r['city'] for r in phases['morgan_distribution']}
        self.assertEqual([(morgan[p]['project'],morgan[p]['minerals']) for p in ('my2504-advance-after-book-of-planet-centauri-empathy-cover',
                                                                                 hydro['checkpoint'],hydro['settled_checkpoint'])],
                         [(-34,187),(-34,12),(273,12)])
        society={r['checkpoint']:r['city'] for r in phases['society_grid']}
        self.assertEqual([(society[p]['tile'],society[p]['project'],society[p]['minerals']) for p in
                           ('my2506-advance',guild['checkpoint'],guild['settled_checkpoint'])],
                         [([2,42],-6,73),([2,42],-43,25),([2,42],-43,25)])
        discovery, = self.record['new_rival_sites']
        self.assertEqual((discovery['year'],discovery['site']['name'],discovery['site']['tile'],discovery['site']['owner']),
                         (2505,'Belly of the Whale',[64,44],6))
        last=cities(self.turns[2511])[(64,44)]
        self.assertEqual((last['population'],last['project'],last['minerals']),(1,403,5))


    def test_public_original_rover_production_native_locations(self):
        points = [r for r in campaign_locations(ROOT, ('point',)) if r['case'] == self.case and r['space'] == MAP_TILE
                  and r['pointer'].startswith('/rover_birth_pending_and_strict/')]
        bases = [r for r in points if r['actor']['kind'] == 'base']
        self.assertEqual([(r['point'],r['production_minerals']) for r in bases],
                         [([67,57], stock) for stock in (49,49,0,0,0,0)])
        new = [r for r in points if r.get('native_design_id') == 68 and r['point'] == [67,57]]
        self.assertEqual([r['actor']['native_slot'] for r in new], [171,171,171,163])
        self.assertEqual([r['home_base_id'] for r in new], [0]*4)
        self.assertTrue(all(r['order_code'] == 0 for r in new))
