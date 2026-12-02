"""Verify original Classic road completion, persistence and rival city scope."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, VIEWPORT, cities
from ui.classic_menu_locations_original import CLASSIC_SHA256


class ClassicRivalColonyTurn240Tests(CadenceSlice, unittest.TestCase):
    end_turn = 240
    file = 'RIVALTAN.SAV'
    file_sha256 = 'd5f0534a6b6a37a1a537fca471c3094afda50f86643f04c68712e8aa80d02c0e'
    expected_minerals = [11] * 11
    first_actor = 2307

    def test_exact_native_source_and_same_live_process(self):
        field = self.parent['post_save_field']
        current = self.turns[2331]
        for key in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(current[key],field['world_after'][key])
        source = self.record['provenance']
        self.assertEqual((source['executable_sha256'], source['viewport'], source['map_dimensions']),
                         (CLASSIC_SHA256, VIEWPORT, [80,80]))
        for key in ('assets_sha256','adapter_sha256','projector_sha256','raw_capture_sha256',
                    'predeclared_scope_sha256','parent_observation_sha256','live_observer_change_receipt_sha256',
                    'measured_notice_policy_sha256'):
            self.assertTrue(digest(source[key]), key)
        handoff = self.record['same_process_trace_handoff']
        self.assertEqual(handoff['input'], 'none')
        self.assertEqual(handoff['from'], field['native_samples'][-1]['checkpoint'])
        self.assertEqual(handoff['to'], current['checkpoint'])
        self.assertEqual(handoff['native_world_sha256'],field['native_world_after_sha256'])
        self.assertEqual(handoff['native_world_sha256'],current['provenance']['native_world_sha256'])
        self.assertNotEqual(handoff['native_world_sha256'],self.parent['original_save_receipts'][-1]['before_native_sha256'])

    def test_original_road_completion_is_observed_across_one_settlement(self):
        target = self.record['road_target_native_samples']
        self.assertEqual([row['checkpoint'] for row in target], list(self.checkpoints))
        self.assertEqual([r['target']['road'] for r in target], [False]*4+[True]*(len(target)-4))
        for row in target:
            tile, rover = row['target'], row['rover']
            self.assertEqual((tile['tile'], tile['tile_offset_bytes'], tile['contour']), ([67,59],105292,3))
            self.assertEqual(tile['items'], 1052674 + (4 if tile['road'] else 0))
            self.assertEqual((rover['tile'], rover['prototype'], rover['owner'], rover['home'], rover['damage']),
                             ([67,59],68,1,0,0))
            self.assertTrue(digest(row['target_tile_receipt_sha256']))
            self.assertEqual(row['native_world_sha256'], self.checkpoints[row['checkpoint']]['native_world_sha256'])
        pending, settled = target[3:5]
        self.assertEqual((pending['checkpoint'], pending['rover']['order'], pending['rover']['spent']),
                         ('my2332-advance', 9, 6))
        self.assertEqual((settled['checkpoint'], settled['rover']['order'], settled['rover']['spent']),
                         ('my2332-advance-after-operations-sunspots-ended', 0, 6))
        a = self.actions[pending['checkpoint']]
        self.assertEqual((a['bounds'], a['input_viewport_point'], a['to']), ([182,422,840,442], [511,432], settled['checkpoint']))
        self.assertTrue(any('COMMUNICATIONS HAVE BEEN' in row['label']
                            for row in self.checkpoints[pending['checkpoint']]['observed_elements']['message']))
        self.assertTrue(any(r['year']==2333 and r['rover']['spent']==0 for r in target))
        self.assertEqual(target[-1]['native_world_sha256'], self.record['original_save_receipts'][0]['before_native_sha256'])
        indexed = [p for p in campaign_locations(ROOT, ('point','rectangle')) if p['case']==self.case]
        self.assertTrue(any(p['space']==VIEWPORT_SPACE and p['checkpoint']==pending['checkpoint']
                            and p['bounds']==a['bounds'] for p in indexed))
        self.assertTrue(any(p['space']==MAP_TILE and p['checkpoint']=='MY2341' and p['point']==[67,59]
                            and p['actor']['owner_slot']==1 for p in indexed))

    def test_city_queue_and_observed_rival_sites(self):
        for row in self.record['rover_formers_native_samples']:
            self.assertEqual((row['city']['project'],row['city']['project_design']),(68,'Rover Formers'))
            self.assertEqual(len(row['gaian_rover_formers']),1)
        sites = self.record['new_rival_sites']
        expected = [(2337,'Manufacturing Warrens',[75,31],2,130),(2341,'Blessed Saviour',[29,39],6,391)]
        self.assertEqual([(r['year'],r['site']['name'],r['site']['tile'],r['site']['owner'],r['site']['project'])
                          for r in sites],expected)
        for year,name,tile,owner,project in expected:
            location = tuple(tile)
            self.assertNotIn(location, cities(self.turns[year-1]))
            self.assertEqual(cities(self.turns[year])[location]['minerals'], 10)
        warren = cities(self.turns[2341])[(75,31)]
        self.assertEqual((warren['project'],warren['minerals']), (132,0))
        self.assertEqual(cities(self.turns[2337])[(67,69)]['name'], 'The Word of God')
        self.assertNotIn((67,69), cities(self.turns[2338]))
