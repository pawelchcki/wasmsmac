import unittest
from copy import deepcopy

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry
from ui.classic_monolith_decisions_original import CASES, ROUTE_ID, fingerprint


RECORD = CASES.parent.parent / 'observations/smac-gog-classic-monolith-decisions.json'
EXECUTABLE = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'


def elements(step):
    return {element['id']: element for element in step['locations']['elements']}


def actor(step):
    return next(unit for unit in step['world']['units'] if unit['slot'] == 6)


class ClassicMonolithDecisionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(RECORD)
        cls.cases = validate_observations(cls.archive, read_json(CASES))
        cls.decisions = {case['choice']: case for case in cls.cases.values()}

    def steps(self, choice):
        return {step['id']: step for step in self.decisions[choice]['trace']}

    def test_exact_original_source_and_all_faction_locations(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual((reference['kind'], reference['engine_version'], reference['executable_sha256']),
                         ('original-executable', 'wine-11.20', EXECUTABLE))
        self.assertEqual(reference['adapter_sha256'], fingerprint())
        for case in self.cases.values():
            self.assertEqual((case['space'], case['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(case['source']['matched_movement_case'], ROUTE_ID)
            self.assertEqual(case['source']['matched_movement_checkpoints'], 12)
            self.assertEqual(case['rng_fixture'], {'seed': 1, 'readback': {'crt': 1, 'game': 1}})
            for step in case['trace']:
                world = step['world']
                self.assertEqual([faction['slot'] for faction in world['players']], list(range(1, 8)))
                self.assertEqual((len(world['bases']), len(world['units'])), (6, 9))

    def test_original_editor_drafts_and_committed_fixture(self):
        for choice in self.decisions:
            steps = self.steps(choice)
            self.assertEqual(steps['editor-activated']['locations']['elements'][0]['label'],
                             'SCENARIO EDITOR ACTIVATED.')
            self.assertEqual(steps['restored-play-mode']['locations']['elements'][0]['label'],
                             'SCENARIO EDITOR DEACTIVATED.')
            before = steps['vehicle-data-before']['world']
            self.assertEqual(steps['draft-damage']['world'], before)
            self.assertEqual(steps['draft-moves']['world'], before)
            self.assertEqual((steps['draft-moves']['locations']['draft_damage'],
                              steps['draft-moves']['locations']['draft_moves_spent']), (5, 0))
            committed = deepcopy(before)
            committed['units'][6].update(damage=5, moves_spent=0)
            self.assertEqual(steps['damage-fixture-applied']['world'], committed)
            self.assertEqual(elements(steps['damaged-rover-ready'])['damage']['bounds'], [66, 529, 86, 536])
            self.assertEqual(elements(steps['damaged-rover-ready'])['movement']['label'], 'MOVES: 1')
            self.assertEqual(elements(steps['damage-guide'])['close']['bounds'], [24, 557, 424, 577])

    def test_prompt_focus_native_position_and_each_original_control(self):
        expected = {'leave': [153, 250, 644, 269], 'investigate': [153, 272, 644, 291],
                    'always': [153, 294, 644, 313], 'ok': [153, 322, 644, 342]}
        for choice in self.decisions:
            stages = self.steps(choice)
            default = stages['monolith-choice-default']
            self.assertEqual(default['locations']['selected'], 'leave')
            self.assertEqual({key: elements(default)[key]['bounds'] for key in expected}, expected)
            self.assertTrue(elements(default)['leave']['selected'])
            self.assertEqual((actor(default)['x'], actor(default)['y'], actor(default)['damage'],
                              actor(default)['moves_spent']), (28, 18, 5, 3))
        investigate = self.steps('investigate')
        focused = investigate['monolith-investigate-focused']
        self.assertTrue(elements(focused)['investigate']['selected'])
        self.assertEqual(focused['world'], investigate['monolith-choice-default']['world'])

    def test_confirmed_investigation_repairs_and_announces_promotion(self):
        investigate = self.steps('investigate')
        before = investigate['monolith-investigate-focused']
        report = investigate['monolith-investigation-result']
        after = investigate['monolith-investigation-dismissed']
        self.assertEqual((actor(report)['damage'], actor(report)['moves_spent']), (0, 6))
        self.assertEqual((actor(report)['x'], actor(report)['y']), (28, 18))
        self.assertEqual((before['rover_status_raw_at_4'], report['rover_status_raw_at_4']),
                         (0x04010004, 0x04010104))
        self.assertEqual(report['locations']['announced_morale'], 'Veteran (+)')
        self.assertEqual(elements(report)['ok']['bounds'], [152, 252, 646, 272])
        self.assertEqual(after['world'], report['world'])
        self.assertEqual(elements(after)['menu']['label'], 'MENU')
        leave = self.steps('leave')
        untouched = leave['monolith-left-alone']
        self.assertEqual(untouched['world'], leave['monolith-choice-default']['world'])
        self.assertEqual(elements(untouched)['commlink']['label'], 'COMMLINK')
        for final, item_word in ((after, 0x12103002), (untouched, 0x10103002)):
            tile, = (row for row in final['tile_fields'] if row['tile_xy'] == [28, 18])
            self.assertEqual((tile['offset'], tile['item_word'], tile['word_at_32']),
                             (19624, item_word, 0x10103002))
        self.assertEqual((actor(untouched)['damage'], actor(untouched)['moves_spent']), (5, 3))

    def test_locations_index_the_dialog_and_rover_in_their_actual_spaces(self):
        for case in self.cases.values():
            rows = list(walk_geometry(case, ('rectangle', 'point')))
            geometry = [(kind, phase, space, value) for kind, _, _, phase, space, value in rows]
            self.assertIn(('rectangle', 'monolith-choice-default', VIEWPORT_SPACE, [153, 272, 644, 291]),
                          geometry)
            self.assertIn(('point', 'monolith-choice-default', MAP_TILE, [28, 18]), geometry)
            rectangles = [bounds for kind, _, space, bounds in geometry if kind == 'rectangle' and space == VIEWPORT_SPACE]
            self.assertTrue(all(0 <= l < r <= 800 and 0 <= t < b <= 600 for l, t, r, b in rectangles))
