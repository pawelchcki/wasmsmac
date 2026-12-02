"""Verify motion, actual report geometry, and audio receipts for the original Classic orbital attack."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from ui.classic_menu_locations_original import CLASSIC_SHA256


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASE = UI / 'cases/classic-orbital-attack-presentation.json'
OBSERVATION = UI / 'observations/smac-gog-classic-orbital-attack-presentation.json'
PARENT = UI / 'observations/smac-gog-classic-orbital-attack-viewport.json'
PARENT_CASE = UI / 'cases/classic-orbital-attack-viewport.json'


def digest(value):
    return len(value) == 64 and set(value) <= set('0123456789abcdef')


class ClassicOrbitalAttackPresentationReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.case, = read_json(CASE)['cases']
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.metadata = cls.record['reference']
        cls.ground = cls.output['native_world']
        cls.witnesses = cls.metadata['two_fresh_media_capture_witnesses']
        cls.motion = cls.output['normalized_same_frame_geometry']

    def test_exact_frozen_original_positive_world_and_report(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.metadata['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(self.metadata['engine_version'], 'wine-11.20')
        self.assertEqual(self.metadata['frozen_mechanical_observation_sha256'], sha256(PARENT.read_bytes()).hexdigest())
        self.assertTrue(all(digest(self.metadata[field]) for field in ('adapter_sha256', 'capture_recipe_sha256',
                                                                       'projection_sha256', 'frame_decode_source_sha256')))
        previous, = validate_observations(read_json(PARENT), read_json(PARENT_CASE)).values()
        prior = {row['id']: row for row in previous['trace']}
        self.assertEqual(self.output['source'], {'case':self.case['input']['source_case'],
                         'exact_mechanical_checkpoints':13, 'fixture_bytes_preserved':True})
        self.assertEqual(self.output['size'], [800, 600])
        self.assertTrue(self.output['ground_state_preserved'])
        self.assertEqual([row['slot'] for row in self.ground['players']], list(range(1,8)))
        self.assertEqual((len(self.ground['bases']), len(self.ground['units'])), (6, 9))
        for row in prior.values():
            self.assertEqual(self.ground, row['world'])
        for row in self.output['trace']:
            actual = {element['id']: element for element in prior[row['checkpoint']]['locations']['elements']}
            self.assertEqual(row['elements'], [actual[element['id']] for element in row['elements']])
        before, after = self.output['satellite_summary_before'], self.output['satellite_summary_after']
        self.assertEqual(before, prior['ordinary-summary-ready']['locations']['satellite_rows'])
        self.assertEqual(after, prior['ordinary-summary-after-attack']['locations']['satellite_rows'])
        changes = [(old['slot'], label, start, new['satellites'][label])
                   for old,new in zip(before, after, strict=True) for label,start in old['satellites'].items()
                   if start != new['satellites'][label]]
        self.assertEqual(changes, [(1, 'hydroponics', '1', '0'), (5, 'defense', '1/1', '0/1')])

    def test_original_actions_and_exact_impact_samples(self):
        attack, ok = self.output['actions']
        self.assertEqual((attack['label'], attack['bounds'], attack['input_viewport_point']),
                         ('Attack!', [153,309,647,329], [400,319]))
        self.assertEqual((ok['label'], ok['bounds'], ok['input_viewport_point']),
                         ('Operations Director OK', [152,369,646,389], [399,379]))
        self.assertEqual(self.motion['pre_attack_globe']['bounds'], [112,91,688,301])
        first = self.motion['first_changed_globe']
        self.assertEqual((first['bounds'], first['changed_pixels']), ([343,139,486,253], 6349))
        poses = self.motion['burst_poses']
        self.assertEqual(len(poses), 16)
        self.assertEqual(len({entry['field_pixels_sha256'] for entry in poses}), 16)
        self.assertTrue(all(digest(entry['field_pixels_sha256']) for entry in poses))
        self.assertEqual((poses[0]['bounds'], poses[0]['qualifying_pixels']), ([421,229,434,243],73))
        self.assertEqual((poses[4]['bounds'], poses[4]['qualifying_pixels']), ([417,222,448,254],578))
        self.assertEqual((poses[-1]['bounds'], poses[-1]['qualifying_pixels']), ([418,233,439,249],72))
        self.assertEqual([entry['white_pixels'] for entry in poses[-4:]], [0,0,0,0])
        self.assertFalse(self.motion['separate_traveling_projectile_resolved'])

    def test_two_independent_timing_and_owner_verified_pcm_witnesses(self):
        first, second = self.witnesses
        self.assertNotEqual(first['video_sha256'], second['video_sha256'])
        self.assertNotEqual(first['pcm_sha256'], second['pcm_sha256'])
        self.assertEqual(self.output['software_audio'], {
            'source':'owner-verified isolated original terran.exe virtual stream', 'format':'s16le', 'rate':44100,
            'channels':2, 'window_class':'signal', 'separate_effect_attribution':False})
        cases = [(19,86,886,229320), (28,95,895,225792)]
        for run, (globe,begun,notice,stereo_frames) in zip(self.witnesses, cases, strict=True):
            self.assertTrue(all(digest(s) for field,s in run.items() if field.endswith('_sha256')))
            self.assertEqual(run['captured_frame_count'], 160)
            self.assertGreater(run['stable_preinput_globe_frame_count'], 40)
            self.assertLess(run['last_baseline_globe_ms_from_dispatch_start'], 0)
            self.assertEqual(run['first_changed_globe_sample']['ms_from_dispatch_start'], globe)
            self.assertEqual(run['burst_pose_samples'][0]['first_ms_from_dispatch_start'], begun)
            self.assertEqual(run['first_result_title_sample']['ms_from_dispatch_start'], notice)
            self.assertEqual(run['burst_pose_samples'][-1]['last_ms_from_dispatch_start'],
                             run['last_pre_title_frame_ms_from_dispatch_start'])
            self.assertLess(run['last_pre_title_frame_ms_from_dispatch_start'], notice)
            self.assertEqual([pose['pose'] for pose in run['burst_pose_samples']], list(range(1,17)))
            pcm = run['original_pcm']
            self.assertTrue(pcm['private_process_cwd_verified'])
            self.assertEqual((pcm['stream_count_before_action'], pcm['stream_count_before_ack']), (1,1))
            self.assertEqual(pcm['complete_stereo_frames'], stereo_frames)
            self.assertGreater(pcm['samples_ge_32_abs'], 0)
        self.assertEqual([row['first_frame_sha256'] for row in first['burst_pose_samples']],
                         [row['first_frame_sha256'] for row in second['burst_pose_samples']])

    def test_location_index_includes_measured_orbital_poses(self):
        points = [row for row in locations(ROOT, ('rectangle','point')) if row['case']==self.case['id']]
        for rectangle in ([112,91,688,301], [153,309,647,329], [421,229,434,243], [152,369,646,389]):
            self.assertTrue(any(row['space']==VIEWPORT_SPACE and row.get('viewport_size')==[800,600] and
                                row.get('bounds')==rectangle for row in points), rectangle)
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row.get('point')==[400,319] for row in points))
