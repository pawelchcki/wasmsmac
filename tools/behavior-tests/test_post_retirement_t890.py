"""Asset-free checks for the original T880–T890 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t890_extract as trace


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2991.json')
ARCHIVE_SHA = '7f0e662f70bf45ac8e159b966344c688adee640403bdc32362e8576e7e12eb01'


class OriginalT890Tests(unittest.TestCase):
    def test_counter_whitelist_applies_to_survey_and_nested_audit(self):
        old = {'column': trace.SKY_COLUMN, 'ocr': '0', 'bounds': [367, 126, 374, 135],
               'grey_ink': [[128, 128, 128]], 'glyph_pixels': ['##'], 'unrelated': 'ignored'}
        new = {'column': trace.SKY_COLUMN, 'ocr': '1', 'bounds': [368, 126, 373, 135],
               'ink_rgb': [[116, 156, 56]], 'glyph_pixels': ['.#']}
        survey = {key: None for key in ('scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines')}
        survey['rows'] = [{'owner': 1, 'label': 'Gaians', 'counters': [old]}]
        clean = trace.clean_survey(survey)
        counter = clean['rows'][0]['counters'][0]
        self.assertEqual(counter, {'column': trace.SKY_COLUMN, 'ocr': '0', 'bounds': [367, 126, 374, 135],
                                   'ink_rgb': [[128, 128, 128]]})
        audit = {key: None for key in ('scope', 'calendar_project_and_stock', 'global_resource_checkpoints',
                                       'original_survey_refs', 'report_inputs', 'completion_control')}
        audit['only_changed_painted_satellite_counter'] = [{'owner': 1, 'old': old, 'new': new}]
        cleaned_audit = trace.clean_audit(audit)
        trace.reject_glyph_matrices([clean, cleaned_audit])
        contaminated = deepcopy(cleaned_audit)
        contaminated['only_changed_painted_satellite_counter'][0]['new']['glyph_pixels'] = ['##']
        with self.assertRaises(ValueError):
            trace.reject_glyph_matrices(contaminated)

    def test_turn_complete_uses_actual_journal_year_and_links_only_matching_maps(self):
        actual = {'index': 2665, 'action': 'turn-complete', 'point': [890, 584], 'year': 2983}
        self.assertEqual(trace.normalize_action(actual),
                         {'index': 2665, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 2983})
        stages = {}
        for index, stage, element in trace.LINKS:
            x, y = next(a['point'] for a in trace.INPUTS if a['index'] == index)
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, [x, y, x + 1, y + 1]))
        links = trace.action_links(stages, trace.INPUTS)
        self.assertEqual([link['stage'] for link in links if link['element'] == 'turn-complete'],
                         [f'MY{y}' for y in range(2983, 2991)])
        self.assertTrue({2654, 2663}.isdisjoint(link['index'] for link in links))
        wrong = deepcopy(trace.INPUTS)
        next(a for a in wrong if a['index'] == 2644)['point'] = [308, 445]
        with self.assertRaises(ValueError):
            trace.action_links(stages, wrong)

    def test_non_owner_only_and_symlink_roots_fail_before_access(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            shared = root / 'shared'
            shared.mkdir()
            shared.chmod(0o755)
            alias = root / 'alias'
            alias.symlink_to(shared, target_is_directory=True)
            for path in (shared, alias):
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'owner-only'):
                    trace.project(path)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), ARCHIVE_SHA)
        document = json.loads(data)
        trace.validate(document)
        self.assertEqual(data, (json.dumps(document, indent=2) + '\n').encode())
        self.assertNotIn(b'"glyph_pixels"', data)

    def test_locations_keep_hydroponics_inputs_and_perihelion_control(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        sky = [r for r in rows if (r['label'] or '').startswith('Gaians Sky Hydroponics Lab:')]
        self.assertEqual([(r['label'][-1], r['bounds']) for r in sky],
                         [('0', [367, 126, 374, 135])] * 2 + [('1', [368, 126, 373, 135])] * 2)
        restored = [r for r in rows if (r['label'] or '').startswith('Gaians Orbital Power Transmitter:')]
        self.assertEqual(len(restored), 4)
        self.assertTrue(all(r['label'].endswith(': 1') for r in restored))
        intake = [r for r in rows if '/intake_witness/city_stored_intakes/' in r['pointer']]
        self.assertEqual(len(intake), 615)
        gaia = [r for r in intake if r['actor']['owner_slot'] == 1]
        self.assertTrue(all(r['space'] == MAP_TILE for r in gaia))
        self.assertEqual([[r['intake']['nutrients'] for r in gaia if r['checkpoint'] == stage]
                          for stage in ('MY2981', trace.PAID, trace.COMPLETION, 'MY2982', 'MY2991')],
                         [[20, 17], [20, 17], [20, 17], [21, 18], [21, 18]])
        inputs = [r for r in rows if r['space'] == VIEWPORT_SPACE and 'control_pointer' in r]
        self.assertEqual(len(inputs), 21)
        self.assertEqual([(r['point'], r['native_year']) for r in inputs if r['checkpoint'] == trace.PERIHELION],
                         [([511, 432], 2990)])
        control, = [r for r in rows if r['checkpoint'] == trace.PERIHELION and r.get('crop_rgb_sha256')]
        self.assertEqual(control['bounds'], [182, 422, 840, 442])
        self.assertEqual(control['crop_rgb_sha256'], '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b')


if __name__ == '__main__':
    unittest.main()
