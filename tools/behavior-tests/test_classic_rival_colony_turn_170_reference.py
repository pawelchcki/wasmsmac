"""Verify original Classic project race, same-process authoring, and cadence saves."""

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
PARENT = 'classic-rival-colony-cadence-continue-turn-150'
CASE = 'classic-rival-colony-cadence-continue-turn-170'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}



class ClassicRivalColonyTurn170Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_and_same_live_process(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2251]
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
                         ('my2251-after-save', current['checkpoint'], 'none'))

    def test_all_seven_factions_and_native_tile_offsets(self):
        self.assertEqual(self.record['observation_mode'], 'one-consecutive-original-campaign')
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2251, 170, 170))
        self.assertEqual(list(self.turns), list(range(2251, 2272)))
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
        self.assertEqual(turns, list(range(2251, 2271)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], list(range(10, 151, 10)))
        self.assertEqual(receipts[-2:], self.parent['original_save_receipts'])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2261,2271),
                                       ('RIVALLYN.SAV','RIVALZEB.SAV'), strict=True):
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

    def test_same_year_rover_formers_preview_apply_and_production_choice(self):
        branch = self.record['milestone_workshop']
        self.assertTrue(branch['same_original_process'])
        self.assertEqual((branch['year'],branch['checkpoint_count'],branch['input_count']), (2261,16,15))
        source = self.record['original_save_receipts'][0]
        expected = source['prior_saves_preserved'] | {source['file']:source['sha256']}
        self.assertEqual(branch['protected_saves'], expected)
        self.assertEqual(branch['native_world_before_sha256'], source['before_native_sha256'])
        self.assertNotEqual(branch['native_world_before_sha256'], branch['native_world_after_sha256'])
        before, after = branch['gaia_before'], branch['gaia_after']
        self.assertEqual((before['tile'],before['runtime_id'],before['population'],before['project'],before['minerals']),
                         ([67,57],0,5,-38,0))
        self.assertEqual(after, before | {'project':68,'project_design':'Rover Formers'})
        self.assertEqual(after['waiting'], [])
        for statement in branch['observer_handoff']:
            self.assertEqual(statement['input'], 'none')
            for key in ('from','to'):
                self.assertEqual(self.checkpoints[statement[key]]['native_world_sha256'], statement['native_world_sha256'])
        prefix = 'my2261-workshop-'
        self.assertEqual(self.checkpoints[prefix+'city-budget']['observed_elements']['measured_budget']['treasury']['value'],62)
        allocations = self.checkpoints[prefix+'city-budget']['observed_elements']['measured_budget']
        self.assertEqual(allocations['mineral_intake_and_support']['label'],'005 - 004')
        self.assertEqual(allocations['mineral_surplus']['label'],'= +001*')
        draft, = branch['registry_delta_by_checkpoint']['rover-former-draft']
        self.assertEqual(draft['before']['id'], 63)
        scratch, registered = branch['registry_delta_by_checkpoint']['rover-former-applied']
        self.assertEqual(scratch['after']['id'], 63)
        self.assertEqual((registered['before']['id'],registered['before']['name'],registered['after']['name']),
                         (68,'','Rover Formers'))
        for stage in ('rover-former-draft','rover-former-applied'):
            elements = self.checkpoints[prefix+stage]['observed_elements']['elements']
            labels = {row['id']:row['label'] for row in elements}
            self.assertEqual((labels['design'],labels['cost'],labels['stats']), ('ROVER FORMERS','COST: 50','0-1-2'))
        choice = self.checkpoints[prefix+'city-chooser']['observed_elements']
        focus = self.checkpoints[prefix+'city-chooser-rover-focus']['observed_elements']
        self.assertEqual((choice['selected_index'],focus['selected_index']), (11,6))
        self.assertEqual(choice['cards'][6]['option']['turn_estimate'], 50)
        self.assertEqual(self.actions[prefix+'city-chooser']['bounds'], [311,177,443,282])
        self.assertEqual(self.actions[prefix+'city-chooser-rover-focus']['bounds'], [512,505,612,525])

    def test_original_project_race_notices_and_native_retargets(self):
        before = ('my2258-advance','operations-believer-human-genome-built',[182,488,840,508])
        hive = ('my2258-advance-after-operations-believer-human-genome-built','netflash-hive-human-genome-cancelled',
                [182,422,840,442])
        university = ('my2258-advance-after-netflash-hive-human-genome-cancelled','netflash-university-human-genome-cancelled',
                      [182,422,840,442])
        for stage, view, bounds in (before,hive,university):
            self.assertEqual(self.checkpoints[stage]['observed_elements']['view'], view)
            self.assertEqual(self.actions[stage]['bounds'], bounds)
        self.assertEqual(self.actions[before[0]]['to'], hive[0])
        self.assertEqual(self.actions[hive[0]]['to'], university[0])
        samples = self.record['pending_site_samples']
        def project(stage,tile):
            city, = (row for row in samples[stage] if row['tile']==tile)
            return city['project'], city['minerals']
        self.assertEqual(project(before[0],[74,50]), (-39,0))
        self.assertEqual(project(hive[0],[74,50]), (395,0))
        self.assertEqual(project(before[0],[78,40]), (-39,88))
        self.assertEqual(project(hive[0],[78,40]), (-41,88))
        self.assertEqual(project(hive[0],[55,31]), (-39,81))
        self.assertEqual(project(university[0],[55,31]), (-41,81))
        final = 'my2271-advance'
        self.assertEqual(self.checkpoints[final]['observed_elements']['view'], 'operations-hive-weather-built')
        self.assertEqual(self.actions[final]['bounds'], [182,488,840,508])

    def test_peacekeepers_eliminated_through_actual_signal_and_native_census(self):
        notice = 'my2254-advance'
        view = self.checkpoints[notice]['observed_elements']
        self.assertEqual(view['view'], 'security-chief-peacekeepers-eradicated')
        self.assertTrue(any('THE BELIEVERS HAVE ERADICATED THE PEACEKEEPERS' in row['label'] for row in view['message']))
        self.assertEqual(self.actions[notice]['bounds'], [182,422,840,442])
        site = (12,40)
        self.assertEqual(cities(self.turns[2253])[site]['owner'],7)
        self.assertEqual(cities(self.turns[2254])[site]['owner'],6)
        for year in range(2254,2272):
            self.assertEqual(self.turns[year]['all_factions'][6], {'slot':7,'units':[],'cities':[]})

    def test_new_rival_sites_and_live_workshop_control_index(self):
        for year, pos, owner, name in ((2260,[49,45],4,'Morgan Interstellar'),(2262,[61,31],2,'Communal Nexus')):
            self.assertNotIn(tuple(pos), cities(self.turns[year-1]))
            city = cities(self.turns[year])[tuple(pos)]
            self.assertEqual((city['owner'],city['name'],city['population']), (owner,name,1))
        indexed = [row for row in campaign_locations(ROOT, ('rectangle','point')) if row['case'] == CASE]
        self.assertTrue(any(row['space']==MAP_TILE and row['checkpoint']=='MY2262' and row['point']==[61,31]
                            and row['actor']['kind']=='base' and row['actor']['owner_slot']==2 for row in indexed))
        for stage in ('city-budget-entry','workshop-entry','rover-former-draft','city-chooser','city-chooser-rover-focus'):
            key = 'my2261-workshop-'+stage
            self.assertTrue(any(row['space']==VIEWPORT_SPACE and row['checkpoint']==key and
                                row['bounds']==self.actions[key]['bounds'] for row in indexed))

    def test_settled_production_progress_and_pending_weather_completion(self):
        for year in range(2262,2272):
            with self.subTest(year=year):
                own = self.turns[year]['all_factions'][0]
                city = cities(self.turns[year])[(67,57)]
                self.assertEqual((city['project'],city['minerals'],city['waiting']), (68,year-2261,[]))
                self.assertFalse(any(row['prototype']==68 for row in own['units']))
        samples = self.record['pending_site_samples']
        years = ('my2270-advance-after-planetologist-hercules-approach','my2271-advance',
                 'my2271-advance-after-operations-hive-weather-built')
        before = cities(self.turns[2270])[(78,40)]
        self.assertEqual(before['minerals'],209)
        for stage, expected in zip(years[1:],((-41,0),(130,0)),strict=True):
            (site,) = (city for city in samples[stage] if city['tile']==[78,40])
            self.assertEqual((site['project'],site['minerals']),expected)
        opening, no_focused = self.record['incoming_channel_checkpoints']
        first, second = self.checkpoints[opening], self.checkpoints[no_focused]
        self.assertIn('COLONEL SANTIAGO OF THE SPARTANS ON CHANNEL 6', first['observed_elements']['prompt']['label'])
        self.assertEqual(first['native_world_sha256'], second['native_world_sha256'])
        self.assertEqual(self.actions[opening]['bounds'],[183,436,838,456])
        self.assertEqual(self.actions[no_focused]['bounds'],[183,488,838,508])

    def test_scoped_live_original_locations_include_workshop_and_pending_rival_cities(self):
        relative = RECORDS.relative_to(ROOT) / f'{CASE}.json'
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT / relative, destination)
            indexed = list(campaign_locations(root, ('point', 'rectangle')))
        native = [r for r in indexed if r['space'] == MAP_TILE]
        regions = {r['pointer']: r for r in indexed if r['kind'] == 'rectangle'}
        clicks = [r for r in indexed if r['pointer'].startswith('/actual_inputs/')]
        self.assertEqual((len(native), len(regions), len(clicks)), (2287, 1745, 88))
        for click in clicks:
            target = regions[click['control_pointer']]
            self.assertEqual(target['viewport_sha256'], click['viewport_sha256'])
            self.assertTrue(contains(target['bounds'], click['point']))
        pending = [r for r in native if r['pointer'].startswith('/pending_site_samples/')]
        self.assertEqual(len(pending), 16)
        gaia = [r for r in native if r['pointer'].startswith('/milestone_workshop/')]
        self.assertEqual([(r['point'], r['production_project']) for r in gaia], [([67, 57], -38), ([67, 57], 68)])
        self.assertNotEqual(gaia[0]['source_receipt_sha256'], gaia[1]['source_receipt_sha256'])
