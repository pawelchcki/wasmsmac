"""Asset-free checks for the original University Secrets research bonus."""

from collections import Counter
from copy import deepcopy
import hashlib
import unittest

from protocol import ProtocolError
from state_trace import ai_stock_scout_removals_contract as losses
from state_trace import ai_university_bonus_contract as contract
from test_ai_peacekeeper_formers_reference import STOCK_CASES, read_worlds


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-university-bonus.json'
STOCK_LOSS = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-stock-scout-removals.json'


def census_of_actors(world):
    return Counter((row['owner'], row['prototype_id']) for row in world['units'])


class OriginalUniversityBonusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.prior, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.notice = cls.states['secrets-notice']
        cls.result = cls.worlds[-1]['university_research_bonus']
        cls.events = cls.result['events']

    def test_exact_fresh_pair_matches_archived_stock_boundaries(self):
        meta = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], meta['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(meta['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(meta[key], self.prior['reference'][key])
        _, independently_observed = read_worlds(STOCK_LOSS, losses.CASES)
        for label in ('year-2126', 'year-2127'):
            world = self.states[label]
            projection = {key: world[key] for key in contract.WORLD_KEYS}
            self.assertEqual(projection, self.stock[label])
            self.assertEqual(projection, {key: independently_observed[label][key] for key in contract.WORLD_KEYS})
        self.assertEqual(contract.normalize(self.worlds, self.events, self.result['technology_labels']), self.result)

    def test_first_award_crosses_threshold_and_precedes_open_notice(self):
        entry, threshold, acquisition, wrote = self.events[:4]
        self.assertEqual((entry['city_slot'], entry['city_tile'], entry['contribution']), (2, [12, 8], 3))
        self.assertEqual((entry['labs'], threshold['labs'], threshold['required'], threshold['target']), (21, 24, 22, 48))
        self.assertEqual((acquisition['arguments'], wrote['technology']), ([3, 48, 0, 0], 48))
        self.assertEqual(self.notice['notice_execution']['native_event_prefix'],
                         [row['kind'] for row in (entry, threshold, acquisition, wrote)])
        self.assertEqual(self.notice['research'][contract.OWNER],
                         {'accumulated': 24, 'target_id': -1, 'owned_tech_ids': [0, 2, 3, 4, 32, 48]})
        self.assertEqual(self.events[4]['kind'], 'acquisition-return')

    def test_after_ok_bonus_acquisition_precedes_next_research(self):
        self.assertEqual(len(self.events), 13)
        first, second = [row for row in self.events if row['kind'] == 'chooser-return']
        self.assertEqual([(row['labs'], row['target'], row['result']) for row in (first, second)],
                         [(0, -1, 44), (0, -1, 1)])
        index = self.events.index(first)
        grant, wrote = self.events[index + 1:index + 3]
        self.assertEqual((grant['kind'], grant['arguments'], grant['labs'], grant['target']),
                         ('acquisition-entry', [3, 44, 0, 0], 0, -1))
        self.assertEqual((wrote['kind'], wrote['technology'], wrote['depth']), ('ownership-write', 44, 1))
        self.assertEqual(self.worlds[-1]['research'][contract.OWNER],
                         {'accumulated': 0, 'target_id': 1, 'owned_tech_ids': [0, 2, 3, 4, 32, 44, 48]})

    def test_notice_contains_measured_frame_and_original_acknowledgment(self):
        view = self.notice['presentation']
        self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
        elements = view['elements']
        self.assertEqual({key: item['bounds'] for key, item in elements.items()}, contract.NOTICE_BOUNDS)
        self.assertEqual((elements['notice-panel']['measurement'], elements['ok']['measurement']),
                         ('painted-frame', 'painted-control'))
        self.assertEqual((elements['title']['label'], elements['ok-label']['label']),
                         ('SECRETS OF THE HUMAN BRAIN', 'OK'))
        left, top, right, bottom = elements['ok-label']['bounds']
        x, y = contract.OK_CLICK
        self.assertTrue(left <= x < right and top <= y < bottom)
        for world in (self.worlds[0], self.worlds[-1]):
            viewport = world['presentation']
            self.assertEqual({key: item['bounds'] for key, item in viewport['elements'].items()}, {
                'mission-year': [789, 729, 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })

    def test_original_locations_of_all_actors_survive_the_open_notice(self):
        before, during, after = [census_of_actors(world) for world in self.worlds]
        self.assertEqual(before - during, {('player:2', 2): 1})
        self.assertEqual(during - after, {('player:3', 2): 1, ('player:4', 2): 1, ('player:7', 2): 1})
        baseline = self.worlds[0]['terrain']['tiles']
        for world, count in zip(self.worlds, (12, 11, 8), strict=True):
            self.assertEqual((len(world['players']), len(world['bases']), len(world['units'])), (7, 7, count))
            self.assertEqual(set(world['research']), contract.OWNERS)
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)
            rows = contract.census.recover_terrain(baseline, world['terrain'])
            grid = {tuple(row[1:3]): row for row in rows}
            self.assertEqual(len(grid), 1600)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': grid[row['x'], row['y']][6]}
                            for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            cap = world['native_entity_locations']['bases'][self.result['capital']]
            self.assertEqual(cap, {'tile': [12, 8], 'visibility_mask': 8})

    def test_rejects_unobserved_bonus_timing_selection_or_geometry(self):
        for changed in ('notice-tech', 'prefix', 'bonus-target', 'layout'):
            with self.subTest(changed=changed):
                events, worlds = deepcopy(self.events), deepcopy(self.worlds)
                notice = worlds[1]
                if changed == 'notice-tech':
                    notice['research'][contract.OWNER]['owned_tech_ids'].append(44)
                elif changed == 'prefix':
                    notice['notice_execution']['native_event_prefix'].append('acquisition-return')
                elif changed == 'bonus-target':
                    next(row for row in events if row['kind'] == 'chooser-return')['result'] = 1
                else:
                    notice['presentation']['elements']['ok']['bounds'][0] -= 1
                with self.assertRaises(ProtocolError):
                    contract.normalize(worlds, events, self.result['technology_labels'])


if __name__ == '__main__':
    unittest.main()
