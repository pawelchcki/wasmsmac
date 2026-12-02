"""Asset-free checks for the original completed Shard Rover status and offers."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import campaign_locations
from state_trace.oak_production_milestones_contract import (
    contains, digest, physical_bounds, validate_world_locations,
)


DIRECTORY = Path(__file__).with_name('state_trace') / 'original-campaign-observations'
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-status.json'
COMPLETED = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-east.json'


class OakShardRoverWorkshopStatusTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.stages = {row['phase']: row for row in self.trace['stages'] if row['phase'] != 'scan'}
        self.geometry = {
            frame['checkpoint']: {item['id']: item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }
        self.actions = {row['stage']: row for row in self.trace['actual_inputs']}

    def elements(self, phase):
        return self.geometry[self.stages[phase]['stage']]

    def test_exact_paired_original_world_scope(self):
        source = self.trace['provenance']
        parent = read_json(COMPLETED)['provenance']
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'd4a0b79b4417d65b522c260a21e55d8cbd9ef2d09aa50a66a9aa2daf87ac3eae')
        self.assertEqual(source['completed_prototype_observation_sha256'], sha256(COMPLETED.read_bytes()).hexdigest())
        for field in ('actual_original_save_sha256', 'executable_sha256', 'engine_version', 'viewport'):
            self.assertEqual(source[field], parent[field])
        self.assertTrue(all(digest(v) for key, v in source.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'], {
            'input_original_save_read_only': True,
            'original_turn_advance_actions': 0,
            'original_save_actions': 0,
        })
        comparison = self.trace['world_comparison']
        self.assertEqual(len(self.trace['stages']), 34)
        self.assertEqual(comparison['equal_native_checkpoint_count'], 35)
        self.assertEqual(comparison['changed_world_fields'], ['prototype_registry'])
        self.assertEqual(comparison['same_fields_across_user_actions'], [
            'native', 'all_faction_diplomacy', 'queues', 'world_tiles', 'entity_locations', 'active_selection',
        ])
        for point in self.trace['stages']:
            self.assertEqual(point['actor'], self.stages['map']['actor'])
            self.assertEqual(point['actor'][0]['home_base_id'], 36)
            self.assertEqual(point['oak_project'], {
                'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 72, 'waiting': [], 'minerals': 9,
            })
            self.assertTrue(all(digest(v) for repeat in ('first', 'second') for v in point[repeat].values()))
        point, = self.trace['settled_turns']
        validate_world_locations(point)
        self.assertEqual(point['native_turn'], 1111)

    def test_original_retirement_warning_cancels_on_default(self):
        completed = self.elements('completed')
        self.assertEqual(completed['prototype-complete']['bounds'], [441, 244, 576, 253])
        self.assertEqual(completed['retire']['bounds'], [675, 489, 780, 509])
        self.assertEqual(completed['retire']['measurement'], 'native-rect-and-paint')
        warning = self.elements('retire-prompt')
        self.assertEqual(warning['chief-engineer']['label'], 'CHIEF ENGINEER')
        self.assertIn('1 UNIT OF THAT TYPE', warning['retire-warning-line-1']['label'])
        self.assertEqual(warning['retire-warning-line-2']['label'], 'STILL IN OPERATION WILL BE DISBANDED.')
        self.assertTrue(warning['never-mind']['selected'])
        self.assertFalse(warning['retire-choice']['selected'])
        self.assertEqual(warning['never-mind']['bounds'], [183, 427, 838, 447])
        self.assertEqual(warning['retire-choice']['bounds'], [183, 449, 838, 469])
        action = self.actions[self.stages['retire-prompt']['stage']]
        self.assertEqual((action['element'], action['point'], action['bounds']),
                         ('ok', [512, 489], [183, 479, 838, 499]))
        self.assertEqual(self.stages['retire-prompt']['native_modal'], 2)
        self.assertEqual(self.stages['retire-canceled']['native_modal'], 1)
        self.assertEqual(self.stages['retire-canceled']['registry_changes'], [])
        self.assertEqual(self.stages['retire-canceled']['workshop_draft']['slot'], 72)

    def test_obsolete_status_and_measured_catalogue_remove_and_restore(self):
        baseline, hidden, restored = (
            self.stages[phase]['catalogue'] for phase in ('baseline-picker', 'marked-picker', 'restored-picker')
        )
        self.assertEqual((len(baseline['options']), len(hidden['options']), len(restored['options'])), (26, 25, 26))
        self.assertEqual((baseline['selected_index'], hidden['selected_index'], restored['selected_index']), (0, -1, 0))
        self.assertEqual(baseline, restored)
        self.assertEqual(baseline['options'][0], {
            'native_id': 72, 'label': 'Shard Rover', 'details': ['135 turns', '13-8-2*2'],
        })
        self.assertEqual(hidden['options'], baseline['options'][1:])
        for phase in ('baseline-picker', 'restored-picker'):
            entries = self.elements(phase)
            self.assertEqual(entries['option-0']['bounds'], [176, 69, 308, 174])
            self.assertEqual(entries['option-0-focus']['bounds'], [177, 70, 307, 173])
        self.assertFalse(any(item['role'] == 'selection-highlight' or item.get('native_id') == 72
                             for item in self.elements('marked-picker').values()))
        for phase in ('marked-city', 'marked-canceled', 'restored-city'):
            self.assertEqual(self.elements(phase)['active-project']['label'], 'SHARD ROVER')
        for phase in ('marked', 'marked-picker', 'selected-obsolete'):
            self.assertEqual(self.stages[phase]['registry_changes'], [{'slot': 72, 'fields': {'obsolete': [0, 2]}}])
        scan = [row for row in self.trace['stages'] if row['phase'] == 'scan']
        self.assertEqual(len(scan), 12)
        self.assertTrue(all(row['design']['obsolete'] == 2 for row in scan))
        scroll_actions = [self.actions[row['stage']] for row in scan[:-1]]
        self.assertTrue(all(action['element'] == 'roster-scroll-left' and action['point'] == [18, 730]
                            for action in scroll_actions))
        scan_action = self.actions[scan[-1]['stage']]
        card = self.geometry[scan[-1]['stage']][scan_action['element']]
        self.assertEqual(card['label'], 'OBSOLETE (9)')
        self.assertEqual(card['bounds'], [27, 706, 97, 756])
        self.assertEqual((scan_action['bounds'], scan_action['point']), (card['bounds'], [62, 731]))
        self.assertEqual(self.stages['selected-obsolete']['workshop_draft']['slot'], 72)
        self.assertEqual(self.elements('selected-obsolete')['obsolete-status']['bounds'], [479, 244, 541, 253])
        self.assertEqual(self.stages['restored']['design']['obsolete'], 0)
        self.assertEqual(self.stages['restored']['workshop_draft']['slot'], 66)
        self.assertEqual(self.stages['end']['registry_changes'], [
            {'slot': 66, 'fields': {'flags': [133, 5]}},
            {'slot': 72, 'fields': {'flags': [5, 13]}},
        ])
        self.assertTrue(self.stages['end']['design']['prototyped'])

    def test_viewport_coverage_and_original_location_index(self):
        self.assertEqual(len(self.geometry), len(self.trace['stages']) + 2)
        for point in self.trace['human_measured_geometry']:
            self.assertTrue(digest(point['viewport_frame_sha256']) and digest(point['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'], [1024, 768]) for item in point['observed_elements']))
        for action in self.trace['actual_inputs']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'], action['point']))
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            records = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == self.stages['retire-prompt']['stage']
                            and row.get('bounds') == [183, 479, 838, 499]
                            and row.get('viewport_size') == [1024, 768] for row in records))
        self.assertTrue(any(row['checkpoint'] == 'MY3211' and row.get('point') == [4, 38]
                            and row.get('actor', {}).get('prototype_name') == 'Shard Rover' for row in records))

        by_pointer = {entry['pointer']: entry for entry in records}
        options = [entry for entry in records if entry['kind'] == 'rectangle'
                   and 'native_id' in entry and 'option_pointer' not in entry]
        self.assertEqual(len(options), 60)
        source_rows = self.trace['human_measured_geometry']
        for entry in options:
            indexed = entry['pointer'].split('/')
            original = source_rows[int(indexed[2])]['observed_elements'][int(indexed[4])]
            self.assertEqual((entry['bounds'], entry['native_id']), (original['bounds'], original['native_id']))
        settled_oak = by_pointer['/settled_turns/0/oak/tile_xy']
        self.assertEqual((settled_oak['point'], settled_oak['production_project'], settled_oak['production_minerals']),
                         ([4, 38], 72, 9))
        inputs = [entry for entry in records if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(inputs), 28)
        city_picks = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual([entry['point'] for entry in city_picks], [[720, 312], [528, 312], [528, 312]])
        for entry in city_picks:
            native = by_pointer[entry['target_tile_pointer']]
            self.assertEqual((native['point'], native['actor']['native_slot']), ([4, 38], 36))
            self.assertEqual(native['checkpoint'], entry['checkpoint'])
        controls = [entry for entry in inputs if 'control_pointer' in entry]
        self.assertEqual(len(controls), 25)
        for entry in controls:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['viewport_sha256'], entry['viewport_sha256'])
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            self.assertTrue(contains(control['bounds'], entry['point']))
