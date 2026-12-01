"""Check the real original support warning choices and actor loss boundaries."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-late-support-loss'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
TILE = [19, 67]
CITY = {'base_slot': 0, 'owner': 1, 'tile': TILE, 'project': 66, 'waiting': [], 'minerals': 0}
DESIGN = {'slot': 66, 'name': 'Laser Penetrator', 'chassis': 5, 'weapon': 1, 'armor': 0, 'reactor': 1,
          'capacity': 0, 'cost': 2, 'abilities': 0, 'obsolete': 0, 'flags': 5, 'prototyped': True}


def watched(point):
    return [(row['runtime_id'], row['prototype_id'], row['tile'])
            for row in point['gaia']['actors'] if row['prototype_id'] in (0, 66)]


class LateSupportLossTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_save_and_five_pre_loss_turns(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 511, 'TRACE510.SAV'))
        trace = self.output['trace']
        self.assertEqual([point['year'] for point in trace], self.fixture['years'])
        self.assertEqual([point['native_turn'] for point in trace], list(range(511, 518)))
        self.assertTrue(all(trace[0]['comparison_to_primary_campaign']['native_exact'].values()))
        self.assertEqual([watched(point) for point in trace], [[(4, 0, TILE), (14, 66, TILE)]] * 5 + [[], []])
        self.assertEqual({point['capital_name'] for point in trace}, {"Gaia's Landing"})

    def test_each_actor_stays_until_its_own_ok(self):
        collapse, colony, colony_focus, laser, laser_focus = self.output['support']
        self.assertEqual([point['id'] for point in self.output['support']],
                         ['industrial-collapse', 'colony-pod-warning', 'colony-pod-warning-proceed',
                          'laser-penetrator-warning', 'laser-penetrator-warning-proceed'])
        self.assertTrue(all(point['native_turn'] == 516 and point['world']['diplomacy']['modal'] == 1
                            for point in self.output['support']))
        both = [(4, 0, TILE), (14, 66, TILE)]
        self.assertEqual([watched(row) for row in (collapse, colony, colony_focus, laser, laser_focus)],
                         [both, both, both, [(13, 66, TILE)], [(13, 66, TILE)]])
        for before, focused in ((colony, colony_focus), (laser, laser_focus)):
            self.assertEqual(before['gaia'], focused['gaia'])
            self.assertEqual(before['world'], focused['world'])
        self.assertEqual([len(row['world']['native']['units']) for row in (collapse, colony, colony_focus, laser, laser_focus)],
                         [78, 78, 78, 77, 77])
        for modal in (collapse, colony, laser):
            self.assertEqual(watched({'gaia': self.output['primary'][modal['id']]}), watched(modal))
        self.assertEqual(self.output['outcome'], {'losses': [{'prototype': 0, 'runtime_id_before_ok': 4, 'tile': TILE},
                                                            {'prototype': 66, 'runtime_id_before_ok': 13, 'tile': TILE}],
                                                 'remaining_city_project': 66, 'remaining_design': DESIGN})
        for row in self.output['trace'] + self.output['support']:
            self.assertEqual(row['gaia']['capital'], CITY)
            self.assertEqual(row['gaia']['laser_design'], DESIGN)
            self.assertTrue(all(actor['home_base_id'] == 0 for actor in row['gaia']['actors'] if actor['prototype_id'] in (0, 66)))

    def test_measured_support_controls_actual_focus_and_tutorial(self):
        collapse, *warnings = self.output['support']
        warning_by_id = {row['id']: row for row in collapse['locations']['elements']}
        self.assertIn('INDUSTRIAL COLLAPSE AT GAIA', warning_by_id['message-1']['label'])
        self.assertIn('-1 MINERALS', warning_by_id['message-1']['label'])
        self.assertIn('NEXT 10 YEARS', warning_by_id['message-2']['label'])
        self.assertEqual((collapse['input_control'], collapse['input_viewport_point']), ('ok', [511, 432]))
        for record, choice in zip(warnings, ('zoom', 'proceed', 'zoom', 'proceed'), strict=True):
            controls = {row['id']: row for row in record['locations']['elements']}
            self.assertEqual([key for key, row in controls.items() if row.get('selected')], [choice])
            self.assertEqual(controls['zoom']['bounds'], [183, 420, 838, 440])
            self.assertEqual(controls['proceed']['bounds'], [183, 442, 838, 462])
            self.assertEqual(controls['suppress']['bounds'], [184, 472, 508, 492])
            self.assertEqual(controls['ok']['bounds'], [514, 472, 838, 492])
            self.assertIn('THE UNIT HAS BEEN DISBANDED.', controls['message-2']['label'])
            self.assertEqual((record['input_control'], record['input_viewport_point']),
                             ('proceed', [510, 452]) if choice == 'zoom' else ('ok', [676, 482]))
        adjacent = self.output['notices']
        self.assertEqual([(row['id'], row['native_turn']) for row in adjacent],
                         [('peacekeeper-call', 512), ('peacekeeper-call-decline', 512)])
        for row, selected in zip(adjacent, ('option-0', 'option-1'), strict=True):
            contact = {item['id']: item for item in row['locations']['elements']}
            self.assertEqual([key for key, item in contact.items() if item.get('selected')], [selected])
            self.assertEqual(contact['option-1']['bounds'], [183, 436, 838, 456])
            self.assertIn('BROTHER LAL', contact['contact-message']['label'])
        affected_map = {row['id']: row for row in self.output['trace'][-2]['locations']['elements']}
        self.assertEqual(affected_map['tip-close']['bounds'], [548, 725, 998, 745])
        self.assertEqual(affected_map['turn-complete']['bounds'], [783, 572, 1016, 595])
        self.assertNotIn('mission-year', affected_map)
        recovered_map = {row['id']: row for row in self.output['trace'][-1]['locations']['elements']}
        self.assertEqual(recovered_map['mission-year']['label'], 'MISSION YEAR 2617')

    def test_all_faction_positions_and_measured_viewport_spaces(self):
        for point in self.output['trace'] + self.output['support']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        support_locations = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and ('losses' in path or 'input_viewport_point' in path):
                support_locations.append((space, location))
        self.assertIn((VIEWPORT_SPACE, [510, 452]), support_locations)
        self.assertIn((VIEWPORT_SPACE, [676, 482]), support_locations)
        self.assertEqual(support_locations.count((MAP_TILE, TILE)), 2)


if __name__ == '__main__':
    unittest.main()
