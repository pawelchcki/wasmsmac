"""Check the original zero-reserve Dome Hurry quote and default decline."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_workforce_reference import VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-hurry-shortfall'
PRIOR = 'workshop-t1070-dome-overlap'
PHASES = ('dome-hurry-before', 'dome-hurry-quote', 'dome-hurry-declined')


class WorkshopT1070DomeHurryShortfallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.trace = cls.output['trace']
        cls.before, cls.quote, cls.declined = cls.trace
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_dome_prefix(self):
        _, prior_archive, prior, digest = load(PRIOR)
        spec = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, '2e8b48323a58731be48c5f115ed0f80187f5fc3363aec66c3912a01802addb7a')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], spec['source_save_sha256'])
        self.assertEqual(digest, spec['overlap_archive_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(tuple(row['id'] for row in self.trace), PHASES)
        baseline = prior['trace'][0]
        self.assertEqual(self.worlds[self.before['world']], prior['worlds'][baseline['world']])
        for row in self.trace:
            self.assertEqual(row['native_resources'], baseline['native_resources'])
            self.assertEqual(row['all_faction_energy'], baseline['all_faction_energy'])

    def test_original_quote_shortfall_and_safe_default_decline(self):
        self.assertEqual(self.quote['quote'], {'cost': 512, 'reserve': 0, 'default': 'never-mind',
                                              'visible_choices': ['never-mind', 'partial-payment']})
        location = elements(self.quote)
        self.assertTrue(location['never-mind']['selected'])
        self.assertFalse(location['partial-payment']['selected'])
        self.assertEqual({row['id'] for row in location.values() if row['role'] == 'button'}, {'never-mind', 'partial-payment', 'ok'})
        for row, control, xy in ((self.before, 'hurry', [187, 747]), (self.quote, 'ok', [511, 449])):
            self.assertEqual(row['input'], {'control': control, 'click_viewport_point': xy, 'messages': [512, 513, 514],
                                            'window_title': "Sid Meier's Alpha Centauri"})
            l, t, r, b = elements(row)[control]['bounds']
            self.assertTrue(l <= xy[0] < r and t <= xy[1] < b)
        self.assertNotIn('input', self.declined)
        self.assertEqual(self.output['outcome'], {'native_city_slot': 38, 'tile_xy': [0, 38], 'native_project': -25,
                                                  'quoted_cost': 512, 'available_energy': 0, 'confirmed_choice': 'never-mind',
                                                  'paid_energy': 0, 'mineral_stock': 0, 'mineral_surplus': 0, 'observed_turn': 1071,
                                                  'ordinary_turn_advances': 0})

    def test_same_year_modal_only_and_full_seven_faction_world(self):
        settled, pending = (self.worlds[row['world']] for row in (self.before, self.quote))
        self.assertEqual(self.declined['world'], self.before['world'])
        self.assertEqual(set(self.worlds), {fingerprint(settled), fingerprint(pending)})
        self.assertEqual(pending, {**settled, 'all_faction_diplomacy': {**settled['all_faction_diplomacy'], 'modal': 1}})
        self.assertEqual([row['id'] for row in settled['native']['players']], list(range(1, 8)))
        self.assertEqual(len(settled['native']['units']), 1661)
        for row, modal in zip(self.trace, (0, 1, 0), strict=True):
            self.assertEqual((row['native_turn'], row['modal']), (1071, modal))
            self.assertEqual(row['queue'], {'base_slot': 38, 'owner': 1, 'tile': [0, 38],
                                            'project': -25, 'waiting': [], 'minerals': 0})
            self.assertEqual(row['native_resources']['mineral_surplus'], 0)
            self.assertEqual(row['native_resources']['minerals_stored'], 0)
            self.assertEqual(row['all_faction_energy']['player:1'], 0)

    def test_measured_original_dialog_and_tiles_use_explicit_geometry(self):
        for row in (self.before, self.declined):
            original = elements(row)
            self.assertEqual(original['hurry']['bounds'], [139, 736, 237, 756])
            self.assertEqual(original['energy-reserve']['bounds'], [227, 474, 234, 483])
            self.assertEqual(original['project-estimate']['label'], 'NO MINERALS')
        original = elements(self.quote)
        measurements = {'dialog': [200, 300, 823, 469], 'quote-line-1': [213, 340, 798, 355],
                        'quote-line-2': [213, 360, 441, 375], 'never-mind': [212, 387, 809, 407],
                        'partial-payment': [212, 409, 809, 429], 'ok': [212, 439, 809, 459],
                        'tooltip': [104, 722, 271, 736], 'tooltip-line-1': [108, 725, 270, 735]}
        for identity, bounds in measurements.items():
            self.assertEqual(original[identity]['bounds'], bounds, identity)
        self.assertEqual(original['tooltip']['target'], 'hurry')
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        clicks = list(trace_input_clicks(self.output))
        self.assertEqual([(label, space, point) for _, _, label, _, space, point in clicks],
                         [('hurry', VIEWPORT_SPACE, [187, 747]), ('ok', VIEWPORT_SPACE, [511, 449])])
        for _, path, _, _, space, _ in clicks:
            self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)


    def test_location_index_binds_hurry_and_default_acknowledgment(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / relative
            output.parent.mkdir(parents=True)
            copyfile(Path(__file__).parent / relative, output)
            records = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point' and 'control_pointer' in entry]
        self.assertEqual(len(inputs), 5)
        city_inputs = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual(len(city_inputs), 2)
        expected = [([187, 747], [139, 736, 237, 756]), ([511, 449], [212, 439, 809, 459])]
        for (point, bounds), entry in zip(expected, city_inputs, strict=True):
            control = by_pointer[entry['control_pointer']]
            target = by_pointer[entry['target_tile_pointer']]
            self.assertEqual((entry['point'], control['bounds'], target['point']), (point, bounds, [0, 38]))
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            self.assertEqual(target['checkpoint'], entry['checkpoint'])


if __name__ == '__main__':
    unittest.main()
