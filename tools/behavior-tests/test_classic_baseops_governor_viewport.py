"""Validate the paired original compact Classic Base Operations Governor trace."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-base-operations-changes-ironholm-build-at-800-by-600'
CASES = UI / 'cases/classic-baseops-governor-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-baseops-governor-viewport.json'
ADAPTER = UI / 'classic_baseops_governor_viewport_original.py'
ICONS = UI / 'observations/smac-gog-classic-report-icons.json'
ICON_CASES = UI / 'cases/classic-report-icons.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'bf30f3a17ea243186251ae82cf26d1937503f7ca46b2ae0fbdf13977252dd0c4'
FINGERPRINT = '529ca8ee07f5f2de4a27daabfc4c5110a02a64d888b33dceb0d703bc26fa581b'
PHASES = (
    'stock-map', 'headings', 'headquarters', 'base-operations', 'ironholm-focused',
    'ironholm-set-to-build', 'ironholm-governor-off', 'updated-map', 'ironholm-production-readback',
)


class ClassicBaseOpsGovernorViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def view(self, stage):
        return self.steps[stage]['locations']

    def elements(self, stage):
        return {entry['id']: entry for entry in self.view(stage)['elements']}

    def test_original_pair_and_frozen_report_provenance(self):
        ref = self.record['reference']
        self.assertEqual((self.record['repeat'], ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         (2, 'original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'report_icons_observation_sha256': sha256(ICONS.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(self.output['native_base_record'], {
            'record_bytes': 304, 'governor_word_offset_bytes': 56, 'signed_project_offset_bytes': 80,
        })
        prior, = validate_observations(read_json(ICONS), read_json(ICON_CASES)).values()
        report = next(row for row in prior['trace'] if row['id'] == 'base-operations')
        opened = self.steps['base-operations']
        expected = report['locations']
        self.assertEqual(opened['world'], report['world'])
        self.assertEqual(opened['locations']['elements'][:len(expected['elements'])], expected['elements'])
        self.assertEqual(opened['locations']['report_icons'], expected['report_icons'])
        self.assertEqual(tuple(self.steps), PHASES)

    def test_actual_report_focus_and_governor_buttons(self):
        command = self.view('headquarters')['child']['rows'][9]
        self.assertEqual((command['label'], command['bounds']), ('Base Operations Status', [140, 336, 424, 350]))
        for phase in PHASES[3:7]:
            view = self.view(phase)
            elements = self.elements(phase)
            self.assertEqual([row['city'] for row in view['rows']], ['SPARTA COMMAND', 'IRONHOLM', 'BUNKER 118'])
            self.assertEqual([row['city'] for row in view['rows'] if row['selected']],
                             ['IRONHOLM'] if phase != 'base-operations' else [])
            self.assertTrue(elements['production']['selected'])
            self.assertTrue(elements['governor']['selected'])
            self.assertEqual(elements['governor-action-3']['bounds'], [13, 497, 236, 519])
            self.assertEqual(elements['governor-action-6']['bounds'], [13, 563, 236, 585])
            self.assertEqual(elements['budget']['label'], 'ENERGY RESERVES: 91')
            if phase != 'base-operations':
                self.assertEqual(elements['locator-outline']['bounds'], [655, 470, 727, 503])
        self.assertEqual(self.view('ironholm-focused')['ironholm_project'], 'SCOUT PATROL')
        for phase, status in (('ironholm-set-to-build', 'BUILD'), ('ironholm-governor-off', 'GOVERNOR OFF')):
            self.assertEqual(self.view(phase)['ironholm_project'], 'RECYCLING TANKS')
            self.assertEqual(self.elements(phase)['ironholm-governor-status']['label'], status)

    def test_governor_changes_one_city_and_preserves_world_and_stock(self):
        start = self.steps['stock-map']
        world = start['world']
        self.assertEqual((len(world['players']), len(world['bases']), len(world['units'])), (7, 6, 9))
        self.assertEqual((world['bases'][2]['name'], world['bases'][2]['project'], world['bases'][2]['minerals']),
                         ('Ironholm', 2, 6))
        changed = deepcopy(world)
        changed['bases'][2].update(project=-3, project_name='Recycling Tanks')
        self.assertEqual(start['governors'][2], {'slot': 2, 'word': 0x80DFBE01, 'active': True, 'build_focus': False})
        for index, phase in enumerate(PHASES):
            checkpoint = self.steps[phase]
            self.assertEqual(checkpoint['world'], changed if index >= 5 else world, phase)
            self.assertEqual(checkpoint['waypoints'], start['waypoints'], phase)
            self.assertEqual(checkpoint['tiles'], start['tiles'], phase)
            governors = deepcopy(start['governors'])
            if index >= 5:
                governors[2].update(word=0x84DFBE01 if index == 5 else 0x04DFBE01, active=index == 5, build_focus=True)
            self.assertEqual(checkpoint['governors'], governors, phase)
        readback = self.steps['ironholm-production-readback']
        self.assertEqual(readback['input_viewport_point'], [193, 188])
        self.assertEqual((readback['locations']['city'], readback['locations']['project'],
                          readback['locations']['production_turns']), ('IRONHOLM', 'RECYCLING TANKS', 30))
        self.assertEqual(self.elements('ironholm-production-readback')['mineral-flow']['label'], '002-001')
        self.assertEqual(self.elements('updated-map')['ironholm-new-project']['label'], '(RECYCLING TANKS)')

    def test_index_finds_report_controls_and_ironholm_position(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 400)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 236)
        self.assertEqual(sum(row[0] == 'point' and row[4] == VIEWPORT_SPACE for row in rows), 1)
        self.assertTrue(any(kind == 'rectangle' and label == 'SET TO BUILD' and phase == 'ironholm-set-to-build'
                            and space == VIEWPORT_SPACE and value == [13, 497, 236, 519]
                            for kind, _, label, phase, space, value in rows))
        self.assertTrue(any(kind == 'point' and label == 'Tile (23,21)' and phase == 'ironholm-production-readback'
                            and space == MAP_TILE and value == [23, 21] for kind, _, label, phase, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
