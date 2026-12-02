"""Verify the original market defeat, actual Continue route, and turn-280 save."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, VIEWPORT, cities
from ui.classic_menu_locations_original import CLASSIC_SHA256


class ClassicRivalColonyTurn280Tests(CadenceSlice, unittest.TestCase):
    end_turn = 280
    file = 'RIVALJET.SAV'
    file_sha256 = 'f02ca14a9d97c9b026ffaeb4673cf5088f979e6d521221a30687523a81fb4a94'
    expected_minerals = [37]+list(range(37,47))
    first_actor = 2307

    def test_exact_native_source_and_same_live_process(self):
        field = self.parent['post_save_field']
        start = self.turns[2371]
        for key in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(start[key],field['world_after'][key])
        source = self.record['provenance']
        self.assertEqual((source['executable_sha256'],source['viewport'],source['map_dimensions']),
                         (CLASSIC_SHA256,VIEWPORT,[80,80]))
        for key in ('economic_ending_geometry_sha256','economic_ending_observer_sha256','parent_observation_sha256',
                    'active_notice_policy_sha256','raw_capture_sha256','live_observer_change_receipt_sha256'):
            self.assertTrue(digest(source[key]), key)
        handoff = self.record['same_process_trace_handoff']
        self.assertEqual((handoff['input'],handoff['from'],handoff['to']),
                         ('none',field['native_samples'][-1]['checkpoint'],start['checkpoint']))
        self.assertEqual(handoff['native_world_sha256'],field['native_world_after_sha256'])
        self.assertEqual(handoff['native_world_sha256'],self.parent['original_save_receipts'][-1]['before_native_sha256'])

    def test_original_economic_defeat_and_actual_continue_timeline(self):
        episode = self.record['economic_defeat_continuation']
        self.assertEqual((episode['original_terminal_choice'],episode['displayed_market_year']),('continue',2372))
        notice, returned = episode['economy_notice_checkpoint'],episode['settled_return_checkpoint']
        self.assertEqual(returned,self.turns[2372]['checkpoint'])
        frame = self.checkpoints[notice]['observed_elements']
        self.assertEqual(frame['title']['label'],'ECONOMIC DEFEAT!')
        self.assertEqual(frame['painted_mission_year']['label'],'MISSION YEAR 2372')
        self.assertTrue(any('CORNERS THE GLOBAL ENERGY MARKET' in row['label'] for row in frame['message']))
        self.assertEqual(self.actions[notice]['bounds'],[182,422,840,442])
        points = [self.checkpoints[id] for id in episode['steps']]
        names = [x['observed_elements']['view'] for x in points]
        self.assertEqual(names,['gaian-score','planetary-archives','highest-score','replay-early','replay-late',
                                'game-over-default','game-over-wait','transient-turn-warning'])
        projected = [p['observed_elements'] for p in points]
        self.assertEqual([r['value']['label'] for r in projected[0]['rows']],['+6','+11','17'])
        self.assertEqual(projected[1]['rating']['label'],'ALPHA CENTAURI RATING: 0%')
        self.assertEqual([g['title']['year'] for g in projected[3:5]],[2134,2371])
        self.assertTrue(all(p['native_world_sampled'] is False for p in points[3:5]))
        self.assertTrue(all('native_world_sha256' not in p for p in points[3:5]))
        self.assertEqual([c['selected'] for c in projected[5]['choices']],[True,False])
        self.assertEqual([c['selected'] for c in projected[6]['choices']],[False,True])
        self.assertEqual(self.actions[points[5]['checkpoint']]['bounds'],[183,442,838,462])
        self.assertEqual(self.actions[points[6]['checkpoint']]['bounds'],[183,472,838,492])
        self.assertEqual([r['label'] for r in projected[7]['choices'] if r['selected']],['CANCEL.'])
        self.assertNotIn(points[7]['checkpoint'],self.actions)
        self.assertEqual(episode['without_additional_input'],[{'from':points[3]['checkpoint'],'to':points[4]['checkpoint']},
                                                             {'from':points[7]['checkpoint'],'to':returned}])
        native = episode['terminal_world_sha256']
        self.assertEqual(native,episode['post_return_world_sha256'])
        self.assertEqual(native,self.checkpoints[returned]['native_world_sha256'])
        self.assertEqual(native,self.checkpoints[notice]['native_world_sha256'])
        self.assertTrue(all(p.get('native_world_sha256',native)==native for p in points))
        phases = episode['measured_native_boundaries']
        self.assertEqual([(x['cities'],x['actors_including_neutral']) for x in phases],[(34,125),(35,125),(35,130),(35,130)])
        self.assertEqual(phases[0]['society_grid'],[])
        self.assertEqual([x['society_grid'][0]['tile'] for x in phases[1:]],[[2,42]]*3)
        index = [r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==points[6]['checkpoint'] and
                            r['bounds']==[183,472,838,492] for r in index))

    def test_rival_outcomes_and_still_pending_farm(self):
        notices = self.record['original_informational_notices']
        self.assertEqual([r['view'] for r in notices],['netflash-university-virtual-world-authorization','economist-economic-defeat'])
        university = self.checkpoints[notices[0]['checkpoint']]['observed_elements']
        self.assertTrue(any('PROVOST ZAKHAROV' in line['label'] for line in university['message']))
        actual = self.record['new_rival_sites']
        self.assertEqual([(r['year'],r['site']['name'],r['site']['tile'],r['site']['owner']) for r in actual],
                         [(2372,'Society Grid',[2,42],2),(2373,'The Rapture',[21,31],6)])
        for sample in self.record['farm_target_native_samples']:
            tile = sample['target']
            unit, = sample['gaian_rover_formers']
            self.assertEqual((tile['tile'],tile['road'],tile['farm'],tile['items']),([67,59],True,False,1052678))
            self.assertEqual((unit['order'],unit['spent'],unit['home'],unit['tile']),(4,0,0,[67,59]))
        final = self.turns[2381]
        self.assertEqual(len(cities(final)),36)
        self.assertEqual(sum(len(x['units']) for x in final['all_factions'])+len(final['neutral_units']),127)
