"""Verify repeated original Fusion replies, native fan-out and physical locations."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'design-workshop-fusion-all'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
CROSSED = {'0': {'current': 65, 'waiting': [65, 64]}, '7': {'current': 64, 'waiting': [64, 65]}}
REDIRECTED = {'0': {'current': 65, 'waiting': [65, 66]}, '7': {'current': 66, 'waiting': [66, 65]}}


class WorkshopFusionAllTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        outputs = validate_observations(cls.archive, spec)
        cls.fixtures = [case['input'] for case in spec['cases']]
        cls.yes, cls.yes_to_all = (outputs[case['id']] for case in spec['cases'])

    @staticmethod
    def phases(output):
        return {row['phase']: row for row in output['trace']}

    @staticmethod
    def elements(row):
        return {element['id']: element for element in row['locations']['elements']}

    @staticmethod
    def design(row, slot):
        result, = (prototype for prototype in row['designs'] if prototype['slot'] == slot)
        return result

    def test_matched_original_founding_research_and_queued_projects(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], EXE)
        self.assertEqual(self.fixtures[1], dict(self.fixtures[0], production_reply='yes-to-all'))
        self.assertEqual(self.fixtures[0]['starting_technologies'], ['Algor', 'Super', 'Indust'])
        self.assertEqual(self.yes['opening'], self.yes_to_all['opening'])
        self.assertEqual(self.yes['gatling_placement'], self.yes_to_all['gatling_placement'])
        self.assertEqual(self.yes['founder_menu'], self.yes_to_all['founder_menu'])
        control, alternate = map(self.phases, (self.yes, self.yes_to_all))
        for phase in control:
            self.assertEqual(control[phase], alternate[phase], phase)
        self.assertEqual(set(alternate) - set(control), {'focus-no-first-offer', 'focus-yes-to-all'})
        self.assertEqual(self.elements(control['research-goals'])['goal-4']['bounds'], [40, 399, 271, 740])
        self.assertEqual(control['set-fusion-goal']['world']['players'][0]['research_target'], 10)
        founder = control['name-garden']['world']['units'][8]
        self.assertEqual((founder['owner'], founder['prototype_id'], founder['x'], founder['y']), (1, 0, 23, 67))
        self.assertEqual(self.elements(control['name-garden'])['name-selection']['label'], 'Garden of Paradise')
        garden = control['open-garden']
        self.assertEqual(garden['cities']['7'], {'name': 'Garden of Paradise', 'owner': 1, 'x': 23, 'y': 67, 'stock': 10})
        self.assertNotIn(8, {actor['runtime_id'] for actor in garden['world']['units']})
        for phase in ('store-gaia-queue', 'research-2102', 'research-2103', 'research-2104'):
            row = control[phase]
            self.assertEqual({identity: row['queues'][identity] for identity in CROSSED}, CROSSED)
            self.assertEqual(row['world']['players'][0]['owned_tech_ids'], [1, 6, 7, 30])
        self.assertFalse(control['hold-fielded-units']['editor']['active'])

    def test_original_choice_focus_and_two_distinct_free_production_offers(self):
        rows = self.phases(self.yes_to_all)
        offer = rows['synthmetal-offer']
        self.assertEqual(offer['world']['turn'], 5)
        self.assertEqual(offer['world']['players'][0]['owned_tech_ids'], [1, 6, 7, 10, 30])
        old, new = (self.design(offer, slot) for slot in (64, 66))
        self.assertEqual((old['name'], new['name']), ('Synthmetal Garrison', 'Synthmetal Sentinels'))
        self.assertEqual((old['reactor_id'], new['reactor_id']), (1, 2))
        self.assertEqual((old['stored_cost'], new['stored_cost']), (2, 3))
        self.assertTrue(old['obsolete_for_player'])
        self.assertFalse(any(row['slot'] == 67 for row in offer['designs']))
        first_offer = ('synthmetal-offer', 'focus-no-first-offer', 'focus-yes-to-all')
        for phase, focus in (('synthmetal-offer', 'yes'), ('focus-no-first-offer', 'no'),
                             ('focus-yes-to-all', 'all'), ('gatling-offer', 'yes'), ('focus-no-second-offer', 'no')):
            row = rows[phase]
            painted = self.elements(row)
            self.assertEqual(painted['title']['label'], 'PRODUCTION CHIEF')
            self.assertEqual([key for key, element in painted.items() if element.get('selected')], [focus])
            self.assertEqual(painted['yes']['bounds'], [182, 340, 839, 360])
            self.assertEqual(painted['no']['bounds'], [182, 362, 839, 382])
            self.assertEqual(painted['all']['bounds'], [182, 384, 839, 404])
            self.assertEqual(painted['ok']['bounds'], [182, 414, 839, 434])
            expected = '(1-2-1*2) MODEL AT NO COST?' if phase in first_offer else 'AT NO COST?'
            self.assertEqual(painted['message-1']['label'], expected)
            if phase in ('focus-no-first-offer', 'focus-yes-to-all'):
                for key in ('world', 'designs', 'cities', 'queues', 'energy'):
                    self.assertEqual(row[key], offer[key])

    def test_each_first_reply_redirects_both_city_references_and_keeps_second_no_available(self):
        for output in (self.yes, self.yes_to_all):
            rows = self.phases(output)
            start, second, after = (rows[phase] for phase in ('synthmetal-offer', 'gatling-offer', 'chief-engineer'))
            expected_world = deepcopy(start['world'])
            expected_world['bases'][7]['project_id'] = 66
            expected_queues = dict(start['queues'], **REDIRECTED)
            self.assertEqual(second['world'], expected_world)
            self.assertEqual(after['world'], expected_world)
            self.assertEqual(second['queues'], expected_queues)
            self.assertEqual(after['queues'], expected_queues)
            self.assertEqual(self.design(second, 67), dict(self.design(second, 65), name='Gatling Squad', slot=67,
                                                          reactor_id=2, stored_cost=3, obsolete_for_player=False))
            self.assertTrue(self.design(second, 65)['obsolete_for_player'])
            expected_designs = deepcopy(second['designs'])
            next(row for row in expected_designs if row['slot'] == 65)['obsolete_for_player'] = False
            self.assertEqual(after['designs'], expected_designs)
            self.assertTrue(self.design(after, 64)['obsolete_for_player'])
            self.assertEqual([after['cities'][identity]['stock'] for identity in CROSSED], [13, 13])
            self.assertEqual(after['energy']['1'], 14)
            for key in ('cities', 'native_minerals', 'energy', 'camera', 'editor', 'selection'):
                self.assertEqual(start[key], second[key], key)
                self.assertEqual(start[key], after[key], key)
            self.assertEqual(after['world']['units'][7], start['world']['units'][7])
            actor = after['world']['units'][7]
            self.assertEqual([actor[key] for key in ('owner', 'prototype_id', 'x', 'y', 'home_base_id', 'order_code', 'damage')],
                             [1, 65, 19, 67, 0, 2, 0])
            notice = self.elements(after)
            self.assertEqual(notice['title']['label'], 'CHIEF ENGINEER')
            self.assertEqual([key for key, item in notice.items() if item['role'] in ('option', 'button')], ['ok'])
            for key in ('world', 'designs', 'queues', 'cities', 'native_minerals', 'energy'):
                self.assertEqual(rows['fusion-breakthrough'][key], after[key])

    def test_location_index_binds_actor_city_and_control_positions_to_the_original_spaces(self):
        for output in (self.yes, self.yes_to_all):
            for row in output['trace']:
                self.assertEqual([p['id'] for p in row['world']['players']], list(range(1, 8)))
                self.assertEqual(set(row['energy']), {str(i) for i in range(1, 8)})
                self.assertEqual({str(base['runtime_id']): base['project_id'] for base in row['world']['bases']},
                                 {base: q['current'] for base, q in row['queues'].items()})
            points = []
            for kind, path, _, _, space, location in walk_geometry(output, ('rectangle', 'point')):
                self.assertNotEqual(space, UNSPECIFIED, path)
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)['viewport_size'], [1024, 768], path)
                    if kind == 'point' and path[-1] in ('home_viewport_point', 'garden_viewport_point'):
                        points.append((path[-1], location))
            self.assertEqual(sum(name == 'home_viewport_point' for name, _ in points), len(output['trace']))
            self.assertIn(('home_viewport_point', [336, 216]), points)
            self.assertIn(('garden_viewport_point', [528, 216]), points)
            rows = self.phases(output)
            change = self.elements(rows['open-gaia-change'])
            self.assertEqual(change['picker-ok']['bounds'], [460, 505, 560, 525])
            self.assertEqual(change['picker-reset']['bounds'], [563, 505, 663, 525])
            self.assertEqual(change['option-0-title']['bounds'], [186, 76, 295, 87])
            self.assertEqual(change['option-1-title']['bounds'], [339, 76, 412, 98])
            for phase, slot in (('garden-focus-synthmetal', 64), ('garden-focus-gatling', 65),
                                ('gaia-focus-gatling', 65), ('gaia-focus-synthmetal', 64)):
                frame = rows[phase]
                picker = frame['picker']
                self.assertEqual(picker['options'][picker['selected_index']]['native_id'], slot)
                opt = self.elements(frame)[f'option-{picker["selected_index"]}']
                self.assertTrue(opt['selected'])
                self.assertEqual(opt['native_id'], slot)


if __name__ == '__main__':
    unittest.main()
