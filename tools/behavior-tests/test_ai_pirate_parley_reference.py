"""Asset-free checks for the original Pirates Commlink refusal and retry."""

from copy import deepcopy
import hashlib
import unittest

from original_locations import LOCAL, VIEWPORT_SPACE, element_metadata, walk_geometry
from protocol import ProtocolError
from state_trace import ai_pirate_combat_contract as battle
from state_trace import ai_pirate_parley_contract as contract
from test_ai_peacekeeper_formers_reference import read_worlds


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-pirate-parley.json'


class OriginalPiratesParleyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.prior, cls.waters = read_worlds(contract.PREFIX_RECORD, battle.CASES)
        cls.points = cls.record['observations'][0]['output']['checkpoints']
        cls.final = cls.states['returned']['pirate_commlink_refusal']
        cls.postbattle = cls.waters[contract.POST_BATTLE]
        cls.events = cls.postbattle['pirate_naval_combat']['events']

    def test_exact_fresh_pair_continues_the_archived_original_battle(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], metadata['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for field in ('map_sha256', 'executable_sha256', 'roster_input_sha256'):
            self.assertEqual(metadata[field], self.prior['reference'][field])
        before = self.states[contract.POST_BATTLE]
        retired = {'pirate_naval_combat', 'terrain'}
        self.assertEqual({key: value for key, value in self.postbattle.items() if key not in retired},
                         {key: value for key, value in before.items() if key not in retired | {'parley_ui'}})
        grid = contract.census.recover_terrain(self.waters['year-2102']['terrain']['tiles'], self.postbattle['terrain'])
        self.assertEqual(before['terrain']['tiles'], grid)
        self.assertEqual(contract.normalize(self.points, self.events), self.final)

    def test_both_original_hails_refuse_and_ok_returns_to_commlink(self):
        self.assertEqual(tuple(self.states), contract.CHECKPOINTS)
        self.assertEqual(self.final['denials'], ['first-refusal', 'second-refusal'])
        self.assertEqual((self.final['peer_slot'], self.final['archived_battle_events']), (7, 18))
        for label, state in self.states.items():
            native, ui = state['diplomacy'], state['parley_ui']
            modal = int(label in contract.REFUSALS)
            self.assertEqual((native['modal'], native['session'], native['peer_slot'], native['commlink']), (modal, modal, 7, 0))
            geometry = ui['native_geometry']
            self.assertFalse(geometry['portrait_popup_visible'])
            visible = label in contract.LIST_VISIBLE
            self.assertEqual(ui['contact_list_visible'], visible)
            contacts, council = geometry['commlink_widgets']
            self.assertEqual((contacts['id'], contacts['child_count'], council['id'], council['parent'],
                              council['registry_index'], contacts['subtree_visible'], council['subtree_visible']),
                             ('commlink-list', 1, 'council', 'commlink-list', 0, visible, visible))

    def test_directed_words_and_seven_full_diplomatic_records_stay_settled(self):
        relation = self.postbattle['diplomacy']['relationships']
        self.assertEqual(set(relation), contract.ROSTER)
        self.assertEqual(self.final['settled_relationship_words'], [3355475992, 3355476248])
        for state in self.states.values():
            self.assertEqual(state['diplomacy']['relationships'], relation)
            for field in ('research', 'treasuries', 'players'):
                self.assertEqual(state[field], self.postbattle[field])

    def test_all_actor_locations_and_tiles_remain_at_the_postbattle_map(self):
        baseline = self.states[contract.POST_BATTLE]['terrain']['tiles']
        local = {tuple(tile) for tile in battle.SITES.values()}
        for state in self.states.values():
            self.assertEqual((state['turn'], state['native_camera']), (3, {'zoom_factor': 0, 'target_tile': [2, 76]}))
            grid = {tuple(row[1:3]): row for row in contract.census.recover_terrain(baseline, state['terrain'])}
            self.assertEqual(len(grid), 1600)
            self.assertEqual({tile for tile, row in grid.items() if row[4] is not None}, local)
            for domain in ('bases', 'units'):
                self.assertEqual(len(state[domain]), 8)
                expected = {actor['id']: {'tile': [actor['x'], actor['y']], 'visibility_mask': grid[actor['x'], actor['y']][6]}
                            for actor in state[domain]}
                self.assertEqual(state['native_entity_locations'][domain], expected)
                self.assertEqual(state[domain], self.postbattle[domain])

    def test_viewport_rectangles_support_the_actual_contact_and_ok_clicks(self):
        for label, state in self.states.items():
            view = state['parley_ui']['paint']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            boxes = {name: item['bounds'] for name, item in view['elements'].items()}
            if label in contract.REFUSALS:
                self.assertEqual(boxes, contract.NOTICE_BOUNDS | contract.LIST_BOUNDS)
                self.assertEqual(view['elements']['ok']['measurement'], 'painted-control')
            elif label in contract.LIST:
                self.assertEqual(boxes, contract.LIST_BOUNDS)
            else:
                self.assertEqual(boxes, {'mission-year': [789, 729, 889, 738], 'turn-complete': [839, 579, 957, 589]})
        for prior, (_, action, (x, y)) in zip(self.states, contract.STEPS):
            ui = self.states[prior]['parley_ui']
            if action in ('open-original-commlink', 'close-original-commlink'):
                x0, y0, x1, y1 = ui['native_geometry']['native_commlink_button']
            else:
                name = 'contact' if action == 'hail-original-svensgaard' else 'ok'
                x0, y0, x1, y1 = ui['paint']['elements'][name]['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_native_widget_locations_use_the_paired_screenshot_viewport(self):
        output = self.record['observations'][0]['output']
        council_bounds = [('commlink_widgets', 1, key) for key in ('viewport_bounds', 'local_bounds')]
        council_rows = [row for row in walk_geometry(output, ('rectangle',)) if row[1][-3:] in council_bounds]
        self.assertEqual(len(council_rows), 2 * len(self.points))
        for _, path, _, phase, space, bounds in council_rows:
            with self.subTest(phase=phase, space=space):
                metadata = element_metadata(output, path, space)
                self.assertEqual(metadata['element_state']['subtree_visible'], phase in contract.LIST_VISIBLE)
                if space == VIEWPORT_SPACE:
                    self.assertEqual(metadata['viewport_size'], [1024, 768])
                    self.assertEqual(bounds, [896, 474, 1017, 492])
                else:
                    self.assertEqual(space, LOCAL)
                    self.assertNotIn('viewport_size', metadata)
                    self.assertEqual(bounds, [10, 117, 131, 135])

    def test_guards_reject_an_extra_relation_mutation_or_unobserved_choice(self):
        for mutation in ('modal', 'unrelated-faction', 'choice-list', 'acknowledgment'):
            with self.subTest(mutation=mutation):
                points = deepcopy(self.points)
                state = points[2]['state']
                if mutation == 'modal':
                    state['diplomacy']['peer_slot'] = 6
                elif mutation == 'unrelated-faction':
                    state['diplomacy']['relationships']['player:3']['status'][1] ^= 16
                elif mutation == 'choice-list':
                    state['parley_ui']['native_geometry']['portrait_popup_visible'] = True
                else:
                    state['parley_ui']['paint']['elements']['ok']['bounds'][0] += 1
                with self.assertRaises(ProtocolError):
                    contract.normalize(points, self.events)


if __name__ == '__main__':
    unittest.main()
