"""Asset-free checks of the original Classic Artifact Voice comparison."""

from hashlib import sha256
import unittest

from compare import read_json, validate_observations
from ui import classic_artifact_voice_original as recorder


ARCHIVE = recorder.UI / 'observations/smac-gog-classic-artifact-voice.json'
CASES = read_json(recorder.CASES)


class ClassicArtifactVoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(ARCHIVE)
        cls.outputs = validate_observations(cls.archive, CASES)
        source_cases = read_json(recorder.artifact.CASES)
        cls.source_id, = [case['id'] for case in source_cases['cases']]
        source = validate_observations(read_json(recorder.REFERENCE), source_cases)[cls.source_id]
        cls.original_route = {point['id']: point for point in source['trace']}

    def test_exact_record_reuses_the_original_artifact_source(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['adapter_sha256'], recorder.fingerprint())
        self.assertEqual(reference['executable_sha256'],
                         read_json(recorder.REFERENCE)['reference']['executable_sha256'])
        for case in CASES['cases']:
            observed = self.outputs[case['id']]
            self.assertEqual(observed['source_case'], self.source_id)
            self.assertEqual(observed['source_sha256'], sha256(recorder.REFERENCE.read_bytes()).hexdigest())
            self.assertEqual((observed['space'], observed['size']), ('viewport-pixels-top-left', [800, 600]))
            self.assertIs(observed['voice_enabled'], case['input']['voice_enabled'])

    def test_actual_switches_and_locations_persist_on_reopen(self):
        for output in self.outputs.values():
            enabled = output['voice_enabled']
            trace = {step['id']: step for step in output['trace']}
            expected = {'preferences-stock': recorder.SWITCHES,
                        'preferences-music-off': {'MAIN', 'VOICE', 'SFX'},
                        'preferences-sfx-off': {'MAIN', 'VOICE'},
                        'preferences-reopened': {'MAIN', 'VOICE'} if enabled else set()}
            if not enabled:
                expected['preferences-voice-off'] = {'MAIN'}
            self.assertEqual({name for name in trace if name.startswith('preferences-')}, set(expected))
            for name, switches in expected.items():
                step = trace[name]
                with self.subTest(name=name, voice_enabled=enabled):
                    knobs = step['locations']['volume_buttons']
                    self.assertEqual({key for key, knob in knobs.items() if knob['selected']}, switches)
                    self.assertEqual(step['world'], self.original_route['artifact-ready']['world'])
                    for key, knob in knobs.items():
                        self.assertEqual(knob['label'], f'{key} {"ON" if key in switches else "OFF"}')
                        self.assertEqual(set(knob) & {'left_arrow', 'right_arrow', 'track', 'thumb'},
                                         {'left_arrow', 'right_arrow', 'track', 'thumb'})
                        self.assertTrue(all(0 <= knob[field][0] < knob[field][2] <= 800
                                            and 0 <= knob[field][1] < knob[field][3] <= 600
                                            for field in ('painted_bounds', 'left_arrow', 'right_arrow', 'track', 'thumb')))
            for key, prior in (('music', 'stock'), ('sfx', 'music-off'), ('voice', 'sfx-off')):
                if f'preferences-{key}-off' in trace:
                    previous = trace[f'preferences-{prior}']['locations']['volume_buttons'][key.upper()]
                    observed = trace[f'preferences-{key}-off']['input_viewport_point']
                    self.assertEqual(observed, recorder.point(previous['painted_bounds']))

    def test_audio_timing_categories_match_the_visible_original_route(self):
        phases = ('artifact-ready', 'link-consumed-artifact', 'technology-awarded', 'new-unit-proposal', 'map-restored')
        for output in self.outputs.values():
            voice = output['voice_enabled']
            audio = [step for step in output['trace'] if 'audio' in step]
            self.assertEqual(tuple(step['id'] for step in audio), phases)
            self.assertEqual(output['audio_source'], {'source': 'isolated-virtual-sink-monitor', 'sample_rate': 44100,
                                                     'channels': 2, 'format': 's16le'})
            for step in audio:
                name = step['id']
                original = self.original_route[name]
                self.assertEqual({key: step[key] for key in original}, original)
                expected = 'signal' if voice and name in recorder.CUE_POINTS else 'silence'
                self.assertEqual(step['audio'], {'pcm': expected, 'original_streams': 1,
                                                 'seconds_requested': 2 if name in recorder.QUIET_POINTS else 5})
            by_phase = {step['id']: step for step in audio}
            for prior, current in recorder.CUE_INPUTS.items():
                button, = [row for row in self.original_route[prior]['locations']['elements'] if row['id'] == 'ok']
                self.assertEqual(by_phase[current]['input_viewport_point'], recorder.point(button['bounds']))


if __name__ == '__main__':
    unittest.main()
