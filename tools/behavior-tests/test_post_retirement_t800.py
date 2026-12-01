"""Asset-free checks for the original T790–T800 evidence boundary."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t800_extract as trace

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2901.json')


class OriginalT800Tests(unittest.TestCase):
    def test_exact_farm_fungus_bits(self):
        trace.validate_items(0x20108402, 0x20100422, 0x20100402)
        for word_triplet in (
            (0x20108402, 0x20108422, 0x20100402),  # Farm retained when planting
            (0x20108402, 0x20100422, 0x20108402),  # Farm restored on removal
            (0x20108402, 0x20100420, 0x20100402),  # Unrelated bit changed
        ):
            with self.subTest(words=word_triplet), self.assertRaises(ValueError):
                trace.validate_items(*word_triplet)

    def test_measured_clicks_and_geometry_are_independent_guards(self):
        stages = {}
        for (stage, element), bounds in trace.CONTROL_BOUNDS.items():
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, bounds))
        trace.validate_control_bounds(stages)
        links = trace.action_links(stages, trace.INPUTS)
        self.assertEqual(len(links), 9)
        self.assertTrue({2354, 2358}.isdisjoint(link['index'] for link in links))
        changed = deepcopy(trace.INPUTS)
        next(a for a in changed if a['index'] == 2368)['point'] = [315, 241]
        with self.assertRaises(ValueError):
            trace.action_links(stages, changed)
        bounds = next(p for p in stages[trace.PLANT]['paint'] if p['id'] == 'plant-fungus')['bounds']
        next(p for p in stages[trace.PLANT]['paint'] if p['id'] == 'plant-fungus')['bounds'] = [
            bounds[0], bounds[1] - 1, bounds[2], bounds[3]]
        trace.action_links(stages, trace.INPUTS)
        with self.assertRaises(ValueError):
            trace.validate_control_bounds(stages)

    def test_rejects_non_owner_only_and_symlink_roots_without_reading_manifest(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            unsafe = root / 'unsafe'
            unsafe.mkdir(mode=0o755)
            unsafe.chmod(0o755)
            alias = root / 'alias'
            alias.symlink_to(unsafe, target_is_directory=True)
            for path in (unsafe, alias):
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'owner-only'):
                    trace.project(path)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), 'e2cf91ef0b53bd0d6ce0b93d1488b059b54f1334753c2b70cd55847889eeaf37')
        doc = json.loads(data)
        trace.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        stages = {row['id']: row for row in doc['route']}
        self.assertEqual(stages[trace.FIRST_SELECTION]['native_selection']['selected_native_slot'], 20)
        self.assertEqual(stages[trace.CONFIRMED]['native_selection']['selected_native_slot'], 140)

    def test_locations_follow_original_context_clicks_and_former_route(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        clicks = [(row['checkpoint'], row['point'], row['space']) for row in rows
                  if row['pointer'].endswith('/secondary_mouse/viewport_point')]
        self.assertEqual(clicks, [(trace.LOCATED, [384, 288], VIEWPORT_SPACE), (trace.HELD, [384, 288], VIEWPORT_SPACE)])
        receipt, = [row for row in rows if row['checkpoint'] == trace.VERIFIED and '/fungicidal_formers/' in row['pointer']]
        self.assertEqual((receipt['space'], receipt['point'], receipt['home_base_id']), (MAP_TILE, [0, 32], 44))
        choice, = [row for row in rows if row.get('point') == [390, 278]]
        self.assertEqual((choice['checkpoint'], choice['label']), (trace.CHOOSER, 'ADVANCED SPACEFLIGHT'))


if __name__ == '__main__':
    unittest.main()
