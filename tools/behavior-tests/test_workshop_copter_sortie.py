"""Validate the repeat-verified original Workshop Copter sortie without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/design-workshop-copter-sortie.json'
RECORD = UI / 'observations/smacx-gog-2.0-design-workshop-copter-sortie.json'
PREFIX = UI / 'observations/smacx-gog-2.0-design-workshop-copter.json'
CROSSFIRE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'


class WorkshopCopterSortieTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row['id']: row for row in cls.original['trace']}

    def elements(self, stage):
        return {item['id']: item for item in self.trace[stage]['locations']['elements']}

    def test_pinned_original_and_declared_composed_fixture(self):
        self.assertEqual(self.record['repeat'], 2)
        reference = self.record['reference']
        self.assertEqual(reference['executable_sha256'], CROSSFIRE)
        self.assertEqual(reference['contract'], 'ui.workshop_copter_sortie.v1')
        self.assertEqual(reference['map_sha256'], 'b561f828c7bb1108cb02732d2e9ffcfcc9e920f93e48356dcca7ec85e37c7628')
        self.assertEqual(reference['gaian_original_sha256'],
                         '6c25fe3492f83a9ac3a8da7c7e2ddc0a62134c46e244f8872e1e9067b2564cf2')
        self.assertEqual(reference['gaian_fixture_sha256'],
                         '73fda14daeb371d3b2491c23692f477d923e19462b32b2a5237f75420cb5f76e')
        self.assertEqual(reference['gaian_composed_fixture'], {
            'original_sha256': reference['gaian_fixture_sha256'],
            'overridden_sha256': '016c32fa115dfbf1d86e3f0597edcad4c4e55fd852a562190f876688d2354ed3',
        })
        self.assertEqual(reference['prefix_observation_sha256'], sha256(PREFIX.read_bytes()).hexdigest())
        spec = self.suite['cases'][0]['input']
        self.assertEqual(self.original['verified_prefix'], spec['prefix'])
        self.assertEqual(len(spec['prefix']), 14)
        self.assertEqual(spec['fixture']['added_starting_energy_bonus'], 100)
        self.assertEqual(spec['fixture']['added_starting_technologies'], ['DocAir', 'MindMac', 'Integ'])
        frozen = read_json(PREFIX)['observations'][0]['output']['trace']
        source = next(point for point in frozen if point['id'] == 'confirm-production')
        self.assertEqual(self.trace['before-hurry']['world'], source['world'])
        for stage in self.trace.values():
            self.assertEqual(stage['design'], source['design'])
            self.assertEqual(stage['human_base']['project_id'], 66)
            self.assertEqual(stage['queue_size'], 0)
            self.assertEqual(sorted(stage['energy']), list('1234567'))
            self.assertEqual([row['id'] for row in stage['world']['players']], list(range(1, 8)))

    def test_original_quotes_focus_and_gameplay_charge_exactly_one_faction(self):
        before = self.trace['before-hurry']
        self.assertEqual(before['readouts'], {'project': 'TRAINED GUN COPTER', 'turns': 15, 'credits': 111})
        for focus, identity in enumerate(('open-hurry', 'focus-full-payment')):
            point = self.trace[identity]
            self.assertEqual(point['readouts'], {'available_energy': 111, 'full_cost_energy': 82, 'selected': focus})
            self.assertEqual((point['world'], point['energy']), (before['world'], before['energy']))
            options = [row for row in self.elements(identity).values() if row['role'] == 'option']
            self.assertEqual([row['label'] for row in options],
                             ['NEVER MIND.', 'SPEND 82 ENERGY CREDITS.', 'MAKE PARTIAL PAYMENT.'])
            self.assertEqual([row['selected'] for row in options], [index == focus for index in range(3)])
            self.assertEqual(options[1]['bounds'], [212, 398, 809, 418])
        paid = self.trace['pay-copter-hurry']
        self.assertEqual(paid['readouts'], {'project': 'TRAINED GUN COPTER', 'turns': 0, 'credits': 29})
        self.assertEqual(paid['energy'], {**before['energy'], '1': before['energy']['1'] - 82})
        expected = deepcopy(before['world'])
        next(city for city in expected['bases'] if city['owner'] == 1)['raw_minerals'] = 24
        self.assertEqual(paid['world'], expected)
        self.assertEqual(paid['human_base']['raw_minerals'], 24)
        self.assertEqual(self.trace['close-funded-city']['world'], paid['world'])

    def test_original_first_air_milestone_unit_birth_and_actual_move(self):
        built = self.trace['produce-copter']
        at_home = self.trace['close-gallery']
        moved = self.trace['fly-east']
        self.assertEqual(built['world']['turn'], 2)
        self.assertEqual(built['human_base']['raw_minerals'], 1)
        self.assertEqual(built['garrison'], [0, 7])
        self.assertEqual(built['world'], self.trace['back-to-gallery']['world'])
        self.assertEqual(self.elements('produce-copter')['action']['label'], 'BACK')
        self.assertEqual(self.elements('back-to-gallery')['action']['label'], 'CLOSE')
        notice = self.elements('close-gallery')['production-notice']
        self.assertEqual((notice['label'], notice['bounds']),
                         ("GAIA'S LANDING BUILDS TRAINED GUN COPTER.", [294, 589, 526, 599]))
        self.assertEqual(at_home['map_selection'], {'mode': 1, 'unit_runtime_id': 7})
        self.assertEqual(at_home['readouts'], {'moves': 10, 'fuel': '10/10', 'damage_percent': None, 'tile': [19, 67]})
        actor, = (row for row in at_home['world']['units'] if row['runtime_id'] == 7)
        self.assertEqual(actor, {'runtime_id': 7, 'owner': 1, 'prototype_id': 66, 'prototype_name': 'Trained Gun Copter',
                                 'x': 19, 'y': 67, 'damage': 0, 'home_base_id': 0, 'movement_spent': 0,
                                 'order_code': 0, 'work': 0})
        expected = deepcopy(at_home['world'])
        next(row for row in expected['units'] if row['runtime_id'] == 7).update(x=21, movement_spent=3)
        self.assertEqual(moved['world'], expected)
        self.assertEqual(moved['readouts'], {'moves': 9, 'fuel': '9/10', 'damage_percent': None, 'tile': [21, 67]})
        self.assertEqual(moved['garrison'], [0])
        self.assertEqual(moved['tile_anchors'][1]['xy'], [21, 67])
        self.assertTrue(moved['tile_anchors'][1]['vehicle_present'])
        self.assertFalse(moved['tile_anchors'][1]['base_present'])

    def test_real_away_turn_confirmation_and_damage_on_the_same_copter(self):
        moved = self.trace['fly-east']
        for identity, focus in (('request-away-turn', 'cancel'), ('focus-away-yes', 'yes')):
            point = self.trace[identity]
            self.assertEqual((point['world'], point['energy']), (moved['world'], moved['energy']))
            self.assertEqual(point['readouts'], {**moved['readouts'], 'confirmation_focus': focus})
            self.assertEqual(self.elements(identity)['confirmation']['bounds'], [262, 255, 761, 546])
            self.assertEqual([row['id'] for row in self.elements(identity).values() if row.get('selected')], [focus])
        after = self.trace['confirm-away-turn']
        self.assertEqual((after['world']['turn'], after['modal_state'], after['human_base']['raw_minerals']), (3, 0, 2))
        self.assertEqual(after['readouts'], {'moves': 10, 'fuel': '10/10', 'damage_percent': 30, 'tile': [21, 67]})
        airborne, = (row for row in moved['world']['units'] if row['runtime_id'] == 7)
        settled, = (row for row in after['world']['units'] if row['runtime_id'] == 7)
        self.assertEqual(settled, {**airborne, 'movement_spent': 0, 'damage': 3})
        self.assertEqual(after['map_selection'], {'mode': 1, 'unit_runtime_id': 7})
        damage = self.elements('confirm-away-turn')['displayed-damage']
        self.assertEqual((damage['label'], damage['bounds'], damage['rgb']), ('30%', [75, 726, 99, 735], [255, 255, 0]))
        self.assertEqual(self.elements('confirm-away-turn')['visible-fuel']['bounds'], [45, 712, 75, 721])

    def test_coordinates_index_and_actual_pointer_targets(self):
        steps = self.suite['cases'][0]['input']['steps']
        self.assertEqual(list(self.trace), [step['id'] for step in steps])
        for i, step in enumerate(steps):
            self.assertEqual(self.trace[step['id']]['input'], step['input'])
            if 'target' in step:
                x, y = step['input']
                left, top, right, bottom = self.elements(steps[i - 1]['id'])[step['target']]['bounds']
                self.assertTrue(left <= x < right and top <= y < bottom)
        geometry = list(walk_geometry(self.original, ('rectangle', 'point')))
        rectangles = [entry for entry in geometry if entry[0] == 'rectangle' and entry[4] == VIEWPORT_SPACE]
        self.assertEqual(len(rectangles), 158)
        for _, _, _, stage, _, (left, top, right, bottom) in rectangles:
            self.assertIn(stage, self.trace)
            self.assertTrue(0 <= left < right <= 1024 and 0 <= top < bottom <= 768)
        tiles = [entry for entry in geometry if entry[0] == 'point' and entry[4] == MAP_TILE]
        self.assertEqual(len(tiles), 220)
        self.assertTrue(any(row[3] == 'confirm-away-turn' and row[5] == [21, 67] for row in tiles))


if __name__ == '__main__':
    unittest.main()
