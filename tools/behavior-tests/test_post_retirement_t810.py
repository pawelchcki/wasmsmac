"""Asset-free checks for the original T800–T810 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t810_extract as trace

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2911.json')


class OriginalT810Tests(unittest.TestCase):
    def test_restoration_requires_the_whole_original_tile(self):
        before = dict(zip(trace.TILE_COLUMNS, (28160, 0, 32, 97, 64, 1, 254, 1, 1, 0x20100402, 4194304),
                          strict=True))
        restored = before | {'items': 0x20108402}
        trace.validate_restoration(before, restored, restored.copy())
        for wrong in (
            restored | {'items': 0x20108422},
            restored | {'occupant_slot': 0},
            restored | {'visibility_mask': 0},
        ):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                trace.validate_restoration(before, wrong, restored)
        with self.assertRaises(ValueError):
            trace.validate_restoration(before, restored, restored | {'climate': 0})

    def test_neutral_window_requires_the_actual_slots_and_no_persistence(self):
        old = {'owner': 0, 'runtime_id': 105, 'prototype_name': 'Spore Launcher', 'x': 4, 'y': 6}
        sealurk = {'owner': 0, 'runtime_id': 168, 'prototype_name': 'Sealurk', 'x': 26, 'y': 6}
        locusts = sealurk | {'runtime_id': 169, 'prototype_name': 'Locusts of Chiron'}
        trace.validate_neutral_window([old], [old, sealurk, locusts], [old])
        for before, pending, after in (
            ([old], [old, sealurk], [old]),
            ([old], [old, sealurk, locusts], [old, locusts]),
            ([old, locusts], [old, sealurk, locusts], [old]),
            ([old], [old, sealurk, locusts | {'x': 24}], [old]),
        ):
            with self.assertRaises(ValueError):
                trace.validate_neutral_window(before, pending, after)

    def test_only_measured_inputs_have_control_links(self):
        stages = {
            trace.MENU: {'paint': [trace.row('cultivate-farm', 'CULTIVATE FARM (4 TURNS)', trace.FARM_BOUNDS)]},
            trace.NOTICE: {'paint': [trace.row('ok', 'OK', trace.OK_BOUNDS)]},
        }
        self.assertEqual([link['index'] for link in trace.action_links(stages, trace.INPUTS)], [2400, 2419])
        wrong = deepcopy(trace.INPUTS)
        wrong[2]['point'] = [315, 21]
        with self.assertRaises(ValueError):
            trace.action_links(stages, wrong)

    def test_shared_and_symlink_roots_fail_before_access(self):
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
        self.assertEqual(sha256(data).hexdigest(), 'cff36ab88645f0e899a150a200877f617543291a7ccb437ec0028470868c15fe')
        doc = json.loads(data)
        trace.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())

    def test_locations_follow_pending_neutrals_and_farm_route(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        clicks = [(row['checkpoint'], row['point']) for row in rows
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(trace.MENU, [315, 11]), (trace.NOTICE, [511, 432])])
        former_sites = {(row['space'], tuple(row['point']), row['home_base_id']) for row in rows
                        if row['checkpoint'] == trace.BIRTH and '/fungicidal_formers/' in row['pointer']}
        self.assertEqual(former_sites, {(MAP_TILE, (0, 32), 44), (MAP_TILE, (0, 38), 44)})
        new_neutrals = [(row['checkpoint'], row['actor']['native_slot']) for row in rows
                        if row.get('point') == [26, 6] and row.get('actor', {}).get('owner_slot') == 0]
        self.assertEqual(new_neutrals, [(trace.NOTICE, 168), (trace.NOTICE, 169)])


if __name__ == '__main__':
    unittest.main()
