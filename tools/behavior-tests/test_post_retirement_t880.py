"""Asset-free checks for the original T870–T880 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t880_extract as trace


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2981.json')
ARCHIVE_SHA = '174607e19844a8dbd55f460c3197cce55bfd40ebdb466b36bacc01de1c2dda49'


class OriginalT880Tests(unittest.TestCase):
    def test_only_gaian_transmitter_counter_can_show_one(self):
        survey = {'scope': 'visible original satellite report, top-left half-open viewport pixels',
                  'caption': 'GAIAN SATELLITE SURVEY', 'summary_selected': True,
                  'controls': [{'id': 'close', 'bounds': [513, 510, 759, 530]}],
                  'visible_rule_lines': [{'label': 'Synthetic', 'bounds': [0, 0, 10, 10]}] * 9, 'rows': []}
        for owner in range(1, 8):
            survey['rows'].append({'owner': owner, 'label': str(owner), 'counters': [
                {'column': col, 'bounds': [571, 126, 578, 135], 'grey_ink': [[128, 128, 128]],
                 'ocr': 'OO' if col == 'Orbital Defense Pod' else '0'} for col in trace.COLUMNS]})
        self.assertEqual(len(trace.survey_counters(survey, False)), 35)
        launched = deepcopy(survey)
        c = launched['rows'][0]['counters'][2]
        c.update(ocr='1', bounds=[572, 126, 577, 135], ink_rgb=[[224, 156, 28]])
        del c['grey_ink']
        self.assertEqual(trace.survey_counters(launched, True)[(1, trace.ORBITAL_COLUMN)]['ocr'], '1')
        with self.assertRaises(ValueError):
            trace.survey_counters(launched, False)
        launched['rows'][1]['counters'][2]['ocr'] = '1'
        with self.assertRaises(ValueError):
            trace.survey_counters(launched, True)

    def test_links_use_only_measured_pre_input_stages(self):
        stages = {}
        for index, stage, element in trace.LINKS:
            x, y = next(a['point'] for a in trace.INPUTS if a['index'] == index)
            bounds = [x, y, x + 1, y + 1]
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, bounds))
        links = trace.action_links(stages, trace.INPUTS)
        self.assertEqual(len(links), 17)
        self.assertEqual([link['stage'] for link in links if link['element'] == 'turn-complete'],
                         [f'MY{y}' for y in range(2973, 2981)])
        self.assertTrue({2609, 2618}.isdisjoint(link['index'] for link in links))
        wrong = deepcopy(trace.INPUTS)
        next(a for a in wrong if a['index'] == 2603)['point'] = [510, 408]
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

    def test_locations_keep_report_intakes_and_real_hurry_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        report = [r for r in rows if r['label'].startswith('Gaians Orbital Power Transmitter:')]
        self.assertEqual([(r['checkpoint'], r['label'][-1], r['bounds']) for r in report], [
            (trace.BEFORE_SURVEY, '0', [571, 126, 578, 135]), (trace.PAID_SURVEY, '0', [571, 126, 578, 135]),
            (trace.AFTER_SURVEY, '1', [572, 126, 577, 135]), (trace.FINAL_SURVEY, '1', [572, 126, 577, 135]),
        ])
        intake = [r for r in rows if '/intake_witness/city_stored_intakes/' in r['pointer']]
        self.assertEqual(len(intake), 533)
        gaia = [r for r in intake if r['actor']['owner_slot'] == 1]
        self.assertTrue(all(r['space'] == MAP_TILE for r in gaia))
        self.assertEqual([[r['intake']['energy'] for r in gaia if r['checkpoint'] == stage]
                          for stage in ('MY2971', trace.PAID, trace.COMPLETION, 'MY2972', 'MY2981')],
                         [[3, 2], [3, 2], [3, 2], [4, 3], [4, 3]])
        inputs = [r for r in rows if r['space'] == VIEWPORT_SPACE and 'control_pointer' in r]
        self.assertEqual(len(inputs), 17)
        self.assertEqual([(r['checkpoint'], r['point'], r['native_year']) for r in inputs
                          if r['checkpoint'] in (trace.QUOTE, trace.FOCUS)],
                         [(trace.QUOTE, [510, 408], 2971), (trace.FOCUS, [510, 460], 2971)])
        probe, = [r for r in rows if '/probe_home_witness/' in r['pointer']]
        self.assertEqual((probe['point'], probe['home_base_id'], probe['actor']['native_slot']), ([4, 38], 40, 234))


if __name__ == '__main__':
    unittest.main()
