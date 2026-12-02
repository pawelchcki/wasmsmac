"""Verify same-process original Classic city, actor, interlude and save locations."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-reload-turn-110'
CASE = 'classic-rival-colony-cadence-continue-turn-130'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


def gaian_rovers(turn):
    return [unit for unit in turn['all_factions'][0]['units'] if unit['prototype'] == 64]


class ClassicRivalColonyTurn130Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_and_same_live_process(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2211]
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
                         ('map-after-workshop', current['checkpoint'], 'none'))

    def test_all_seven_factions_and_native_tile_offsets(self):
        self.assertEqual(self.record['observation_mode'], 'one-consecutive-original-campaign')
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2211, 130, 130))
        self.assertEqual(list(self.turns), list(range(2211, 2232)))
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
        self.assertEqual(turns, [2211, 2212, 2213, *range(2213, 2231)])
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], list(range(10,111,10)))
        self.assertEqual(receipts[-2:], self.parent['original_save_receipts'])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2221,2231),
                                       ('RIVALSEA.SAV','RIVALTIG.SAV'), strict=True):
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

    def test_book_of_planet_and_same_year_native_production_boundary(self):
        before, story, after = ('interlude-2213-before','interlude-2213-story','after-interlude-2213-map-before-turn')
        observed = self.record['same_year_interlude_native']
        keys = observed['native_sha256_by_checkpoint']
        states = observed['observed_worlds']
        self.assertEqual(keys[before], keys[story])
        self.assertNotEqual(keys[before], keys[after])
        self.assertEqual(keys[after], self.checkpoints['my2213-turn-complete']['native_world_sha256'])
        for stage, view in ((before,'book-of-planet-interlude-title'),(story,'book-of-planet-interlude-body'),(after,'map')):
            self.assertEqual(self.checkpoints[stage]['year'], 2213)
            self.assertEqual(self.checkpoints[stage]['observed_elements']['view'], view)
        self.assertEqual((self.actions[before]['bounds'], self.actions[before]['to']), ([211,482,811,502],story))
        self.assertEqual((self.actions[story]['input_viewport_point'], self.actions[story]['to']), ([314,326],after))
        self.assertEqual((self.actions[after]['bounds'], self.actions[after]['to']), (TURN_COMPLETE,'my2213-turn-complete'))
        old, new = states[keys[before]], states[keys[after]]
        for state, project, minerals, rover_count in ((old,64,18,1),(new,-38,0,2)):
            city = cities(state)[(67,57)]
            self.assertEqual((city['project'],city['minerals']), (project,minerals))
            units = gaian_rovers(state)
            self.assertEqual(len(units), rover_count)
            self.assertTrue(all(row['tile']==[67,57] and row['home']==0 for row in units))

    def test_physical_interlude_input_and_native_city_index(self):
        indexed = [row for row in campaign_locations(ROOT, ('rectangle','point')) if row['case'] == CASE]
        for stage in ('interlude-2213-before','interlude-2213-story'):
            self.assertTrue(any(row['space']==VIEWPORT_SPACE and row['checkpoint']==stage and
                                row['bounds']==self.actions[stage]['bounds'] for row in indexed))
        self.assertTrue(any(row['space']==MAP_TILE and row['checkpoint']=='MY2213' and
                            row['point']==[67,57] and row['actor']['kind']=='base' for row in indexed))

    def test_measured_gene_splicing_priorities_and_santiago_close_channel(self):
        award = 'my2218-advance'
        priorities = 'my2218-advance-after-research-breakthrough'
        geometry = self.checkpoints[award]['observed_elements']
        self.assertEqual(geometry['technology']['label'], 'GENE SPLICING')
        self.assertEqual((self.actions[award]['bounds'], self.actions[award]['to']), ([252,649,772,669],priorities))
        geometry = self.checkpoints[priorities]['observed_elements']
        self.assertEqual([row['discipline'] for row in geometry['choices']], ['EXPLORE','DISCOVER','BUILD','CONQUER'])
        self.assertEqual([row['discipline'] for row in geometry['choices'] if row['checked']], ['EXPLORE'])
        self.assertEqual((self.actions[priorities]['label'], self.actions[priorities]['bounds']), ('OK',[182,436,839,456]))
        opening, no_focused = self.record['incoming_channel_checkpoints']
        boundary, changed = self.checkpoints[opening], self.checkpoints[no_focused]
        for entry in (boundary, changed):
            info = entry['observed_elements']
            self.assertEqual(entry['year'], 2227)
            self.assertEqual(info['painted_mission_year']['label'], 'MISSION YEAR 2226')
            self.assertIn('COLONEL SANTIAGO OF THE SPARTANS ON CHANNEL 8', info['prompt']['label'])
        self.assertEqual(boundary['native_world_sha256'], changed['native_world_sha256'])
        for entry, selected in ((boundary,'YES, SWITCH TO MAIN VIEWSCREEN.'),(changed,'NO, CLOSE THE CHANNEL.')):
            self.assertEqual([row['label'] for row in entry['observed_elements']['choices'] if row['selected']], [selected])
        self.assertEqual((self.actions[opening]['bounds'],self.actions[opening]['to']), ([183,436,838,456],no_focused))
        self.assertEqual((self.actions[no_focused]['bounds'],self.actions[no_focused]['to']),
                         ([183,488,838,508],'my2227-advance-after-incoming-communications'))

    def test_hive_city_first_census_and_observed_follow_up(self):
        site = (68,40)
        earlier = self.turns[2225]
        self.assertNotIn(site, cities(earlier))
        self.assertTrue(any(row['tile']==list(site) and row['prototype_name']=='Colony Pod' and row['home']==1
                            for row in earlier['all_factions'][1]['units']))
        first, = self.record['first_new_rival_sites']
        self.assertEqual((first['year'],first['site']['name'],first['site']['owner']), (2226,'Seat of Proper Thought',2))
        for year, project, minerals in ((2226,130,10),(2227,130,16),(2228,130,20),
                                        (2229,130,22),(2230,139,0),(2231,139,2)):
            city = cities(self.turns[year])[site]
            self.assertEqual((city['project'],city['minerals'],city['population']), (project,minerals,1))
        earlier_roster, later_roster = [self.turns[year]['all_factions'][1]['units'] for year in (2229,2230)]
        def local_garrison(roster):
            return [row for row in roster if row['tile']==[68,40] and row['prototype']==130 and row['home']==21]
        self.assertFalse(local_garrison(earlier_roster))
        self.assertEqual(len(local_garrison(later_roster)), 1)

    def test_final_original_save_list_scroll_boundary(self):
        for stage in ('my2231-save-selector','my2231-save-typed'):
            geometry = self.checkpoints[stage]['observed_elements']
            self.assertEqual(geometry['entries'][0]['label'], 'AUTO')
            self.assertNotIn('..', [row['label'] for row in geometry['entries']])
            self.assertEqual([row['label'] for row in geometry['entries'] if row['selected']], ['RIVALSEA.SAV'])
            scroll = geometry['scroll_part']
            self.assertEqual(scroll['top_visible_entry'], 'AUTO')
            self.assertEqual(len(scroll['elements']), 3)

    def test_scoped_original_location_index_keeps_interlude_world_boundaries(self):
        relative = RECORDS.relative_to(ROOT) / f'{CASE}.json'
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT / relative, destination)
            indexed = list(campaign_locations(root, ('point', 'rectangle')))
        archive = read_json(ROOT / relative)
        measured = archive['same_year_interlude_native']
        self.assertEqual(sum(r.get('actor') is not None for r in indexed), 2184)
        self.assertEqual(sum(r['kind'] == 'rectangle' for r in indexed), 958)
        physical = [r for r in indexed if r['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(physical), 69)
        regions = {r['pointer']: r for r in indexed if r['kind'] == 'rectangle'}
        for click in physical:
            control = regions[click['control_pointer']]
            self.assertEqual(control['viewport_sha256'], click['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], click['point']))
        samples = [r for r in indexed if r['pointer'].startswith('/same_year_interlude_native/')]
        for checkpoint, receipt in measured['native_sha256_by_checkpoint'].items():
            points = [r for r in samples if r['checkpoint'] == checkpoint]
            self.assertEqual(len(points), 88)
            self.assertEqual({r['source_receipt_sha256'] for r in points}, {receipt})
            self.assertTrue(any(r['point'] == [67, 57] and r['actor']['kind'] == 'base' for r in points))
