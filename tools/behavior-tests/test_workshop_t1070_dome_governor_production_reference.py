"""Check the original late capital Governor production setting and persistence."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from protocol import fingerprint
from test_workshop_t1070_dome_workforce_reference import VIEWPORT, elements, load

SLUG = 'workshop-t1070-dome-governor-production'
DEFAULT = 'workshop-t1070-dome-hurry-shortfall'
PHASES = ('capital-before', 'map-before-report', 'main-menu', 'headquarters-menu', 'report-open', 'report-capital-selected',
          'settings-initial', 'settings-first-draft', 'report-cancelled', 'settings-after-cancel', 'settings-second-draft',
          'report-applied', 'settings-persisted')
SETTINGS = (6, 7, 9, 10, 12)
REPORTS = (4, 5, 8, 11)


class WorkshopT1070DomeGovernorProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, cls.digest = load(SLUG)
        cls.trace = cls.output['trace']
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_protected_source_and_dome_prefix(self):
        _, prior_archive, prior, digest = load(DEFAULT)
        case = self.case['input']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.digest, '177c962826b0d719ec44e4919ddb2276d1205c6530ba70c91b5170211482c51c')
        self.assertEqual(self.archive['reference']['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(self.archive['reference']['source_save_sha256'], case['source_save_sha256'])
        self.assertEqual(digest, case['default_archive_sha256'])
        for key in ('load', 'isolation', 'replayed_queue_checkpoints'):
            self.assertEqual(self.output[key], prior[key])
        self.assertEqual(tuple(row['id'] for row in self.trace), PHASES)
        old = prior['trace'][0]
        self.assertEqual(self.worlds[self.trace[0]['world']], prior['worlds'][old['world']])
        self.assertEqual(self.trace[0]['native_cities']['capital']['resources'], old['native_resources'])

    def test_actual_actions_and_measured_coordinates(self):
        actions = [('close-city', [648, 524]), ('menu', [60, 540]), ('header-1', [25, 376]),
                   ('base-operations', [281, 570]), ('capital', [300, 75]), ('advanced-settings', [121, 722]),
                   ('manage-production', [194, 271]), ('cancel', [676, 616]), ('advanced-settings', [121, 722]),
                   ('manage-production', [194, 271]), ('ok', [343, 616]), ('advanced-settings', [121, 722])]
        for row, (control, point) in zip(self.trace[:-1], actions, strict=True):
            self.assertEqual(row['input'], {'control': control, 'click_viewport_point': point, 'messages': [512, 513, 514],
                                            'window_title': "Sid Meier's Alpha Centauri"})
            l, t, r, b = elements(row)[control]['bounds']
            self.assertTrue(l <= point[0] < r and t <= point[1] < b)
        self.assertNotIn('input', self.trace[-1])
        clicks = list(trace_input_clicks(self.output))
        self.assertEqual([(label, point) for _, _, label, _, _, point in clicks], actions)
        for _, path, _, _, space, _ in clicks:
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)

    def test_advanced_draft_cancel_commit_and_independent_native_readback(self):
        expected = [True, False, True, False, False]
        for index, checked in zip(SETTINGS, expected, strict=True):
            row = self.trace[index]
            self.assertEqual((row['modal'], row['governor_active'], row['production_checked']), (2, False, checked))
            options = elements(row)
            self.assertEqual(sum(r['role'] == 'checkbox' for r in options.values()), 19)
            self.assertEqual(row['checked_option_indices'], [i for i in range(3, 18) if i != 4 or checked])
            self.assertFalse(options['option-0']['checked'])
            self.assertTrue(options['option-3']['checked'])
            self.assertEqual(options['manage-production']['checked'], checked)
            self.assertEqual(options['manage-production-row']['checked'], checked)
        for i, row in enumerate(self.trace):
            self.assertEqual(row['native_cities']['capital']['governor_bytes'], [65 if i < 11 else 64, 190, 223, 0])
            self.assertEqual(row['native_cities']['oak'], self.trace[0]['native_cities']['oak'])
        # The report keeps the painted capital outline after both dialog closures.
        self.assertEqual([self.trace[i]['report_selection_code'] for i in REPORTS], [-1, 1062, -1, -1])
        self.assertEqual([self.trace[i]['report_selection_code'] for i in SETTINGS], [1062, 1062, -1, -1, -1])

    def test_same_year_world_and_city_resource_census(self):
        start = self.trace[0]
        world = self.worlds[start['world']]
        self.assertEqual(len(world['native']['units']), 1661)
        self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
        self.assertEqual(len(self.worlds), 3)
        for row in self.trace:
            state = self.worlds[row['world']]
            self.assertEqual(row['world'], fingerprint(state))
            self.assertEqual(state, {**world, 'all_faction_diplomacy': {**world['all_faction_diplomacy'], 'modal': row['modal']}})
            self.assertEqual((row['native_turn'], row['all_faction_energy'], row['camera']),
                             (1071, start['all_faction_energy'], start['camera']))
            self.assertEqual(row['queue'], {'base_slot': 38, 'owner': 1, 'tile': [0, 38], 'project': -25, 'waiting': [], 'minerals': 0})
            self.assertEqual(row['native_cities']['capital']['resources'], start['native_cities']['capital']['resources'])
            self.assertEqual(row['native_cities']['oak']['resources'], start['native_cities']['oak']['resources'])
        self.assertEqual(self.output['outcome'], {'native_city_slot': 38, 'tile_xy': [0, 38], 'native_project': -25,
                                                  'mineral_stock': 0, 'mineral_surplus': 0, 'governor_active': False,
                                                  'production_checked_initial': True, 'production_checked_after_cancel': True,
                                                  'production_checked_after_ok': False, 'observed_turn': 1071, 'ordinary_turn_advances': 0})

    def test_report_and_all_advanced_controls_are_measured(self):
        for index in REPORTS:
            rows = elements(self.trace[index])
            self.assertEqual(rows['capital']['bounds'], [193, 59, 831, 99])
            self.assertEqual(rows['capital']['selected'], index != 4)
            self.assertEqual(rows['oak']['bounds'], [193, 101, 831, 141])
            self.assertFalse(rows['oak']['selected'])
            self.assertEqual(rows['advanced-settings']['bounds'], [13, 712, 236, 732])
            self.assertEqual(rows['capital-governor']['label'], 'GOVERNOR OFF')
            self.assertEqual((rows['capital-stock']['label'], rows['capital-stock']['bounds']),
                             ('(0/128) NO MINERALS', [709, 74, 825, 85]))
        for index in SETTINGS:
            rows = elements(self.trace[index])
            self.assertEqual(rows['settings-title-panel']['bounds'], [176, 139, 847, 163])
            self.assertEqual(rows['settings-options']['bounds'], [179, 170, 842, 594])
            self.assertEqual(rows['manage-production']['bounds'], [185, 262, 203, 280])
            self.assertEqual(rows['manage-production-row']['bounds'], [206, 262, 839, 281])
            self.assertEqual(rows['ok']['bounds'], [183, 606, 508, 626])
            self.assertEqual(rows['cancel']['bounds'], [514, 606, 839, 626])
        for _, path, _, _, space, _ in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)


    def test_location_index_binds_original_reports_and_settings_inputs(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{SLUG}.json'
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / relative
            output.parent.mkdir(parents=True)
            copyfile(Path(__file__).parent / relative, output)
            records = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {entry['pointer']: entry for entry in records}
        inputs = [entry for entry in records if entry['kind'] == 'point' and 'control_pointer' in entry]
        self.assertEqual(len(inputs), 15)
        city_inputs = [entry for entry in inputs if 'target_tile_pointer' in entry]
        self.assertEqual([entry['point'] for entry in city_inputs],
                         [[300, 75], [121, 722], [194, 271], [676, 616],
                          [121, 722], [194, 271], [343, 616], [121, 722]])
        for entry in inputs:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        for entry in city_inputs:
            target = by_pointer[entry['target_tile_pointer']]
            self.assertEqual((entry['checkpoint'], target['point']), (target['checkpoint'], [0, 38]))


if __name__ == '__main__':
    unittest.main()
