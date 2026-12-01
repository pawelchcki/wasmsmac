"""Asset-free checks for the original T810–T820 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t820_extract as trace

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2921.json')


class OriginalT820Tests(unittest.TestCase):
    def test_only_exact_n819_sidecar_worker_omission_is_allowed(self):
        def city(population, specialists, worked_mask, workers):
            return {'runtime_id': 19, 'owner': 2, 'x': 31, 'y': 5, 'population': population,
                    'specialists': specialists, 'worked_mask': worked_mask, 'workers': workers}

        guarded = city(4, 5, 1041, None)
        trace.validate_workers({'turn': 818, 'bases': [city(7, 2, 33821, 5)]})
        trace.validate_workers({'turn': 819, 'bases': [guarded]})
        trace.validate_workers({'turn': 820, 'bases': [city(3, 0, 29, 3)]})
        for turn, bases in (
            (818, [guarded]), (820, [guarded]),
            (819, [guarded | {'workers': -1}]),
            (819, [guarded | {'workers': 0}]),
            (819, [guarded | {'worked_mask': 1040}]),
            (819, [guarded, guarded]),
            (819, [guarded, guarded | {'runtime_id': 20}]),
            (820, [city(3, 0, 29, None)]),
        ):
            with self.subTest(turn=turn, bases=bases), self.assertRaises(ValueError):
                trace.validate_workers({'turn': turn, 'bases': bases})

    def test_measured_click_links_reference_prior_stage_controls(self):
        rects = (trace.CARD_BOUNDS, trace.OK_BOUNDS, trace.AWARD_OK, [352, 158, 668, 636])
        stages = {stage: {'paint': [trace.row(element, element, bounds)]}
                  for (_, stage, element), bounds in zip(trace.LINKS, rects, strict=True)}
        links = trace.action_links(stages, trace.INPUTS)
        self.assertEqual([(link['index'], link['stage']) for link in links],
                         [(2426, trace.PICKER), (2427, trace.FOCUS), (2450, trace.AWARD), (2451, trace.CHOOSER)])
        wrong = deepcopy(trace.INPUTS)
        wrong[2]['point'] = [848, 445]
        with self.assertRaises(ValueError):
            trace.action_links(stages, wrong)

    def test_rejects_shared_and_symlink_roots_before_reading(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            shared = root / 'shared'
            shared.mkdir()
            shared.chmod(0o755)
            alias = root / 'alias'
            alias.symlink_to(shared, target_is_directory=True)
            for path in (shared, alias):
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'owner-only'):
                    trace.project(path)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '9a001a9cfa7d4e23ad1cc8df29cea92321af09fbcbd95979db52a12f21b001de')
        doc = json.loads(data)
        trace.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())

    def test_locations_keep_hive_city_and_both_actual_picker_routes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        clicks = [(row['checkpoint'], row['point']) for row in rows
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(trace.PICKER, [782, 445]), (trace.FOCUS, [561, 515]),
                                  (trace.AWARD, [512, 658]), (trace.CHOOSER, [510, 278])])
        city, = [row for row in rows if row['checkpoint'] == 'MY2919'
                 and row.get('actor') == {'kind': 'base', 'owner_slot': 2, 'native_slot': 19}]
        self.assertEqual((city['space'], city['point']), (MAP_TILE, [31, 5]))


if __name__ == '__main__':
    unittest.main()
