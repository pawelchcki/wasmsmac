"""Check original Human Genome completion presentation, animation and PCM receipts."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations
from ui.classic_menu_locations_original import CLASSIC_SHA256


ROOT = Path(__file__).resolve().parent
UI = ROOT / 'ui'
CASE = UI / 'cases/classic-human-genome-presentation.json'
OBSERVATION = UI / 'observations/smac-gog-classic-human-genome-presentation.json'
PARENT = UI / 'observations/smac-gog-classic-secret-project-completion-viewport.json'
PARENT_CASE = UI / 'cases/classic-secret-project-completion-viewport.json'


def digest(value):
    return len(value) == 64 and set(value) <= set('0123456789abcdef')


class ClassicHumanGenomePresentationReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.case, = read_json(CASE)['cases']
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.metadata = cls.record['reference']
        cls.witnesses = cls.metadata['two_fresh_media_capture_witnesses']
        cls.paint = cls.output['original_media_geometry']

    def test_exact_frozen_completion_and_all_seven_native_rosters(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.metadata['executable_sha256'], CLASSIC_SHA256)
        self.assertEqual(self.metadata['engine_version'], 'wine-11.20')
        self.assertEqual(self.metadata['frozen_mechanical_observation_sha256'], sha256(PARENT.read_bytes()).hexdigest())
        self.assertEqual(self.output['exact_frozen_mechanical_checkpoints'], 20)
        self.assertTrue(self.output['fixture_bytes_preserved'])
        self.assertTrue(all(digest(s) for field,s in self.metadata.items() if field.endswith('_sha256')))
        previous, = validate_observations(read_json(PARENT), read_json(PARENT_CASE)).values()
        expected = {row['id']: row for row in previous['trace']}
        progress = []
        for stage in self.output['native_stage_worlds']:
            world = stage['world']
            self.assertEqual(world, expected[stage['checkpoint']]['world'])
            self.assertEqual([row['slot'] for row in world['players']], list(range(1,8)))
            base = world['bases'][3]
            self.assertEqual((base['slot'],base['owner'],base['x'],base['y']), (3,5,30,20))
            self.assertEqual((len(world['bases']),len(world['units'])), (6,9))
            progress.append((base['project'],base['minerals'],base['waiting_count']))
        self.assertEqual(progress, [(-39,179,0),(-39,0,0),(320,0,0)])
        self.assertEqual(self.output['sampled_project_owner_in_report'],
                         {'city':'Bunker 118','faction':'Spartans','tile_xy':[30,20]})

    def test_original_inputs_and_stable_lit_and_unlit_paint(self):
        controls = [(row['label'],row['bounds'],row['input_viewport_point']) for row in self.output['actions']]
        self.assertEqual(controls, [('Turn warning OK',[240,214,557,234],[398,224]),
                                    ('Datalinks Exit',[402,334,648,354],[525,344]),
                                    ('Human Genome Project report row',[81,43,399,97],[240,70])])
        goal = self.paint['locator']
        self.assertEqual(goal['marker_rgb'], [228,104,24])
        mark = goal['orange_locator_mark']
        self.assertEqual((mark['bounds'],mark['pixels']), ([695,481,701,487],12))
        self.assertTrue(digest(mark['pixel_sha256']))
        self.assertTrue(goal['unlit_while_project_row_still_focused'])
        self.assertNotEqual(goal['project_row_focused_pixels_sha256'],goal['project_row_before_focus_pixels_sha256'])
        cases = dict((row['checkpoint'],row) for row in self.output['trace'])
        card = cases['completed-project-card']
        self.assertEqual(card['article']['title']['bounds'], [363,15,646,27])
        self.assertEqual(card['footer']['exit']['bounds'], [402,334,648,354])
        self.assertEqual([row['bounds'] for row in cases['completion-map-message']['elements'] if row['id'].startswith('completion-')],
                         [[293,420,481,429],[293,434,427,445]])

    def test_two_independent_picture_and_owner_verified_pcm_witnesses(self):
        first,second = self.witnesses
        self.assertNotEqual(first['completion']['video_sha256'],second['completion']['video_sha256'])
        self.assertNotEqual(first['locator']['pcm_sha256'],second['locator']['pcm_sha256'])
        av = self.output['original_av_controls']
        self.assertEqual(sorted(av['volumes']), ['MAIN ON','MUSIC ON','SFX ON','VOICE ON'])
        self.assertFalse(av['secret_project_movies'])
        self.assertTrue(av['interludes'])
        self.assertFalse(self.output['software_audio']['separate_effect_attribution'])
        for run in self.witnesses:
            turn, locator = run['completion'],run['locator']
            for clip in (turn,locator):
                self.assertTrue(all(digest(clip[field]) for field in ('video_sha256', 'pcm_sha256',
                                                                     'private_presentation_receipt_sha256',
                                                                     'result_still_frame_sha256')))
                for field in ('source_control_frame_sha256','current_input_frame_sha256'):
                    self.assertEqual(len(clip[field]),len(clip['physical_input_offsets_ms']))
                    self.assertTrue(all(digest(s) for s in clip[field]))
                self.assertGreater(clip['captured_frame_count'], 100)
                pcm = clip['original_pcm']
                self.assertTrue(pcm['private_process_cwd_verified'])
                self.assertEqual((pcm['stream_count_before_action'],pcm['stream_count_before_return']), (1,1))
                self.assertGreater(pcm['complete_stereo_frames'], 44100)
                self.assertGreater(pcm['samples_ge_32_abs'], 0)
            title = turn['first_datalinks_title_sample']['ms_from_dispatch_start']
            exit_click = turn['physical_input_offsets_ms'][1]
            message = turn['first_map_build_notice_sample']
            self.assertLess(0, title)
            self.assertLess(title, exit_click)
            self.assertLess(exit_click, message['ms_from_dispatch_start'])
            pulses = locator['painted_locator_pulses']
            self.assertEqual(len(pulses), 2)
            previous = locator['first_selected_project_row_sample']['ordinal']
            for pulse in pulses:
                self.assertLess(previous,pulse['first_on']['ordinal'])
                self.assertLessEqual(pulse['first_on']['ordinal'],pulse['last_on']['ordinal'])
                self.assertEqual(pulse['last_on']['ordinal']+1,pulse['first_off']['ordinal'])
                previous = pulse['first_off']['ordinal']
        self.assertEqual(first['completion']['first_datalinks_title_sample']['ms_from_dispatch_start'], 441)
        self.assertEqual(first['completion']['first_map_build_notice_sample']['ms_from_datalinks_exit_dispatch_start'], 50)
        self.assertEqual(second['completion']['first_datalinks_title_sample']['ms_from_dispatch_start'], 419)
        self.assertEqual(second['completion']['first_map_build_notice_sample']['ms_from_datalinks_exit_dispatch_start'], 43)
        self.assertEqual([run['completion']['pairs_sharing_capture_timestamp'] for run in self.witnesses], [0,3])
        self.assertEqual([p['first_on']['ms_from_dispatch_start'] for p in first['locator']['painted_locator_pulses']], [309,1209])

    def test_location_index_includes_measured_marker_and_input(self):
        points = [row for row in locations(ROOT, ('rectangle','point')) if row['case']==self.case['id']]
        for rectangle in ([695,481,701,487],[81,43,399,97],[363,15,646,27],[240,214,557,234]):
            self.assertTrue(any(row['space']==VIEWPORT_SPACE and row.get('viewport_size')==[800,600] and
                                row.get('bounds')==rectangle for row in points), rectangle)
        self.assertTrue(any(row['space']==VIEWPORT_SPACE and row.get('point')==[240,70] for row in points))
