"""Check the read-only original TRACE1070 Habitation Dome queue and first turn."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, locations, walk_geometry
from protocol import fingerprint

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t1070-dome-queue'
PHASES = ('map-loaded', 'capital-open', 'picker-open', 'dome-focused', 'dome-queued', 'map-queued',
          'space-elevator', 'market', 'riot', 'riot-proceed', 'next-year')
VIEWPORT, CAPITAL = [1024, 768], [0, 38]


def elements(point):
    return {entry['id']: entry for entry in point['locations']['elements']}


class WorkshopT1070DomeQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / f'cases/{SLUG}.json')
        cls.case, = suite['cases']
        cls.path = ROOT / f'observations/smacx-gog-2.0-{SLUG}.json'
        cls.archive = read_json(cls.path)
        cls.output = validate_observations(cls.archive, suite)[SLUG]
        cls.points = {point['id']: point for point in cls.output['trace']}
        cls.worlds = cls.output['worlds']

    def test_exact_fresh_read_only_inputs_and_original_selector_locations(self):
        save = self.case['input']['save']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(),
                         '9cd1e7361b467eacc00b533edcb724a801fc22cec7f2a06445d8e7a41f5e2f3b')
        self.assertEqual(self.archive['reference']['source_save_sha256'], save['sha256'])
        self.assertEqual(self.output['isolation'], {'native_wine_source_sha256': save['sha256'],
                                                    'source_read_only': True, 'older_original_trees_hidden': True})
        self.assertEqual(tuple(self.points), PHASES)
        load = self.output['load']
        self.assertEqual(load['filename'], 'TRACE1070.SAV')
        selected = elements(load['selector'])
        self.assertEqual(selected['file-row']['bounds'], [359, 208, 664, 224])
        self.assertEqual(selected['filename']['bounds'], [384, 212, 477, 221])
        self.assertEqual(selected['input-field-text']['bounds'], [366, 482, 459, 491])
        self.assertEqual(load['selector']['focus_input'], {'control': 'file-row', 'click_viewport_point': [425, 216]})
        self.assertEqual(elements(load['summary'])['mission-year']['label'], 'MISSION YEAR 3171')

    def test_original_dome_focus_and_confirmation_with_no_numeric_estimate(self):
        initial, focused, queued = (self.points[key] for key in ('picker-open', 'dome-focused', 'dome-queued'))
        self.assertEqual(initial['picker'], {**focused['picker'], 'selected': 24})
        self.assertEqual((focused['picker']['selected'], focused['picker']['first'], focused['picker']['visible'],
                          len(focused['picker']['options'])), (18, 5, 20, 27))
        self.assertEqual(focused['picker']['options'][18], {'id': 25, 'label': 'Habitation Dome',
                                                           'details': ['-No Minerals-', 'Increase Population Limit']})
        for point in (initial, focused):
            self.assertEqual(point['queue']['project'], -69)
            self.assertEqual(sum(row['role'] == 'option' for row in elements(point).values()), 20)
        controls = elements(focused)
        self.assertEqual(controls['option-18']['bounds'], [581, 285, 713, 390])
        self.assertEqual(controls['focus-outline']['bounds'], [582, 286, 712, 389])
        self.assertEqual(controls['ok']['bounds'], [512, 505, 612, 525])
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [561, 515]})
        self.assertEqual(queued['queue'], {'base_slot': 38, 'owner': 1, 'tile': CAPITAL,
                                          'project': -25, 'waiting': [], 'minerals': 0})
        self.assertEqual(queued['painted_production']['estimate_text'], 'No Minerals')
        self.assertEqual(elements(queued)['project-estimate']['bounds'], [40, 729, 104, 738])
        self.assertIsNone(self.output['outcome']['displayed_numeric_cost'])
        self.assertIsNone(self.output['outcome']['displayed_turn_estimate'])

    def test_original_same_year_transition_keeps_complete_unrelated_native_world(self):
        start = self.worlds[self.points['map-loaded']['world']]
        self.assertEqual((len(start['native']['units']), len(start['world_tiles']['tiles'])), (1661, 1600))
        self.assertEqual(set(self.worlds), {point['world'] for point in self.points.values()})
        for key, world in self.worlds.items():
            self.assertEqual(fingerprint(world), key)
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(len(world['entity_locations']['units']), len(world['native']['units']))
        for key in PHASES[:6]:
            point = self.points[key]
            current = self.worlds[point['world']]
            changed = key in ('dome-queued', 'map-queued')
            native = start['native']
            if changed:
                native = {**native, 'bases': [{**base, 'project_id': -25} if base['runtime_id'] == 38 else base
                                              for base in native['bases']]}
            self.assertEqual(current, {**start, 'native': native,
                                       'all_faction_diplomacy': {**start['all_faction_diplomacy'], 'modal': point['modal']},
                                       'queues': [{**queue, 'project': -25} if changed and queue['base_slot'] == 38 else queue
                                                  for queue in start['queues']]})
        self.assertEqual(self.points['capital-open']['painted_production']['mineral_surplus'], '+000*')
        self.assertEqual(self.points['dome-queued']['painted_production']['mineral_surplus'], '+000')

    def test_first_ordinary_advance_keeps_active_dome_with_zero_stock_and_no_install(self):
        first, market, offer, proceeded, end = (self.points[key] for key in PHASES[-5:])
        self.assertEqual([(point['native_turn'], point['modal']) for point in (first, market, offer, proceeded, end)],
                         [(1071, 1), (1071, 1), (1072, 1), (1072, 1), (1072, 0)])
        self.assertEqual(first['input'], {'control': 'ok', 'click_viewport_point': [511, 472]})
        self.assertEqual(market['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertTrue(elements(offer)['zoom']['selected'])
        self.assertTrue(elements(proceeded)['proceed']['selected'])
        self.assertEqual(proceeded['input'], {'control': 'ok', 'click_viewport_point': [676, 482]})
        self.assertEqual(offer['world'], proceeded['world'])
        self.assertEqual((end['capital']['population'], end['capital']['raw_nutrients'], end['queue']['project'],
                          end['queue']['minerals']), (14, 80, -25, 0))
        self.assertEqual(end['capital_readback']['installed'], [1, 3, 4, 6, 7, 24, 29])
        self.assertEqual(end['capital_readback']['minerals'], {'mineral_intake': 2, 'mineral_intake_2': 2,
                                                              'mineral_surplus': 0, 'minerals_stored': 0})
        self.assertFalse(self.output['outcome']['facility_installed_after_first_ordinary_advance'])

    def test_physical_actions_and_native_locations_use_independent_spaces(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in geometry:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], VIEWPORT, path)
        self.assertTrue(any(kind == 'point' and space == MAP_TILE and tile == CAPITAL
                            for kind, _, _, _, space, tile in geometry))
        for point in self.points.values():
            if 'input' not in point:
                continue
            action = point['input']
            x, y = action['click_viewport_point']
            if action['control'] == 'capital-map-tile':
                self.assertEqual([x, y], point['capital_viewport_point'])
                continue
            l, t, r, b = elements(point)[action['control']]['bounds']
            self.assertTrue(l <= x < r and t <= y < b, point['id'])

        with TemporaryDirectory() as work:
            directory = Path(work)
            archive = directory / 'state_trace' / 'observations' / self.path.name
            archive.parent.mkdir(parents=True)
            archive.symlink_to(self.path.resolve())
            rows = list(locations(directory, ('rectangle', 'point')))
        references = {r['pointer']: r for r in rows}
        inputs = [r for r in rows if r['kind'] == 'point' and
                  r['pointer'].endswith('/click_viewport_point')]
        self.assertEqual((len(inputs), len({r['pointer'] for r in inputs})), (13, 13))
        for entry in inputs:
            if 'target_tile_pointer' in entry:
                self.assertEqual(entry['point'], [528, 312])
                self.assertEqual(references[entry['target_tile_pointer']]['point'], CAPITAL)
                continue
            control = references[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)


if __name__ == '__main__':
    unittest.main()
