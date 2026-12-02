"""Asset-free verification for the original Classic MUSIC output lifecycle."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256


UI = Path(__file__).with_name('ui')
CASE = UI / 'cases/classic-music-toggle.json'
OBSERVATION = UI / 'observations/smac-gog-classic-music-toggle.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
MUSIC_BOUNDS = [421, 506, 541, 526]
PCM = {'stream_count_begin': 1, 'stream_count_end': 1, 'rate': 44100, 'format': 's16le', 'channels': 2}


class ClassicMusicToggleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.phases = {phase['id']: phase for phase in cls.output['trace']}
        cls.reference = cls.record['reference']

    def test_original_preview_cancel_and_restore_keep_distinct_audio_and_paint(self):
        values = (
            ('initial-audio', 'MUSIC ON', 'signal'),
            ('off-preview', 'MUSIC OFF', 'silence'),
            ('after-cancel-audio', 'MUSIC ON', 'silence'),
            ('commit-off-choice', 'MUSIC OFF', 'silence'),
            ('committed-off-audio', 'MUSIC OFF', 'silence'),
            ('restore-on-choice', 'MUSIC ON', 'signal'),
            ('restored-audio', 'MUSIC ON', 'signal'),
        )
        for stage, label, pcm in values:
            with self.subTest(stage=stage):
                point = self.phases[stage]
                buttons = point['geometry']['volume']
                self.assertEqual(buttons['MUSIC']['label'], label)
                self.assertEqual(buttons['MUSIC']['selected'], label.endswith('ON'))
                self.assertEqual(buttons['MUSIC']['painted_bounds'], MUSIC_BOUNDS)
                self.assertEqual(buttons['MUSIC']['glyph_bounds'], [449, 511, 513 if label.endswith('ON') else 515, 521])
                self.assertTrue(all(buttons[role]['label'] == role + ' ON' and buttons[role]['selected']
                                    for role in ('MAIN', 'VOICE', 'SFX')))
                self.assertEqual(point['software_audio'], PCM | {'pcm':pcm})
                self.assertTrue(point['geometry']['controls']['AUDIO/VISUAL PREFERENCES']['highlighted'])
        for stage, pcm in (('initial-map', 'signal'), ('after-cancel-map', 'silence'), ('committed-off-map', 'silence'),
                           ('restored-map', 'signal'), ('final-map', 'signal')):
            self.assertEqual(self.phases[stage]['geometry']['view'], 'map')
            self.assertEqual(self.phases[stage]['software_audio'], PCM | {'pcm':pcm})

    def test_every_actual_pointer_has_matching_visible_original_geometry(self):
        transitions = self.output['actual_inputs']
        self.assertEqual(len(transitions), 15)
        for action, before, after in zip(transitions, self.output['trace'][:-1], self.output['trace'][1:], strict=True):
            self.assertEqual((action['from'], action['to']), (before['id'], after['id']))
            if 'key' in action:
                self.assertEqual((action['key'], before['geometry']['view'], after['geometry']['view']),
                                 ('ctrl+p', 'map', 'basic'))
                continue
            geometry = before['geometry']
            label = action['label']
            entry = geometry['volume']['MUSIC'] if label.startswith('MUSIC ') else geometry['controls'][label]
            self.assertEqual(action['bounds'], entry['painted_bounds'])
            self.assertTrue(physical_bounds(action['bounds'], [1024, 768]))
            self.assertTrue(contains(action['bounds'], action['input_viewport_point']))
        cancel, = [action for action in transitions if action.get('label') == 'CANCEL']
        self.assertEqual((cancel['from'], cancel['to'], cancel['bounds'], cancel['input_viewport_point']),
                         ('off-preview', 'after-cancel-map', [195, 510, 409, 530], [302, 520]))
        self.assertEqual([action['to'] for action in transitions if action.get('label') == 'OK'],
                         ['committed-off-map', 'restored-map', 'final-map'])

    def test_original_provenance_monitor_and_within_process_world(self):
        source = self.reference
        self.assertEqual((self.record['repeat'], source['executable_sha256'], source['engine_version']),
                         (2, CLASSIC_SHA256, 'wine-11.20'))
        self.assertTrue(all(digest(value) for key, value in source.items() if key.endswith('_sha256')))
        self.assertEqual(self.output['source_landing_sha256'], sha256(LANDING.read_bytes()).hexdigest())
        self.assertTrue(all(digest(value) for value in source['installed_menu_source_assets'].values()))
        self.assertEqual((len(self.phases), self.output['ordinary_turn_inputs'], self.output['save_inputs']), (16, 0, 0))
        self.assertEqual(self.output['world_guard'], {'covered_faction_slots':list(range(1,8)), 'bases':7, 'units':7,
                                                     'map_dimensions':[80,80], 'sampled_tile_count':3200,
                                                     'matches_own_original_before':True})
        self.assertEqual(self.output['audio_monitor'], {'application':'terran.exe','rate':44100,'format':'s16le',
                                                       'channels':2,'requested_seconds':2.2,
                                                       'initial_idle_wait_seconds':0.8,'physical_device_used':False})
        first, second = source['independent_capture_receipts']
        self.assertEqual(source['exact_cross_run_world_match'], first['initial_world_sha256'] == second['initial_world_sha256'])
        self.assertFalse(source['exact_cross_run_world_match'])
        self.assertEqual([run['all_faction_native_sites'][0]['unit_tile_xy'] for run in (first,second)], [[30,40],[79,43]])
        for run in (first, second):
            sites = run['all_faction_native_sites']
            self.assertEqual([site['owner_slot'] for site in sites], list(range(1, 8)))
            for site in sites:
                self.assertEqual(site['base_tile_xy'], site['unit_tile_xy'])
                x, y = site['base_tile_xy']
                self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
            self.assertTrue(digest(run['original_capture_sha256']) and digest(run['initial_world_sha256']))
            self.assertEqual(set(run['frame_sha256_by_stage']), set(self.phases))
            self.assertTrue(all(digest(value) for value in run['frame_sha256_by_stage'].values()))
            windows = run['audio_receipts_by_stage']
            self.assertEqual(len(windows), 12)
            self.assertEqual(set(windows), {key for key, phase in self.phases.items() if 'software_audio' in phase})
            for window in windows.values():
                self.assertTrue(digest(window['original_audio_receipt_sha256']) and digest(window['pcm_sha256']))
                self.assertGreaterEqual(window['complete_stereo_frames'], 44100)

    def test_indexed_original_rectangles_and_pointer_targets(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            file = root / 'ui' / 'observations' / OBSERVATION.name
            file.parent.mkdir(parents=True)
            copyfile(OBSERVATION, file)
            found = list(locations(root, ('rectangle', 'point')))
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '593e1a57ca6a85c4e6302c5687ec705cc57e8ed9e1de930f2dd2c4b9a88c6fb7')
        viewport = [row for row in found if row['space'] == VIEWPORT_SPACE]
        native = [row for row in found if row['space'] == MAP_TILE]
        self.assertTrue(all(row['viewport_size'] == [1024, 768] for row in viewport))
        self.assertEqual(len(native), 28)
        for run in (1, 2):
            original = self.reference['independent_capture_receipts'][run - 1]
            points = [row for row in native if row['checkpoint'] == f'initial-map-run-{run}']
            self.assertEqual(len(points), 14)
            self.assertTrue(all(row['source_receipt_sha256'] == original['initial_world_sha256'] for row in points))
            self.assertEqual({row['actor']['owner_slot'] for row in points}, set(range(1,8)))
        by_pointer = {row['pointer']: row for row in viewport}
        clicks = [row for row in viewport if row['kind'] == 'point']
        self.assertEqual(len(clicks), 11)
        for row in clicks:
            control = by_pointer[row['control_pointer']]
            self.assertEqual(row['viewport_sha256'], control['viewport_sha256'])
            self.assertEqual(row['repeat_viewport_sha256'], control['repeat_viewport_sha256'])
            self.assertTrue(contains(control['bounds'], row['point']))
        self.assertTrue(any(row['checkpoint'] == 'off-preview' and row.get('bounds') == MUSIC_BOUNDS
                            and row['label'] == 'MUSIC OFF' and row['element_state']['selected'] is False for row in found))
        self.assertTrue(any(row.get('point') == [481, 516] and row['label'] == 'MUSIC ON' for row in found))
