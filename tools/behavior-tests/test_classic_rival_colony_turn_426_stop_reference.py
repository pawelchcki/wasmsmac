"""Verify the stock original Sensor route and later Morgan-popup stop."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS, cities


class ClassicRivalColonyTurn426StopTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-stop-turn-426'
    field = 'my2521-third-rover-'

    @classmethod
    def setUpClass(cls):
        cls.record=read_json(RECORDS/f'{cls.case}.json')
        cls.parent=read_json(RECORDS/'classic-rival-colony-cadence-continue-turn-420.json')
        cls.views={r['checkpoint']:r for r in cls.record['human_measured_geometry']}
        cls.inputs={r['from']:r for r in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.views[self.field+stage]['observed_elements']

    def test_select_third_original_rover_and_issue_actual_sensor_order(self):
        trace=self.record['field_sensor_order']
        self.assertTrue(trace['same_original_process'])
        self.assertTrue(trace['older_rover_orders_preserved'])
        self.assertEqual(trace['target'],[66,56])
        self.assertEqual(trace['native_world_before_sha256'],self.parent['original_save_receipts'][0]['before_native_sha256'])
        self.assertEqual(len(trace['protected_saves']),42)
        self.assertEqual(self.geometry('map')['capital_native_hit']['input_point'],[528,312])
        first=self.geometry('unit-chooser')['activate_unit_dialog']['rows']
        focused=self.geometry('third-rover-focused')['activate_unit_dialog']['rows']
        self.assertEqual(len(first),7)
        self.assertEqual([i for i,r in enumerate(first) if r['selected']],[0])
        self.assertEqual([i for i,r in enumerate(focused) if r['selected']],[2])
        self.assertEqual(focused[2]['label']['label'],'HARDENED ROVER FORMERS')
        self.assertEqual(self.inputs[self.field+'third-rover-focused']['bounds'],[211,539,508,559])
        key=self.inputs[self.field+'third-rover-selected']
        self.assertEqual((key['key'],key['native_destination']),('KP_Home',[66,56]))
        self.assertEqual(self.geometry('third-rover-northwest')['nutrient_guide']['close']['bounds'],[24,725,682,745])
        choices=self.geometry('terraform-menu')['gameplay_menu']['child']['rows']
        selected,=[r for r in choices if 'SENSOR ARRAY' in r.get('label','')]
        self.assertEqual((selected['label'],selected['tone'],selected['bounds']),
                         ('CONSTRUCT SENSOR ARRAY (4 TURNS)','light',[140,121,491,141]))
        self.assertEqual(self.inputs[self.field+'terraform-menu']['bounds'],selected['bounds'])
        self.assertEqual(self.geometry('sensor-order-map')['gameplay_menu']['headers'],[])
        sample=trace['native_samples']
        self.assertEqual(len(sample),11)
        self.assertEqual([(r['third_rover']['tile'],r['third_rover']['order'],r['third_rover']['spent']) for r in sample],
                         [([67,57],0,0)]*5+[([66,56],0,3)]*4+[([66,56],13,6)]*2)
        self.assertEqual([r['target_tile']['items'] for r in sample],[4096]*5+[1052674]*6)
        self.assertTrue(all(not r['target_tile']['sensor'] for r in sample))
        indexed=[r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==self.field+'terraform-menu' and
                            r['bounds']==[140,121,491,141] for r in indexed))

    def test_authentic_settled_sensor_order_follow_through(self):
        follow=self.record['sensor_native_follow_through']
        self.assertEqual([r['year'] for r in follow],list(range(2521,2528))+[2528,2528])
        self.assertEqual([r['third_rover']['spent'] for r in follow],[6]+[0]*8)
        self.assertTrue(all(r['third_rover']['order']==13 and r['third_rover']['tile']==[66,56] for r in follow))
        self.assertTrue(all(not r['target_tile']['sensor'] and r['target_tile']['items']==1052674 for r in follow))
        for turn,row in zip(self.record['settled_turns'],follow[:7],strict=True):
            self.assertEqual([f['slot'] for f in turn['all_factions']],list(range(1,8)))
            self.assertEqual(turn['provenance']['native_world_sha256'],row['world_sha256'])
            self.assertEqual(len(cities(turn)),39)
        for r in self.record['rover_formers_native_samples']:
            self.assertEqual(sorted((u['tile'],u['order']) for u in r['gaian_rover_formers']),
                             [([66,56],13),([67,59],4),([68,58],7)])

    def test_later_morgan_popup_preserves_distinct_boundaries(self):
        record=self.record
        self.assertEqual((record['settled_ordinary_turns'],record['turn_limit'],record['outcome']),
                         (426,440,'unresolved-original-interruption'))
        self.assertEqual(record['original_save_receipts'],[])
        self.assertEqual(len(record['source_save_receipts']),42)
        pending=record['pending_morgan_urgent_message']
        self.assertEqual((pending['pending_advance_year'],pending['painted_mission_year']['label']),
                         (2528,'MISSION YEAR 2527'))
        self.assertTrue(pending['same_original_panel_and_world_after_ok'])
        first,last=[self.views[pending[k]] for k in ('first_checkpoint','first_mouse_outcome')]
        self.assertEqual(first['observed_elements'],last['observed_elements'])
        self.assertEqual(first['native_world_sha256'],last['native_world_sha256'])
        self.assertEqual(self.inputs[first['checkpoint']]['bounds'],[182,459,840,479])
        earlier=pending['earlier_distinct_stop']
        self.assertEqual(earlier['pending_advance_year'],2519)
        self.assertNotEqual(earlier['native_world_sha256'],pending['native_world_sha256'])
