"""Asset-free checks for the original Classic opening fault and Credits route."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256


UI = Path(__file__).with_name('ui')
CASE = UI / 'cases/classic-opening-presentation.json'
OBSERVATION = UI / 'observations/smac-gog-classic-opening-presentation.json'
MENU = UI / 'observations/smac-gog-classic-menu-locations.json'
FAULT = 'classic-opening-enabled-runtime-boundary'
CREDITS = 'classic-opening-disabled-view-credits'
PCM = {'rate': 44100, 'channels': 2, 'format': 's16le', 'classic_streams': 1}


class ClassicOpeningPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.results = validate_observations(cls.record, read_json(CASE))
        cls.reference = cls.record['reference']

    def test_pinned_original_movie_lookup_failure_and_audio_boundary(self):
        reference = self.reference
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertTrue(digest(reference['adapter_sha256']))
        self.assertEqual(reference['source_assets']['movies/opening.wve'],
                         '030efbc9edc6121a673d506d82e81b3393c316fdb334cf2eefe82f22ccd3d756')
        self.assertTrue(all(digest(s) for s in reference['source_assets'].values()))
        self.assertEqual(reference['independent_asset_decode']['video_dimensions'], [400, 192])
        self.assertEqual(reference['independent_asset_decode']['sample_rate'], 22050)
        output = self.results[FAULT]
        lookup, found, fault, error = output['trace']
        self.assertEqual((lookup['id'], lookup['path'], lookup['api']),
                         ('movie-lookup', 'movies/opening.wve', 'FindFirstFileExW'))
        self.assertEqual((found['id'], found['api']), ('movie-found', 'FindNextFileW'))
        self.assertEqual(fault, {'id': 'wine-fault', 'origin': 'wine', 'kind': 'unhandled-page-fault', 'access': 'read'})
        self.assertEqual((error['vendor'], error['label'], error['bounds']), ('Wine', 'Program Error', [150, 163, 560, 447]))
        self.assertEqual(output['launch_to_error_audio'], PCM | {'virtual_pcm': 'silence'})
        self.assertFalse(output['video_frame_verified'] or output['original_skip_input_observed'])
        self.assertEqual(output['input_events'], 0)
        witnesses = reference['runtime_fault_witnesses']
        self.assertEqual([run['directdraw'] for run in witnesses], [0, 0])
        self.assertEqual(reference['additional_directdraw_enabled_fault']['directdraw'], 1)
        for run in (*witnesses, reference['additional_directdraw_enabled_fault']):
            self.assertTrue(all(digest(value) for key, value in run.items() if key.endswith('_sha256')))
            self.assertGreaterEqual(run['captured_audio_frames'], PCM['rate'])
            self.assertGreater(run['runtime_fault_observed_ms'], 0)

    def test_actual_classic_credits_input_focus_and_audio(self):
        original = self.results[CREDITS]
        title, credits, returned = original['trace']
        self.assertEqual([row['id'] for row in original['trace']], ['title', 'credits', 'returned-to-title'])
        self.assertEqual(original['opening_movie_lookup_count'], 0)
        self.assertEqual(original['opening_menu_audio_file_read_request'], 'fx/opening menu.wav')
        self.assertEqual(credits['credits_file_read_request'], 'CREDITS.TXT')
        self.assertFalse(credits['title_menu_visible'])
        self.assertFalse(original['world_created'])
        self.assertEqual(original['save_inputs'], 0)
        base = read_json(MENU)['observations'][0]['output']['trace'][0]['locations']
        self.assertEqual(title['locations'], base)
        expected = [row | {'selected': row['label'] == 'VIEW CREDITS'} for row in base['buttons']]
        self.assertEqual(returned['locations']['buttons'], expected)
        click, escape = original['actions']
        self.assertEqual((click['label'], click['control_bounds'], click['input_viewport_point']),
                         ('VIEW CREDITS', [684, 644, 971, 678], [827, 661]))
        self.assertTrue(contains(click['control_bounds'], click['input_viewport_point']))
        self.assertEqual(escape, {'from': 'credits', 'key': 'Escape'})
        self.assertTrue(all(phase['virtual_audio'] == PCM | {'virtual_pcm': 'signal'} for phase in original['trace']))

    def test_measured_credits_timings_and_exploratory_variants(self):
        _, credits, _ = self.results[CREDITS]['trace']
        heading = credits['heading']
        self.assertEqual((heading['direction'], heading['horizontal_ink_span'], heading['line_height_px']),
                         ('up', [75, 381], 10))
        runs = self.reference['credits_timing_witnesses']
        self.assertEqual(len(runs), 2)
        for run in runs:
            first, second = run['heading_samples']
            self.assertLess(first['observed_ms_after_click'], second['observed_ms_after_click'])
            self.assertGreater(run['reported_timing_ms']['menu_observed_after_escape'], 0)
            for sample, band in zip((first, second), ('lower_sample_y_range', 'upper_sample_y_range'), strict=True):
                x, top, right, bottom = sample['heading_bounds']
                self.assertEqual((x, right, bottom - top), (75, 381, 10))
                self.assertTrue(heading[band][0] <= top < bottom <= heading[band][1])
                self.assertTrue(digest(sample['frame_sha256']))
            self.assertEqual(set(run['software_audio_windows']), {'title', 'credits', 'returned'})
            for window in run['software_audio_windows'].values():
                self.assertGreaterEqual(window['complete_frames'], PCM['rate'])
                self.assertTrue(digest(window['audio_receipt_sha256']) and digest(window['audio_pcm_sha256']))
        self.assertEqual(len(self.reference['exploratory_credits_stalls']), 2)
        for stall in self.reference['exploratory_credits_stalls']:
            self.assertEqual(stall['outcome'], 'credits entered and sampled heading stayed clipped')
            self.assertTrue(digest(stall['first_frame_sha256']) and digest(stall['last_frame_sha256']))

    def test_original_locations_for_title_and_fault(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            file = root / 'ui' / 'observations' / OBSERVATION.name
            file.parent.mkdir(parents=True)
            copyfile(OBSERVATION, file)
            found = list(locations(root, ('rectangle', 'point')))
        self.assertTrue(all(row['space'] == VIEWPORT_SPACE and row['viewport_size'] == [1024, 768]
                            and (row['kind'] == 'point' or physical_bounds(row['bounds'], [1024, 768])) for row in found))
        self.assertTrue(any(row['case'] == FAULT and row.get('bounds') == [150, 163, 560, 447] for row in found))
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'c84114ac2e80e6ae2f3ca9c7a85d0d085ec2e4edc6dc7b04ef4f2c13848e1021')
        click, = [row for row in found if row['kind'] == 'point']
        self.assertEqual((click['case'], click['checkpoint'], click['point']), (CREDITS, 'title', [827, 661]))
        control, = [row for row in found if row['pointer'] == click['control_pointer']]
        self.assertEqual(control['bounds'], [684, 644, 971, 678])
        self.assertEqual(click['viewport_sha256'], control['viewport_sha256'])
        self.assertEqual(click['viewport_sha256'], self.reference['credits_timing_witnesses'][0]['title_frame_sha256'])
        self.assertTrue(any(row['case'] == CREDITS and row['checkpoint'] == 'returned-to-title'
                            and row['label'] == 'VIEW CREDITS' and row['element_state']['selected'] for row in found))
