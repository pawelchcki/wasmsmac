"""Verify compact original Classic Disband geometry and roster evidence without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-conquer-field-disband-cancel-and-ironholm-recycling-at-800-by-600'
CASES = UI / 'cases/classic-disband-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-disband-viewport.json'
MAP = UI / 'observations/smac-gog-classic-map-viewport.json'
ADAPTER = UI / 'classic_disband_viewport_original.py'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = '69bed2869c4069dde7b4b6bd4dab12c57df9a2a8ac7681171e289371593a71d8'
FINGERPRINT = 'f4912b7bd3888fae51fd1a5331d664e213f18d90c6ddd8a1ae991c003a1bb31a'


class ClassicDisbandViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def layout(self, stage):
        return self.steps[stage]['locations']

    def elements(self, stage):
        return {entry['id']: entry for entry in self.layout(stage)['elements']}

    def test_fresh_original_repeats_and_original_conquer_source(self):
        meta = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(meta['kind'], 'original-executable')
        self.assertEqual(meta['executable_sha256'], CLASSIC)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(meta['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['original_map_sha256'], sha256(MAP.read_bytes()).hexdigest())
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(list(self.steps), [
            'map-loaded', 'menu-open', 'field-action-menu', 'field-disband', 'field-confirmed-draft',
            'field-never-mind', 'field-canceled', 'ironholm-hold-guide', 'ironholm-rover', 'owned-city-disband',
            'hold-guide-after-city-cancel', 'city-canceled', 'ironholm-resource-before', 'ironholm-support-before', 'ironholm-rover-recentered',
            'owned-city-reopened', 'owned-city-confirmed', 'rover-recycled', 'ironholm-support-after',
            'ironholm-resource-after',
        ])

    def test_original_field_and_city_confirmation_choices_and_layouts(self):
        commands = self.elements('field-action-menu')
        self.assertEqual(commands['action-1']['label'], 'DISBAND UNIT')
        self.assertEqual(commands['action-1-key']['label'], 'SHIFT+D')
        self.assertEqual(sum(element['role'] in {'menuitem', 'separator'} for element in commands.values()), 22)
        for stage, field, active in (
            ('field-disband', True, 'never-mind'), ('field-confirmed-draft', True, 'confirmed'),
            ('field-never-mind', True, 'never-mind'), ('owned-city-disband', False, 'never-mind'),
            ('owned-city-reopened', False, 'never-mind'), ('owned-city-confirmed', False, 'confirmed'),
        ):
            elements = self.elements(stage)
            choices = [entry for entry in elements.values() if entry['role'] == 'option']
            self.assertEqual([item['id'] for item in choices], ['never-mind', 'confirmed', 'overload']
                             if field else ['never-mind', 'confirmed'])
            self.assertEqual([item['id'] for item in choices if item['selected']], [active])
            self.assertEqual(elements['message-text']['label'], 'REALLY DISBAND UNITY ROVER?')
            self.assertEqual(elements['ok']['bounds'], [153, 322, 644, 342] if field else [153, 300, 644, 320])
        self.assertEqual(self.layout('field-canceled')['tile_xy'], [28, 22])
        self.assertEqual(self.layout('city-canceled')['tile_xy'], [23, 21])
        self.assertEqual(self.elements('ironholm-hold-guide')['pointer']['bounds'], [191, 191, 226, 473])
        self.assertEqual(self.layout('hold-guide-after-city-cancel'), self.layout('ironholm-hold-guide'))

    def test_only_actual_city_recycling_changes_all_player_projection(self):
        initial = self.steps['map-loaded']['world']
        self.assertEqual((len(initial['players']), len(initial['bases']), len(initial['units']),
                          len(initial['focus_tiles'])), (7, 6, 9, 3))
        actual = self.steps['rover-recycled']['world']
        target = initial['units'][7]
        self.assertEqual((target['prototype_name'], target['owner'], target['x'], target['y'], target['home_slot']),
                         ('Unity Rover', 5, 23, 21, 2))
        self.assertEqual(self.layout('rover-recycled')['tile_xy'], [26, 20])
        expected = deepcopy(initial)
        former = expected['units'].pop()
        self.assertEqual((former['prototype_name'], former['slot'], former['x'], former['y']), ('Formers', 8, 24, 24))
        expected['units'][7] = dict(former, slot=7)
        expected['players'][4]['unit_slots'].remove(8)
        expected['bases'][0]['supported_unit_slots'] = [0, 7]
        expected['bases'][2].update(minerals=15, supported_unit_slots=[1, 6])
        self.assertEqual(actual, expected)
        self.assertEqual(initial['bases'][2]['minerals'], 6)
        after = False
        for phase, row in self.steps.items():
            after |= phase == 'rover-recycled'
            self.assertEqual(row['world'], expected if after else initial, phase)

    def test_ironholm_support_consumption_stock_and_turns_read_back_in_both_tabs(self):
        for phase, tab, after in (
            ('ironholm-resource-before', 'RESOURCE', False), ('ironholm-support-before', 'SUPPORT', False),
            ('ironholm-support-after', 'SUPPORT', True), ('ironholm-resource-after', 'RESOURCE', True),
        ):
            view = self.layout(phase)
            elements = self.elements(phase)
            self.assertEqual(view['selected_tab'], tab)
            self.assertEqual([entry['label'] for entry in elements.values() if entry['role'] == 'tab' and entry['selected']],
                             [tab])
            self.assertEqual(view['mineral_flow'], {'intake': 2, 'consumption': 0 if after else 1,
                                                    'surplus': 2 if after else 1})
            self.assertEqual(view['production_turns'], 0 if after else 3)
            self.assertEqual(view['observed_supported_count'], 2 if after else 3)
            self.assertEqual(elements['project']['label'], 'SCOUT PATROL')
            self.assertEqual('stationed-rover' in elements, not after)
            self.assertEqual('support-marker' in elements, not after)
            self.assertEqual('stock-extra' in elements, after)
            if after:
                self.assertEqual(elements['stock-extra']['bounds'], [19, 526, 101, 559])

    def test_viewport_rectangles_and_native_actors_keep_their_coordinate_spaces(self):
        geometry = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in geometry), 514)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in geometry), 365)
        self.assertTrue(any(kind == 'rectangle' and label == 'Hold guide pointer to Ironholm'
                            and phase == 'ironholm-hold-guide' and space == VIEWPORT_SPACE
                            and bounds == [191, 191, 226, 473] for kind, _, label, phase, space, bounds in geometry))
        self.assertTrue(any(kind == 'point' and label == 'Formers' and phase == 'rover-recycled'
                            and space == MAP_TILE and bounds == [24, 24]
                            for kind, _, label, phase, space, bounds in geometry))
        for kind, _, _, phase, space, bounds in geometry:
            if kind == 'rectangle':
                left, top, right, bottom = bounds
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        self.assertEqual([row[5] for row in geometry if row[0] == 'point' and row[4] == VIEWPORT_SPACE],
                         [[193, 188], [432, 205]])


if __name__ == '__main__':
    unittest.main()
