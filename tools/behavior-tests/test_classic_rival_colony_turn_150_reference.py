"""Verify same-process original Classic city, actor, research and save locations."""

from pathlib import Path
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-continue-turn-130'
CASE = 'classic-rival-colony-cadence-continue-turn-150'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}



class ClassicRivalColonyTurn150Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_and_same_live_process(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2231]
        for field in ('all_factions', 'neutral_units', 'tile_sample_sha256'):
            self.assertEqual(previous[field], current[field])
        source = self.record['provenance']
        self.assertEqual(source['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(source['viewport'], VIEWPORT)
        self.assertEqual(source['map_dimensions'], [80, 80])
        for key in ('assets_sha256', 'adapter_sha256', 'projector_sha256', 'raw_capture_sha256',
                    'predeclared_scope_sha256', 'parent_observation_sha256', 'live_observer_change_receipt_sha256'):
            self.assertTrue(digest(source[key]), key)
        receipt = self.parent['original_save_receipts'][-1]
        handoff = self.record['same_process_trace_handoff']
        self.assertEqual(handoff['native_world_sha256'], receipt['before_native_sha256'])
        self.assertEqual(handoff['native_world_sha256'], current['provenance']['native_world_sha256'])
        self.assertEqual((handoff['from'], handoff['to'], handoff['input']),
                         ('my2231-after-save', current['checkpoint'], 'none'))

    def test_all_seven_factions_and_native_tile_offsets(self):
        self.assertEqual(self.record['observation_mode'], 'one-consecutive-original-campaign')
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2231, 150, 150))
        self.assertEqual(list(self.turns), list(range(2231, 2252)))
        for year, turn in self.turns.items():
            with self.subTest(year=year):
                self.assertEqual(turn['completed_ordinary_turns'], year - 2101)
                self.assertEqual([row['slot'] for row in turn['all_factions']], list(range(1, 8)))
                self.assertTrue(digest(turn['tile_sample_sha256']))
                for faction in turn['all_factions'] + [{'slot': 0, 'units': turn['neutral_units'], 'cities': []}]:
                    for row in faction['cities'] + faction['units']:
                        x, y = row['tile']
                        self.assertEqual(row['owner'], faction['slot'])
                        self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
                        self.assertEqual(row['tile_offset_bytes'], 44 * (40 * y + x // 2))
                fields = self.checkpoints[turn['checkpoint']]
                self.assertEqual(fields['year'], year)
                self.assertEqual(fields['observed_elements']['turn_complete']['bounds'], TURN_COMPLETE)
                self.assertEqual(fields['native_world_sha256'], turn['provenance']['native_world_sha256'])
        turns = [self.checkpoints[action['from']]['year'] for action in self.actions.values()
                 if action['label'] == 'TURN COMPLETE']
        self.assertEqual(turns, list(range(2231, 2251)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], list(range(10, 131, 10)))
        self.assertEqual(receipts[-2:], self.parent['original_save_receipts'])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2241,2251),
                                       ('RIVALOWL.SAV','RIVALYAK.SAV'), strict=True):
            self.assertEqual((receipt['turns'], receipt['year'], receipt['file']), (year - 2101, year, name))
            self.assertGreater(receipt['size'], 4096)
            self.assertTrue(digest(receipt['sha256']))
            self.assertEqual(receipt['prior_saves_preserved'], prior)
            self.assertEqual(receipt['observed_game_relative_path'].casefold(), f'saves/{name.casefold()}')
            stage = self.turns[year]['checkpoint']
            selector, typed, returned = (f'my{year}-{end}' for end in ('save-selector','save-typed','after-save'))
            self.assertEqual((self.actions[stage]['key'], self.actions[stage]['to']), ('ctrl+s',selector))
            self.assertEqual((self.actions[selector]['key'], self.actions[selector]['to']), (name,typed))
            self.assertEqual((self.actions[typed]['label'], self.actions[typed]['to']), ('OK',returned))
            for boundary in (stage,selector,typed,returned):
                self.assertEqual(self.checkpoints[boundary]['native_world_sha256'], receipt['before_native_sha256'])
            paint = self.checkpoints[selector]['observed_elements']
            self.assertEqual(paint['filename']['bounds'], [362, 476, 662, 496])
            self.assertEqual(paint['ok']['bounds'], [364, 502, 510, 522])
            prior[name] = receipt['sha256']

    def test_rival_founding_production_and_owner_change(self):
        site = (5, 29)
        earlier = self.turns[2236]
        self.assertNotIn(site, cities(earlier))
        self.assertTrue(any(row['tile'] == list(site) and row['prototype_name'] == 'Colony Pod' and row['home'] == 9
                            for row in earlier['all_factions'][6]['units']))
        (first,) = self.record['first_new_rival_sites']
        self.assertEqual((first['year'], first['site']['name'], first['site']['owner']), (2237, 'U.N. Humanity Base', 7))
        for year, owner, project, minerals in ((2237,7,448,10),(2239,7,448,22),(2240,7,452,0),
                                                (2250,7,448,23),(2251,2,130,0)):
            with self.subTest(year=year):
                city = cities(self.turns[year])[site]
                self.assertEqual((city['owner'],city['project'],city['minerals'],city['population']), (owner,project,minerals,1))
        for year, owner, prototype, home in ((2240,7,448,22),(2251,2,131,1)):
            units = self.turns[year]['all_factions'][owner-1]['units']
            (actor,) = (row for row in units if row['tile'] == list(site))
            self.assertEqual((actor['prototype'],actor['home']), (prototype,home))
        indexed = [row for row in campaign_locations(ROOT, ('point',)) if row['case'] == CASE]
        self.assertTrue(any(row['space'] == MAP_TILE and row['checkpoint'] == 'MY2251' and row['point'] == [5,29]
                            and row['actor']['kind'] == 'base' and row['actor']['owner_slot'] == 2 for row in indexed))

    def test_observed_authorization_research_and_design_viewing_offer(self):
        notice, award, offer = ('my2244-advance','my2248-advance','my2248-advance-after-research-breakthrough')
        netflash = self.checkpoints[notice]['observed_elements']
        self.assertEqual(netflash['view'], 'netflash-university-human-genome')
        self.assertTrue(any('THE HUMAN GENOME PROJECT' in line['label'] for line in netflash['message']))
        self.assertEqual(self.actions[notice]['bounds'], [182,422,840,442])
        unlock = self.checkpoints[award]['observed_elements']
        self.assertEqual(unlock['technology']['label'], 'DOCTRINE: FLEXIBILITY')
        self.assertEqual(self.actions[award]['to'], offer)
        chooser = self.checkpoints[offer]['observed_elements']
        self.assertEqual(chooser['view'], 'design-proposals')
        self.assertEqual([row['label'] for row in chooser['choices'] if row['selected']], ['NO.'])
        self.assertEqual((self.actions[offer]['label'],self.actions[offer]['bounds']), ('OK',[182,392,839,412]))
        indexed = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == CASE]
        self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == offer and
                            row['bounds'] == self.actions[offer]['bounds'] for row in indexed))

    def test_save_selected_alias_and_scroll_windows(self):
        for year, top, focused in ((2241,'RIVALBEE.SAV','RIVALTIG.SAV'),(2251,'..','RIVALOWL.SAV')):
            selector = self.checkpoints[f'my{year}-save-selector']['observed_elements']
            self.assertEqual(selector['scroll_part']['top_visible_entry'],top)
            self.assertEqual(len(selector['entries']),13)
            self.assertEqual([row['label'] for row in selector['entries'] if row['selected']], [focused])
