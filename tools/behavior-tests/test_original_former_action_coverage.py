"""Check every measured row of the original TRACE950 Super Former menu."""

import unittest

from test_workshop_t950_condenser_reference import elements, reference


# IDs follow the original menu positions, including groups and separators.
ROWS = (
    ('terrain-0', 'CULTIVATE FARM (4 TURNS)'),
    ('soil-enricher', 'CONSTRUCT SOIL ENRICHER (4 TURNS)'),
    ('terrain-2', 'CONSTRUCT MINE (4 TURNS)'),
    ('terrain-3', 'CONSTRUCT SOLAR COLLECTOR (2 TURN)'),
    ('terrain-4', 'PLANT FOREST (2 TURN)'),
    ('terrain-5', None),
    ('terrain-6', 'BUILD ROAD (1 TURNS)'),
    ('terrain-7', 'CONSTRUCT BUNKER (3 TURNS)'),
    ('terrain-8', 'CONSTRUCT AIRBASE (5 TURNS)'),
    ('terrain-9', 'CONSTRUCT SENSOR ARRAY (2 TURN)'),
    ('terrain-10', 'REMOVE FUNGUS (3 TURNS)'),
    ('terrain-11', 'PLANT FUNGUS (3 TURNS)'),
    ('terrain-12', None),
    ('condenser', 'CONSTRUCT CONDENSER (6 TURNS)'),
    ('terrain-14', 'CONSTRUCT ECHELON MIRROR (6 TURNS)'),
    ('terrain-15', 'CONSTRUCT THERMAL BOREHOLE (12 TURNS)'),
    ('terrain-16', None),
    ('terrain-17', 'DRILL TO AQUIFER (9 TURNS)'),
    ('terrain-18', 'TERRAFORM UP (6 TURNS)'),
    ('terrain-19', 'TERRAFORM DOWN (6 TURNS)'),
    ('terrain-20', 'TERRAFORM LEVEL (4 TURNS)'),
    ('terrain-21', None),
    ('terrain-22', 'FARM+SOLARTROAD'),
    ('terrain-23', 'FARM+MINE+ROAD'),
    ('terrain-24', None),
    ('terrain-25', 'CONSTRUCT ROAD TO'),
    ('terrain-26', 'CONSTRUCT TUBE TO'),
    ('terrain-27', None),
    ('terrain-28', 'AUTOMATIC ROADS'),
    ('terrain-29', 'AUTOMATIC TUBES'),
    ('terrain-30', 'AUTOMATIC SENSORS'),
    ('terrain-31', 'AUTOMATIC FUNGUS REMOVAL'),
    ('terrain-32', 'AUTOIMPROVE HOME BASE'),
    ('terrain-33', 'FULLY AUTOMATE FORMER'),
)


class OriginalFormerActionCoverageTests(unittest.TestCase):
    def test_super_former_menu_rows_have_complete_order_bounds_and_enabled_state(self):
        _, archive, case, _ = reference('workshop-t950-condenser')
        self.assertEqual(archive['repeat'], 2)
        menu, = [point for point in case['trace'] if point['id'] == 'terraform-menu']
        self.assertEqual(menu['viewport_size'], [1024, 768])
        self.assertEqual((menu['native_turn'], menu['worker']['prototype_id'], menu['work_tile']['tile_xy']),
                         (956, 72, [5, 37]))
        all_elements = elements(menu)
        self.assertEqual(all_elements['terrain-submenu']['bounds'], [140, 1, 491, 681])
        controls = [row for row in menu['locations']['elements'] if row.get('parent') == 'terrain-submenu']
        self.assertEqual([(row['id'], row['label']) for row in controls], list(ROWS))
        for index, row in enumerate(controls):
            with self.subTest(control=row['id']):
                top = 1 + index * 20
                self.assertEqual(row['bounds'], [140, top, 491, top + 20])
                if row['label'] is None:
                    self.assertEqual(row['role'], 'separator')
                    self.assertNotIn('enabled', row)
                    continue
                self.assertEqual(row['role'], 'option')
                self.assertIs(row['enabled'], True)
                glyph = all_elements[row['id'] + '-label']
                self.assertEqual((glyph['parent'], glyph['label']), (row['id'], row['label']))
                left, upper, right, lower = glyph['bounds']
                self.assertTrue(140 <= left < right <= 491 and top <= upper < lower <= top + 20)
        self.assertEqual(menu['terrain_options'], [
            {'id': identity, 'label': label, 'enabled': True} for identity, label in ROWS if label is not None
        ])
