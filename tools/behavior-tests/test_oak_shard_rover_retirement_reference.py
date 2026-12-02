"""Asset-free checks for retiring the completed original OAK080 Shard Rover."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-retirement.json'
CANCELED = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-status.json'


class OakShardRoverRetirementTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.retirement = self.trace['retirement']
        self.stages = {row['phase']: row for row in self.trace['stages']}
        self.geometry = {
            frame['checkpoint']: {item['id']: item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }
        self.actions = {row['stage']: row for row in self.trace['actual_inputs']}

    def elements(self, phase):
        return self.geometry[self.stages[phase]['stage']]

    def test_equal_fresh_runs_and_read_only_original_save(self):
        provenance = self.trace['provenance']
        parent = read_json(CANCELED)['provenance']
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '1da958f598aa59fca201892fa6b86daff9cc5c9939cf27562c4456a901d35694')
        self.assertEqual(provenance['retirement_cancellation_observation_sha256'],
                         sha256(CANCELED.read_bytes()).hexdigest())
        for field in ('actual_original_save_sha256', 'executable_sha256', 'engine_version', 'viewport'):
            self.assertEqual(provenance[field], parent[field])
        self.assertTrue(all(digest(v) for key, v in provenance.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'], {
            'input_original_save_read_only': True,
            'original_turn_advance_actions': 0,
            'original_save_actions': 0,
        })
        self.assertEqual(len(self.stages), 15)
        self.assertEqual(len(self.geometry), 17)
        self.assertEqual(self.trace['world_comparison'], {
            'equal_native_checkpoint_count': 16,
            'same_fields_across_user_actions': ['all_faction_diplomacy', 'world_tiles', 'active_selection'],
            'changed_world_fields': ['native', 'queues', 'prototype_registry', 'entity_locations'],
        })
        for phase in self.stages.values():
            self.assertTrue(all(digest(v) for repeat in ('first', 'second') for v in phase[repeat].values()))
        for point in self.trace['settled_turns']:
            validate_world_locations(point)
            self.assertEqual(point['native_turn'], 1111)
            self.assertEqual([faction['owner_slot'] for faction in point['all_factions']], list(range(1, 8)))

    def test_original_affirmative_focus_precedes_confirmation(self):
        starting = self.elements('retire-prompt')
        focused = self.elements('retire-focused')
        self.assertTrue(starting['never-mind']['selected'])
        self.assertFalse(starting['retire-choice']['selected'])
        self.assertFalse(focused['never-mind']['selected'])
        self.assertTrue(focused['retire-choice']['selected'])
        self.assertIn('1 UNIT OF THAT TYPE', focused['retire-warning-line-1']['label'])
        self.assertEqual(focused['retire-warning-line-2']['label'], 'STILL IN OPERATION WILL BE DISBANDED.')
        for phase, element, point, bounds in (
            ('retire-prompt', 'retire-choice', [330, 459], [183, 449, 838, 469]),
            ('retire-focused', 'ok', [512, 489], [183, 479, 838, 499]),
        ):
            stage = self.stages[phase]
            action = self.actions[stage['stage']]
            self.assertEqual((action['element'], action['point'], action['bounds']), (element, point, bounds))
            self.assertEqual(action['frame_sha256'], stage['first']['frame_sha256'])
            self.assertEqual(action['bounds'], self.elements(phase)[element]['bounds'])
            self.assertEqual(stage['native_modal'], 2)
            self.assertEqual(stage['design'], self.retirement['removed_design'])
            self.assertEqual(stage['actor'], [self.retirement['removed_actor']])
        self.assertEqual(self.stages['confirmed']['native_modal'], 1)

    def test_original_disband_support_and_queue_outcome(self):
        result = self.retirement
        self.assertTrue(result['remaining_design_records_exact'])
        self.assertTrue(result['no_added_designs'])
        self.assertEqual((result['removed_design']['slot'], result['removed_design']['prototyped']), (72, True))
        removed = result['removed_actor']
        self.assertEqual((removed['runtime_id'], removed['owner'], removed['prototype_id'], removed['home_base_id'],
                          removed['x'], removed['y']), (1786, 1, 72, 36, 4, 38))
        self.assertEqual((result['actor_roster_before_count'], result['actor_roster_after_count']), (1916, 1915))
        self.assertEqual(result['compacted_surviving_slots'], {
            'before_inclusive': [1787, 1915], 'after_inclusive': [1786, 1914], 'count': 129,
        })
        prior = {'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 72, 'waiting': [], 'minerals': 9}
        self.assertEqual(result['oak_before'], prior)
        self.assertEqual(result['oak_after'], prior | {'project': -69})
        before, after = result['support_before'], result['support_after']
        self.assertEqual(len(before['home_actors']), 4)
        self.assertEqual(after['home_actors'], [row for row in before['home_actors'] if row != removed])
        self.assertEqual(after['mineral_fields'], before['mineral_fields'])
        self.assertEqual(after['mineral_fields'], {
            'minerals_stored': 9, 'mineral_intake': 2, 'mineral_intake_2': 3, 'mineral_surplus': 1,
        })
        refreshed = result['support_after_city_open']
        self.assertEqual(refreshed, after | {'mineral_fields': after['mineral_fields'] | {'mineral_surplus': 2}})
        self.assertEqual(self.elements('baseline-city')['minerals-in-use']['label'], '003 - 002')
        self.assertEqual(self.elements('baseline-city')['mineral-surplus']['bounds'], [715, 355, 755, 364])
        self.assertEqual(self.elements('post-city')['minerals-in-use']['label'], '003-001')
        self.assertEqual(self.elements('post-city')['mineral-surplus']['label'], '= +002*')
        self.assertEqual(self.elements('post-city')['mineral-surplus']['bounds'], [715, 355, 761, 364])
        self.assertEqual(result['faction_credits'], {
            'player:1': 0, 'player:2': 199700, 'player:3': 24, 'player:4': 110,
            'player:5': 14, 'player:6': 17, 'player:7': 17,
        })
        for phase in ('confirmed', 'post-workshop-map', 'post-city', 'post-picker', 'post-picker-cancel', 'end'):
            point = self.stages[phase]
            self.assertIsNone(point['design'])
            self.assertEqual(point['actor'], [])
            self.assertEqual(point['oak_support'], after if phase in ('confirmed', 'post-workshop-map') else refreshed)
            self.assertEqual(point['oak_project'], result['oak_after'])
            self.assertEqual(point['credits'], result['faction_credits'])

    def test_measured_new_draft_and_city_catalogue_index(self):
        draft = self.stages['confirmed']['workshop_draft']
        self.assertEqual(draft['slot'], 72)
        self.assertEqual(self.elements('confirmed')['draft-preview']['bounds'], [440, 209, 581, 221])
        self.assertEqual(self.elements('confirmed')['draft-slot']['bounds'], [371, 653, 654, 670])
        self.assertEqual(self.elements('post-city')['active-project']['bounds'], [36, 643, 101, 652])
        self.assertEqual(self.elements('post-city')['active-project-line-2']['bounds'], [47, 657, 91, 666])
        initial = self.stages['baseline-picker']['catalogue']
        later = self.stages['post-picker']['catalogue']
        self.assertEqual(initial['options'][0]['native_id'], 72)
        self.assertEqual(self.retirement['catalogue_count_and_focus'], [[26, 0], [25, 23]])
        self.assertEqual(later['first_index'], 5)
        self.assertEqual(later['options'][23]['label'], 'Stockpile Energy')
        self.assertEqual(self.elements('post-picker')['option-23']['bounds'], [581, 393, 713, 498])
        self.assertEqual(self.elements('post-picker')['option-23-focus']['bounds'], [582, 394, 712, 497])
        changed = []
        for before, after in zip(initial['options'][1:], later['options'], strict=True):
            self.assertEqual((before['native_id'], before['label']), (after['native_id'], after['label']))
            self.assertEqual(before['details'][1], after['details'][1])
            if before['details'][0] != after['details'][0]:
                changed.append({
                    'native_id': before['native_id'], 'label': before['label'],
                    'before': before['details'][0], 'after': after['details'][0],
                })
        self.assertEqual(len(changed), 23)
        self.assertEqual(changed, self.retirement['catalogue_turn_estimate_changes'])
        self.assertEqual([row for row in changed if row['label'] == 'Energy Bank'], [
            {'native_id': 7, 'label': 'Energy Bank', 'before': '55 turns', 'after': '28 turns'},
        ])
        self.assertEqual(self.retirement['energy_bank_painted_estimate'], [
            {'checkpoint': self.stages['baseline-picker']['stage'], 'label': 'Energy Bank',
             'painted_estimate': '55 TURNS', 'bounds': [629, 369, 665, 376]},
            {'checkpoint': self.stages['post-picker']['stage'], 'label': 'Energy Bank',
             'painted_estimate': '28 TURNS', 'bounds': [494, 261, 530, 268]},
        ])
        for frame in self.trace['human_measured_geometry']:
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'], [1024, 768]) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'], action['point']))
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            records = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == self.stages['retire-focused']['stage']
                            and row.get('bounds') == [183, 479, 838, 499]
                            and row.get('viewport_size') == [1024, 768] for row in records))
        by_pointer = {entry['pointer']: entry for entry in records}
        estimates = [entry for entry in records if entry.get('native_id') == 7
                     and entry['label'] in ('55 turns', '28 turns')]
        self.assertEqual([(entry['label'], entry['bounds']) for entry in estimates],
                         [('55 turns', [629, 369, 665, 376]), ('28 turns', [494, 261, 530, 268])])
        for estimate in estimates:
            option = by_pointer[estimate['option_pointer']]
            self.assertEqual((option['label'], option['native_id']), ('Energy Bank', 7))
            self.assertEqual(option['viewport_sha256'], estimate['viewport_sha256'])
        inputs = [entry for entry in records if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(inputs), 11)
        city_picks = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual([entry['point'] for entry in city_picks], [[720, 312], [528, 312]])
        for entry in city_picks:
            target = by_pointer[entry['target_tile_pointer']]
            self.assertEqual(target['point'], [4, 38])
            self.assertEqual(target['checkpoint'], entry['checkpoint'])
        controls = [entry for entry in inputs if 'control_pointer' in entry]
        self.assertEqual(len(controls), 9)
        for action in controls:
            control = by_pointer[action['control_pointer']]
            self.assertEqual(control['viewport_sha256'], action['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], action['point']))
        removed = by_pointer['/retirement/removed_actor']
        self.assertEqual((removed['point'], removed['actor']['native_slot'], removed['absent_at_checkpoint']),
                         ([4, 38], 1786, self.stages['confirmed']['stage']))
        oak = {entry['checkpoint']: entry for entry in records if entry['pointer'].endswith('/oak_project/tile')}
        self.assertEqual(len(oak), 15)
        for phase, project, surplus, supported in (
            ('retire-focused', 72, 1, [29, 40, 148, 1786]),
            ('confirmed', -69, 1, [29, 40, 148]),
            ('post-city', -69, 2, [29, 40, 148]),
        ):
            city = oak[self.stages[phase]['stage']]
            self.assertEqual((city['production_project'], city['production_minerals'],
                              city['original_mineral_fields']['mineral_surplus'], city['supported_native_slots']),
                             (project, 9, surplus, supported))
