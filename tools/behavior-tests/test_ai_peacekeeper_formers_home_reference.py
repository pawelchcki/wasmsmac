"""Asset-free checks for the original Peacekeeper Formers home-field observations."""

from copy import deepcopy
import hashlib
import unittest

from protocol import ProtocolError
from state_trace import ai_peacekeeper_formers_home_contract as contract
from state_trace import ai_spartan_expansion_contract as census
from test_ai_peacekeeper_formers_reference import SENSOR_CASES, SENSOR_RECORD, STOCK_CASES, read_worlds


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-peacekeeper-formers-home.json'


def actor(world):
    match, = [row for row in world['units'] if row['id'] == contract.ACTOR]
    return match


class OriginalPeacekeeperFormersHomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.prior, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['formers_home_field']
        cls.events = cls.result['events']

    def test_exact_fresh_pair_matches_archived_stock_and_sensor_boundaries(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], metadata['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(metadata[key], self.prior['reference'][key])
        for name in ('year-2115', 'year-2116', 'year-2118'):
            observed = self.states[name]
            self.assertEqual({key: observed[key] for key in contract.WORLD_KEYS}, self.stock[name])
        _, later = read_worlds(SENSOR_RECORD, SENSOR_CASES)
        self.assertEqual(actor(self.states['year-2118']), actor(later['year-2118']))
        self.assertEqual(contract.normalize(self.worlds, self.events), self.result)

    def test_native_home_references_foreign_cities_while_owner_stays_fixed(self):
        self.assertEqual([actor(world)['home_native_slot'] for world in self.worlds], [6, 3, 4, 5])
        expected = [('U.N. Headquarters', 'player:7', 14, 60), ('Morgan Industries', 'player:4', 37, 53),
                    ('Sparta Command', 'player:5', 32, 20), ('New Jerusalem', 'player:6', 9, 13)]
        for world, city in zip(self.worlds, expected, strict=True):
            current = actor(world)
            self.assertEqual((current['native_slot'], current['owner'], current['prototype_id']), (9, 'player:7', 1))
            home, = [base for base in world['bases'] if base['id'] == current['home_base']]
            self.assertEqual((home['name'], home['owner'], home['x'], home['y']), city)

    def test_original_callee_changes_city_word_before_home_store_and_dispatch(self):
        self.assertEqual(len(self.events), 24)
        expected = [(3, 4, [37, 53], 24576, 24608), (4, 5, [32, 20], 8192, 8224), (5, 6, [9, 13], 8192, 8224)]
        for index, (slot, owner, tile, before, after) in enumerate(expected):
            rows = self.events[index * 8:(index + 1) * 8]
            self.assertEqual([row['turn'] for row in rows], [index + 15] * 8)
            self.assertEqual(tuple(row['kind'] for row in rows), contract.PHASES)
            _, _, word, write, returned, dispatch, _, _ = rows
            self.assertEqual((word['mask'], word['referenced_city']), (32, dict(slot=slot, owner=owner, tile=tile, flags=before)))
            self.assertEqual(write['referenced_city'], dict(slot=slot, owner=owner, tile=tile, flags=after))
            self.assertEqual(write['actor'], dict(word['actor'], home=slot))
            self.assertEqual(returned['actor'], dispatch['actor'])

    def test_only_middle_native_action_moves_the_original_formers(self):
        positions = []
        for entry, end in zip(self.events[6::8], self.events[7::8], strict=True):
            start, finish = entry['actor'], end['actor']
            self.assertEqual((end['result'], start['order'], start['spent'], finish['order'], finish['spent']),
                             (0, 24, 0, 0, 3))
            self.assertEqual((start['owner'], start['home']), (finish['owner'], finish['home']))
            positions.append(((start['x'], start['y']), (finish['x'], finish['y'])))
        self.assertEqual(positions, [((14, 58), (14, 58)), ((14, 58), (14, 56)), ((14, 56), (14, 56))])

    def test_all_faction_world_locations_and_measured_viewport(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            self.assertEqual((len(world['players']), len(world['bases']), len(world['units'])), (7, 7, 10))
            self.assertEqual(set(world['research']), contract.OWNERS)
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            terrain = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in terrain}
            self.assertEqual(len(index), 1600)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })
            self.assertTrue(all(row['measurement'] == 'glyph-pixels' for row in view['elements'].values()))

    def test_rejects_changed_live_write_return_order_and_settled_location(self):
        for changed in ('word', 'owner', 'order', 'location'):
            with self.subTest(changed=changed):
                worlds, events = deepcopy(self.worlds), deepcopy(self.events)
                if changed == 'word':
                    events[3]['referenced_city']['flags'] = 8192
                elif changed == 'owner':
                    events[3]['actor']['owner'] = 4
                elif changed == 'order':
                    events[4], events[5] = events[5], events[4]
                else:
                    actor(worlds[2])['y'] = 58
                with self.assertRaises(ProtocolError):
                    contract.normalize(worlds, events)


if __name__ == '__main__':
    unittest.main()
