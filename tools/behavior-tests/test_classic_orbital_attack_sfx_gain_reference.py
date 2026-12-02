"""Verify the controlled original Classic orbital attack audio comparison."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from ui.classic_menu_locations_original import CLASSIC_SHA256

ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASE = UI / 'cases/classic-orbital-attack-sfx-gain.json'
OBSERVATION = UI / 'observations/smac-gog-classic-orbital-attack-sfx-gain.json'
MECHANICS = UI / 'observations/smac-gog-classic-orbital-attack-viewport.json'
MEDIA = UI / 'observations/smac-gog-classic-orbital-attack-presentation.json'


def digest(value):
    return len(value) == 64 and set(value) <= set('0123456789abcdef')


def committed(treatment):
    return next(row['volume_buttons'] for row in treatment['settings'] if row['checkpoint']=='audio-committed')


class ClassicOrbitalSfxGainReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.case, = read_json(CASE)['cases']
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.reference = cls.record['reference']

    def test_exact_frozen_mechanical_and_physical_result(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.reference['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(self.reference['engine_version'], 'wine-11.20')
        self.assertEqual(self.reference['complete_fresh_runs_per_treatment'], 2)
        self.assertEqual(self.reference['frozen_mechanics_sha256'], sha256(MECHANICS.read_bytes()).hexdigest())
        self.assertEqual(self.reference['frozen_media_sha256'], sha256(MEDIA.read_bytes()).hexdigest())
        self.assertEqual(self.output['original_mechanical_checkpoints_matched'], 13)
        self.assertTrue(digest(self.output['matched_ground_and_camera_sha256']))
        self.assertEqual(self.output['shared_actual_attack_inputs'], [
            {'label':'Attack!', 'bounds':[153,309,647,329], 'input_viewport_point':[400,319]},
            {'label':'Operations Director OK','bounds':[152,369,646,389], 'input_viewport_point':[399,379]},
        ])
        rounds = self.reference['independent_round_witnesses']
        all_clips = [row for pair in rounds for row in pair]
        baseline = {run['guarded_ground_and_camera_sha256'] for run in all_clips}
        self.assertEqual(baseline, {self.output['matched_ground_and_camera_sha256']})
        images = [run['visible_action'] for run in all_clips]
        self.assertEqual(len({row['video_sha256'] for row in images}), 4)
        self.assertEqual(len({row['result_title_rgb_sha256'] for row in images}), 1)
        for trial in images:
            self.assertLess(trial['first_qualified_burst_sample']['ms_from_dispatch_start'],
                            trial['first_result_title_sample']['ms_from_dispatch_start'])
        shared = self.output['common_exact_burst_poses']
        self.assertEqual(len(shared),16)
        self.assertEqual(shared[0]['bounds'],[421,230,434,244])
        self.assertTrue(all(trial['qualified_burst_bounds_are_one_pixel_below_earlier_capture'] for trial in images))
        self.assertTrue(all(digest(row['field_pixels_sha256']) for row in shared))
        for result in images:
            observed = {row['field_pixels_sha256'] for row in result['observed_distinct_burst_samples']}
            self.assertTrue(all(pose['field_pixels_sha256'] in observed for pose in shared))

    def test_actual_switches_and_persisted_sound_effect_gain_only(self):
        default,minimum = self.output['treatments']
        self.assertEqual((default['treatment'],minimum['treatment']), ('default-sfx','minimum-sfx'))
        self.assertEqual(self.output['audio_switches_held_equal'],
                         {'MAIN':'ON','MUSIC':'OFF','VOICE':'OFF','SFX':'ON'})
        left,right = committed(default),committed(minimum)
        for key in ('MAIN','VOICE','MUSIC'):
            self.assertEqual(left[key],right[key])
        self.assertEqual((left['SFX']['label'],right['SFX']['label']), ('SFX ON','SFX ON'))
        self.assertEqual(left['SFX']['full_track_thumb_bounds'], [653,284,671,301])
        self.assertEqual(right['SFX']['thumb'], [457,284,472,301])
        self.assertEqual(right['SFX']['full_track_thumb_bounds'], [454,284,472,301])
        self.assertEqual(left['SFX']['left_arrow_paint_before_track_bounds'],
                         right['SFX']['left_arrow_paint_before_track_bounds'])
        for profile in (default,minimum):
            states = {point['checkpoint']:point['volume_buttons'] for point in profile['settings']}
            self.assertEqual([states['audio-stock'][name]['label'] for name in ('MAIN','VOICE','SFX','MUSIC')],
                             ['MAIN ON','VOICE ON','SFX ON','MUSIC ON'])
            self.assertEqual(states['audio-committed'], states['audio-after-attack'])
        events = {event['id']:event for event in minimum['actual_settings_inputs']}
        self.assertEqual(events['sfx-drag-left']['drag_destination_viewport_point'], [454,292])
        self.assertEqual(events['verify-sfx-left-arrow']['input_viewport_point'], [446,292])
        states = {point['checkpoint']:point['volume_buttons'] for point in minimum['settings']}
        self.assertEqual(states['sfx-left'],states['sfx-at-left-stop'])

    def test_independent_owned_pcm_and_per_channel_measurements(self):
        self.assertEqual((self.output['audio_sample_rate_hz'], self.output['pcm_format'],
                          self.output['stereo_channels']), (44100,'s16le',2))
        self.assertFalse(self.output['individual_sound_cues_identified'])
        rounds = self.reference['independent_round_witnesses']
        self.assertEqual(len(rounds), 2)
        expected = [(13127,8950), (12507,8946)]
        for (default,minimum),(peak,count) in zip(rounds,expected,strict=True):
            for run in (default,minimum):
                self.assertTrue(run['quiet_stream_edges_identify_one_private_original_each'])
                self.assertTrue(run['attack_stream_edges_identify_one_private_original_each'])
                quiet = run['quiet_target_audio']
                self.assertEqual((quiet['class'],quiet['stereo_frames']), ('digital silence',95256))
                for clip in (quiet,run['attack_window_audio']):
                    self.assertTrue(digest(clip['source_sha256']))
                    self.assertEqual([ch['channel'] for ch in clip['channel_values']], ['left','right'])
                    for ch in clip['channel_values']:
                        if clip['class']=='digital silence':
                            self.assertEqual((ch['peak_absolute_sample'],ch['qualified_samples']), (0,0))
                            self.assertIsNone(ch['first_qualified_sample_from_pcm_start'])
                            self.assertIsNone(ch['last_qualified_sample_from_pcm_start'])
                        else:
                            self.assertLessEqual(ch['first_qualified_sample_from_pcm_start'],
                                                 ch['last_qualified_sample_from_pcm_start'])
                            self.assertLess(ch['last_qualified_sample_from_pcm_start'], clip['stereo_frames'])
            stock,stop = default['attack_window_audio'],minimum['attack_window_audio']
            self.assertEqual((stock['class'],stop['class']), ('signal','digital silence'))
            self.assertEqual(max(ch['peak_absolute_sample'] for ch in stock['channel_values']),peak)
            self.assertEqual(sum(ch['qualified_samples'] for ch in stock['channel_values']),count)

    def test_location_index_includes_measured_controls_and_inputs(self):
        points = [row for row in locations(ROOT, ('rectangle','point')) if row['case']==self.case['id']]
        for bounds in ([653,284,671,301],[454,284,472,301],[153,309,647,329],[152,369,646,389]):
            self.assertTrue(any(row['space']==VIEWPORT_SPACE and row.get('viewport_size')==[800,600] and
                                row.get('bounds')==bounds for row in points), bounds)
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row.get('point')==[400,319] for row in points))
