"""Asset-free checks for the original TRACE720 input and advancement guards."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from compare import read_json
from protocol import ProtocolError, probe_request

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from state_trace import alien_crossfire_late_economic_terminal_pilot_original as pilot


class OriginalLateEconomicTerminalPilotTests(unittest.TestCase):
    def setUp(self):
        self.spec = probe_request(read_json(pilot.CASES))['cases'][0]['input']
        self.manifest = {
            'version': 1, 'save_name': 'TRACE720.SAV', 'byte_count': 123,
            'sha256': 'a' * 64, 'native_turn': 721, 'base_count': 1,
            'market': {'owner_slot': 2, 'deadline_turn': 726, 'stake': 1000,
                       'hq_base_slot': 0, 'hq_tile_xy': [1, 3]},
            'runtime': {'executable_sha256': 'b' * 64, 'assets_sha256': 'c' * 64,
                        'engine_version': 'wine-11.20'},
        }
        self.raw = {'turn': 721, 'players': [
            {'id': slot, 'faction_filename': name, 'alive': slot in (1, 2), 'is_human': slot == 1}
            for slot, name in pilot.opening.ROSTER.items()
        ], 'bases': [{'runtime_id': 0, 'owner': 2, 'x': 1, 'y': 3}]}
        self.context = {'turn': 721, 'modal_flag': 0, 'human_mask': 2, 'alive_mask': 6}
        self.markets = {f'player:{slot}': {'deadline_turn': 0, 'stake': 0} for slot in range(1, 8)}
        self.markets['player:2'] = {'deadline_turn': 726, 'stake': 1000}

    def test_manifest_rejects_wrong_save_turn_digest_and_market(self):
        self.assertEqual(pilot.validate_manifest(self.manifest, self.spec), self.manifest)
        for key, wrong in (('native_turn', 711), ('save_name', '../TRACE720.SAV'),
                           ('sha256', 'z' * 64), ('byte_count', True),
                           ('market', {**self.manifest['market'], 'owner_slot': 1}),
                           ('runtime', {})):
            with self.subTest(key=key), self.assertRaises(ProtocolError):
                pilot.validate_manifest({**self.manifest, key: wrong}, self.spec)

    def test_start_rejects_modal_wrong_selection_missing_slot_or_hq(self):
        pilot.start_guard(self.raw, self.context, pilot.READY, self.markets, 0x02, self.manifest)
        wrong_city = deepcopy(self.raw)
        wrong_city['bases'][0]['x'] = 3
        for raw, context, selection, bits in (
            (self.raw, {**self.context, 'modal_flag': 1}, pilot.READY, 2),
            (self.raw, self.context, {'mode': 1, 'selected_native_slot': 0}, 2),
            ({**self.raw, 'players': self.raw['players'][:-1]}, self.context, pilot.READY, 2),
            (self.raw, self.context, pilot.READY, 0),
            (wrong_city, self.context, pilot.READY, 2),
        ):
            with self.assertRaises(ProtocolError):
                pilot.start_guard(raw, context, selection, self.markets, bits, self.manifest)

    def test_start_rejects_another_active_market_and_turn_limit_is_bounded(self):
        other = {**self.markets, 'player:1': {'deadline_turn': 727, 'stake': 1000}}
        with self.assertRaises(ProtocolError):
            pilot.start_guard(self.raw, self.context, pilot.READY, other, 2, self.manifest)
        self.assertEqual(list(range(self.spec['start_turn'], self.spec['turn_limit'])),
                         [721, 722, 723, 724, 725, 726])
        self.assertEqual(self.spec['turn_complete_point'], [890, 584])

    def test_native_modal_stops_the_poll_before_a_ready_click(self):
        blocked = {**self.context, 'modal_flag': 1}
        with patch.object(pilot, 'picture'), patch.object(pilot, 'context_at', return_value=blocked), patch.object(
                pilot, 'read_boundary', return_value={'status': 'native-modal-observed'}) as boundary:
            observed, result = pilot.wait_ready(None, None, None, Path('unused'), 726, [890, 584])
        self.assertIsNone(observed)
        self.assertEqual(result['status'], 'native-modal-observed')
        self.assertEqual(boundary.call_args.args[-2:], (blocked, 'native-modal-observed'))

    def test_exact_award_and_card_paint_required(self):
        award = {'title': {'painted_label': 'APPLIED RELATIVITY'},
                 'ok': {'painted_label': 'OK', 'control_bounds': pilot.AWARD_OK}}
        self.assertEqual(pilot.award_input(award)['click_viewport_point'], [512, 658])
        with self.assertRaises(pilot.VisionError):
            pilot.award_input({**award, 'title': {'painted_label': 'OTHER'}})
        card = {'card_bounds': pilot.CHOICE, 'title': {'lines': [
            {'painted_label': 'ADV. ECOLOGICAL', 'bounds': pilot.CHOICE_LINES[0]},
            {'painted_label': 'ENGINEERING', 'bounds': pilot.CHOICE_LINES[1]},
        ]}}
        chooser = {'caption': {'painted_label': 'SELECT RESEARCH GOAL'}, 'cards': [card]}
        result = pilot.chooser_input(chooser)
        self.assertTrue(pilot.contains(pilot.CHOICE, result['click_viewport_point']))
        with self.assertRaises(pilot.VisionError):
            pilot.chooser_input({**chooser, 'cards': [card, card]})
        card['title']['lines'][1]['bounds'] = [646, 240, 740, 252]
        with self.assertRaises(pilot.VisionError):
            pilot.chooser_input(chooser)

    def test_research_native_guards_before_and_after(self):
        raw = deepcopy(self.raw)
        raw['turn'] = 726
        gaian = raw['players'][0]
        gaian.update(owned_tech_ids=[9], research_target=-1, research_accumulated=0)
        context = {**self.context, 'turn': 726, 'modal_flag': 1}
        hqs = [{'owner_slot': 2, 'base_slot': 0, 'tile_xy': [1, 3]},
               {'owner_slot': 1, 'base_slot': 1, 'tile_xy': [2, 4]}]
        pilot.research_guard(raw, context, pilot.READY, self.markets, hqs, False)
        for markets, headquarters in (({**self.markets, 'player:2': {}}, hqs), (self.markets, hqs[:1])):
            if not markets['player:2']:
                markets['player:2'] = {'deadline_turn': 0, 'stake': 0}
            with self.assertRaises(ProtocolError):
                pilot.research_guard(raw, context, pilot.READY, markets, headquarters, False)
        gaian['research_target'] = 62
        ready = {**context, 'modal_flag': 0}
        self.assertEqual(pilot.research_guard(raw, ready, pilot.READY, self.markets, hqs, True)
                         ['gaian_research_target'], 62)
        gaian['research_accumulated'] = 1
        with self.assertRaises(ProtocolError):
            pilot.research_guard(raw, ready, pilot.READY, self.markets, hqs, True)

    def test_exact_projection_keeps_route_fields_and_leaves_ambient_world_private(self):
        row = {'players': self.raw['players'], 'actors': ['private'], 'base_projects': ['private'],
               'camera': [1, 2], 'markets': self.markets, 'input': {'click_viewport_point': [890, 584]}}
        full = {'trace': [row], 'research_events': [{'stage': 'award'}], 'boundary': row}
        scoped = pilot.repeat_projection(full)
        self.assertEqual(scoped['trace'][0]['camera'], row['camera'])
        self.assertEqual(scoped['trace'][0]['markets'], row['markets'])
        self.assertEqual(scoped['trace'][0]['input'], row['input'])
        self.assertEqual(len(scoped['trace'][0]['faction_slots']), 7)
        self.assertNotIn('actors', scoped['boundary'])
        self.assertEqual(full['boundary']['actors'], ['private'])
