"""Asset-free checks for original Spartan production with Recon Rover available."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_recon_use_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-recon-use.json'


class OriginalSpartanReconUseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.by_id = {p['id']: p['state'] for p in cls.points}
        cls.trace = cls.points[-1]['state']['spartan_recon_use_trace']
        cls.events = cls.trace['events']
        frozen = validate_observations(read_json(contract.PREFIX_RECORD), read_json(contract.prior.CASES))
        cls.previous = frozen[contract.PREFIX_CASE]['checkpoints']

    def test_two_fresh_originals_and_no_shift_in_the_stock_prefix(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(self.record['reference']['prior_spartan_rover_record_sha256'],
                         '9080c88445cc571aea6f62f38159ac3f3ac5976d803968212e1d90fb4f1cf727')
        before = deepcopy(self.previous[-1]['state'])
        del before['spartan_rover_trace']
        self.assertEqual(self.by_id['resolved-2119'], before)
        self.assertEqual((len(self.points), len(self.events)), (22, 42))
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events), self.trace)

    def test_gaian_proposal_has_selected_no_and_confirm_keeps_the_same_year(self):
        before, modal, after = (self.by_id[k] for k in ('resolved-2119', contract.PROPOSAL, contract.DECLINED))
        elements = modal['design_proposal_presentation']['elements']
        self.assertEqual((elements['proposal']['bounds'], elements['proposal-title']['label']),
                         ([174, 255, 849, 548], 'OPERATIONS DIRECTOR'))
        self.assertEqual([(elements[k]['label'], elements[k]['selected'])
                          for k in ('proposal-no', 'proposal-yes', 'proposal-ok')],
                         [('NO.', True), ('YES.', False), ('OK', False)])
        self.assertEqual([state['turn'] for state in (before, modal, after)], [19, 19, 19])
        self.assertEqual(before['unit_designs']['city_queues'], after['unit_designs']['city_queues'])
        self.assertEqual(before['units'], after['units'])
        self.assertEqual([state['ecology']['treasuries']['player:1']['credits'] for state in (before, after)], [28, 29])
        self.assertEqual([state['research']['player:1']['target_id'] for state in (before, after)], [-1, 4])

    def test_both_actual_ai_project_choices_return_colony_pod(self):
        selects = [e for e in self.events if e['kind'].startswith('selection-')]
        self.assertEqual([(e['kind'], e['turn'], e['minerals'], e.get('selected')) for e in selects],
                         [('selection-entry', 19, 1, None), ('selection-return', 19, 1, 0),
                          ('selection-entry', 37, 19, None), ('selection-return', 37, 19, 0)])
        self.assertTrue(all(e['project_id'] == 0 and e['base_slot'] == 4 for e in selects))
        self.assertEqual(self.trace['colony_pod_selection_years'], [2120, 2138])

    def test_real_production_updates_minerals_without_watched_upgrade_or_allocation(self):
        self.assertEqual({e['kind'] for e in self.events},
                         {'production-entry', 'production-return', 'selection-entry', 'selection-return'})
        stations = [e for e in self.events if e['kind'].startswith('production-')]
        for i, (entry, returned) in enumerate(zip(stations[::2], stations[1::2], strict=True)):
            with self.subTest(native_turn=19 + i):
                self.assertEqual((entry['minerals'], returned['minerals']), (i, i + 1))
                self.assertEqual((entry['project_id'], returned['project_id']), (0, 0))
                self.assertEqual((returned['turn'], returned['result']), (19 + i, 0))
        self.assertEqual(len(stations), 38)

    def test_recon_registers_as_armed_through_two_natural_tech_acquisitions(self):
        years = [self.by_id[f'resolved-{year}'] for year in (2119, 2120, 2137, 2138)]
        banks = [contract.spartan_designs(state) for state in years]
        recons = [bank[1] for bank in banks]
        self.assertTrue(all((r['slot'], r['weapon'], r['prototyped']) == (321, 1, True) for r in recons))
        self.assertEqual([r['flags'] for r in recons], [197, 5, 5, 5])
        self.assertEqual([(d['slot'], d['name'], d['weapon'], d['armor']) for d in banks[-1][2:]],
                         [(322, 'Synthmetal Garrison', 0, 1), (323, 'Laser Squad', 1, 1)])
        self.assertEqual([s['research'][contract.SPARTANS]['owned_tech_ids'] for s in years],
                         [[3, 5], [0, 3, 5], [0, 3, 5], [0, 1, 3, 5]])

    def test_native_actor_slots_follow_compaction_and_keep_scout_design(self):
        ids = []
        for year in (2126, 2127, 2128, 2138):
            state = self.by_id[f'resolved-{year}']
            actors = contract.prior.standing(state)
            ids.append([actor['native_slot'] for actor in actors])
            self.assertEqual([actor['prototype_id'] for actor in actors], [320, 320])
            self.assertEqual((actors[1]['x'], actors[1]['y'], actors[1]['order_code']), (32, 20, 2))
        self.assertEqual(ids, [[4, 10], [3, 7], [2, 6], [2, 6]])
        self.assertEqual(self.by_id['resolved-2138']['native_entity_locations']['units']['unit-slot:2']['tile'], [28, 30])

    def test_seven_player_world_and_measured_late_colony_pod_label(self):
        for state in self.by_id.values():
            self.assertEqual({p['id'] for p in state['players']}, contract.ROSTER)
            self.assertEqual(state['terrain']['tile_count'], 1600)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
        end = self.by_id['resolved-2138']
        view = end['capital_guard_presentation']
        self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
        self.assertEqual(view['elements']['gaia-city']['bounds'], [488, 235, 569, 246])
        self.assertEqual(view['elements']['gaian-unit']['label'], 'COLONY POD')
        self.assertEqual(view['elements']['gaian-unit']['bounds'], [39, 642, 101, 653])
        self.assertEqual(end['native_entity_locations']['units']['unit-slot:6'],
                         {'tile': [32, 20], 'visibility_mask': 32})

    def test_rejects_invented_recon_selection_or_changed_no(self):
        edited = deepcopy(self.events)
        edited[-1]['selected'] = 321
        with self.assertRaisesRegex(ProtocolError, 'selector chronology differs'):
            contract.normalize(self.points, self.fixture, edited)
        points = deepcopy(self.points)
        points[1]['state']['design_proposal_presentation']['elements']['proposal-no']['selected'] = False
        with self.assertRaisesRegex(ProtocolError, 'selected No or OK'):
            contract.normalize(points, self.fixture, self.events)


if __name__ == '__main__':
    unittest.main()
