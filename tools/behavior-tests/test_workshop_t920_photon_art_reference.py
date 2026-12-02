"""Check original Workshop art, living-unit portrait and a sampled map blink."""

from hashlib import sha256
import unittest

from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry
from protocol import fingerprint
from test_workshop_t920_photon_hovertank_production_reference import ROOT, reference

STEM = 'workshop-t920-photon-art'
DESIGN = 'workshop-t920-photon-hovertank'
PRODUCTION = 'workshop-t920-photon-hovertank-production'
PHASES = ('recon-tank', 'photon-draft', 'photon-applied', 'oak-photon-focused', 'build-photon-focused',
          'birth-settled', 'first-east-move')
SIZE = [1024, 768]


def elements(stage):
    return {entry['id']: entry for entry in stage['locations']['elements']}


class WorkshopT920PhotonArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output = reference(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_independent_originals_and_pinned_world_checkpoints(self):
        _, _, design = reference(DESIGN)
        _, older_meta, older = reference(PRODUCTION)
        expected = {stage['id']: stage for stage in [*design['trace'], *older['trace']]}
        slug = self.output['source_production_case']
        source = ROOT / f'observations/smacx-gog-2.0-{slug}.json'
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(tuple(self.rows), PHASES)
        self.assertEqual((slug, self.output['source_production_sha256']), (PRODUCTION, sha256(source.read_bytes()).hexdigest()))
        self.assertEqual(self.output['source_production_outcome'], older['outcome'])
        for name in ('source_save_sha256', 'executable_sha256', 'assets_sha256', 'engine_version', 'map_sha256'):
            self.assertEqual(self.archive['reference'][name], older_meta['reference'][name])
        for row in self.rows.values():
            historic = expected[row['id']]
            self.assertEqual(row['native_world_sha256'], fingerprint(historic['world']))
            self.assertEqual(row['native_turn'], historic['native_turn'])
            self.assertEqual([actor['id'] for actor in historic['world']['native']['players']], list(range(1, 8)))

    def test_original_armor_art_appears_before_apply_and_roster_art_only_after_apply(self):
        selected, draft, applied = (elements(self.rows[name]) for name in PHASES[:3])
        self.assertFalse(selected['armor-art']['visible'])
        self.assertEqual(draft['armor-art'], applied['armor-art'])
        self.assertEqual(draft['armor-art']['bounds'], [276, 382, 318, 423])
        self.assertTrue(draft['armor-art']['visible'])
        self.assertEqual(selected['recon-roster-icon'], draft['recon-roster-icon'])
        self.assertEqual(selected['recon-roster-icon']['bounds'], [336, 728, 358, 740])
        self.assertEqual(applied['recon-roster-icon']['bounds'], [340, 728, 358, 739])
        self.assertFalse(applied['recon-roster-icon']['selected'])
        self.assertFalse(selected['photon-roster-icon']['visible'])
        self.assertFalse(draft['photon-roster-icon']['visible'])
        self.assertIsNone(draft['photon-roster-icon']['art_sha256'])
        self.assertEqual(applied['photon-roster-icon']['bounds'], [408, 728, 430, 740])
        self.assertTrue(applied['photon-roster-icon']['selected'])
        self.assertTrue(applied['photon-roster-icon']['visible'])
        self.assertRegex(applied['photon-roster-icon']['art_sha256'], r'^[0-9a-f]{64}$')
        self.assertEqual(self.rows['photon-draft']['draft'], self.rows['photon-applied']['draft'])
        self.assertEqual([self.rows[name]['draft']['armor_id'] for name in PHASES[:3]], [0, 4, 4])

    def test_no_input_preview_measurement_is_scoped_to_observable_silhouettes(self):
        for name in PHASES[:3]:
            row = self.rows[name]
            self.assertEqual(row['sample_duration_ms'], 2400)
            self.assertEqual(elements(row)['preview-orbit']['bounds'], [356, 177, 667, 488])
            self.assertEqual(elements(row)['preview-motion-search']['bounds'], [420, 256, 607, 418])
            motion = row['preview_motion']
            self.assertEqual(motion['preview_orbit_center_viewport_point'], [511, 332])
            self.assertTrue(motion['closed_foreground_in_all_samples'])

    def test_both_original_production_chooser_visits_retain_distinct_unit_card_art(self):
        first, second = (self.rows[name] for name in PHASES[3:5])
        self.assertEqual(first['offered_designs'], second['offered_designs'])
        self.assertEqual([entry['native_id'] for entry in first['offered_designs']], [71, 72])
        self.assertEqual(first['locations'], second['locations'])
        icons = elements(first)
        self.assertEqual(icons['recon-card-art']['bounds'], [227, 102, 257, 133])
        self.assertEqual(icons['photon-card-art']['bounds'], [632, 102, 662, 136])
        self.assertNotEqual(icons['recon-card-art']['art_sha256'], icons['photon-card-art']['art_sha256'])
        self.assertTrue(icons['photon-card-art']['checked_stationary'])

    def test_living_actor_retains_two_state_blink_at_translated_map_rectangles(self):
        birth, after = (self.rows[name] for name in PHASES[-2:])
        for point, actor_key in ((birth, 'newborn'), (after, 'after_first_east')):
            self.assertEqual(point['selected_actor'], self.output['source_production_outcome'][actor_key])
            self.assertEqual(point['native_turn'], 922)
            blink = elements(point)['selected-actor-map-blink']
            self.assertTrue(blink['selected'])
            self.assertTrue(blink['recurrence_observed'])
            self.assertEqual(blink['distinct_states'], 2)
            self.assertEqual(len(set(blink['state_sha256'])), 2)
            for signature in blink['state_sha256']:
                self.assertRegex(signature, r'^[0-9a-f]{64}$')
        figures = [elements(birth), elements(after)]
        self.assertEqual([figure['selected-actor-map-blink']['bounds'] for figure in figures],
                         [[499, 268, 524, 294], [595, 268, 620, 294]])
        self.assertEqual([figure['unit-portrait']['bounds'] for figure in figures], [[55, 597, 90, 619], [53, 599, 97, 619]])
        self.assertNotEqual(figures[0]['unit-portrait']['art_sha256'], figures[1]['unit-portrait']['art_sha256'])
        self.assertEqual([row['actor_viewport_point'] for row in (birth, after)], [[528, 312], [624, 312]])
        self.assertEqual([row['tile_xy'] for row in (birth, after)], [[4, 38], [6, 38]])

    def test_all_art_rectangles_and_projections_keep_explicit_coordinate_spaces(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)
        rects = {(phase, label, tuple(value)) for kind, _, label, phase, space, value in entries
                 if kind == 'rectangle' and space == VIEWPORT_SPACE}
        self.assertIn(('birth-settled', 'Selected unit map blink', (499, 268, 524, 294)), rects)
        self.assertIn(('first-east-move', 'Selected unit map blink', (595, 268, 620, 294)), rects)
        pixels = {(phase, tuple(value)) for kind, path, _, phase, space, value in entries
                  if kind == 'point' and space == VIEWPORT_SPACE and path[-1] == 'actor_viewport_point'}
        self.assertEqual(pixels, {('birth-settled', (528, 312)), ('first-east-move', (624, 312))})
        tiles = {(phase, tuple(value)) for kind, path, _, phase, space, value in entries
                 if kind == 'point' and space == MAP_TILE and path[-1] == 'tile_xy'}
        self.assertEqual(tiles, {('birth-settled', (4, 38)), ('first-east-move', (6, 38))})


if __name__ == '__main__':
    unittest.main()
