"""Asset-free tests for installed facility points and distinct queue witnesses."""

from pathlib import Path
import unittest

from compare import read_json
from state_trace.original_route_locations import MAP_TILE, project_readback_locations


ROOT = Path(__file__).parent
STAGE = ('route', 3)
CITY = '/route/3/project_readback/city_queues_and_names/0'
ACTOR = {'kind': 'base', 'owner_slot': 1, 'native_slot': 39}
META = {'checkpoint': 'completion-pending'}


class NativeFacilityLocationTests(unittest.TestCase):
    def readback(self, facilities):
        return {'project_id': 93, 'project_location_slot': 26,
                'original_catalogue_labels': {'29': 'Aerospace Complex', '93': 'The Living Refinery'},
                'city_queues_and_names': [
                    {'city_name': 'Children of Earth', 'base_slot': 39, 'owner': 1, 'tile': [0, 38],
                     'project': -29, 'minerals': 60, 'installed_facilities': facilities},
                    {'city_name': 'Society Grid', 'base_slot': 26, 'owner': 2, 'tile': [17, 13],
                     'project': -5, 'minerals': 16, 'installed_facilities': None},
                ]}

    def test_pending_completion_keeps_queue_and_installed_facility_distinct(self):
        before = list(project_readback_locations(self.readback([1, 3, 4, 6, 7]), STAGE, META))
        pending = list(project_readback_locations(self.readback([1, 3, 4, 6, 7, 29]), STAGE, META))
        self.assertEqual(pending[:2], before)
        self.assertEqual(before[0], {
            **META, 'pointer': f'{CITY}/tile', 'kind': 'point', 'space': MAP_TILE,
            'label': 'Aerospace Complex production', 'point': [0, 38], 'city_name': 'Children of Earth',
            'production_project': -29, 'production_minerals': 60, 'actor': ACTOR,
        })
        self.assertEqual(before[1]['label'], 'The Living Refinery')
        self.assertEqual(pending[2:], [{
            **META, 'pointer': f'{CITY}/tile', 'kind': 'point', 'space': MAP_TILE,
            'label': 'Aerospace Complex', 'point': [0, 38], 'city_name': 'Children of Earth',
            'facility_id': 29, 'installed': True, 'installed_facility_pointer': f'{CITY}/installed_facilities/5',
            'actor': ACTOR,
        }])
        self.assertEqual(len({(r['pointer'], r.get('installed_facility_pointer')) for r in pending}), len(pending))

    def test_no_invented_label_or_facility_absence(self):
        for facilities in (None, [], [1], [29, 29]):
            rows = list(project_readback_locations(self.readback(facilities), STAGE, META))
            self.assertEqual(len(rows), 2)
            self.assertTrue(all('installed_facility_pointer' not in row for row in rows))
        readback = self.readback([29])
        readback['original_catalogue_labels']['5'] = 'aerospace complex'
        self.assertEqual(len(list(project_readback_locations(readback, STAGE, META))), 2)

    def test_named_installed_facility_does_not_require_a_named_active_queue(self):
        readback = self.readback([29])
        readback['city_queues_and_names'][0]['project'] = -5
        rows = list(project_readback_locations(readback, STAGE, META))
        self.assertEqual([row['label'] for row in rows], ['The Living Refinery', 'Aerospace Complex'])

    def test_original_t860_has_aerospace_production_only(self):
        archive = ROOT / 'state_trace/post-retirement-campaign-observations/citizen-gaian-my2961.json'
        doc = read_json(archive)
        rows = [entry for i, stage in enumerate(doc['route']) if 'project_readback' in stage
                for entry in project_readback_locations(stage['project_readback'], ('route', i),
                                                        {'checkpoint': stage['id']})]
        aerospace = [row for row in rows if row['label'].startswith('Aerospace Complex')]
        self.assertEqual([(row['label'], row['production_minerals']) for row in aerospace],
                         [('Aerospace Complex production', stock) for stock in range(49, 60)])
        self.assertFalse(any(row.get('facility_id') == 29 for row in rows))
