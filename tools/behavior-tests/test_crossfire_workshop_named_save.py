"""Verify original compact cold Load preserves a committed named Laser design."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-workshop-named-save.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-named-save.json'
NAMED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json'
COLD = UI / 'observations/smacx-gog-2.0-crossfire-compact-save-restart.json'


class OriginalCompactWorkshopNamedSaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.trace = {row['id']: row for row in cls.out['trace']}
        prior = read_json(NAMED)
        cls.author_reference = prior['reference']
        cls.author = {row['id']: row for row in prior['observations'][0]['output']['trace']}
        cls.case = suite['cases'][0]['input']

    def native(self, phase):
        return self.trace[phase]['native']

    def elements(self, phase):
        return {row['id']: row for row in self.trace[phase]['paint']['elements']}

    def test_paired_fixtures_original_process_restart_and_private_file_guard(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['author_reference_sha256'], sha256(NAMED.read_bytes()).hexdigest())
        self.assertEqual(reference['cold_save_reference_sha256'], sha256(COLD.read_bytes()).hexdigest())
        for key in ('gaian_source', 'map_sha256', 'assets_sha256'):
            self.assertEqual(reference[key], self.author_reference[key])
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(self.out['matched_authoring'],
                         ['map', 'tour', 'workshop', 'weapon', 'laser', *self.case['author_steps']])
        self.assertEqual(len(self.trace), 19)
        self.assertIs(self.out['fresh_original_process'], True)
        self.assertIs(self.out['original_save_bytes_preserved'], True)
        self.assertEqual(self.out['filename'], 'RAYTRACE.SAV')
        self.assertEqual(self.out['quit_exit_status'], 1)
        self.assertIsNone(self.native('cold-title'))
        self.assertIsNone(self.native('load-open'))
        self.assertEqual(self.native('before-save'), self.author['publish']['native'])

    def test_save_default_selection_and_three_matching_filename_masks(self):
        opened = self.elements('save-open')
        self.assertTrue(self.trace['save-open']['paint']['title_clipped'])
        self.assertTrue(opened['save-parent']['selected'])
        self.assertEqual(opened['save-parent']['label'], '..')
        self.assertEqual(opened['save-filename']['bounds'], [250, 294, 550, 314])
        self.assertTrue(opened['save-filename']['focused'])
        self.assertEqual(opened['save-default-selection']['bounds'], [254, 297, 432, 312])
        self.assertEqual(opened['save-default-name']['label'], 'DEIRDRE OF THE GAIANS, 2101.SAV')
        self.assertEqual(opened['save-default-name']['bounds'], [255, 300, 430, 311])
        save = self.elements('save-typed')
        self.assertNotIn('save-default-selection', save)
        self.assertEqual(save['save-ok']['bounds'], [252, 320, 398, 338])
        self.assertEqual(save['save-cancel']['bounds'], [401, 320, 548, 338])
        self.assertEqual(save['typed-filename']['bounds'], [255, 300, 342, 309])
        load = self.elements('load-open')
        self.assertEqual(load['load']['bounds'], [249, 199, 569, 580])
        self.assertEqual(load['selected-save']['bounds'], [256, 278, 561, 294])
        self.assertTrue(load['selected-save']['selected'])
        self.assertEqual(load['selected-file-name']['bounds'], [282, 282, 369, 291])
        self.assertEqual(load['load-filename']['bounds'], [259, 524, 559, 544])
        self.assertEqual(load['load-filename-selection']['bounds'], [263, 527, 356, 541])
        self.assertTrue(load['load-filename-selection']['selected'])
        self.assertEqual(load['loaded-filename-text']['bounds'], [264, 530, 351, 539])
        file_names = [save['typed-filename'], load['selected-file-name'], load['loaded-filename-text']]
        self.assertEqual([row['label'] for row in file_names], ['RAYTRACE.SAV'] * 3)
        self.assertEqual({row['glyph_sha256'] for row in file_names},
                         {'84f51a194463a6340b489a8c9555286c20607740a11b808dbf4db65e322fe990'})

    def test_quit_focus_title_and_actual_original_load_confirmation(self):
        default = self.elements('quit-default')
        selected = self.elements('quit-selected')
        self.assertEqual(default['quit']['bounds'], [143, 87, 656, 358])
        self.assertEqual(default['quit-question']['label'], 'DO YOU REALLY WANT TO QUIT?')
        self.assertEqual(default['quit-focus']['parent'], 'quit-no')
        self.assertEqual(default['quit-focus']['bounds'], [153, 250, 644, 269])
        self.assertEqual(selected['quit-focus']['parent'], 'quit-yes')
        self.assertEqual(selected['quit-focus']['bounds'], [153, 272, 644, 291])
        self.assertEqual(selected['quit-ok']['bounds'], [153, 300, 644, 320])
        self.assertEqual(self.elements('cold-title')['title-load']['bounds'], [557, 339, 665, 351])
        summary = self.elements('load-summary')
        self.assertEqual(summary['load-summary']['bounds'], [163, 181, 636, 418])
        self.assertEqual(summary['summary-difficulty']['label'], 'DIFFICULTY LEVEL: CITIZEN')
        self.assertEqual(summary['summary-leader']['label'], 'LADY DEIRDRE OF THE GAIANS')
        self.assertEqual(summary['summary-year']['label'], 'MISSION YEAR 2101')
        self.assertEqual(summary['summary-ok']['bounds'], [174, 383, 397, 403])
        self.assertEqual(summary['summary-cancel']['bounds'], [401, 383, 624, 403])
        self.assertEqual(self.native('load-summary'), dict(self.native('before-save'), modal_state=1))
        self.assertEqual(self.native('loaded-map'), self.native('before-save'))

    def test_all_player_worlds_queues_and_named_recipe_survive_the_cold_load(self):
        before = self.native('before-save')
        self.assertEqual([player['id'] for player in before['world']['players']], list(range(1, 8)))
        self.assertEqual(before['world']['turn'], 1)
        self.assertEqual(before['world']['bases'][0]['raw_minerals'], 13)
        self.assertEqual(before['cities'][0]['current'], 0)
        self.assertEqual(before['cities'][0]['waiting'], [])
        named, = [row for row in before['prototypes'] if row['slot'] == 66]
        self.assertEqual(named, {
            'slot': 66, 'name': 'Ray Scout', 'chassis_id': 0, 'weapon_id': 1, 'armor_id': 0, 'reactor_id': 1,
            'ability_flags': 0, 'stored_cost': 2, 'prototyped': True, 'obsolete_for_player': False,
        })
        for phase, point in self.trace.items():
            state = point['native']
            if state is not None:
                for field in ('world', 'cities', 'energy', 'editor', 'prototypes', 'map_selection'):
                    self.assertEqual(state[field], before[field], (phase, field))

    def test_loaded_workshop_and_city_change_match_the_observed_original_design(self):
        self.assertEqual(self.native('loaded-workshop')['draft']['slot'], 67)
        active = self.native('loaded-select-roster')['draft']
        self.assertEqual(active, self.author['published-select-roster']['native']['draft'])
        self.assertEqual(active['slot'], 66)
        self.assertEqual(active['custom_name'], 'Ray Scout')
        for phase, original in (('loaded-workshop', 'published-roster'),
                                ('loaded-select-roster', 'published-select-roster')):
            painted = self.trace[phase]['paint']
            self.assertEqual(painted['roster'], self.author[original]['paint']['roster'])
            self.assertEqual(painted['preview'], self.author[original]['paint']['preview'])
        roster = self.elements('loaded-select-roster')
        self.assertEqual(roster['roster-4']['bounds'], [223, 538, 270, 588])
        self.assertTrue(roster['roster-4']['selected'])
        self.assertEqual(roster['draft-name']['label'], 'RAY SCOUT')
        for phase, original in (('loaded-offers', 'published-offers'), ('loaded-focus', 'published-focus')):
            self.assertEqual(self.trace[phase]['paint'], self.author[original]['paint'])
        picker = self.trace['loaded-focus']['paint']['picker']
        self.assertEqual(picker['selected_index'], 0)
        self.assertEqual(picker['options'][0], {'id': 66, 'label': 'Ray Scout', 'details': ['3 turns', '2-1-1']})
        self.assertEqual(self.native('loaded-close-city'), self.native('before-save'))
        index = {(phase, label) for _, _, label, phase, space, _ in walk_geometry(self.out, {'rectangle'})
                 if space == VIEWPORT_SPACE and isinstance(label, str)}
        self.assertIn(('load-open', 'RAYTRACE.SAV'), index)
        self.assertIn(('loaded-select-roster', 'RAY SCOUT'), index)


if __name__ == '__main__':
    unittest.main()
