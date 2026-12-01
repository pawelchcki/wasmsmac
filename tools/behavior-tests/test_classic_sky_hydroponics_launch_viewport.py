"""Check repeated original compact orbital launch evidence without game assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-sky-hydroponics-launch-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-sky-hydroponics-launch-viewport.json'
ADAPTER = UI / 'classic_sky_hydroponics_launch_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-explore-viewport.json'
PREFIX_CASES = UI / 'cases/classic-explore-viewport.json'
PHASES = ('editor-warning', 'editor-accepted', 'scenario-editor-activated', 'technology-inventory-start',
          'orbital-spaceflight-visible', 'orbital-spaceflight-focused', 'orbital-spaceflight-awarded',
          'new-unit-proposal', 'orbital-spaceflight-discovered', 'edit-base-actions', 'facility-inventory-start',
          'aerospace-not-available', 'aerospace-focused', 'aerospace-installed', 'bunker-aerospace-city',
          'sky-hydroponics-available', 'sky-hydroponics-focused', 'sky-hydroponics-active', 'mineral-field',
          'mineral-draft', 'one-turn-stock-applied', 'editor-deactivated', 'satellite-summary-before-launch',
          'overview-before-launch', 'end-turn-warning', 'end-turn-confirmed', 'first-satellite-notice',
          'sky-hydroponics-built-notice', 'proceed-focused', 'revealed-overview', 'satellite-summary-after-launch',
          'returned-from-satellite-summary', 'bunker-nutrients-after-launch')
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '4f88535f1c0d9e1fe39b1db1cc45d69dd92b90ccea5044f8bc5eb23d9f139877'
BUNDLE = 'dbc5f33991f036fcf9ac086b0aac89d25fe3cb9dd4dc79980864f7ee304b6613'


class ClassicSkyHydroponicsLaunchViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_record_and_fresh_source(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
            'loaded_map_source_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output['rng_fixture'], {
            'checkpoint': 'end-turn-confirmed', 'seed': 1, 'readback': {'crt': 1, 'game': 1},
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_late_tech_aerospace_and_production_fixture(self):
        for phase, target, status in (
            ('orbital-spaceflight-focused', 'ORBITAL SPACEFLIGHT', 'DISTANT'),
            ('orbital-spaceflight-discovered', 'ORBITAL SPACEFLIGHT', 'DISCOVERED'),
            ('aerospace-focused', 'AEROSPACE COMPLEX', 'NOT AVAILABLE'),
            ('aerospace-installed', 'AEROSPACE COMPLEX', 'PRESENT'),
        ):
            location = self.steps[phase]['locations']
            self.assertEqual((location['target'], location['status']), (target, status))
            self.assertTrue(any(e.get('selected') and e['label'] == target for e in location['elements']))
        picker = self.elements('sky-hydroponics-focused')
        self.assertEqual((picker['card-12']['selected'], picker['lab-title']['bounds']), (True, [339, 227, 458, 238]))
        self.assertEqual(self.steps['mineral-draft']['locations']['field_value'], 107)
        self.assertEqual(self.steps['mineral-draft']['world']['bases'][3]['minerals'], 0)
        threshold = self.steps['one-turn-stock-applied']['locations']
        self.assertEqual((threshold['city']['native_project'], threshold['city']['minerals'], threshold['forecast_turns']),
                         (-34, 107, 1))

    def test_original_launch_notices_satellite_totals_and_nutrients(self):
        self.assertEqual(self.elements('first-satellite-notice')['title']['label'], 'OPERATIONS DIRECTOR')
        self.assertEqual(self.steps['sky-hydroponics-built-notice']['locations']['selected'], 'zoom')
        self.assertEqual(self.steps['proceed-focused']['locations']['selected'], 'proceed')
        buffer = self.elements('proceed-focused')
        self.assertEqual((buffer['suppress-popup']['bounds'], buffer['ok']['bounds']),
                         ([154, 300, 397, 320], [401, 300, 644, 320]))
        pre = self.steps['satellite-summary-before-launch']['locations']
        post = self.steps['satellite-summary-after-launch']['locations']
        expected_before = [{'slot': i + 1, 'faction': name,
                            'satellites': {'hydroponics': '0', 'nessus': '0', 'transmitter': '0', 'defense': '0/0'}}
                           for i, name in enumerate(('GAIANS', 'HIVE', 'UNIVERSITY', 'MORGANITES', 'SPARTANS',
                                                     'BELIEVERS', 'PEACEKEEPERS'))]
        expected_after = deepcopy(expected_before)
        expected_after[4]['satellites']['hydroponics'] = '1'
        self.assertEqual((pre['satellite_rows'], post['satellite_rows']), (expected_before, expected_after))
        column = self.elements('satellite-summary-after-launch')['faction-5-hydroponics']
        self.assertEqual((column['label'], column['bounds']), ('1', [344, 208, 349, 217]))
        self.assertEqual(self.steps['overview-before-launch']['locations']['overview_color_pixels'],
                         {'land': 634, 'water': 368})
        self.assertEqual(self.steps['revealed-overview']['locations']['overview_color_pixels'],
                         {'land': 859, 'water': 14542})
        first_city = self.steps['one-turn-stock-applied']['locations']
        city = self.steps['bunker-nutrients-after-launch']['locations']
        self.assertEqual((first_city['nutrients'], city['nutrients']),
                         ({'intake': 3, 'consumed': 2, 'surplus': 1}, {'intake': 4, 'consumed': 2, 'surplus': 2}))
        self.assertEqual((city['city']['native_project'], city['city']['minerals']), (320, 0))

    def test_native_world_and_physical_index(self):
        initial = self.frozen['trace'][0]['world']
        researched = deepcopy(initial)
        self.assertIsNone(researched['bases'][0]['project_name'])
        self.assertEqual(researched['bases'][0]['project'], 321)
        researched['bases'][0]['project_name'] = 'Impact Squad'
        production = deepcopy(researched)
        production['bases'][3].update(project=-34, project_name='Sky Hydroponics Lab')
        staged = deepcopy(production)
        staged['bases'][3]['minerals'] = 107
        during = deepcopy(staged)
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
        after['bases'][3].update(project=320, project_name='Synthmetal Garrison')
        expected = [initial] * 6 + [researched] * 11 + [production] * 3 + [staged] * 6 + [during] * 3 + [after] * 4
        self.assertEqual([s['world'] for s in self.output['trace']], expected)
        for index, phase in enumerate(PHASES):
            self.assertEqual(self.steps[phase]['aerospace_by_city'], [False, False, False, index >= 13, False, False])
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        self.assertTrue(any(kind == 'point' and label == 'Bunker 118' and phase == 'bunker-nutrients-after-launch'
                            and space == MAP_TILE and bounds == [30, 20] for kind, _, label, phase, space, bounds in rows))


if __name__ == '__main__':
    unittest.main()
