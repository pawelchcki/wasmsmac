"""Asset-free checks for the original T860–T870 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t870_extract as trace


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2971.json')
ARCHIVE_SHA = '1139c0209c22ab512ad2a4213ecb072a4f3c7ad4ed227d3d45670d3fa4ecb9de'


class OriginalT870Tests(unittest.TestCase):
    def test_only_the_capital_project_changes_on_same_year_apply(self):
        before = {
            'native': {'turn': 866, 'bases': [
                {'owner': 1, 'runtime_id': 39, 'x': 0, 'y': 38, 'project_id': -69},
                {'owner': 2, 'runtime_id': 26, 'x': 17, 'y': 13, 'project_id': -20},
            ]},
            'queues': [{'owner': 1, 'base_slot': 39, 'tile': [0, 38], 'project': -69, 'minerals': 0}],
            'relationships': {'player:1': {'energy': 1223}},
        }
        after = deepcopy(before)
        after['native']['bases'][0]['project_id'] = after['queues'][0]['project'] = -67
        trace.sole_project_change(before, after)
        for group, key, value in (('queues', 'minerals', 1), ('bases', 'project_id', -69)):
            wrong = deepcopy(after)
            if group == 'bases':
                wrong['native'][group][0][key] = value
            else:
                wrong[group][0][key] = value
            with self.assertRaises(ValueError):
                trace.sole_project_change(before, wrong)
        wrong = deepcopy(after)
        wrong['relationships']['player:1']['energy'] = 1222
        with self.assertRaises(ValueError):
            trace.sole_project_change(before, wrong)

    def test_measured_clicks_reference_their_actual_pre_input_stages(self):
        bounds = ([183, 442, 838, 462], [514, 472, 838, 492], [311, 393, 443, 498],
                  [512, 505, 612, 525], trace.AWARD_OK, [276, 206, 507, 587])
        stages = {}
        for (_, stage, element), rect in zip(trace.LINKS, bounds, strict=True):
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, rect))
        for _, stage, element in trace.TURN_LINKS:
            stages[stage] = {'paint': [trace.row(element, element, [839, 579, 957, 589])]}
        bound = trace.action_links(stages, trace.INPUTS)
        self.assertEqual([link['index'] for link in bound],
                         sorted(set(trace.TURN_INDICES) - {2581} | {2572, 2573, 2578, 2579, 2585, 2586}))
        wrong = deepcopy(trace.INPUTS)
        next(a for a in wrong if a['index'] == 2578)['point'] = [443, 445]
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
        self.assertEqual(sha256(data).hexdigest(), ARCHIVE_SHA)
        document = json.loads(data)
        trace.validate(document)
        self.assertEqual(data, (json.dumps(document, indent=2) + '\n').encode())

    def test_locations_distinguish_installed_and_in_production(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        aerospace = [row for row in rows if row['space'] == MAP_TILE and row['label'].startswith('Aerospace Complex')]
        installed = [row for row in aerospace if row.get('facility_id') == 29]
        self.assertEqual([row['checkpoint'] for row in installed], [trace.COMPLETION, 'MY2966', trace.QUEUED,
                          'MY2967', trace.AWARD, *(f'MY{y}' for y in range(2968, 2972))])
        pending = [row for row in aerospace if row['checkpoint'] == trace.COMPLETION]
        self.assertEqual([(row['point'], row.get('production_project'), row.get('facility_id')) for row in pending],
                         [([0, 38], -29, None), ([0, 38], None, 29)])
        self.assertTrue(all(row['installed_facility_pointer'].endswith('/installed_facilities/5') for row in installed))
        orbital = [row for row in rows if row['label'] == 'Orbital Power Transmitter production']
        self.assertEqual([(row['point'], row['production_minerals']) for row in orbital],
                         [([0, 38], stock) for stock in (0, 1, 2, 2, 3, 4, 5)])
        self.assertTrue(all(row['production_label_pointer'] == '/audit/selected_original_entry/option/label'
                            for row in orbital))
        linked = [row for row in rows if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        yearly_clicks = [row for row in linked if row['label'] == 'TURN COMPLETE']
        self.assertEqual([(row['checkpoint'], row['point']) for row in yearly_clicks],
                         [(f'MY{y}', [890, 584]) for y in range(2961, 2971) if y != 2966])
        unbound, = [row for row in rows if row['checkpoint'] == 'input-2581']
        self.assertEqual(unbound['point'], [890, 584])
        self.assertNotIn('control_pointer', unbound)
        clicks = [(row['checkpoint'], row['point']) for row in linked if row['label'] != 'TURN COMPLETE']
        self.assertEqual(clicks, [(trace.COMPLETION, [510, 452]), (trace.PROCEED, [675, 482]),
                                  (trace.PICKER, [377, 445]), (trace.FOCUS, [561, 515]),
                                  (trace.AWARD, [512, 658]), (trace.CHOOSER, [390, 278])])


if __name__ == '__main__':
    unittest.main()
