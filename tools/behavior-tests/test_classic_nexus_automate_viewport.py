"""Check the original compact Classic Nexus automation evidence without assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-spartan-nexus-automates-three-rovers-at-800-by-600'
CASES = UI / 'cases/classic-nexus-automate-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-nexus-automate-viewport.json'
ADAPTER = UI / 'classic_nexus_automate_viewport_original.py'
MAP_CASES = UI / 'cases/classic-map-viewport.json'
MAP_RECORD = UI / 'observations/smac-gog-classic-map-viewport.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'e948e99cbbc00c476fbbd77d577359f718780a7766d28fca0232e8b0b0ecd3f7'
FINGERPRINT = '19ec35ed598d8a4e845859a8f42637c3a920e26aad447b3a35408ecd780909b3'
PHASES = (
    'stock-map', 'menu-headings', 'headquarters', 'nexus-open', 'unity-rover-selected',
    'automate-unity-rovers', 'automate-repeated', 'rover-automation-cleared', 'stock-map-restored',
)


class ClassicNexusAutomateViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def view(self, phase):
        return self.steps[phase]['locations']

    def elements(self, phase):
        return {entry['id']: entry for entry in self.view(phase)['elements']}

    def test_original_provenance_and_guarded_map(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'loaded_map_observation_sha256': sha256(MAP_RECORD.read_bytes()).hexdigest(),
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        prior, = validate_observations(read_json(MAP_RECORD), read_json(MAP_CASES)).values()
        accepted = next(stage for stage in prior['trace'] if stage['id'] == 'map-loaded')
        start = self.steps['stock-map']
        elements = accepted['locations']['elements']
        self.assertEqual(start['locations']['elements'][:len(elements)], elements)
        self.assertEqual(start['world'], accepted['world'])
        self.assertEqual(tuple(self.steps), PHASES)
        restored = self.steps['stock-map-restored']
        for key in ('world', 'waypoints', 'tiles', 'actor_states'):
            self.assertEqual(start[key], restored[key])
        self.assertEqual(self.elements('stock-map')['minimap-water']['bounds'], [655, 472, 715, 503])
        self.assertEqual(self.elements('stock-map-restored')['minimap-water']['bounds'], [656, 472, 715, 502])
        elements = [
            {**entry, 'bounds': [656, 472, 715, 502]} if entry['id'] == 'minimap-water' else entry
            for entry in start['locations']['elements']
        ]
        self.assertEqual(restored['locations'], {**start['locations'], 'elements': elements})

    def test_actual_hq_report_row_and_commands(self):
        hq = self.view('headquarters')['child']['rows'][12]
        self.assertEqual((hq['label'], hq['bounds']), ('Military Command Nexus', [140, 378, 367, 392]))
        opening = self.view('nexus-open')
        self.assertEqual([(row['design'], row['active'], row['selected']) for row in opening['rows']],
                         [('FORMERS', 1, False), ('SCOUT PATROL', 2, False), ('UNITY ROVER', 3, False)])
        self.assertTrue(opening['report_icons'][5]['selected'])
        selected = self.view('unity-rover-selected')
        self.assertEqual([row['design'] for row in selected['rows'] if row['selected']], ['UNITY ROVER'])
        self.assertEqual(selected['rows'][2]['bounds'], [81, 129, 719, 170])
        for stage in ('automate-unity-rovers', 'automate-repeated', 'rover-automation-cleared'):
            self.assertEqual(self.view(stage), selected, stage)
        buttons = self.elements('automate-unity-rovers')
        self.assertEqual(buttons['automate-units']['bounds'], [564, 454, 787, 474])
        self.assertEqual(buttons['cancel-orders']['bounds'], [564, 476, 787, 496])
        self.assertEqual(buttons['close']['bounds'], [401, 342, 647, 362])

    def test_three_own_rover_bits_and_all_other_native_state(self):
        self.assertEqual(self.output['raw_actor_guard'], {
            'record_bytes': 52, 'state_word_offset_bytes': 4, 'changed_bit': 512, 'activated_slots': [2, 6, 7],
        })
        start = self.steps['stock-map']
        world = start['world']
        self.assertEqual((len(world['players']), len(world['bases']), len(world['units']),
                          len(world['focus_tiles'])), (7, 6, 9, 3))
        self.assertEqual([(u['slot'], u['owner'], u['x'], u['y'], u['order'], u['moves_spent'])
                          for u in world['units'] if u['prototype_name'] == 'Unity Rover'], [
            (2, 5, 28, 22, 0, 3), (5, 1, 26, 14, 0, 0), (6, 5, 26, 20, 0, 0), (7, 5, 23, 21, 0, 0),
        ])
        before = start['actor_states']
        self.assertTrue(all(not row['alert_bit_0x200'] for row in before))
        enabled = [
            {**row, 'state_word': row['state_word'] | 0x200, 'alert_bit_0x200': True}
            if row['slot'] in (2, 6, 7) else row for row in before
        ]
        for phase, checkpoint in self.steps.items():
            self.assertEqual(checkpoint['world'], world, phase)
            self.assertEqual(checkpoint['waypoints'], start['waypoints'], phase)
            self.assertEqual(checkpoint['tiles'], start['tiles'], phase)
            expected = enabled if phase in ('automate-unity-rovers', 'automate-repeated') else before
            self.assertEqual(checkpoint['actor_states'], expected, phase)

    def test_location_index_retains_original_commands_and_actor_tiles(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rows), 506)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rows), 200)
        self.assertTrue(any(kind == 'rectangle' and label == 'AUTOMATE UNITS' and phase == 'automate-unity-rovers'
                            and space == VIEWPORT_SPACE and value == [564, 454, 787, 474]
                            for kind, _, label, phase, space, value in rows))
        for xy in ((28, 22), (26, 20), (23, 21), (26, 14)):
            self.assertTrue(any(kind == 'point' and label == f'Tile ({xy[0]},{xy[1]})'
                                and phase == 'automate-unity-rovers' and space == MAP_TILE and value == list(xy)
                                for kind, _, label, phase, space, value in rows))
        for kind, _, _, phase, space, value in rows:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
