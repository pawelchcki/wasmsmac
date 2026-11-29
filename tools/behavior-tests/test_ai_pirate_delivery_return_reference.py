"""Asset-free checks for the Pirates' original return after offshore delivery."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_pirate_delivery_return_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-pirate-delivery-return.json'


class OriginalPirateDeliveryReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = [point['state'] for point in cls.points]
        cls.result = cls.states[-1]['pirate_delivery_return']
        cls.events = cls.result['events']
        cls.old = read_json(contract.PREFIX_RECORD)
        prior_suite = read_json(contract.prior.CASES)
        cls.prefix = validate_observations(cls.old, prior_suite)[contract.PREFIX_CASE]['checkpoints'][-1]['state']

    def test_repeat_and_exact_delivery_endpoint(self):
        source = self.record['reference']
        self.assertEqual((self.record['repeat'], self.old['repeat'], source['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(source['prior_boarded_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('executable_sha256', 'map_sha256', 'roster_input_sha256'):
            self.assertEqual(source[key], self.old['reference'][key])
        prior = {key: value for key, value in self.prefix.items() if key != 'pirate_boarded_trace'}
        self.assertEqual({key: self.states[0][key] for key in prior}, prior)
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events, self.prefix), self.result)

    def test_original_retargets_before_moving_and_reaches_safe_haven(self):
        route = self.result['foil_return']
        self.assertEqual((route['from'], route['to']), ([2, 74], [2, 76]))
        entry, retarget, arrival, returned = [self.events[route[key]]
                                               for key in ('entry', 'first_retarget_sample', 'arrival_write', 'return')]
        self.assertEqual(entry['actors'][1]['order_words'], [37, 75])
        self.assertEqual((retarget['kind'], retarget['actors'][1]['order_words']), ('foil-position-write', [2, 76]))
        self.assertEqual((arrival['actors'][1]['tile'], arrival['actors'][1]['spent']), ([2, 76], 3))
        self.assertEqual((returned['result'], returned['actors'][1]['spent']), (0, 9))
        valid = [row['actors'][1]['tile'] for row in self.events if row['kind'] == 'foil-position-write'
                 and min(row['actors'][1]['tile']) >= 0]
        self.assertEqual(valid, [[2, 74], [2, 76]])

    def test_scout_has_independent_land_actions_and_foil_holds_next_round(self):
        self.assertEqual([row['tile'] for row in self.result['scout_steps']], [[3, 71], [4, 70]])
        self.assertFalse(self.result['scout_reboarded_observed_foil'])
        self.assertTrue(all(row['actors'][0]['order'] != 1 for row in self.events if 'actors' in row))
        self.assertEqual(self.events[40]['actors'][0]['order_words'], [4, 70])
        hold = self.result['foil_later_held']
        entered, returned = [self.events[hold[name]] for name in ('entry', 'return')]
        self.assertEqual((entered['actors'][1]['tile'], entered['actors'][1]['order_words']), ([2, 76], [2, 74]))
        self.assertEqual((returned['actors'][1]['tile'], returned['actors'][1]['order_words'], returned['result']),
                         ([2, 76], [2, 76], 1))
        self.assertFalse(any(event['kind'] == 'foil-position-write' and event['turn'] == 6 for event in self.events))

    def test_all_faction_location_and_hud_observations(self):
        for turn, state in enumerate(self.states, start=5):
            factions = {row['id'] for row in state['players']}
            self.assertEqual((len(factions), len(state['bases']), state['terrain']['tile_count']), (7, 8, 1600))
            self.assertEqual(set(state['treasuries']), factions)
            self.assertEqual(len(state['native_entity_locations']['units']), 10 if turn == 7 else 9)
            presentation = state['presentation']['paint']
            self.assertEqual((presentation['size'], presentation['space']), ([1024, 768], 'viewport-pixels-top-left'))
            self.assertEqual(presentation['elements']['mission-year']['label'], f'MISSION YEAR {2100 + turn}')
            self.assertEqual(presentation['elements']['gaia-city']['bounds'], [488, 324, 569, 335])
            self.assertEqual(state['route_tiles']['scout-final'][4], 66)
            self.assertEqual(state['route_tiles']['safe-haven'][4], 50)

    def test_new_rover_and_queue_are_settled_census_observations(self):
        before, after = self.states[-2:]
        self.assertEqual((len(before['units']), len(after['units'])), (9, 10))
        unit = after['units'][9]
        self.assertEqual((unit['prototype_id'], unit['home_native_slot'], unit['owner']), (448, 7, 'player:7'))
        self.assertEqual(after['native_entity_locations']['units'][unit['id']]['tile'], [37, 75])
        self.assertEqual((before['bases'][7]['project']['id'], after['bases'][7]['project']['id']), (448, 450))
        self.assertFalse(any(row.get('slot') == unit['native_slot'] for row in self.events))

    def test_rejects_mutated_launch_or_reboarding(self):
        fixture = dict(self.fixture, ordinary_continuation_turns=3)
        with self.assertRaisesRegex(ProtocolError, 'beyond two ordinary turns'):
            contract.normalize(self.points, fixture, self.events, self.prefix)
        events = deepcopy(self.events)
        events[24]['actors'][0]['order'] = 1
        with self.assertRaisesRegex(ProtocolError, 'changed its action edges'):
            contract.normalize(self.points, self.fixture, events, self.prefix)


if __name__ == '__main__':
    unittest.main()
