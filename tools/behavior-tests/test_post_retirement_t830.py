"""Asset-free checks for the original T820–T830 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t830_extract as trace

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2931.json')


class OriginalT830Tests(unittest.TestCase):
    def test_native_catalogue_checks_scope_and_invisible_entries(self):
        for identity, labels, slot, tile, idx, turns in (
            (trace.OAK_PICKER, trace.OAK_PICKER_LABELS, 45, [4, 38], 22, '26 turns'),
            (trace.CAPITAL_PICKER, trace.CAPITAL_PICKER_LABELS, 44, [0, 38], 19, '45 turns'),
        ):
            with self.subTest(identity=identity):
                options = [{'id': i, 'label': label, 'details': []} for i, label in enumerate(labels)]
                options[idx] = {'id': 29, 'label': 'Aerospace Complex', 'details': [turns, '+2 Morale:Air']}
                oak = identity == trace.OAK_PICKER
                geometry = None if oak else {
                    'card': [716, 393, 848, 498], 'title_extent': [723, 400, 838, 411], 'focused': True}
                picker = {'native_turn': 821, 'city_slot': slot, 'city_tile': tile, 'owner': 1,
                          'selected_index': 19, 'first_index': 0, 'visible': 20, 'native_options': options,
                          'orbital_and_aerospace_entries': [
                              {'index': idx, 'option': options[idx], 'visible': not oak, 'paint': geometry}]}
                trace.validate_picker(picker, identity)
                wrong = deepcopy(picker)
                wrong['native_options'].append({'id': 30, 'label': 'Orbital Power Transmitter', 'details': []})
                with self.assertRaises(ValueError):
                    trace.validate_picker(wrong, identity)
                wrong = deepcopy(picker)
                wrong['orbital_and_aerospace_entries'][0]['visible'] = oak
                with self.assertRaises(ValueError):
                    trace.validate_picker(wrong, identity)

    def test_click_links_use_measured_pre_input_stages(self):
        stages = {identity: {'paint': [trace.row(element, element, bounds)]}
                  for (_, identity, element), bounds in zip(
                      trace.LINKS, (trace.CANCEL_BOUNDS, trace.CANCEL_BOUNDS, trace.OK_BOUNDS, trace.OK_BOUNDS),
                      strict=True)}
        self.assertEqual([link['index'] for link in trace.action_links(stages, trace.INPUTS)], [2458, 2463, 2467, 2485])
        wrong = deepcopy(trace.INPUTS)
        next(a for a in wrong if a['index'] == 2467)['point'] = [511, 442]
        with self.assertRaises(ValueError):
            trace.action_links(stages, wrong)

    def test_refinery_schedule_has_distinct_sites_and_empty_samples(self):
        source = {'base_slot': 8, 'owner': 2, 'tile': [31, 1], 'project': -93, 'minerals': 146}
        later = source | {'base_slot': 30, 'tile': [17, 13], 'minerals': 170}
        self.assertEqual(trace.refinery_queues({'queues': [source]}), trace.REFINERY_SCHEDULE[1])
        self.assertEqual(trace.refinery_queues({'queues': [source | {'project': 179}]}), trace.REFINERY_SCHEDULE[3])
        self.assertEqual(trace.refinery_queues({'queues': [later]}), trace.REFINERY_SCHEDULE[-1])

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
        self.assertEqual(sha256(data).hexdigest(), '6b2f7f250afef2a28c16fe1eb3e095b27ac7eb454f2ac20cccacc7e1df485709')
        doc = json.loads(data)
        trace.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())

    def test_locations_keep_refinery_sites_and_original_notice_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        clicks = [(row['checkpoint'], row['point']) for row in rows
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(trace.OAK_PICKER, [665, 515]), (trace.CAPITAL_PICKER, [665, 515]),
                                  (trace.REFINERY, [511, 432]), (trace.RECESSION, [511, 432])])
        projects = [row for row in rows if row['label'] == 'The Living Refinery production']
        self.assertEqual([(row['checkpoint'], row['point'], row['project_location_slot'], row['production_minerals'])
                          for row in projects], [(trace.REFINERY, [31, 1], -1, 102), ('MY2931', [17, 13], -1, 170)])
        self.assertTrue(all(row['space'] == MAP_TILE and row['actor']['owner_slot'] == 2 for row in projects))


if __name__ == '__main__':
    unittest.main()
