"""Verify the original Classic follow-up growth and the authenticated T380 Save."""

import unittest

from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import cities
from test_classic_rival_colony_turn_370_reference import ContinuingReportCadence


class ClassicRivalColonyTurn380Tests(ContinuingReportCadence, unittest.TestCase):
    end_turn = 380
    file = 'RIVALJUN.SAV'
    file_sha256 = '513219b04cfee3df613ab13e7a2b682293af92046057466b3487d38e8de7525e'
    expected_minerals = [19,19,*range(20,29)]

    def test_saved_turn_exact_receipt_after_aggregate_writer_interruption(self):
        manifest = self.record['manifest_recovery']
        self.assertEqual(manifest['new_game_inputs'], 0)
        self.assertEqual(manifest['protected_saves_count'], 38)
        self.assertEqual(manifest['stage'], 'my2481-after-save')
        self.assertTrue(manifest['same_original_process'])
        self.assertEqual(manifest['native_world_sha256'], self.record['original_save_receipts'][0]['before_native_sha256'])
        self.assertEqual(manifest['native_world_sha256'], self.checkpoints[manifest['stage']]['native_world_sha256'])
        self.assertTrue(digest(self.record['provenance']['final_manifest_recovery_sha256']))
        inputs = manifest['inputs_recovered_from_guarded_source_and_recorded_transition']
        self.assertEqual(manifest['recovered_input_count'],len(inputs))
        self.assertEqual(len(inputs),33)
        self.assertEqual([(p['from'],p['label']) for p in inputs],[(r['from'],r['label']) for r in self.actions.values()])
        for p in inputs:
            self.assertEqual(p['source_frame_sha256'],self.checkpoints[p['from']]['frame_sha256'])
            self.assertTrue(digest(p['input_check_sha256']))

    def test_genuine_growth_and_later_rival_projects(self):
        phases = self.record['measured_rival_city_phases']
        morgan = phases['morgan_distribution']
        self.assertEqual([(r['city']['tile'],r['city']['project']) for r in morgan], [([57,41],-44)]*11)
        self.assertEqual([r['city']['minerals'] for r in morgan], [184,201,218,235,254,272,289,307,325,344,360])
        city = phases['hole_of_aspiration']
        self.assertEqual((city[0]['city']['owner'],city[0]['city']['population']), (6,1))
        self.assertEqual((city[1]['city']['owner'],city[1]['city']['population']), (6,2))
        before, after = city[8:10]
        self.assertEqual([(r['city']['tile'],r['city']['project'],r['city']['minerals']) for r in (before,after)],
                         [([70,20],391,23), ([70,20],395,1)])
        garrison, = [u for u in after['home_actors'] if u['prototype']==391]
        self.assertEqual((garrison['owner'],garrison['tile'],garrison['home']), (6,[70,20],31))
        self.assertEqual([cities(r)[(67,57)]['population'] for r in self.turns.values()],[5]+[6]*10)
        self.assertEqual(self.record['new_rival_sites'],[])
        last = self.turns[2481]
        self.assertEqual(len(cities(last)),38)
        self.assertEqual(sum(len(x['units']) for x in last['all_factions'])+len(last['neutral_units']),156)
