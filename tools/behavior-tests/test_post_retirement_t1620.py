"""Focused original typed archive checks with opt-in owner fixtures."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1620_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_ORBITAL_REBUILD_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)

PIN = (5266466, 'f7f51d6132ca92a3b4ebc5dfffa038c9cf09c5b32a14ddbcb7b039ca37b05749')
FIXTURES = ('CROSSFIRE_T1620_TYPED_DIR', 'CROSSFIRE_T1620_PRIOR')


class SourceChecks(unittest.TestCase):
    def test_calendar_and_market_journal_clocks(self):
        self.assertEqual(trace.YEARS, tuple(range(3711, 3722)))
        self.assertEqual(trace.CONFIG['journal'], (3649, 3743))
        self.assertEqual([trace.market_journal_year(y) for y in range(3713, 3718)],
                         [3713, 3713, 3714, 3715, 3717])


@unittest.skipUnless(all(os.environ.get(key) for key in FIXTURES), 'Owner typed fixture paths are unset')
class TypedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        typed, prior = (Path(os.environ[key]) for key in FIXTURES)
        with TemporaryDirectory() as work:
            results = []
            for scope in ('live', 'mirror'):
                output = trace.serialize(typed / f'{scope}-1620.json', prior)
                stored = Path(work) / f'{scope}.json'
                stored.write_bytes(output)
                reread = stored.read_bytes()
                if reread != output or (len(reread), sha256(reread).hexdigest()) != PIN:
                    raise AssertionError(f'{scope} stored archive pin differs')
                trace.validate(json.loads(reread))
                results.append(reread)
            if results[0] != results[1]:
                raise AssertionError('Normalized archive copies differ')
        cls.doc = json.loads(results[0])

    def test_save_and_separate_report_scope(self):
        audit = self.doc['audit']
        post = audit['post_save_original_satellite']
        self.assertEqual(len(self.doc['original_journal']), 95)
        self.assertEqual(self.doc['original_journal'][-1]['index'], 3743)
        self.assertEqual(self.doc['original_inputs'][-1]['index'], 3743)
        self.assertEqual(audit['save_game']['number_of_preexisting_native_saves'], 167)
        self.assertEqual([a['index'] for a in post['post_save_inputs']], list(range(3744, 3748)))
        self.assertEqual(post['post_save_inputs'][-1]['input']['index'], 3747)
        self.assertEqual(len(audit['ui_measurements']), 20)
        self.assertEqual(sum('-orbital-build-' in e['source_id'] for e in audit['episodes']), 11)

    def test_report_values_masks_and_project(self):
        post = self.doc['audit']['post_save_original_satellite']
        report = next(e['measurement'] for name, e in post['original_measurements'].items()
                      if name.endswith('digit-verified-report.private.json'))
        self.assertEqual(sum(len(r['cells']) for r in report['rows']), 35)
        self.assertEqual([c['painted_value'] for c in report['rows'][1]['cells']],
                         ['60', '62', '60', '18/18', '35'])
        defense = report['rows'][1]['cells'][3]
        digits = defense['verified_numerals']
        self.assertEqual(''.join(n['character'] for n in digits), '18/18')
        self.assertEqual(digits[1]['mask_receipt'], digits[4]['mask_receipt'])
        self.assertEqual({vote['read'] for vote in digits[1]['raw_ocr']}, {'', '4', '5'})
        self.assertNotIn('\"mask\":', json.dumps(self.doc, separators=(',', ':')))
        for key in ('original_render_byte_equality', 'original_report_world_byte_equality'):
            first, second = post['index'][key]
            self.assertEqual((first['bytes'], first['sha256']), (second['bytes'], second['sha256']))
        self.assertEqual([(p['measurement']['project_id'], p['measurement']['project_location_slot'])
                          for p in post['project_readbacks']], [(86, 0), (86, 0)])

    def test_glyph_receipts_recompute_from_typed_observation(self):
        typed = Path(os.environ[FIXTURES[0]]) / 'live-1620.json'
        original = json.loads(typed.read_bytes())['post_save_original_satellite']['index']
        normalized = self.doc['audit']['post_save_original_satellite']['index']
        field = 'selected_hive_defense_mask_counter'
        for raw, projected in zip(original[field]['verified_numerals'],
                                  normalized[field]['verified_numerals'], strict=True):
            encoded = json.dumps(raw['mask'], separators=(',', ':')).encode()
            x0, y0, x1, y1 = raw['bounds']
            self.assertEqual(projected,
                             {k: v for k, v in raw.items() if k != 'mask'} | {'mask_receipt': {
                                 'sha256': sha256(encoded).hexdigest(),
                                 'width': x1 - x0, 'height': y1 - y0,
                             }})

    def test_rejects_moved_post_save_click(self):
        audit = self.doc['audit']
        post = audit['post_save_original_satellite']
        actions = post['post_save_inputs'][:]
        actions[0] = actions[0] | {'point': [61, 539]}
        changed = audit | {'post_save_original_satellite': post | {'post_save_inputs': actions}}
        with self.assertRaisesRegex(ValueError, 'post-Save normalization'):
            trace.validate(self.doc | {'audit': changed})


class RebuiltOrbitPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_ORBITAL_REBUILD_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()), PIN)
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (116440, '033f38f3b613ffc8ab9d7522bb87e67067c9bdaad818f88e8b35d584d00e0148'))
        trace.validate(json.loads(self.raw))

    def test_original_cadence_and_separate_post_save_points(self):
        rectangles = {(r['source'], r['pointer']): r for r in self.rows if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in self.rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE}
        self.assertEqual(len(clicks), 56)
        self.assertEqual(sum('related_native_market' in r for r in clicks.values()), 10)
        self.assertEqual(clicks[3743]['point'], [437, 512])
        self.assertNotIn('observation_phase', clicks[3743])
        for index, point in zip(range(3744, 3748), ([60, 539], [27, 375], [260, 231], [636, 520]), strict=True):
            click = clicks[index]
            self.assertEqual((click['point'], click['observation_phase']), (point, 'post-save'))
            link = click['related_control']
            rect = rectangles[link['source'], link['pointer']]
            x, y = point
            left, top, right, bottom = rect['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertEqual('matched_region_rgb_sha256' in rect, index != 3747)
        notices = [r for r in self.rows if r['kind'] == 'point' and '-orbital-build-' in r['checkpoint']]
        self.assertEqual(len(notices), 11)
        self.assertTrue(all(r['production_project'] == -67 and r['original_action_index'] < 3743 for r in notices))

    def test_original_counter_glyphs_and_two_native_project_receipts(self):
        values = [r for r in self.rows if r.get('role') == 'counter']
        self.assertEqual(len(values), 35)
        self.assertEqual([r['value'] for r in values if r['owner_slot'] == 2], ['60', '62', '60', '18/18', '35'])
        defense = [r['value'] for r in self.rows if r.get('role') == 'counter-numeral'
                   and r.get('owner_slot') == 2 and r['column'] == 'Orbital Defense Pod']
        self.assertEqual(defense, list('18/18'))
        self.assertEqual(sum(r.get('role') == 'control-label' for r in self.rows), 4)
        pholus = [r for r in self.rows if r['kind'] == 'point' and r['space'] == MAP_TILE and r.get('project') == 86]
        self.assertEqual([(r['point'], r['project_location_slot'], r['production_minerals']) for r in pholus],
                         [([1, 3], 0, 26802)] * 2)
        self.assertNotEqual(pholus[0]['source_receipt_sha256'], pholus[1]['source_receipt_sha256'])
