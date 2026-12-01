"""Asset-free scope and measurement checks for the stock faction pilot."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, locations

from ui import crossfire_stock_faction_geometry_original as pilot


class Pixels:
    size = (1024, 768)
    width, height = size

    def __init__(self, ink, color):
        self.ink = ink
        self.color = color

    def load(self):
        return self

    def __getitem__(self, point):
        return self.color if point in self.ink else (17, 18, 19)


class StockFactionGeometryTests(unittest.TestCase):
    def test_bounds_come_from_paint_and_reject_clipped_ink(self):
        image = Pixels({(2, 3), (6, 8)}, pilot.BLACK)
        self.assertEqual(pilot.tight_bounds(image, (1, 2, 9, 10), pilot.black_ink), [2, 3, 7, 9])
        with self.assertRaisesRegex(pilot.VisionError, 'touches'):
            pilot.tight_bounds(image, (2, 2, 9, 10), pilot.black_ink)

    def test_unsupported_row_paint_stays_unresolved(self):
        native = {'items': ['one', 'two', 'three', 'four', 'five', 'six', 'seven'], 'selected': 1, 'random': False}
        observer = Mock()
        observer.region.side_effect = ['CHOOSE YOUR FACTIONS', *pilot.FOOTERS, 'ONE', 'TWO', *['AMBIGUOUS'] * 5]
        with (patch.object(pilot, 'tight_bounds', return_value=[10, 20, 30, 40]),
              patch.object(pilot, 'roster_name_bounds', return_value=[342, 141, 400, 155])):
            result = pilot.read_screen(observer, Pixels(set(), pilot.BLACK), native)
        self.assertEqual(result['unresolved_roster_label_slots'], [2, 3, 4, 5, 6])
        self.assertFalse(result['faction_panel_outline_observed'])
        selected = [r for r in result['locations']['elements'] if r.get('selected')]
        self.assertEqual([r['id'] for r in selected], ['roster-1-label'])
        self.assertEqual(selected[0]['selection_source'], 'original-native-roster')


class RecordedStockFactionGeometryTests(unittest.TestCase):
    def test_exact_original_setup_points_and_native_focus(self):
        source = (Path(__file__).parent / 'ui/observations' /
                  'smacx-gog-2.0-crossfire-stock-faction-geometry.json')
        self.assertEqual(sha256(source.read_bytes()).hexdigest(),
                         '214d958a46700d38a299cd8b9370b7c935e930a67dc9779c8fa6055f9d0f4675')
        archive = read_json(source)
        self.assertEqual((archive['repeat'], archive['reference']['executable_sha256']), (2, EXECUTABLE_SHA256))
        output, = validate_observations(archive, read_json(pilot.CASES)).values()
        first, second = output['trace']
        self.assertEqual(first['native_roster']['items'], second['native_roster']['items'])
        self.assertEqual([p['native_roster']['selected'] for p in (first, second)], [0, 1])
        self.assertEqual([p['unresolved_roster_label_slots'] for p in (first, second)], [[], []])
        with TemporaryDirectory() as work:
            root = Path(work)
            path = root / 'ui/observations' / source.name
            path.parent.mkdir(parents=True)
            path.symlink_to(source.resolve())
            indexed = list(locations(root, ('rectangle', 'point')))
        clicks = [r for r in indexed if r['kind'] == 'point']
        self.assertEqual([(r['checkpoint'], r['label'], r['point']) for r in clicks],
                         [(p['id'], p['original_click']['control'], p['original_click']['point']) for p in output['route']])
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE and r['viewport_size'] == [1024, 768] for r in indexed))
        paint = [r for r in indexed if r['kind'] == 'rectangle']
        self.assertEqual(len(paint), 24)
        roster_bounds = [[342, 141, 555, 155], [343, 160, 448, 172], [342, 179, 457, 191],
                         [342, 198, 454, 212], [342, 217, 464, 229], [343, 236, 478, 248], [343, 255, 466, 269]]
        for frame in (first, second):
            indexed_names = [r for r in frame['locations']['elements'] if r['id'].startswith('roster-')]
            self.assertEqual([r['bounds'] for r in indexed_names], roster_bounds)
            self.assertEqual([r['label'] for r in indexed_names],
                             [name.partition('|')[0].upper() for name in frame['native_roster']['items']])
            self.assertEqual([i for i, row in enumerate(indexed_names) if row['selected']],
                             [frame['native_roster']['selected']])
        pirates = [r for r in paint if r['label'] == 'NAUTILUS PIRATES']
        self.assertEqual([r['bounds'] for r in pirates], [[343, 160, 448, 172]] * 2)
        self.assertEqual([p['selected'] for point in (first, second) for p in point['locations']['elements']
                          if p['id'] == 'roster-1-label'], [False, True])
