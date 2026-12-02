"""Verify the genuine original Classic Morgan popup stop before turn 418."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyTurn417StopTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-stop-turn-417'

    @classmethod
    def setUpClass(cls):
        cls.snapshot=read_json(RECORDS/f'{cls.case}.json')
        cls.prior=read_json(RECORDS/'classic-rival-colony-cadence-continue-turn-410.json')
        cls.phases={row['checkpoint']:row for row in cls.snapshot['human_measured_geometry']}
        cls.inputs={row['from']:row for row in cls.snapshot['actual_inputs']}

    def test_strict_maps_end_before_pending_dialog(self):
        record=self.snapshot
        self.assertEqual((record['settled_ordinary_turns'],record['turn_limit'],record['outcome']),
                         (417,420,'unresolved-original-interruption'))
        self.assertEqual([r['year'] for r in record['settled_turns']],list(range(2511,2519)))
        for field in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(record['settled_turns'][0][field],self.prior['settled_turns'][-1][field])
        for checkpoint in record['settled_turns']:
            self.assertEqual([r['slot'] for r in checkpoint['all_factions']],list(range(1,8)))
        for r in record['rover_formers_native_samples']:
            self.assertEqual(sorted((u['tile'],u['order']) for u in r['gaian_rover_formers']),
                             [([67,57],0),([67,59],4),([68,58],7)])
        self.assertEqual(record['original_save_receipts'],[])
        self.assertEqual(record['source_save_receipts'],self.prior['source_save_receipts']+self.prior['original_save_receipts'])
        self.assertEqual(len(record['source_save_receipts']),41)

    def test_original_morgan_popup_after_pointer_return_and_refocus(self):
        pending=self.snapshot['pending_morgan_urgent_message']
        self.assertEqual((pending['pending_advance_year'],pending['painted_mission_year']['label']),
                         (2519,'MISSION YEAR 2518'))
        self.assertFalse(pending['original_dialogue_after_prompt_observed'])
        self.assertTrue(pending['no_original_save_action'])
        self.assertEqual(sum(r[0] for r in pending['native_faction_city_and_actor_counts']),39)
        self.assertEqual(sum(r[1] for r in pending['native_faction_city_and_actor_counts'])+pending['native_neutral_actor_count'],194)
        first=pending['first_checkpoint']; steps=pending['measured_alternate_acknowledgements']
        self.assertEqual(self.inputs[first]['bounds'],[182,459,840,479])
        self.assertEqual(self.inputs[first]['to'],pending['first_mouse_outcome'])
        self.assertEqual(steps[0]['action']['key'],'Return')
        self.assertEqual(steps[1]['action']['input_viewport_point'],[511,469])
        self.assertEqual(self.inputs[steps[0]['outcome_checkpoint']]['runtime_input'],'X11 client focus')
        pane=self.phases[first]['observed_elements']
        self.assertEqual(pane['bounds'],[172,255,852,546])
        self.assertTrue(any('URGENT MESSAGE FROM CEO MORGAN' in row['label'] for row in pane['message']))
        for stage in (first,pending['first_mouse_outcome'],*(r['outcome_checkpoint'] for r in steps)):
            self.assertEqual(self.phases[stage]['observed_elements'],pane)
            self.assertEqual(self.phases[stage]['native_world_sha256'],pending['native_world_sha256'])
        self.assertEqual(steps[-1]['outcome_checkpoint'],pending['last_checkpoint'])
        indexed=[r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==first and r['bounds']==[182,459,840,479]
                            for r in indexed))
