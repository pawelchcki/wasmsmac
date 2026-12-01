"""Offline checks for the observed original Oak production milestones."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original import EXECUTABLE_SHA256
from original_locations import campaign_locations
from protocol import ProtocolError
from state_trace.oak_production_milestones_contract import validate, validate_eighty, validate_onward, validate_sixty


FILE = (Path(__file__).with_name('state_trace') / 'original-campaign-observations' /
        'gaian-oak-original-production-turn-020.json')


class OriginalOakMilestonesTests(unittest.TestCase):
    def setUp(self):
        self.package = read_json(FILE)

    def test_exact_source_and_compact_native_projection(self):
        self.assertEqual(sha256(FILE.read_bytes()).hexdigest(),
                         '02192f6529443ee46598479ee9cfee83ba072bb2718acd912671d6ec6f38d530')
        self.assertEqual(self.package['provenance']['executable_sha256'], EXECUTABLE_SHA256)
        validate(self.package)

    def test_original_spatial_index_finds_oak_and_two_real_choices(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory/'state_trace/original-campaign-observations'/FILE.name
            path.parent.mkdir(parents=True)
            copyfile(FILE,path)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3151' and row.get('point')==[4,38] and
                            row.get('actor', {}).get('native_slot')==39 and row.get('actor', {}).get('kind')=='base' for row in records))
        self.assertTrue(any(row['checkpoint']=='pending-1046-4' and row.get('bounds')==[275,206,508,587] and
                            row.get('viewport_size')==[1024,768] for row in records))
        self.assertTrue(any(row['checkpoint']=='save-1051-named' and row.get('bounds')==[364,502,510,522]
                            for row in records))
        by_pointer = {r['pointer']: r for r in records}
        clicks = [r for r in records if r['kind'] == 'point' and 'control_pointer' in r]
        self.assertEqual(len(clicks), 27)
        self.assertEqual([r['point'] for r in clicks if r['pointer'].startswith('/original_turn_inputs/')],
                         [[890, 584]] * 20)
        for row in clicks:
            control = by_pointer[row['control_pointer']]
            self.assertEqual((row['checkpoint'], row['viewport_sha256']),
                             (control['checkpoint'], control['viewport_sha256']))
            x, y = row['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)

    def test_rejects_false_completion_or_primary_destination(self):
        for edit in ('birth','same inode'):
            changed=deepcopy(self.package)
            if edit=='birth':
                changed['settled_turns'][-1]['oak']['new_design_actors']=[1333]
            else:
                changed['isolation']['private_shadow_inode']=changed['isolation']['primary_save_directory_inode']
            self.assertRaises(ProtocolError,validate,changed)


class OriginalOakOnwardTests(unittest.TestCase):
    def setUp(self):
        self.previous = read_json(FILE)
        self.path = FILE.with_name('gaian-oak-original-production-turn-040.json')
        self.package = read_json(self.path)

    def test_onward_source_matches_frozen_predecessor_and_original_world(self):
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(),
                         '00818e5c0dd326bccec92e586dd9773b231e1a529d74cfc92efa2eff7bfeeafa')
        self.assertEqual(self.package['provenance']['prior_batch_observation_sha256'],sha256(FILE.read_bytes()).hexdigest())
        validate_onward(self.package,self.previous)

    def test_original_spatial_index_finds_source_actor_city_and_new_controls(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory/'state_trace/original-campaign-observations'/self.path.name
            path.parent.mkdir(parents=True)
            copyfile(self.path,path)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3171' and row.get('point')==[4,38] and
                            row.get('actor',{}).get('kind')=='base' for row in records))
        self.assertTrue(any(row['checkpoint']=='pending-1070-5' and row.get('bounds')==[40,206,271,587] and
                            row.get('element_state',{}).get('focused') and row.get('viewport_size')==[1024,768]
                            for row in records))
        self.assertTrue(any(row['checkpoint']=='save-1071-named' and row.get('bounds')==[364,502,510,522]
                            for row in records))
        points = [r for r in records if r['kind'] == 'point' and 'control_pointer' in r]
        by_pointer = {r['pointer']: r for r in records}
        self.assertEqual(len(points), 26)
        for entry in points:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual((entry['checkpoint'], entry['viewport_sha256']),
                             (control['checkpoint'], control['viewport_sha256']))

    def test_onward_rejects_false_prototype_and_nonexclusive_save(self):
        changed=deepcopy(self.package)
        changed['settled_turns'][-1]['design']['prototyped']=True
        self.assertRaises(ProtocolError,validate_onward,changed,self.previous)
        changed=deepcopy(self.package)
        changed['saved_milestones'][1]['preserved_earlier_saves'].pop('OAK030.SAV')
        self.assertRaises(ProtocolError,validate_onward,changed,self.previous)


class OriginalOakSixtyTests(unittest.TestCase):
    def setUp(self):
        prior = FILE.with_name('gaian-oak-original-production-turn-040.json')
        self.previous = read_json(prior)
        self.predecessor_digest = sha256(prior.read_bytes()).hexdigest()
        self.path = FILE.with_name('gaian-oak-original-production-turn-060.json')
        self.package = read_json(self.path)

    def test_exact_reloaded_source_and_retained_variant(self):
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(),
                         'b6a5ebef0fca5b9cdead5eb39c8e59e206cc532bf5154d3c2cd7628299a94260')
        self.assertEqual(self.package['provenance']['prior_batch_observation_sha256'], self.predecessor_digest)
        validate_sixty(self.package, self.previous)
        comparison = self.package['original_reload_comparison']
        self.assertNotEqual(comparison[-1]['first_actor_count'], comparison[-1]['reload_actor_count'])

    def test_original_spatial_index_includes_space_elevator_and_oak(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory/'state_trace/original-campaign-observations'/self.path.name
            path.parent.mkdir(parents=True)
            copyfile(self.path,path)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3191' and row.get('point')==[4,38] and
                            row.get('actor',{}).get('kind')=='base' for row in records))
        self.assertTrue(any(row['checkpoint']=='pending-1074-1' and row.get('bounds')==[182,462,840,482] and
                            row.get('viewport_size')==[1024,768] for row in records))
        self.assertTrue(any(row['checkpoint']=='save-1091-named' and row.get('bounds')==[364,502,510,522]
                            for row in records))

    def test_original_input_locations_use_the_measured_controls(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace' / 'original-campaign-observations' / self.path.name
            path.parent.mkdir(parents=True)
            path.symlink_to(self.path.resolve())
            indexed = list(campaign_locations(directory, ('rectangle', 'point')))
        references = {r['pointer']: r for r in indexed}
        clicks = [r for r in indexed if r['kind'] == 'point' and 'control_pointer' in r]
        self.assertEqual(len(clicks), 26)
        for entry in clicks:
            control = references[entry['control_pointer']]
            self.assertEqual((entry['checkpoint'], entry['viewport_sha256']),
                             (control['checkpoint'], control['viewport_sha256']))

    def test_rejects_erased_variant_and_foreign_build_city(self):
        changed=deepcopy(self.package)
        for row in changed['original_reload_comparison']:
            row['reload_actor_count']=row['first_actor_count']
        self.assertRaises(ProtocolError,validate_sixty,changed,self.previous)
        changed=deepcopy(self.package)
        changed['rival_project']['samples'][1]['city']['tile_xy']=[4,38]
        self.assertRaises(ProtocolError,validate_sixty,changed,self.previous)


class OriginalOakBirthTests(unittest.TestCase):
    def setUp(self):
        prior = FILE.with_name('gaian-oak-original-production-turn-060.json')
        self.previous = read_json(prior)
        self.predecessor_digest = sha256(prior.read_bytes()).hexdigest()
        self.path = FILE.with_name('gaian-oak-original-production-turn-080.json')
        self.package = read_json(self.path)

    def test_exact_native_birth_save_and_read_only_original_load(self):
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(),
                         'a8f6afe4ea9042cabdce0beaa2a1bbe396ae35adc6bbad7ef84b803cd644cdbf')
        self.assertEqual(self.package['provenance']['prior_batch_observation_sha256'], self.predecessor_digest)
        validate_eighty(self.package, self.previous)

    def test_original_spatial_index_finds_birth_hud_and_actor(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory/'state_trace/original-campaign-observations'/self.path.name
            path.parent.mkdir(parents=True)
            copyfile(self.path,path)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3203' and row.get('point')==[4,38] and
                            row.get('actor',{}).get('prototype_name')=='Shard Rover' and
                            row.get('actor',{}).get('native_slot')==1787 for row in records))
        self.assertTrue(any(row['checkpoint']=='MY3203-first-Shard-Rover-selection' and
                            row.get('bounds')==[36,642,106,651] and row.get('viewport_size')==[1024,768]
                            for row in records))
        self.assertTrue(any(row['checkpoint']=='pending-1098-2' and row.get('bounds')==[182,422,840,442]
                            for row in records))
        impacts = [r for r in records if r['pointer'].startswith('/asteroid/contour_changes/')]
        self.assertEqual(len(impacts), 18)
        sites = [r for r in records if r['pointer'].startswith('/asteroid/removed_city_records/')]
        self.assertEqual([r['point'] for r in sites], [[31, 1], [35, 1], [27, 1]])
        birth = [r for r in records if r['pointer'].startswith('/first_birth/')]
        self.assertEqual([(r['point'], r['order_code']) for r in birth], [([4, 38], 0), ([4, 38], 2), ([4, 38], 2)])
        reloaded, = [r for r in records if r['pointer'].startswith('/verified_read_only_reload/reloaded_actor_details/')]
        city, = [r for r in records if r['pointer'] == '/verified_read_only_reload/measured_city/tile_xy']
        self.assertEqual((city['point'], city['actor']['native_slot'], city['production_minerals']), ([4, 38], 36, 9))
        self.assertEqual(city['source_receipt_sha256'], reloaded['source_receipt_sha256'])
        self.assertEqual((reloaded['point'], reloaded['actor']['native_slot'], reloaded['home_base_id']), ([4, 38], 1786, 36))
        physical = [r for r in records if r['kind'] == 'point' and 'control_pointer' in r]
        self.assertEqual(len(physical), 28)
        look_up = {r['pointer']: r for r in records}
        self.assertTrue(all(r['viewport_sha256'] == look_up[r['control_pointer']]['viewport_sha256'] for r in physical))

    def test_rejects_rewritten_home_or_lost_asteroid_site(self):
        changed=deepcopy(self.package)
        changed['verified_read_only_reload']['reloaded_actor_details'][0]['home_base_id']=39
        self.assertRaises(ProtocolError,validate_eighty,changed,self.previous)
        changed=deepcopy(self.package)
        changed['asteroid']['removed_city_records'].pop()
        self.assertRaises(ProtocolError,validate_eighty,changed,self.previous)


if __name__=='__main__':
    unittest.main()
