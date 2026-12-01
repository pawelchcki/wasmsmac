from collections import Counter
import copy
from pathlib import Path
import unittest

from state_trace import sunspot_campaign_record as record
from state_trace.original_route_locations import sunspot_campaign_locations


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'sunspot-campaign-observations'
               / 'citizen-gaian-sunspot-commlink.json')


class SunspotCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def point(self, identity):
        return next(row for row in self.observation['route'] if row['id'] == identity)

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_missing_blocked_repeat(self):
        self.observation['route'].remove(self.point('affected-second-hail'))
        self.reject('Sunspot stage census')

    def test_missing_eliminated_faction_record(self):
        world = self.observation['worlds'][self.point('restored-greeting')['world']]
        world['native']['players'].pop(2)
        self.reject('seven faction identities')

    def test_blocked_contact_never_starts_session(self):
        self.point('affected-first-hail')['original_ui']['session'] = 1
        self.reject('Commlink session or notice modality')

    def test_restored_greeting_starts_session(self):
        self.point('restored-greeting')['original_ui']['session'] = 0
        self.reject('Commlink session or notice modality')

    def test_original_decline_visual_focus(self):
        options = [row for row in self.point('restored-assistance-request')['paint'] if row['role'] == 'choice']
        options[0]['selected'], options[1]['selected'] = False, True
        self.reject('dialogue choices or focus')

    def test_original_diplomatic_target(self):
        target = next(row for row in self.point('restored-assistance-request')['paint'] if row['id'] == 'request-target')
        target['label'] = 'SANTIAGO'
        self.reject('restored request target')

    def test_recognized_row_geometry(self):
        self.point('restored-list')['paint'][0]['bounds'][0] = 900
        self.reject('shared Commlink row geometry')

    def test_actual_same_target_click(self):
        self.observation['original_inputs'][7]['point'][1] = 462
        self.reject('Commlink click timing')

    def test_native_restoration_date(self):
        self.point('restoration-notice')['native_turn'] = 396
        self.reject('stage clock or source census')

    def test_original_notice_control(self):
        self.point('restoration-notice')['paint'][-1]['bounds'][1] += 1
        self.reject('notice title or acknowledgment')

    def test_original_restored_world_after_decline(self):
        world = self.observation['worlds'][self.point('restored-call-closed')['world']]
        world['relationships']['player:7']['status'][1] = record.ORIGINAL_STATUS_BEFORE
        with self.assertRaisesRegex(ValueError, 'refused assistance native bilateral status'):
            record.verify_phase_worlds(self.observation['route'], self.observation['worlds'])

    def test_original_blocked_native_positions_unchanged(self):
        point = self.point('affected-second-hail')
        original = self.observation['worlds'][point['world']]
        changed = copy.deepcopy(original)
        changed['native']['units'][0]['x'] += 2
        point['world'] = record.world_hash(changed)
        self.observation['worlds'][point['world']] = changed
        with self.assertRaisesRegex(ValueError, 'affected clicks changed native world'):
            record.verify_phase_worlds(self.observation['route'], self.observation['worlds'])

    def test_save_provenance(self):
        self.observation['source_saves'][0]['sha256'] = 'a' * 64
        self.reject('Sunspot Save Games differ')


class SunspotCampaignLocationTest(unittest.TestCase):
    def test_notice_geometry_and_same_original_contact_row(self):
        rows = list(sunspot_campaign_locations(Path(__file__).parent, ('rectangle', 'point')))
        self.assertEqual(Counter(row['kind'] for row in rows), {'point': 1096, 'rectangle': 36})
        self.assertEqual(len({(r['checkpoint_pointer'], r['pointer']) for r in rows}), 1132)
        notices = [r for r in rows if r['label'] == 'OK' and r['checkpoint'].endswith('-notice')]
        self.assertEqual([(r['checkpoint'], r['bounds'], r['viewport_size']) for r in notices],
                         [('disruption-notice', [182, 422, 840, 442], [1024, 768]),
                          ('restoration-notice', [182, 422, 840, 442], [1024, 768])])
        lal = [r for r in rows if r['label'] == '5. LAL' and r['checkpoint'] in ('affected-first-hail', 'restored-list')]
        self.assertEqual([(r['checkpoint'], r['bounds']) for r in lal],
                         [('affected-first-hail', [897, 441, 980, 448]), ('restored-list', [897, 441, 980, 448])])
        self.assertNotEqual(lal[0]['viewport_sha256'], lal[1]['viewport_sha256'])


if __name__ == '__main__':
    unittest.main()
