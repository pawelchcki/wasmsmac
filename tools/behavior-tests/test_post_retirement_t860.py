"""Asset-free source-scope and validation checks for the original T860 extractor."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t860_extract as t860

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2961.json')


class OriginalT860Tests(unittest.TestCase):
    def test_exact_seal_census_rejects_malformed_entries(self):
        files = {name: {'sha256': 'a' * 64, 'bytes': 1} for name in sorted(t860.SOURCES)}
        files[t860.PROOF]['sha256'] = t860.PROOF_SHA
        files['session.private.json']['sha256'] = t860.SESSION_SHA
        self.assertEqual(len(files), 49)
        self.assertEqual(t860.manifest_files({'files': files}), files)
        with self.assertRaisesRegex(ValueError, 'inventory'):
            t860.manifest_files({'files': {**files, '../TRACE860.SAV': files['TRACE860.SAV']}})
        with self.assertRaisesRegex(ValueError, 'inventory'):
            t860.manifest_files({'files': {**files, 'TRACE860.SAV': {'sha256': 'a' * 64, 'bytes': True}}})
        with self.assertRaisesRegex(ValueError, 'pin'):
            t860.manifest_files({'files': {**files, t860.PROOF: {'sha256': 'b' * 64, 'bytes': 1}}})

    def test_rejects_shared_or_symlink_input_roots(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
            path = Path(temp)
            shared = path / 'shared'
            shared.mkdir(mode=0o755)
            shared.chmod(0o755)
            alias = path / 'alias'
            alias.symlink_to(shared, target_is_directory=True)
            for root in (shared, alias):
                with self.assertRaisesRegex(ValueError, 'owner-only'):
                    t860.project(root)

    def test_turn_links_need_issued_same_year_clicks_inside_paint(self):
        stages = {f'MY{year}': {'paint': [t860.row('turn-complete', 'TURN COMPLETE', [839, 579, 957, 589])]}
                  for year in t860.YEARS}
        self.assertEqual(t860.journal_actions({'original_actions': [{'action': 'key', 'key': 'Enter'}]}), [])
        self.assertEqual(t860.action_links(stages, []), [])
        journal = [{'action': 'turn-complete', 'point': [890, 584], 'index': i + 10, 'year': year}
                   for i, year in enumerate(t860.YEARS[:-1])]
        actions = t860.journal_actions({'original_actions': journal})
        self.assertEqual(t860.action_links(stages, actions), [
            {'index': action['index'], 'stage': f"MY{action['native_year']}", 'element': 'turn-complete'}
            for action in actions])
        self.assertEqual(t860.journal_actions({'original_actions': journal[:-1]}), [])
        for field, value in (('native_year', 2954), ('point', [957, 584]), ('index', 11), ('action', 'key')):
            bad = deepcopy(actions)
            bad[2][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                t860.action_links(stages, bad)

    def test_project_identity_facilities_and_annual_stock_are_separate(self):
        queues = [
            {'city_name': name, 'base_slot': slot, 'owner': owner, 'tile': tile,
             'project': project, 'minerals': stock, 'installed_facilities': facilities, 'waiting': []}
            for name, slot, owner, tile, project, stock, facilities in (
                ('Proletarian Knot', 7, 2, [31, 1], -33, 37, None),
                ('Society Grid', 26, 2, [17, 13], -5, 25, None),
                ('Children of Earth', 39, 1, [0, 38], -29, 49, [1, 3, 4, 6, 7]),
                ('Resplendent Oak', 40, 1, [4, 38], 67, 4, [3, 6, 24]),
            )
        ]
        readback = {'original_catalogue_labels': t860.PROJECT_LABELS, 'project_id': 93,
                    'project_location_slot': 26, 'city_queues_and_names': queues}
        world = {'queues': [t860.queue_fields(q) for q in queues]}
        t860.validate_project(readback, world, 2951)
        with self.assertRaisesRegex(ValueError, 'Aerospace'):
            t860.validate_project(readback, world, 2952)
        with self.assertRaisesRegex(ValueError, 'named project'):
            t860.validate_project({**readback, 'project_location_slot': 39}, world, 2951)
        queues[2]['installed_facilities'].append(29)
        with self.assertRaisesRegex(ValueError, 'facilities'):
            t860.validate_project(readback, world, 2951)
        # The counted location and native design census are defined independently.
        self.assertEqual(t860.COUNTS[-1], 211)
        self.assertEqual(t860.ORDER[-1], t860.FINAL)

    def test_normalized_validator_rejects_bad_envelope_and_missing_worlds(self):
        scope = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': t860.COORDINATES,
                 'provenance': t860.PROVENANCE, 'route': [], 'worlds': {}, 'original_inputs': [],
                 'input_control_links': [], 'save_receipts': [], 'research_source': {}}
        with self.assertRaisesRegex(ValueError, 'scope'):
            t860.validate({**scope, 'viewport': [800, 600]})
        with self.assertRaisesRegex(ValueError, 'inventory'):
            t860.validate(scope)
        with self.assertRaisesRegex(ValueError, 'inventory'):
            t860.validate({**scope, 'route': [{'id': key, 'world': 'missing'} for key in t860.ORDER]})

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(),
                         '36f3590fd15215fc2262e51e78b5e16a9a275db27dbcf461caf378e8f7b9988a')
        doc = json.loads(data)
        t860.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())

    def test_locations_keep_ten_issued_inputs_and_named_production(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        clicks = [(row['checkpoint'], row['point']) for row in rows
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(f'MY{year}', [890, 584]) for year in range(2951, 2961)])
        projects = [row for row in rows if row['space'] == MAP_TILE and row['label'] == 'Aerospace Complex production']
        yearly = [row for row in projects if row['checkpoint'] in {f'MY{year}' for year in t860.YEARS}]
        self.assertEqual([(row['point'], row['production_minerals']) for row in yearly],
                         [([0, 38], stock) for stock in range(49, 60)])
