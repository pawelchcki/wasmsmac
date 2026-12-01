"""Asset-free checks for the original T840–T850 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t850_extract as trace

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2951.json')


class OriginalT850Tests(unittest.TestCase):
    def test_energy_comparison_uses_tile_owner_and_each_pending_value(self):
        sites = [(0, 38), (4, 38), *((2 * i % 40, 4 + 2 * (i // 20)) for i in range(39))]
        settled = [14, *([4] * 40)]
        early = [n - 1 if i < 2 else n + 1 if 2 <= i < 7 else n for i, n in enumerate(settled)]
        later = [n + 9 if i < 24 else n + 23 if i == 24 else n - 1 if i < 38 else n
                 for i, n in enumerate(settled)]

        def rows(values):
            return [{'tile': list(tile), 'owner': 1 if i < 2 else 2, 'intake': {'energy': value}}
                    for i, (tile, value) in enumerate(zip(sites, values, strict=True))]

        differences = trace.abatement_energy(rows(early), rows(early)[::-1], rows(settled), rows(later))
        self.assertEqual(len(differences), 7)
        wrong = rows(early)
        wrong[0]['intake']['energy'] += 1
        wrong[1]['intake']['energy'] -= 1
        with self.assertRaises(ValueError):
            trace.abatement_energy(rows(early), wrong, rows(settled), rows(later))
        wrong = rows(later)
        wrong[2]['owner'] = 1
        with self.assertRaises(ValueError):
            trace.abatement_energy(rows(early), rows(early), rows(settled), wrong)

    def test_only_three_actual_clicks_link_to_measured_controls(self):
        states = {stage: {'paint': [trace.row(element, element, bounds)]}
                  for (_, stage, element), bounds in zip(
                      trace.LINKS, (trace.AWARD_OK, [352, 158, 668, 636], trace.DUST_OK), strict=True)}
        self.assertEqual([link['index'] for link in trace.action_links(states, trace.INPUTS)], [2525, 2526, 2536])
        wrong = deepcopy(trace.INPUTS)
        wrong[-1]['point'] = [511, 442]
        with self.assertRaises(ValueError):
            trace.action_links(states, wrong)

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
        self.assertEqual(sha256(data).hexdigest(), '55bc43e0f42fd534173044b83d1c78bdf6c5f4c73399a7c3d637a84865570ffe')
        doc = json.loads(data)
        trace.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())

    def test_locations_keep_every_city_intake_and_actual_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        clicks = [(row['checkpoint'], row['point']) for row in rows
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(trace.AWARD, [512, 658]), (trace.CHOOSER, [510, 278]),
                                  (trace.ABATED, [511, 432])])
        intake = [row for row in rows if '/dust_cloud/city_stored_intakes/' in row['pointer']]
        self.assertEqual(len(intake), 574)
        self.assertTrue(all(row['space'] == MAP_TILE for row in intake))
        self.assertEqual([sum(row['intake']['energy'] for row in intake if row['checkpoint'] == stage)
                          for stage in ('MY2949', trace.ABATED, 'MY2950', 'MY2951')], [177, 177, 174, 400])


if __name__ == '__main__':
    unittest.main()
