"""Asset-free checks for the original late Workshop bulk upgrade shortfall."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-recon-speeder-bulk-upgrade-shortfall.json'
INDIVIDUAL = DIRECTORY / 'gaian-oak-original-recon-speeder-upgrade-shortfall.json'


class OakReconSpeederBulkUpgradeShortfallTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.bulk = self.trace['bulk_upgrade']
        self.stages = {row['phase']: row for row in self.trace['stages']}
        self.geometry = {
            frame['checkpoint']: {item['id']: item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }
        self.actions = {row['stage']: row for row in self.trace['actual_inputs']}

    def elements(self, phase):
        return self.geometry[self.stages[phase]['stage']]

    def test_exact_fresh_original_sources_and_world(self):
        provenance = self.trace['provenance']
        single = read_json(INDIVIDUAL)['provenance']
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '818f006444e81308fba87e15bbea2c015b212dbce40ea795b414259aa7eda4f6')
        self.assertEqual(provenance['individual_upgrade_observation_sha256'], sha256(INDIVIDUAL.read_bytes()).hexdigest())
        for field in ('actual_original_save_sha256', 'executable_sha256', 'engine_version', 'viewport'):
            self.assertEqual(provenance[field], single[field])
        self.assertTrue(all(digest(v) for key, v in provenance.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'], {
            'input_original_save_read_only': True,
            'original_turn_advance_actions': 0,
            'original_save_actions': 0,
        })
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'], 8)
        self.assertEqual(comparison['changed_world_fields_from_focus'], ['prototype_registry'])
        self.assertEqual(comparison['same_fields_across_full_route'], [
            'native', 'all_faction_diplomacy', 'queues', 'world_tiles', 'entity_locations', 'active_selection',
        ])
        self.assertEqual(comparison['first_observed_registry_change'], 'source-focused')
        self.assertEqual(comparison['source_registry_change'], {'slot': 64, 'fields': {'flags': [133, 5]}})
        baseline = self.stages['map-start']
        for stage in self.stages.values():
            self.assertTrue(all(digest(v) for repeat in ('first', 'second') for v in stage[repeat].values()))
            for field in ('unit_scope', 'faction_credits', 'oak_project', 'oak_support'):
                self.assertEqual(stage[field], baseline[field])
        end, = self.trace['settled_turns']
        validate_world_locations(end)
        self.assertEqual(end['native_turn'], 1111)

    def test_actual_workshop_focus_and_two_gaian_sources(self):
        self.assertEqual(self.stages['workshop-open']['workshop_draft']['slot'], 73)
        card = self.elements('source-visible')['roster-card-0']
        self.assertEqual((card['label'], card['bounds'], card['selected']), ('1. RECON', [27, 706, 97, 756], False))
        focused = self.elements('source-focused')
        self.assertTrue(focused['roster-card-0']['selected'])
        self.assertEqual(focused['source-preview']['label'], 'RECON SPEEDER')
        self.assertEqual(focused['active-count']['bounds'], [161, 613, 200, 622])
        self.assertEqual(focused['active-count']['label'], '2 ACTIVE')
        self.assertEqual(focused['production-count-digit']['bounds'], [140, 627, 147, 636])
        self.assertEqual(focused['production-count']['label'], '0 IN PRODUCTION')
        self.assertEqual(self.bulk['gaian_source_production_references'], [])
        self.assertEqual([
            (row['runtime_id'], row['owner'], row['prototype_id'], row['x'], row['y'], row['home_base_id'])
            for row in self.bulk['active_source_units']
        ], [(29, 1, 64, 6, 38, 36), (40, 1, 64, 4, 38, 36)])
        self.assertEqual(self.bulk['existing_destination_actor']['runtime_id'], 1786)
        self.assertEqual(self.bulk['same_name_gaian_registry_record']['slot'], 72)
        for phase in ('source-focused', 'shortfall', 'workshop-returned', 'map-returned'):
            self.assertEqual(self.stages[phase]['designs'][0]['flags'], 5)
            self.assertEqual(self.stages[phase]['designs'][0]['obsolete'], 0)

    def test_original_bulk_quote_and_safe_acknowledgment(self):
        command = self.elements('source-focused')['upgrade']
        self.assertEqual((command['label'], command['bounds'], command['enabled']), ('UPGRADE', [567, 515, 672, 535], True))
        notice = self.elements('shortfall')
        self.assertEqual(notice['caption']['label'], 'OPERATIONS DIRECTOR')
        self.assertIn('ALL OF OUR OBSOLETE RECON SPEEDER', notice['message-0']['label'])
        self.assertIn('SHARD ROVER (13-8-2*2) MODEL WOULD COST 700 ENERGY', notice['message-1']['label'])
        self.assertIn('ONLY 0 CREDITS IN RESERVE.', notice['message-2']['label'])
        self.assertEqual([row['id'] for row in notice.values() if row['role'] == 'button'], ['notice-ok'])
        self.assertFalse(self.bulk['observed_confirmation_choice'])
        self.assertEqual((self.bulk['price_energy'], self.bulk['individual_observed_price_energy'],
                          self.bulk['available_energy']), (700, 350, 0))
        self.assertEqual(self.bulk['faction_credits'], {
            'player:1': 0, 'player:2': 199700, 'player:3': 24, 'player:4': 110,
            'player:5': 14, 'player:6': 17, 'player:7': 17,
        })
        self.assertEqual(self.bulk['result'], 'original-bulk-shortfall-acknowledged')
        for phase, element, point, bounds in (
            ('source-focused', 'upgrade', [620, 525], [567, 515, 672, 535]),
            ('shortfall', 'notice-ok', [512, 464], [182, 454, 840, 474]),
            ('workshop-returned', 'done', [295, 525], [243, 515, 348, 535]),
        ):
            stage = self.stages[phase]
            action = self.actions[stage['stage']]
            self.assertEqual((action['element'], action['point'], action['bounds']), (element, point, bounds))
            self.assertEqual(action['frame_sha256'], stage['first']['frame_sha256'])
        self.assertEqual([self.stages[phase]['native_modal'] for phase in (
            'source-focused', 'shortfall', 'workshop-returned', 'map-returned',
        )], [1, 2, 1, 0])

    def test_measured_viewport_and_source_actor_index(self):
        self.assertEqual(len(self.geometry), 9)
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
        self.assertTrue(any(row['checkpoint'] == self.stages['shortfall']['stage']
                            and row.get('bounds') == [182, 454, 840, 474]
                            and row.get('viewport_size') == [1024, 768] for row in records))
        points = {row['actor']['native_slot']: row['point'] for row in records
                  if row.get('actor', {}).get('prototype_name') == 'Recon Speeder'}
        self.assertEqual(points, {29: [6, 38], 40: [4, 38]})

        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/actual_inputs/')]
        self.assertEqual([entry['point'] for entry in inputs],
                         [[18, 730], [62, 731], [620, 525], [512, 464], [295, 525]])
        for entry in inputs:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['viewport_sha256'], entry['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], entry['point']))
        upgrade, = [entry for entry in inputs if 'subject_actor_pointers' in entry]
        self.assertEqual(upgrade['point'], [620, 525])
        sources = [by_pointer[pointer] for pointer in upgrade['subject_actor_pointers']]
        self.assertEqual([(entry['actor']['native_slot'], entry['point']) for entry in sources],
                         [(29, [6, 38]), (40, [4, 38])])
        self.assertTrue(all(entry['checkpoint'] == upgrade['checkpoint'] and entry['home_base_id'] == 36
                            for entry in sources))
