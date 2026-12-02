"""Verify native Classic colony positions and turn-100/110 original save cadence."""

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
PARENT = 'classic-rival-colony-cadence-reload-turn-090'
CASE = 'classic-rival-colony-cadence-reload-turn-110'
VIEWPORT = [1024, 768]
TURN_COMPLETE = [783, 572, 1016, 595]


def cities(turn):
    return {tuple(row['tile']): row for player in turn['all_factions'] for row in player['cities']}


class ClassicRivalColonyTurn110Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = read_json(RECORDS / f'{PARENT}.json')
        cls.record = read_json(RECORDS / f'{CASE}.json')
        cls.turns = {turn['year']: turn for turn in cls.record['settled_turns']}
        cls.checkpoints = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def test_exact_native_source_save_and_original_load_controls(self):
        previous = self.parent['settled_turns'][-1]
        current = self.turns[2191]
        for field in ('all_factions', 'neutral_units', 'tile_sample_sha256'):
            self.assertEqual(previous[field], current[field])
        source = self.record['provenance']['restart_source']
        receipt = self.parent['original_save_receipts'][-1]
        self.assertEqual((receipt['file'], receipt['year']), ('RIVALJAY.SAV', 2191))
        self.assertEqual(source['source_save_sha256'], receipt['sha256'])
        self.assertEqual(source['parent_trace_sha256'], self.parent['provenance']['raw_capture_sha256'])
        self.assertEqual(source['save_byte_count'], receipt['size'])
        self.assertEqual(source['source_world_sha256'], receipt['before_native_sha256'])
        self.assertEqual(source['source_world_sha256'], current['provenance']['native_world_sha256'])
        for flag in ('embedded_dest_absent_before_shadow', 'embedded_parent_resolves_to_new_private_game',
                     'owner_private_directory', 'different_source_destination_inode'):
            self.assertTrue(source[flag])
        overlap = self.record['source_native_overlap']
        self.assertTrue(overlap['parent_source_preserved'] and overlap['equal_all_native_fields'])
        self.assertEqual(overlap['native_changed_groups'], [])
        self.assertEqual(overlap['source_sha256'], overlap['loaded_sha256'])
        selector = self.checkpoints['reload-selector']['observed_elements']
        self.assertEqual(selector['filename_field']['label'], receipt['file'])
        self.assertEqual([row['label'] for row in selector['rows'] if row['selected']], [receipt['file']])
        confirms = self.checkpoints['reload-confirm-year']['observed_elements']
        self.assertEqual(confirms['mission_year']['label'], 'MISSION YEAR 2191')
        self.assertEqual(confirms['ok']['bounds'], [206, 468, 508, 488])
        load = self.record['load_inputs']
        self.assertEqual(load[-1]['to'], current['checkpoint'])
        self.assertEqual(load[-1]['bounds'], confirms['ok']['bounds'])
        for action in load:
            self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_all_seven_factions_and_original_turn_timing_at_each_settlement(self):
        self.assertEqual(self.record['observation_mode'], 'one-consecutive-original-campaign')
        source = self.record['provenance']
        self.assertEqual(source['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(source['viewport'], VIEWPORT)
        self.assertEqual(source['map_dimensions'], [80, 80])
        for key in ('assets_sha256', 'adapter_sha256', 'projector_sha256', 'raw_capture_sha256',
                    'predeclared_scope_sha256'):
            self.assertTrue(digest(source[key]), key)
        self.assertEqual((self.record['first_year'], self.record['turn_limit'], self.record['settled_ordinary_turns']), (2191, 110, 110))
        self.assertEqual(list(self.turns), list(range(2191, 2212)))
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
                self.assertEqual(fields['observed_elements']['view'], 'map')
                self.assertEqual(fields['observed_elements']['turn_complete']['bounds'], TURN_COMPLETE)
                self.assertEqual(fields['native_world_sha256'], turn['provenance']['native_world_sha256'])
        turns = [self.checkpoints[action['from']]['year'] for action in self.actions.values()
                 if action['label'] == 'TURN COMPLETE']
        self.assertEqual(turns, list(range(2191, 2211)))
        for action in self.actions.values():
            if 'input_viewport_point' in action:
                self.assertTrue(physical_bounds(action['bounds'], VIEWPORT))
                self.assertTrue(contains(action['bounds'], action['input_viewport_point']))

    def test_original_save_cadence_keeps_protected_files_and_unchanged_native_world(self):
        self.assertEqual(self.record['save_failures'], [])
        receipts = self.record['source_save_receipts']
        self.assertEqual([row['turns'] for row in receipts], [10, 20, 30, 40, 50, 60, 70, 80, 90])
        self.assertEqual(receipts[-1], self.parent['original_save_receipts'][-1])
        prior = {row['file']: row['sha256'] for row in receipts}
        for receipt, year, name in zip(self.record['original_save_receipts'], (2201, 2211),
                                       ('RIVALPIG.SAV', 'RIVALRAM.SAV'), strict=True):
            self.assertEqual((receipt['turns'], receipt['year'], receipt['file']), (year - 2101, year, name))
            self.assertGreater(receipt['size'], 4096)
            self.assertTrue(digest(receipt['sha256']))
            self.assertEqual(receipt['prior_saves_preserved'], prior)
            self.assertEqual(receipt['observed_game_relative_path'].casefold(), f'saves/{name.casefold()}')
            stage = self.turns[year]['checkpoint']
            selector, typed, returned = (f'my{year}-{end}' for end in ('save-selector', 'save-typed', 'after-save'))
            self.assertEqual((self.actions[stage]['key'], self.actions[stage]['to']), ('ctrl+s', selector))
            self.assertEqual((self.actions[selector]['key'], self.actions[selector]['to']), (name, typed))
            self.assertEqual((self.actions[typed]['label'], self.actions[typed]['to']), ('OK', returned))
            self.assertEqual(receipt['save_input_from'], typed)
            for boundary in (stage, selector, typed, returned):
                self.assertEqual(self.checkpoints[boundary]['native_world_sha256'], receipt['before_native_sha256'])
            paint = self.checkpoints[selector]['observed_elements']
            self.assertEqual(paint['filename']['bounds'], [362, 476, 662, 496])
            self.assertEqual(paint['ok']['bounds'], [364, 502, 510, 522])
            prior[name] = receipt['sha256']

    def test_first_native_city_and_all_measured_original_location_records(self):
        initial = cities(self.turns[2191])
        first = self.record['first_new_rival_sites']
        newly_seen = [(year, {tile: row for tile, row in cities(turn).items()
                             if tile not in initial and row['owner'] != 1})
                      for year, turn in self.turns.items()]
        first_settlement = next(((year, rows) for year, rows in newly_seen if rows), None)
        self.assertEqual(bool(first), bool(first_settlement))
        indexed = [row for row in campaign_locations(ROOT, ('rectangle', 'point')) if row['case'] == CASE]
        if first_settlement:
            year, rows = first_settlement
            self.assertEqual(year, first[0]['year'])
            self.assertEqual(set(rows), {(entry['site']['x'], entry['site']['y']) for entry in first})
            for item in self.record['followed_cities']:
                world = cities(self.turns[item['year']])
                for city in item['cities']:
                    tile = (city['x'], city['y'])
                    self.assertEqual(world[tile]['population'], city['population'])
                    self.assertEqual(world[tile]['project'], city['project'])
                    self.assertEqual(world[tile]['owner'], city['owner'])
                    self.assertTrue(any(row['space'] == MAP_TILE and row['checkpoint'] == f"MY{item['year']}" and
                                        row['point'] == list(tile) and row['actor']['kind'] == 'base' for row in indexed))
        for receipt in self.record['original_save_receipts']:
            stage = receipt['save_input_from']
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == self.actions[stage]['bounds'] for row in indexed))

    def test_same_process_observer_change_and_scout_rover_production(self):
        handoff = self.record['same_process_trace_handoff']
        self.assertEqual((handoff['from'], handoff['to'], handoff['input']),
                         ('my2201-after-save', 'my2201-adopted-same-process-map', 'none'))
        for stage in (handoff['from'], handoff['to']):
            self.assertEqual(self.checkpoints[stage]['native_world_sha256'], handoff['native_world_sha256'])
        capital = (67, 57)
        city = cities(self.turns[2196])[capital]
        self.assertEqual((city['project'], city['minerals']), (-27, 39))
        pending = self.record['pending_city_samples']['my2197-advance']
        self.assertEqual((pending['project'], pending['minerals']), (-27, 2))
        self.assertEqual(self.actions['my2197-operations-notice-before-proceed']['label'], 'PROCEED')
        self.assertEqual(self.actions['my2197-advance']['bounds'], [514, 472, 838, 492])
        for year, minerals in ((2197, 2), (2202, 17), (2203, 0), (2211, 16)):
            city = cities(self.turns[year])[capital]
            self.assertEqual((city['project'], city['minerals'], city['waiting']), (64, minerals, []))
        for turn in self.record['settled_turns'][:12]:
            self.assertFalse(any(row['prototype'] == 64 for row in turn['all_factions'][0]['units']))
        (rover,) = (row for row in self.turns[2203]['all_factions'][0]['units'] if row['prototype'] == 64)
        self.assertEqual((rover['runtime_id'], rover['owner'], rover['home'], rover['tile']), (57, 1, 0, [67, 57]))
        self.assertEqual(rover['prototype_name'], 'Scout Rover')
        self.assertEqual(len(cities(self.turns[2211])), 21)
        self.assertEqual(sum(len(faction['units']) for faction in self.turns[2211]['all_factions'])
                         + len(self.turns[2211]['neutral_units']), 59)

    def test_actual_rival_sites_info_notices_and_workshop_preview(self):
        for year, tile, earlier, name, owner, project, minerals in (
            (2204, (11, 65), 2203, 'Bunker 118', 5, 324, 10),
            (2205, (48, 18), 2204, 'Relativity School', 3, 192, 0),
            (2205, (7, 45), 2204, 'U.N. Education Agency', 7, 448, 10),
        ):
            with self.subTest(city=name):
                self.assertNotIn(tile, cities(self.turns[earlier]))
                row = cities(self.turns[year])[tile]
                self.assertEqual((row['name'], row['owner'], row['project'], row['minerals'], row['population']),
                                 (name, owner, project, minerals, 1))
        for stage, view, text, to in (
            ('my2204-advance', 'netflash-believer-human-genome', 'THE HUMAN GENOME PROJECT',
             'my2204-advance-after-netflash-believer-human-genome'),
            ('my2210-advance', 'planetologist-hercules-receded', 'HERCULES HAS RECEDED FROM PERIHELION',
             'my2210-advance-after-planetologist-hercules-receded'),
        ):
            point = self.checkpoints[stage]
            self.assertEqual(point['observed_elements']['view'], view)
            self.assertTrue(any(text in line['label'] for line in point['observed_elements']['message']))
            self.assertEqual((self.actions[stage]['label'], self.actions[stage]['bounds'], self.actions[stage]['to']),
                             ('OK', [182, 422, 840, 442], to))
            self.assertEqual(self.checkpoints[to]['year'], point['year'])
        self.assertEqual(self.record['incoming_channel_checkpoints'], [])
        workshop = self.record['workshop_after_save']
        self.assertTrue(workshop['same_original_process'])
        save = self.record['original_save_receipts'][-1]
        self.assertEqual((workshop['saved_source_sha256'], workshop['native_source_sha256']),
                         (save['sha256'], save['before_native_sha256']))
        self.assertEqual((workshop['native_design_id'], workshop['native_design_name']), (64, 'Scout Rover'))
        for stage in ('first-workshop', 'workshop-visible'):
            row = self.checkpoints[stage]
            labels = {item['id']: item['label'] for item in row['observed_elements']['elements']}
            self.assertEqual((labels['design-name'], labels['design-cost'], labels['prototype-state'], labels['design-stats']),
                             ('SCOUT ROVER', 'COST: 20', 'PROTOTYPE COMPLETE', '1-1-2'))
            self.assertEqual(row['native_world_sha256'], save['before_native_sha256'])
        self.assertEqual(self.actions['map-before-workshop']['key'], 'u')
        self.assertEqual(self.actions['first-workshop']['bounds'], [327, 725, 624, 745])
        self.assertEqual(self.actions['workshop-visible']['bounds'], [243, 515, 348, 535])
        self.assertEqual(self.checkpoints['map-after-workshop']['native_world_sha256'], save['before_native_sha256'])

    def test_scoped_original_location_index_keeps_post_save_workshop_controls(self):
        relative = Path('state_trace/original-campaign-observations') / f'{CASE}.json'
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            target = root / relative
            target.parent.mkdir(parents=True)
            copyfile(ROOT / relative, target)
            indexed = list(campaign_locations(root, ('point', 'rectangle')))
        regions = {row['pointer']: row for row in indexed if row['kind'] == 'rectangle'}
        clicks = [row for row in indexed if row['pointer'].startswith(('/actual_inputs/', '/load_inputs/'))]
        self.assertEqual((sum('actor' in r for r in indexed), len(regions), len(clicks)), (1564, 1040, 71))
        workshop = [row for row in clicks if 'workshop' in row['checkpoint']]
        self.assertEqual([(r['checkpoint'], r['label']) for r in workshop],
                         [('first-workshop', 'CONTINUE'), ('workshop-visible', 'DONE')])
        for click in clicks:
            rectangle = regions[click['control_pointer']]
            self.assertEqual(rectangle['viewport_sha256'], click['viewport_sha256'])
            self.assertTrue(contains(rectangle['bounds'], click['point']))
