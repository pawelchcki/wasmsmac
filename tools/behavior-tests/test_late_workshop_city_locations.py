"""Asset-free exact location checks for original late Workshop and city recordings."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace.original_route_locations import (
    FOLLOW_ON_DIRECTORY, MAP_TILE, VIEWPORT_SPACE, hovertank_title_location,
    post_retirement_campaign_locations, route_document,
)


ROOT = Path(__file__).parent
QUEUE_SITE_COUNTS = {2941: 26, 3001: 2, 3011: 8, 3021: 2, 3031: 2, 3091: 2, 3101: 2}


class LateWorkshopCityLocationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {}
        cls.rows = {}
        with TemporaryDirectory() as work:
            scratch = Path(work)
            (scratch / FOLLOW_ON_DIRECTORY).mkdir(parents=True)
            for year in QUEUE_SITE_COUNTS:
                source = FOLLOW_ON_DIRECTORY / f'citizen-gaian-my{year}.json'
                cls.docs[year] = route_document(ROOT / source, 'provenance')
                cls.rows[source.as_posix()] = []
                (scratch / source).symlink_to((ROOT / source).resolve())
            for row in post_retirement_campaign_locations(scratch, ('point', 'rectangle')):
                cls.rows[row['source']].append(row)

    def indexed(self, year):
        return self.rows[(FOLLOW_ON_DIRECTORY / f'citizen-gaian-my{year}.json').as_posix()]

    def test_exact_native_workshop_geometry_and_separate_painted_controls(self):
        actual = [r for r in self.indexed(3021) if r.get('geometry_source') == 'original-native-workshop']
        expected = {}
        for i, stage in enumerate(self.docs[3021]['route']):
            if 'workshop' not in stage:
                continue
            workshop = stage['workshop']
            stem = f'/route/{i}/workshop'
            geometry = [
                ('native_window/client_bounds', workshop['native_window']['client_bounds'], VIEWPORT_SPACE),
                ('native_window/local_surface', workshop['native_window']['local_surface'], 'original-element-local'),
                *((f'native_card_bounds/{name}', bounds, 'original-element-local')
                  for name, bounds in workshop['native_card_bounds'].items()),
                *((f'measured_controls/{name}/client_bounds', control['client_bounds'], VIEWPORT_SPACE)
                  for name, control in (workshop.get('measured_controls') or {}).items()),
            ]
            for path, bounds, space in geometry:
                expected[f'{stem}/{path}'] = (bounds, space, stage['id'], stage['source']['workshop_sha256'],
                                              stage['source']['frame_sha256'])
        self.assertEqual(len(actual), 116)
        self.assertEqual(Counter(r['pointer'] for r in actual), Counter(expected.keys()))
        self.assertEqual({r['pointer']: (r['bounds'], r['space'], r['checkpoint'], r['source_receipt_sha256'],
                                        r['viewport_sha256']) for r in actual}, expected)
        self.assertEqual(Counter(r['space'] for r in actual), {'original-element-local': 84, VIEWPORT_SPACE: 32})
        for row in actual:
            self.assertEqual(row.get('viewport_size'), [1024, 768] if row['space'] == VIEWPORT_SPACE else None)
        chassis, = [r for r in actual if r['pointer'] == '/route/3/workshop/measured_controls/chassis/client_bounds']
        paint, = [r for r in self.indexed(3021) if r['checkpoint'] == chassis['checkpoint']
                  and r['label'] == 'Chassis' and '/paint/' in r['pointer']]
        self.assertEqual((chassis['bounds'], paint['bounds']), ([246, 175, 345, 260], [243, 172, 348, 263]))

    def test_unnamed_project_sites_keep_city_name_and_exact_queue_receipt(self):
        for year, count in QUEUE_SITE_COUNTS.items():
            actual = [r for r in self.indexed(year) if '/project_readback/' in r['pointer']
                      and r.get('source_receipt_sha256')]
            expected = {}
            for i, stage in enumerate(self.docs[year]['route']):
                witness = stage.get('project_readback')
                if not witness:
                    continue
                for j, site in enumerate(witness['city_queues_and_names']):
                    if site['city_name'] not in ('Proletarian Knot', 'Resplendent Oak'):
                        continue
                    self.assertNotIn(str(-site['project']), witness['original_catalogue_labels'])
                    pointer = f'/route/{i}/project_readback/city_queues_and_names/{j}/tile'
                    expected[pointer] = (
                        site['city_name'], site['tile'], site['project'], site['minerals'],
                        {'kind': 'base', 'owner_slot': site['owner'], 'native_slot': site['base_slot']},
                        stage['source']['living-refinery-and-aerospace_sha256'], stage['id'],
                    )
            self.assertEqual(len(actual), count)
            self.assertEqual(Counter(r['pointer'] for r in actual), Counter(expected.keys()))
            self.assertEqual({r['pointer']: (r['label'], r['point'], r['production_project'], r['production_minerals'],
                                            r['actor'], r['source_receipt_sha256'], r['checkpoint'])
                              for r in actual}, expected)
            self.assertTrue(all(r['space'] == MAP_TILE and r['label'] == r['city_name']
                                and 'production_label_pointer' not in r and 'facility_id' not in r for r in actual))

    def test_original_terraform_separators_use_menu_receipt_and_never_add_clicks(self):
        for year in (3001, 3011):
            rows = self.indexed(year)
            actual = [r for r in rows if r['label'] == 'Terraform menu separator']
            expected = {}
            for i, stage in enumerate(self.docs[year]['route']):
                child = stage.get('terraform_menu', {}).get('child') or {}
                for j, entry in enumerate(child.get('rows', [])):
                    if entry.get('separator') is True:
                        expected[f'/route/{i}/terraform_menu/child/rows/{j}/bounds'] = (
                            entry['bounds'], stage['source']['mag-tube-menu_sha256'], stage['id'])
            self.assertEqual(len(actual), 12)
            self.assertEqual(Counter(r['pointer'] for r in actual), Counter(expected.keys()))
            self.assertEqual({r['pointer']: (r['bounds'], r['source_receipt_sha256'], r['checkpoint'])
                              for r in actual}, expected)
            self.assertTrue(all(r['kind'] == 'rectangle' and r['space'] == VIEWPORT_SPACE
                                and r['viewport_size'] == [1024, 768] for r in actual))
            self.assertTrue(set(expected).isdisjoint(r.get('control_pointer') for r in rows))

    def test_hovertank_title_glyph_requires_matching_original_receipt(self):
        path = '/audit/tank/workshop/chassis/ink'
        title, = [r for r in self.indexed(3021) if r['pointer'] == path]
        doc = self.docs[3021]
        stage = doc['route'][4]
        self.assertEqual((title['bounds'], title['label'], title['space'], title['checkpoint_pointer']),
                         ([481, 176, 543, 183], 'HOVERTANK', VIEWPORT_SPACE, '/route/4'))
        self.assertEqual((title['source_receipt_sha256'], title['viewport_sha256']),
                         (stage['source']['hover-option_sha256'], stage['source']['frame_sha256']))
        wrong = deepcopy(stage)
        wrong['source']['hover-option_sha256'] = '0' * 64
        self.assertEqual(list(hovertank_title_location(doc, wrong, {}, [1024, 768])), [])
