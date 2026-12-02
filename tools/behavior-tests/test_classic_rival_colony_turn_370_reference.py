"""Verify the original Classic Laboratory lifecycle, Morgan founding and Hive loss."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ContinuingReportCadence(CadenceSlice):
    first_actor = 2307

    def test_native_allocation_and_preserved_unit_orders(self):
        rows = {r['checkpoint']: r for r in self.record['ordinary_capital_allocation_samples']}
        for turn in self.turns.values():
            record = rows[turn['checkpoint']]
            self.assertEqual(record['native_world_sha256'], turn['provenance']['native_world_sha256'])
            self.assertEqual(record['all_faction_city_allocation_counts'], [len(f['cities']) for f in turn['all_factions']])
            self.assertTrue(digest(record['all_city_allocation_sha256']))
            city = record['capital']
            early = turn['year'] < 2472
            self.assertEqual((city['worked_tile_mask'], city['specialist_count'], city['nutrients_intake'],
                              city['nutrients_surplus'], city['minerals_intake'], city['minerals_surplus']),
                             (16477, 0, 11, 1, 5, 0) if early else (16605, 0, 12, 0, 6, 1))
        farm = self.record['farm_target_native_samples']
        solar = self.record['new_improvement_native_samples']
        for a, b in zip(farm, solar, strict=True):
            self.assertEqual((a['checkpoint'], a['native_world_sha256']), (b['checkpoint'], b['native_world_sha256']))
            self.assertEqual((a['target']['tile'], a['target']['items'], a['target']['road'], a['target']['farm']),
                             ([67,59], 1052678, True, False))
            self.assertEqual((b['target']['tile'], b['target']['items'], b['target']['solar']), ([68,58], 1052674, False))
            older, = [u for u in a['gaian_rover_formers'] if u['tile'] == [67,59]]
            newer, = b['rover_on_target']
            self.assertEqual([(u['owner'], u['prototype'], u['home'], u['order']) for u in (older,newer)],
                             [(1,68,0,4), (1,68,0,7)])


class ClassicRivalColonyTurn370Tests(ContinuingReportCadence, unittest.TestCase):
    end_turn = 370
    file = 'RIVALIVY.SAV'
    file_sha256 = 'c51f32609af795ada9094facabb675936da07ac946d5c546e7e859bdcdd2cdf0'
    expected_minerals = [19] * 11

    def test_original_laboratory_reads_and_exact_return(self):
        report = self.record['pre_advance_laboratory']
        for field in ('native_world_preserved', 'native_camera_preserved', 'native_all_city_allocation_preserved',
                      'native_target_tiles_preserved', 'technology_view_restored_pixel_exact'):
            self.assertTrue(report[field], field)
        self.assertFalse(report['native_technology_and_target_measured'])
        self.assertEqual(report['protected_save_count'], 36)
        self.assertEqual(report['same_camera']['target_tile_xy'], [67,59])
        checks = report['source_checks']
        self.assertEqual(len(checks), 7)
        for field in ('native_world_sha256', 'allocation_sha256', 'camera_sha256', 'native_tiles_sha256'):
            self.assertEqual(len({r[field] for r in checks}), 1, field)
        self.assertEqual(checks[0]['native_world_sha256'], self.parent['original_save_receipts'][0]['before_native_sha256'])
        tech, base, again = [self.checkpoints['pre370-laboratory-' + step] for step in ('technology', 'bases', 'technology-restored')]
        self.assertEqual(tech['frame_sha256'], again['frame_sha256'])
        tech, base = tech['observed_elements'], base['observed_elements']
        self.assertEqual((tech['selected_tab'], base['selected_tab']), ('technology', 'bases'))
        self.assertEqual(tech['counters'], base['counters'])
        self.assertEqual({k: r['painted_value'] for k,r in tech['counters'].items()}, {'cost':96, 'accumulated':6, 'per_turn':2})
        self.assertEqual((tech['forecast']['interval']['painted_years'], tech['forecast']['next']['painted_years'],
                          tech['forecast']['next']['painted_year']), (48,45,2506))
        self.assertEqual([r['painted_percent'] for r in tech['tech_progress']], [28,21,9,6])
        self.assertEqual(len(tech['rows']), 8)
        self.assertEqual(tech['rows'][0]['name']['label'], 'DOCTRINE: MOBILITY')
        row, = base['rows']
        self.assertEqual((row['name']['label'], row['native_city_tile'], row['per_year']['painted_value']),
                         ("GAIA'S LANDING", [67,57], 2))
        self.assertEqual(self.actions['pre370-laboratory-bases']['bounds'], [13,576,123,596])
        self.assertEqual(self.actions['pre370-laboratory-technology-restored']['bounds'], [513,510,759,530])
        indexed = [p for p in campaign_locations(ROOT, ('rectangle',)) if p['case'] == self.case]
        self.assertTrue(any(p['space']==VIEWPORT_SPACE and p['checkpoint']=='pre370-laboratory-technology' and
                            p['bounds']==[125,576,236,596] for p in indexed))

    def test_original_hive_eradication_notice_and_city_ownership(self):
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['view'],notice['reviewed_year']), ('security-chief-hive-eradication',2463))
        self.assertEqual(notice['painted_mission_year']['label'], 'MISSION YEAR 2462')
        pending = notice['checkpoint']
        ack = self.actions[pending]
        self.assertEqual((ack['label'], ack['bounds']), ('OK', [182,422,840,442]))
        view = self.checkpoints[pending]['observed_elements']
        self.assertIn('THE BELIEVERS HAVE ERADICATED THE HIVE!', view['message'][0]['label'])
        phases = {r['checkpoint']:r for r in self.record['measured_rival_city_phases']['hole_of_aspiration']}
        pre, during, after = [phases[s] for s in ('my2462-advance', pending, ack['to'])]
        self.assertEqual([r['all_faction_city_and_actor_counts'][1] for r in (pre,during,after)], [[1,2],[0,0],[0,0]])
        self.assertEqual([(r['city']['tile'],r['city']['owner'],r['city']['population'],r['city']['project'],r['city']['minerals'])
                          for r in (pre,during,after)],
                         [([70,20],2,2,130,13), ([70,20],6,1,391,0), ([70,20],6,1,391,0)])
        self.assertNotEqual(during['native_world_sha256'],after['native_world_sha256'])
        actor, = after['site_actors']
        self.assertEqual((actor['owner'],actor['prototype'],actor['home'],actor['tile']), (6,386,16,[70,20]))

    def test_new_morgan_city_and_first_observed_home_defender(self):
        discovery, = self.record['new_rival_sites']
        city = discovery['site']
        self.assertEqual((discovery['year'],city['name'],city['tile'],city['owner'],city['population'],city['project'],city['minerals']),
                         (2462,'Morgan Solarfex',[44,56],4,1,273,10))
        series = self.record['measured_rival_city_phases']['morgan_solarfex']
        before, founded = series[:2]
        self.assertIsNone(before['city'])
        self.assertEqual([(u['owner'],u['prototype_name'],u['home']) for u in before['site_actors']], [(4,'Colony Pod',3)])
        self.assertEqual(founded['site_actors'], [])
        phases = {r['year']: r for r in series}
        self.assertEqual((phases[2468]['city']['project'],phases[2468]['city']['minerals']), (273,46))
        self.assertEqual((phases[2469]['city']['project'],phases[2469]['city']['minerals']), (265,1))
        defender, = [u for u in phases[2469]['home_actors'] if u['prototype']==273]
        self.assertEqual((defender['owner'],defender['home'],defender['tile']), (4,37,[44,56]))
        self.assertNotIn((44,56),cities(self.turns[2461]))
        indexed = [p for p in campaign_locations(ROOT, ('point',)) if p['case']==self.case]
        self.assertTrue(any(p['space']==MAP_TILE and p['checkpoint']=='MY2462' and p['point']==[44,56] and
                            p['actor']['owner_slot']==4 for p in indexed))

    def test_save_collision_protects_earlier_alias_before_recorder_input(self):
        recovery = self.record['save_alias_recovery']
        old, = [r for r in self.record['source_save_receipts'] if r['turns']==270]
        self.assertEqual((recovery['conflicting_alias'],recovery['conflicting_file_sha256']), (old['file'],old['sha256']))
        self.assertEqual(recovery['replacement_alias'],self.file)
        self.assertFalse(recovery['save_input_before_recovery'])
        self.assertEqual(recovery['native_world_sha256'],self.record['original_save_receipts'][0]['before_native_sha256'])
        self.assertEqual(self.actions[recovery['last_checkpoint']]['label'],'Save Game')

    def test_first_rover_damage_without_order_or_tile_change(self):
        original = {r['year']:r['gaian_rover_formers'][0] for r in self.record['rover_formers_native_samples']}
        self.assertEqual([(original[y]['damage'],original[y]['spent']) for y in range(2466,2472)],
                         [(0,0),(7,3),(5,0),(3,0),(2,0),(2,0)])


    def test_public_laboratory_and_rival_sites_keep_separate_location_evidence(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        rectangles = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        lab_inputs = [r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE
                      and r['checkpoint'].startswith('pre370-')]
        self.assertEqual([r['point'] for r in lab_inputs],
                         [[60,539],[25,376],[280,510],[175,585],[69,585],[635,520]])
        self.assertTrue(all(r['viewport_sha256'] == rectangles[r['control_pointer']]['viewport_sha256']
                            for r in lab_inputs))
        technology = {r['pointer'].split('/observed_elements/', 1)[1]: r for r in rectangles.values()
                      if r['checkpoint'] == 'pre370-laboratory-technology'}
        self.assertEqual([technology[f'counters/{key}/bounds']['painted_value']
                          for key in ('cost', 'accumulated', 'per_turn')], [96, 6, 2])
        self.assertEqual(technology['forecast/interval/bounds']['painted_years'], 48)
        forecast = technology['forecast/next/bounds']
        self.assertEqual((forecast['painted_years'], forecast['painted_year']), (45, 2506))
        self.assertEqual([technology[f'tech_progress/{i}/label/bounds']['painted_percent'] for i in range(4)],
                         [28, 21, 9, 6])
        labs, = (r for r in rows if r['kind'] == 'point' and r.get('painted_labs_per_year') == 2)
        self.assertEqual((labs['space'], labs['point'], labs['actor']['native_slot']), (MAP_TILE, [67,57], 0))
        self.assertEqual(rectangles[labs['related_paint_pointer']]['bounds'], [15,609,96,619])
        scoped = [r for r in rows if r['pointer'].startswith('/measured_rival_city_phases/')]
        previous, = (r for r in scoped if r['checkpoint'] == 'my2461-adopted-same-process-map'
                     and r['pointer'].startswith('/measured_rival_city_phases/morgan_solarfex/'))
        self.assertEqual((previous['label'], previous['point']), ('Colony Pod', [44,56]))
        founded, = (r for r in scoped if r['checkpoint'] == 'my2462-advance' and r['label'] == 'Morgan Solarfex')
        self.assertEqual((founded['point'], founded['production_minerals']), ([44,56], 10))
        loss = [r for r in scoped if r['label'] == 'Hole of Aspiration' and r['checkpoint'] in (
                'my2462-advance', 'my2463-advance', 'my2463-advance-after-security-chief-hive-eradication')]
        self.assertEqual([(r['point'], r['actor']['owner_slot']) for r in loss], [([70,20],2),([70,20],6),([70,20],6)])
