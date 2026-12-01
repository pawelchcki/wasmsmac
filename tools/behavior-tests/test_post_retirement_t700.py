"""Asset-free source-boundary checks for the original T700 continuation."""

from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE
from state_trace.post_retirement_t700_extract import (
    CONTROLS, EPIDEMIC, ELIMINATION, HUNTER, LINES, NAMED, ORDER, POPULATION_CHANGES, RESTORED,
    city_comparison, control_proof, notice_paint, validate, verify_terminal,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2801.json')


class PostRetirementT700Test(unittest.TestCase):
    def test_notice_ocr_keeps_only_measured_semantic_lines(self):
        for identity, lines in LINES.items():
            with self.subTest(identity=identity):
                records = [{'ocr': label, 'bounds': bounds} for label, bounds in lines]
                receipt = {'lines': records + [{'label': '=', 'bounds': [383, 288, 384, 289]}]}
                self.assertEqual([(p['label'], p['bounds']) for p in notice_paint(identity, receipt)], list(lines))
                with self.assertRaisesRegex(ValueError, 'notice lines differ'):
                    notice_paint(identity, records[:-1])
        self.assertIn('(Hive}', LINES[HUNTER][0][0])

    def test_actual_pending_and_journal_clocks_stay_distinct(self):
        self.assertEqual(len(ORDER), 19)
        self.assertLess(ORDER.index('MY2794'), ORDER.index(HUNTER))
        self.assertLess(ORDER.index(ELIMINATION), ORDER.index('MY2795'))
        self.assertEqual(NAMED[HUNTER][:2], (694, 1))
        self.assertEqual(NAMED[ELIMINATION][:2], (694, 1))
        self.assertEqual(CONTROLS[ELIMINATION][:2], (2075, 2795))
        self.assertEqual(CONTROLS[HUNTER][2:], ([182, 488, 840, 508], [511, 498]))

    def test_city_context_must_cover_all_native_rows(self):
        prior = [{'runtime_id': slot, 'owner': 2, 'x': 0, 'y': 0, 'population': 3} for slot in range(47)]
        current = deepcopy(prior)
        names = {}
        for name, slot, (x, y), before, after in POPULATION_CHANGES:
            prior[slot].update(x=x, y=y, population=before)
            current[slot].update(x=x, y=y, population=after)
            names[slot] = name
        rows = [{'native_base': base, 'previous_settled_base': old,
                 'original_name': names.get(base['runtime_id'], 'Synthetic'), 'installed_facility_ids': []}
                for base, old in zip(current, prior, strict=True)]
        result = city_comparison({'cities': rows}, {'bases': prior}, {'bases': current})
        self.assertEqual([r['native_slot'] for r in result], [5, 7, 17, 19, 29, 42])
        corrupted = deepcopy(rows)
        corrupted[-1]['previous_settled_base']['population'] += 1
        with self.assertRaisesRegex(ValueError, 'receipt differs'):
            city_comparison({'cities': corrupted}, {'bases': prior}, {'bases': current})

    def test_terminal_uses_original_executable_key(self):
        frame, native = 'a' * 64, 'b' * 64
        source = {'frame_sha256': frame, 'checkpoint_sha256': native}
        state = {'test-only': [1]}
        terminal = {'context': {'path': 'synthetic-only'}, 'world': state, 'frame_sha256': frame,
                    'native_checkpoint_sha256': native,
                    'original_executable_sha256': CAMPAIGN_PROVENANCE['executable_sha256']}
        self.assertIsNone(verify_terminal(terminal, source, state))
        with self.assertRaisesRegex(ValueError, 'terminal witness differs'):
            verify_terminal(terminal | {'original_executable_sha256': 'c' * 64}, source, state)

    def test_regional_rgb_check(self):
        try:
            from PIL import Image
        except ModuleNotFoundError:
            self.skipTest('Owner extraction uses Pillow for RGB crop comparison')
        with Image.new('RGB', (1024, 768), (3, 5, 7)) as frame:
            def png():
                output = BytesIO()
                frame.save(output, format='PNG')
                return output.getvalue()

            original = png()
            bounds = [182, 422, 840, 442]
            digest = sha256(bytes([3, 5, 7]) * (658 * 20)).hexdigest()
            with patch('state_trace.post_retirement_t700_extract.OK_RGB', digest):
                frame.putpixel((0, 0), (0, 0, 0))
                self.assertEqual(control_proof(original, png(), bounds), digest)
                frame.putpixel((182, 422), (0, 0, 0))
                with self.assertRaisesRegex(ValueError, 'RGB crop differs'):
                    control_proof(original, png(), bounds)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '755666b7f850749e16161bc7a499f737994c0b7b694b2a5227635abffe5a47c2')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual([s['id'] for s in doc['route'] if s['paint'] and s['id'] in CONTROLS],
                         [EPIDEMIC, HUNTER, ELIMINATION, RESTORED])

    def test_modal_hits_and_rival_sites_are_queryable(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, (_, _, bounds, point) in CONTROLS.items():
            controls = [r for r in rows if r['checkpoint'] == stage and r['label'] == 'OK']
            frame, = [r for r in controls if r['kind'] == 'rectangle']
            hit, = [r for r in controls if r['kind'] == 'point']
            self.assertEqual((frame['space'], frame['bounds'], hit['space'], hit['point']),
                             (VIEWPORT_SPACE, bounds, VIEWPORT_SPACE, point))
            self.assertNotEqual(frame['viewport_sha256'], frame['measurement_frame_sha256'])
        epidemic, = [r for r in rows if r['checkpoint'] == EPIDEMIC and r['label'] == 'House of Martyrs']
        self.assertEqual((epidemic['space'], epidemic['point'], epidemic['population_before'], epidemic['population_after']),
                         (MAP_TILE, [14, 24], 10, 5))
        installation, = [r for r in rows if r['checkpoint'] == HUNTER and r['label'] == 'The Hunter-Seeker Algorithm']
        self.assertEqual((installation['space'], installation['point'], installation['actor']['native_slot']),
                         (MAP_TILE, [31, 1], 9))
