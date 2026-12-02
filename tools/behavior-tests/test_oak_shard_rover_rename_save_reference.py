"""Asset-free checks for the original Oak Viper save and fresh Load."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import (
    contains, digest, physical_bounds, validate_world_locations,
)


DIRECTORY = Path(__file__).with_name('state_trace') / 'original-campaign-observations'
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-rename-save.json'
PARENT = DIRECTORY / 'gaian-oak-original-shard-rover-rename.json'


class OakShardRoverRenameSaveTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.prior = read_json(PARENT)
        self.viewport = self.trace['provenance']['viewport']
        self.samples = {sample['stage']: sample for sample in self.trace['cold_samples']}
        self.frames = {frame['checkpoint']: frame for frame in self.trace['human_measured_geometry']}

    def elements(self, stage):
        return {item['id']:item for item in self.frames[stage]['observed_elements']}

    def test_isolated_original_save_and_source_protection(self):
        source = self.trace['provenance']
        self.assertEqual(source['previous_late_rename_observation_sha256'], sha256(PARENT.read_bytes()).hexdigest())
        for field in ('executable_sha256', 'engine_version', 'viewport', 'actual_original_save_sha256'):
            self.assertEqual(source[field], self.prior['provenance'][field])
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(self.trace['original_turn_advance_actions_per_pair'], 0)
        self.assertEqual(self.trace['original_save_actions_per_pair'], 1)
        pairs = self.trace['pairs']
        self.assertEqual(len(pairs), 2)
        self.assertEqual(len({pair['isolation']['writable_shadow_inode'] for pair in pairs}), 2)
        self.assertEqual(len({pair['source']['new_original_save']['sha256'] for pair in pairs}), 2)
        for pair in pairs:
            isolation = pair['isolation']
            self.assertEqual(len({isolation['writable_shadow_inode'], isolation['read_only_guest_inode'],
                                  isolation['protected_primary_inode']}), 3)
            self.assertGreaterEqual(isolation['preexisting_primary_saves_verified'], 119)
            for field in ('primary_hidden_from_both_originals', 'protected_source_byte_identical',
                          'preexisting_primary_saves_byte_identical', 'new_filename_absent_from_primary', 'no_overwrite'):
                self.assertIs(isolation[field], True)
            self.assertEqual(pair['source']['parent_oak080'], {'size':326736, 'sha256':source['actual_original_save_sha256']})
            self.assertEqual(pair['source']['new_original_save']['bytes'], 326736)
            self.assertTrue(digest(pair['source']['new_original_save']['sha256']))
            self.assertTrue(all(digest(value) for value in pair['private_receipts'].values()))

    def test_original_save_and_load_controls(self):
        initial = self.elements('save-open')
        typed = self.elements('save-typed')
        selected = self.elements('cold-load-selected')
        summary = self.elements('cold-load-summary')
        self.assertEqual(initial['filename']['bounds'], [362, 476, 662, 496])
        self.assertTrue(initial['filename']['focused'] and initial['filename-selection']['selected'])
        self.assertEqual(typed['filename-ink']['label'], 'OAK081.SAV')
        self.assertEqual(typed['ok']['bounds'], [364, 502, 510, 522])
        self.assertEqual(typed['cancel']['bounds'], [513, 502, 660, 522])
        self.assertEqual(self.trace['actual_inputs']['save_confirmation'], {'bounds':typed['ok']['bounds'], 'point':[437, 512]})
        self.assertEqual(selected['filename-ink']['label'], 'OAK081.SAV')
        self.assertTrue(selected['filename-selection']['selected'])
        self.assertEqual(selected['filename-selection']['bounds'], [366,479,439,493])
        self.assertEqual(selected['selected-save-row']['label'], 'OAK081.SAV')
        self.assertEqual(selected['selected-save-row']['bounds'], [359,208,664,224])
        self.assertEqual(self.trace['actual_inputs']['load_confirmation'], {'bounds':selected['ok']['bounds'], 'point':[437,512]})
        self.assertEqual(self.trace['actual_inputs']['summary_confirmation'], {'bounds':summary['ok']['bounds'], 'point':[357,469]})
        self.assertEqual(summary['mission-year']['label'], 'MISSION YEAR 3211')
        self.assertIs(self.trace['world_comparison']['live_save_and_initial_cold_readback_equal'], True)
        self.assertIs(self.trace['world_comparison']['exact_independent_match_for_sampled_worlds'], True)

    def test_original_cold_actor_and_city_preserve_the_renamed_design(self):
        rename = self.prior['rename']
        self.assertEqual(list(self.samples), ['cold-map', 'cold-workshop-open', 'cold-design', 'cold-map-after-workshop',
                                              'cold-oak-city', 'cold-oak-picker', 'cold-oak-canceled', 'cold-final-map'])
        for point in self.samples.values():
            self.assertEqual(point['native_turn'], 1111)
            self.assertEqual(point['design'], rename['design_after_apply'])
            self.assertEqual(point['actor'], [rename['operating_actor_after']])
            self.assertEqual(point['oak'], {'native_slot':36,'owner_slot':1,'tile_xy':[4,38],
                                           'project':72,'project_name':'oak-viper','waiting':[],'minerals':9})
        self.assertTrue(any(item['label'] == '9. OAK' and item.get('selected')
                            for item in self.elements('cold-design').values()))
        self.assertEqual(self.elements('cold-oak-city')['active-project']['label'], 'OAK VIPER')
        self.assertEqual(self.elements('cold-oak-city')['active-project']['bounds'], [39, 643, 100, 652])
        catalog = self.samples['cold-oak-picker']['catalogue']
        self.assertEqual((len(catalog['options']), catalog['selected_index']), (26, 0))
        self.assertEqual(catalog['options'][0], rename['renamed_production_offer'])
        world, = self.trace['settled_turns']
        validate_world_locations(world)
        self.assertEqual(world['world_counts'], {'factions':7, 'cities':37, 'actors':1916, 'tiles':1600})
        self.assertEqual(world['all_factions'], self.prior['settled_turns'][0]['all_factions'])

    def test_measured_locations_index(self):
        for frame in self.frames.values():
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'], self.viewport) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']['readback']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'], action['point']))
            self.assertEqual(action['frame_sha256'], self.frames[action['stage']]['viewport_frame_sha256'])
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            rows = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'save-typed' and row.get('bounds') == [364,502,510,522]
                            and row.get('viewport_size') == self.viewport for row in rows))
        self.assertTrue(any(row.get('actor', {}).get('native_slot') == 1786 and row.get('point') == [4,38]
                            and row['label'] == 'Oak Viper' for row in rows))

    def test_exact_recording_and_index_original_input_links(self):
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'a95e89479f1e61e67cdca5b1ebb6e179bbb3083e8461f6f9153d1ba069fff0c9')
        rows = [row for row in campaign_locations(OBSERVATION.parents[2], ('point', 'rectangle'))
                if row['case'] == OBSERVATION.stem]
        by_pointer = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(clicks), 9)
        self.assertTrue(all(row['space'] == VIEWPORT_SPACE for row in clicks))
        for row in clicks:
            self.assertEqual(row['viewport_sha256'], self.frames[row['checkpoint']]['viewport_frame_sha256'])
            if 'control_pointer' in row:
                control = by_pointer[row['control_pointer']]
                self.assertEqual(control['viewport_sha256'], row['viewport_sha256'])
                self.assertTrue(contains(control['bounds'], row['point']))
        target, = [row for row in clicks if 'target_tile_pointer' in row]
        self.assertEqual(target['point'], [528, 312])
        self.assertEqual(by_pointer[target['target_tile_pointer']]['point'], [4, 38])
        actors = [row for row in rows if row['pointer'].startswith('/cold_samples/')]
        self.assertEqual(len(actors), 16)
        for row in actors:
            sample = self.samples[row['checkpoint']]
            self.assertEqual((row['space'], row['point']), (MAP_TILE, [4, 38]))
            self.assertEqual(row['source_receipt_sha256'], sample['original_receipt_sha256'])
            self.assertIn(row['actor']['native_slot'], (36, 1786))
