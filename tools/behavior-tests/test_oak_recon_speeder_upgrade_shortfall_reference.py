"""Asset-free checks for the original late Recon Speeder upgrade shortfall."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-recon-speeder-upgrade-shortfall.json'
SOURCE = DIRECTORY / 'gaian-oak-original-production-turn-080.json'


class OakReconSpeederUpgradeShortfallTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.upgrade = self.trace['upgrade']
        self.stages = {row['phase']: row for row in self.trace['stages']}
        self.geometry = {
            frame['checkpoint']: {item['id']: item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }
        self.actions = {row['stage']: row for row in self.trace['actual_inputs']}

    def elements(self, phase):
        return self.geometry[self.stages[phase]['stage']]

    def test_exact_paired_original_load_and_whole_world(self):
        provenance = self.trace['provenance']
        source = read_json(SOURCE)['provenance']
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'a8777e922c9f8d6ea37bd82331e9acc441776e2be0f35ab9f1ab989401e72c51')
        self.assertEqual(provenance['original_save_observation_sha256'], sha256(SOURCE.read_bytes()).hexdigest())
        for field in ('executable_sha256', 'engine_version', 'viewport'):
            self.assertEqual(provenance[field], source[field])
        self.assertEqual(provenance['actual_original_save_sha256'],
                         '9e06664f79997f0b156ac7d4946265432ed6d84e942d366b14aa4e080027944a')
        self.assertTrue(all(digest(v) for key, v in provenance.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'], {
            'input_original_save_read_only': True,
            'original_turn_advance_actions': 0,
            'original_save_actions': 0,
        })
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'], 10)
        self.assertEqual(comparison['changed_world_fields_from_activation'], ['native', 'active_selection'])
        self.assertEqual(comparison['same_fields_across_full_activation_route'], [
            'all_faction_diplomacy', 'queues', 'prototype_registry', 'world_tiles', 'entity_locations',
        ])
        self.assertTrue(self.upgrade['final_original_world_equals_pre_request'])
        self.assertEqual(len(self.geometry), 11)
        for stage in self.stages.values():
            self.assertTrue(all(digest(v) for repeat in ('first', 'second') for v in stage[repeat].values()))
        end, = self.trace['settled_turns']
        validate_world_locations(end)
        self.assertEqual(end['native_turn'], 1111)

    def test_original_actor_focus_and_distinct_activation_change(self):
        self.assertEqual(self.elements('activate-default')['focused-icon']['label'], 'GREEN SHARD ROVER')
        self.assertEqual(self.elements('activate-focused')['focused-icon']['bounds'], [211, 364, 261, 402])
        source = self.upgrade['source_actor']
        identity = ('runtime_id', 'owner', 'prototype_id', 'x', 'y', 'home_base_id', 'movement_spent', 'damage')
        self.assertEqual(tuple(source[key] for key in identity), (40, 1, 64, 4, 38, 36, 0, 0))
        change, = self.trace['world_comparison']['original_actor_changes']
        self.assertEqual(change, {'before': source | {'order_code': 2}, 'after': source})
        self.assertEqual(self.trace['activation'], {
            'first_observed_hold_clear': 'activate-focused',
            'first_observed_map_selection': 'selected',
            'order_sequence': [2, 0, 0],
        })
        self.assertEqual(self.stages['activate-focused']['actor'], source)
        self.assertEqual(self.stages['activate-focused']['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual(self.stages['activate-focused']['native_modal'], 1)
        self.assertEqual(source['order_code'], 0)
        self.assertEqual(self.upgrade['source_design']['slot'], 64)
        for phase in ('selected', 'action-menu', 'shortfall', 'return-map'):
            self.assertEqual(self.stages[phase]['actor'], source)
            self.assertEqual(self.stages[phase]['selection'], {'mode': 1, 'selected_native_slot': 40})
        self.assertEqual(self.elements('selected')['home-guide-close']['bounds'], [701, 725, 998, 745])
        self.assertEqual(self.elements('return-map')['moves']['label'], 'MOVES: 2')
        for phase in self.stages.values():
            self.assertEqual(phase['oak_project'], {
                'base_slot': 36, 'owner': 1, 'tile': [4, 38], 'project': 72, 'waiting': [], 'minerals': 9,
            })
            self.assertEqual(phase['faction_credits'], {
                'player:1': 0, 'player:2': 199700, 'player:3': 24, 'player:4': 110,
                'player:5': 14, 'player:6': 17, 'player:7': 17,
            })
        # Activating a unit changes its order. Its assignment and the base's stocks stay equal.
        starting = self.stages['load-map']['oak_support']
        returned = self.stages['return-map']['oak_support']
        self.assertEqual(starting['mineral_fields'], returned['mineral_fields'])
        self.assertEqual(starting['home_actors'], [
            row | ({'order_code': 2} if row['runtime_id'] == 40 else {}) for row in returned['home_actors']
        ])

    def test_original_upgrade_quote_and_acknowledgment(self):
        command = self.elements('action-menu')['upgrade-command']
        self.assertEqual((command['label'], command['tone'], command['bounds'], command['shortcut']),
                         ('UPGRADE UNIT', 'light', [140, 301, 418, 321], 'CTRL+U'))
        self.assertFalse(self.upgrade['observed_intermediate_target_chooser'])
        self.assertFalse(self.upgrade['observed_confirmation_choice'])
        self.assertEqual(self.upgrade['result'], 'original-shortfall-acknowledged')
        self.assertEqual((self.upgrade['price_energy'], self.upgrade['available_energy']), (350, 0))
        self.assertEqual(self.upgrade['quoted_destination_name'], 'Shard Rover')
        self.assertEqual(self.upgrade['quoted_destination_stats'], '13-8-2*2')
        self.assertEqual(self.upgrade['same_name_gaian_registry_record']['slot'], 72)
        notice = self.elements('shortfall')
        self.assertEqual(notice['caption']['label'], 'OPERATIONS DIRECTOR')
        self.assertEqual(notice['dialog']['bounds'], [172, 255, 852, 546])
        self.assertIn('350 ENERGY CREDITS', notice['line-1']['label'])
        self.assertEqual(notice['line-2']['label'], 'PRESENTLY HAVE ONLY 0 CREDITS IN RESERVE.')
        self.assertEqual([row['id'] for row in notice.values() if row['role'] == 'button'], ['notice-ok'])
        for phase, element, point, bounds in (
            ('action-menu', 'upgrade-command', [270, 311], [140, 301, 418, 321]),
            ('shortfall', 'notice-ok', [512, 432], [182, 422, 840, 442]),
        ):
            stage = self.stages[phase]
            action = self.actions[stage['stage']]
            self.assertEqual((action['element'], action['point'], action['bounds']), (element, point, bounds))
            self.assertEqual(action['frame_sha256'], stage['first']['frame_sha256'])
        self.assertEqual((self.stages['shortfall']['native_modal'], self.stages['return-map']['native_modal']), (1, 0))

    def test_measured_viewport_and_native_site_index(self):
        for frame in self.trace['human_measured_geometry']:
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'], [1024, 768]) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']:
            self.assertTrue(contains(action['bounds'], action['point']))
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            records = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == self.stages['shortfall']['stage']
                            and row.get('bounds') == [182, 422, 840, 442]
                            and row.get('viewport_size') == [1024, 768] for row in records))
        self.assertTrue(any(row.get('point') == [4, 38] and row.get('actor', {}).get('native_slot') == 40
                            and row.get('actor', {}).get('prototype_name') == 'Recon Speeder' for row in records))

        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(inputs), 8)
        native_pick, = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual((native_pick['point'], by_pointer[native_pick['target_tile_pointer']]['point']),
                         ([720, 312], [4, 38]))
        controls = [entry for entry in inputs if 'control_pointer' in entry]
        self.assertEqual(len(controls), 7)
        for action in controls:
            control = by_pointer[action['control_pointer']]
            self.assertEqual(control['viewport_sha256'], action['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], action['point']))
        source = [entry for entry in inputs if 'subject_actor_pointer' in entry]
        self.assertEqual([entry['point'] for entry in source], [[237, 383], [360, 469], [270, 311]])
        for entry in source:
            unit = by_pointer[entry['subject_actor_pointer']]
            self.assertEqual((unit['point'], unit['actor']['native_slot']), ([4, 38], 40))
        self.assertEqual([by_pointer[entry['subject_actor_pointer']]['order_code'] for entry in source],
                         [2, 0, 0])
