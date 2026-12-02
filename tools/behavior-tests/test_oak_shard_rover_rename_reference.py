"""Asset-free checks for the original rename of the operating OAK080 Shard Rover."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-rename.json'
COMPLETED = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-east.json'
ORIGINAL_CATALOGUE = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-status.json'


class OakShardRoverRenameTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.rename = self.trace['rename']
        self.stages = {row['phase']: row for row in self.trace['stages']}
        self.geometry = {
            frame['checkpoint']: {item['id']: item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }
        self.actions = {row['stage']: row for row in self.trace['actual_inputs']}

    def elements(self, phase):
        return self.geometry[self.stages[phase]['stage']]

    def test_exact_fresh_original_sources_and_unchanged_world(self):
        provenance = self.trace['provenance']
        source = read_json(COMPLETED)['provenance']
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'd2379dcf0170efa25bbcc0f0a4ea225cf6cabd31d81f082b7a2bb13b84e636af')
        self.assertEqual(provenance['completed_design_observation_sha256'], sha256(COMPLETED.read_bytes()).hexdigest())
        self.assertEqual(provenance['before_rename_catalogue_observation_sha256'],
                         sha256(ORIGINAL_CATALOGUE.read_bytes()).hexdigest())
        for field in ('actual_original_save_sha256', 'executable_sha256', 'engine_version', 'viewport'):
            self.assertEqual(provenance[field], source[field])
        self.assertTrue(all(digest(v) for key, v in provenance.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'], {
            'input_original_save_read_only': True,
            'original_turn_advance_actions': 0,
            'original_save_actions': 0,
        })
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'], 16)
        self.assertEqual(comparison['changed_world_fields_from_rename'], ['native', 'prototype_registry'])
        self.assertEqual(comparison['same_fields_across_full_route'], [
            'all_faction_diplomacy', 'queues', 'world_tiles', 'entity_locations', 'active_selection',
        ])
        for stage in self.stages.values():
            self.assertTrue(all(digest(v) for repeat in ('first', 'second') for v in stage[repeat].values()))
            self.assertEqual(stage['oak_project'], {
                'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 72, 'waiting': [], 'minerals': 9,
            })
            self.assertEqual(stage['faction_credits'], {
                'player:1': 0, 'player:2': 199700, 'player:3': 24, 'player:4': 110,
                'player:5': 14, 'player:6': 17, 'player:7': 17,
            })
        end, = self.trace['settled_turns']
        validate_world_locations(end)
        self.assertEqual(end['native_turn'], 1111)

    def test_original_name_field_cancel_and_confirmation(self):
        self.assertEqual(self.elements('source-design')['rename']['bounds'], [351, 515, 456, 535])
        for phase in ('cancel-name-selected', 'accept-name-selected'):
            items = self.elements(phase)
            self.assertEqual(items['name-dialog']['bounds'], [169, 329, 855, 440])
            self.assertEqual(items['name-field']['bounds'], [178, 366, 844, 398])
            self.assertEqual(items['name-selection']['bounds'], [233, 370, 316, 390])
            self.assertTrue(items['name-field']['focused'])
        for phase, name, caret in (
            ('cancel-name-typed', 'OAK MIST', [294, 370, 295, 390]),
            ('accept-name-typed', 'OAK VIPER', [300, 370, 301, 390]),
        ):
            items = self.elements(phase)
            self.assertEqual(items['typed-name']['label'], name)
            self.assertEqual(items['name-caret']['bounds'], caret)
            self.assertTrue(items['name-caret']['focused'])
        for phase, element, point, bounds in (
            ('cancel-name-typed', 'name-cancel', [675, 420], [514, 410, 841, 430]),
            ('accept-name-typed', 'name-ok', [344, 420], [181, 410, 508, 430]),
            ('draft-confirmed', 'apply', [295, 499], [243, 489, 348, 509]),
        ):
            stage = self.stages[phase]
            action = self.actions[stage['stage']]
            self.assertEqual((action['element'], action['point'], action['bounds']), (element, point, bounds))
            self.assertEqual(action['frame_sha256'], stage['first']['frame_sha256'])
        self.assertEqual(self.stages['name-canceled']['workshop_draft']['custom_name'], '')
        self.assertEqual(self.stages['name-canceled']['design'], self.rename['design_before'])
        self.assertEqual(self.stages['draft-confirmed']['workshop_draft']['custom_name'], 'Oak Viper')
        self.assertEqual(self.elements('draft-confirmed')['design-preview']['bounds'], [468, 209, 554, 221])

    def test_original_apply_preserves_identity_and_renames_city_project(self):
        pre, pending, applied = (
            self.rename[key] for key in ('design_before', 'design_after_name_ok', 'design_after_apply')
        )
        self.assertEqual((pre['slot'], pre['name'], pre['flags'], pre['prototyped']), (72, 'Shard Rover', 5, True))
        self.assertEqual(pending, pre | {'flags': 7})
        self.assertEqual(applied, pending | {'name': 'Oak Viper'})
        self.assertEqual(self.rename['first_observed_committed_name_change'], 'applied')
        self.assertEqual(self.stages['draft-confirmed']['design'], pending)
        self.assertEqual(self.stages['map-returned']['design'], applied)
        before, after = self.rename['operating_actor_before'], self.rename['operating_actor_after']
        self.assertEqual((before['runtime_id'], before['owner'], before['prototype_id'], before['x'], before['y'],
                          before['home_base_id'], before['order_code'], before['movement_spent']),
                         (1786, 1, 72, 4, 38, 36, 2, 0))
        self.assertEqual(after, before | {'prototype_name': 'Oak Viper'})
        card_before = self.elements('source-design')['roster-card-4']
        card_after = self.elements('applied')['roster-card-5']
        self.assertEqual((card_before['label'], card_before['bounds']), ('9. SHARD', [315, 706, 385, 756]))
        self.assertEqual((card_after['label'], card_after['bounds']), ('9. OAK', [387, 706, 457, 756]))
        self.assertTrue(card_after['selected'])
        self.assertEqual(self.elements('oak-project')['active-project']['bounds'], [39, 643, 100, 652])
        self.assertEqual(self.elements('oak-picker-canceled')['active-project']['label'], 'OAK VIPER')
        self.assertEqual(self.rename['same_id_catalogue_offer_count'], 26)
        self.assertEqual(self.rename['renamed_production_offer']['native_id'], 72)
        self.assertEqual(self.rename['renamed_production_offer']['label'], 'Oak Viper')
        prior_catalogue = next(row['catalogue'] for row in read_json(ORIGINAL_CATALOGUE)['stages']
                               if row['phase'] == 'baseline-picker')
        self.assertEqual(self.stages['oak-picker']['catalogue'], prior_catalogue | {
            'options': [prior_catalogue['options'][0] | {'label': 'Oak Viper'}, *prior_catalogue['options'][1:]],
        })
        self.assertEqual(self.stages['oak-picker']['catalogue']['selected_index'], 0)
        self.assertEqual(self.elements('oak-picker')['option-0']['bounds'], [176, 69, 308, 174])
        self.assertEqual(self.elements('oak-picker')['option-0-focus']['bounds'], [177, 70, 307, 173])

    def test_measured_viewport_and_operating_actor_index(self):
        self.assertEqual(len(self.geometry), 17)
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
        self.assertTrue(any(row['checkpoint'] == self.stages['accept-name-typed']['stage']
                            and row.get('bounds') == [181, 410, 508, 430]
                            and row.get('viewport_size') == [1024, 768] for row in records))
        self.assertTrue(any(row.get('point') == [4, 38] and row.get('actor', {}).get('native_slot') == 1786
                            and row.get('actor', {}).get('prototype_name') == 'Oak Viper' for row in records))

        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(inputs), 11)
        city, = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual((city['point'], by_pointer[city['target_tile_pointer']]['point']), ([720, 312], [4, 38]))
        controls = [entry for entry in inputs if 'control_pointer' in entry]
        self.assertEqual(len(controls), 10)
        for action in controls:
            control = by_pointer[action['control_pointer']]
            self.assertEqual(control['viewport_sha256'], action['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], action['point']))
        source = [entry for entry in inputs if 'subject_actor_pointer' in entry]
        self.assertEqual([entry['point'] for entry in source], [[675, 420], [344, 420], [295, 499]])
        for entry in source:
            unit = by_pointer[entry['subject_actor_pointer']]
            self.assertEqual((unit['point'], unit['actor']['native_slot'], unit['actor']['prototype_name']),
                             ([4, 38], 1786, 'Shard Rover'))
        renamed = [entry for entry in records if entry['checkpoint'] == self.stages['applied']['stage']
                   and entry.get('actor', {}).get('native_slot') == 1786]
        self.assertTrue(any(entry['actor']['prototype_name'] == 'Oak Viper' for entry in renamed))
