"""Check repeated original compact Secret Project completion evidence."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-secret-project-completion-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-secret-project-completion-viewport.json'
ADAPTER = UI / 'classic_secret_project_completion_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-artifact-project-viewport.json'
PREFIX_CASES = UI / 'cases/classic-artifact-project-viewport.json'
PHASES = ('project-movies-enabled', 'project-movies-disabled-draft', 'scenario-editor-activated',
          'bunker-editor-city', 'edit-base-actions', 'original-mineral-field', 'threshold-mineral-draft',
          'one-turn-threshold-applied', 'scenario-editor-deactivated', 'project-movies-disabled-committed',
          'ready-for-end-turn', 'end-turn-warning', 'end-turn-confirmed', 'completed-project-card',
          'completion-map-message', 'secret-project-report-command', 'secret-project-ownership-report',
          'completed-project-selected', 'returned-from-project-report', 'completed-project-in-city')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'd76a1d9b810a1dd335c087bff0498feee6706aa602475e3ffc4dd4a6ed013a2a'
BUNDLE = 'e14a366f11569504d8a79fd50af98d8eb51740d7afce3bb0cc188ebe03599729'


class ClassicSecretProjectCompletionViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_and_repeated_contribution_prefix(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': read_json(PREFIX_CASES)['cases'][0]['id'], 'checkpoints': 16, 'first_link_checkpoints': 17,
            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(), 'bytes_preserved': True,
        })
        self.assertEqual(self.output['rng_fixture'], {
            'checkpoint': 'end-turn-confirmed', 'seed': 1, 'readback': {'crt': 1, 'game': 1},
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_preference_and_mineral_draft_commit(self):
        before, draft, committed = ({r['label']: r for r in self.steps[phase]['locations']['rows']}
                                    for phase in ('project-movies-enabled', 'project-movies-disabled-draft',
                                                  'project-movies-disabled-committed'))
        movie = 'SECRET PROJECT MOVIES.'
        self.assertEqual([x[movie]['checked'] for x in (before, draft, committed)], [True, False, False])
        self.assertEqual(committed[movie]['checkbox_bounds'], [307, 38, 323, 54])
        self.assertEqual({name: row['checked'] for name, row in before.items() if name != movie},
                         {name: row['checked'] for name, row in draft.items() if name != movie})
        original_field = self.steps['original-mineral-field']['locations']
        draft_field = self.steps['threshold-mineral-draft']['locations']
        self.assertEqual((original_field['field_value'], original_field['initial_value_selected']), (50, True))
        self.assertEqual((draft_field['field_value'], draft_field['initial_value_selected']), (179, False))
        applied = self.steps['one-turn-threshold-applied']['locations']
        self.assertEqual((applied['forecast_turns'], applied['city']['minerals']), (1, 179))
        self.assertEqual(self.elements('one-turn-threshold-applied')['mineral-surplus']['label'], '+001')
        self.assertEqual(self.steps['end-turn-confirmed']['locations']['selected'], 'yes')

    def test_completion_card_status_and_ownership_locations(self):
        article = self.steps['completed-project-card']['locations']
        self.assertEqual(article['article']['title']['bounds'], [363, 15, 646, 27])
        self.assertEqual([(i, r['label']) for i, r in enumerate(article['library']['rows']) if r['selected']],
                         [(10, 'HUMAN GENOME PROJECT')])
        self.assertEqual(article['footer']['exit']['bounds'], [402, 334, 648, 354])
        message = self.elements('completion-map-message')
        self.assertEqual((message['completion-first-line']['label'], message['completion-second-line']['label']),
                         ('GOVERNOR OF BUNKER 118 BUILDS THE', 'HUMAN GENOME PROJECT.'))
        self.assertEqual(message['completion-first-line']['bounds'], [293, 420, 481, 429])
        ownership = self.steps['completed-project-selected']['locations']
        self.assertEqual(ownership['project_owner'], {'city': 'Bunker 118', 'faction': 'Spartans', 'tile_xy': [30, 20]})
        self.assertFalse(self.elements('secret-project-ownership-report')['project-row']['selected'])
        row = self.elements('completed-project-selected')
        self.assertTrue(row['project-row']['selected'])
        self.assertEqual(row['project-row']['bounds'], [81, 43, 399, 97])
        self.assertEqual(row['recipient-map-mark']['bounds'], [695, 481, 701, 487])
        city = self.steps['completed-project-in-city']['locations']
        self.assertEqual((city['installed_project'], city['forecast_turns']), ('The Human Genome Project', 18))
        self.assertEqual(self.elements('completed-project-in-city')['installed-project']['bounds'], [607, 72, 707, 79])

    def test_native_world_turn_phases_and_index(self):
        source = self.frozen['trace'][-1]
        initial = source['world']
        before = deepcopy(initial)
        before['bases'][3]['minerals'] = 179
        during = deepcopy(before)
        for base, stock in zip(during['bases'], (25, 2, 7, 0, 2, 0), strict=True):
            base['minerals'] = stock
        for slot in (4, 5):
            during['bases'][slot].update(project=0, project_name='Colony Pod')
        for slot in (3, 4):
            during['units'][slot].update(order=2, moves_spent=3)
        during['units'][2]['moves_spent'] = 0
        during['units'][5].update(x=27, y=17, moves_spent=9, tile_offset_bytes=18524)
        during['focus_tiles'][2]['has_unit'] = False
        after = deepcopy(during)
        after['bases'][3].update(project=320, project_name='Plasma Sentinels')
        self.assertEqual([s['world'] for s in self.output['trace']], [initial] * 7 + [before] * 6 + [during] + [after] * 6)
        self.assertEqual([s['node_bit_by_city'] for s in self.output['trace']], [source['node_bit_by_city']] * len(PHASES))
        self.assertEqual((after['bases'][3]['minerals'], after['bases'][3]['waiting_count']), (0, 0))
        self.assertEqual([p['slot'] for p in after['players']], list(range(1, 8)))
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        self.assertTrue(any(kind == 'point' and label == 'Bunker 118' and phase == 'completed-project-in-city'
                            and space == MAP_TILE and bounds == [30, 20] for kind, _, label, phase, space, bounds in rows))


if __name__ == '__main__':
    unittest.main()
