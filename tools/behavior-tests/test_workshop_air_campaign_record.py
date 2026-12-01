from collections import Counter
import copy
from pathlib import Path
import unittest

from state_trace import workshop_air_campaign_record as record
from state_trace.original_route_locations import workshop_air_campaign_locations


OBSERVATION = (Path(__file__).parent / 'state_trace' / 'workshop-air-campaign-observations'
               / 'citizen-gaian-first-air-sortie.json')


class WorkshopAirCampaignRecordTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = record.read(OBSERVATION)

    def setUp(self):
        self.observation = copy.deepcopy(self.observed)

    def stage(self, identity):
        return next(stage for stage in self.observation['route'] if stage['id'] == identity)

    def world(self, identity):
        return self.observation['worlds'][self.stage(identity)['world']]

    def paint(self, stage, identity):
        return next(row for row in self.stage(stage)['paint'] if row['id'] == identity)

    def reject(self, error):
        with self.assertRaisesRegex(ValueError, error):
            record.validate(self.observation)

    def reject_sequence(self, error):
        route = {row['id']: self.observation['worlds'][row['world']] for row in self.observation['route']}
        with self.assertRaisesRegex(ValueError, error):
            record.validate_world_route(route)

    def test_asset_free_normalized_original(self):
        record.validate(self.observation)

    def test_missing_gallery_stage(self):
        self.observation['route'].remove(self.stage('gallery'))
        self.reject('stage census')

    def test_missing_inactive_university_slot(self):
        self.world('first-gaian-air-notice')['native']['players'].pop(2)
        self.reject('seven faction identities')

    def test_missing_rival_location(self):
        self.world('gallery')['entity_locations']['units'].pop(20)
        self.reject('actor location census')

    def test_bad_save_provenance(self):
        self.observation['source_save']['sha256'] = '0' * 64
        self.reject('Save Game receipt')

    def test_apply_requires_original_laser_component(self):
        self.stage('applied')['draft']['weapon_id'] = 4
        self.reject('Workshop component choice')

    def test_original_chassis_bounds(self):
        self.paint('chassis-choice', 'cell-1-0')['bounds'][1] += 1
        self.reject('Workshop, gallery or flight HUD')

    def test_focus_requires_actual_highlight(self):
        self.paint('production-focus', 'production-card')['selected'] = False
        self.reject('production card focus')

    def test_funding_does_not_spawn_aircraft(self):
        self.world('hurry-paid')['native']['units'].append(copy.deepcopy(record.AIRCRAFT))
        self.reject_sequence('pre-production actor')

    def test_forged_payment(self):
        self.observation['payment']['after_native_balances']['player:1'] += 1
        self.reject('payment or faction balances')

    def test_actual_first_air_notice(self):
        self.paint('first-gaian-air-notice', 'air-notice')['label'] = 'Gaians build the first aircraft on Planet'
        self.reject('Workshop, gallery or flight HUD')

    def test_native_first_turn(self):
        self.observation['ordinary_turn']['settled_year'] = 2523
        self.reject('ordinary turn receipt')

    def test_native_sortie_spent(self):
        record.unit(self.world('sortie-return'))['movement_spent'] = 3
        self.reject_sequence('aircraft identity, tile or spent movement')

    def test_sortie_cannot_move_a_second_actor(self):
        rival = next(actor for actor in self.world('sortie-east')['native']['units'] if actor['owner'] == 7)
        rival['movement_spent'] += 1
        self.reject_sequence('changed other world or actor state')

    def test_measured_fuel_and_displayed_home(self):
        for stage, key, label in [('sortie-return', 'fuel-value', '20/20'), ('sortie-east', 'home-base', 'GARDEN OF PARADISE')]:
            with self.subTest(stage=stage, key=key):
                field = self.paint(stage, key)
                original = field['label']
                field['label'] = label
                self.reject('Workshop, gallery or flight HUD')
                field['label'] = original

    def test_later_compacted_native_slot_and_home(self):
        self.observation['later_home']['actors'][0]['runtime_id'] = 55
        self.reject('later unique design home-base readback')


class WorkshopAirLocationTest(unittest.TestCase):
    def test_exact_fuel_paint_and_same_flight_actor_at_each_observed_site(self):
        rows = list(workshop_air_campaign_locations(Path(__file__).parent, ('rectangle', 'point')))
        self.assertEqual(Counter(row['kind'] for row in rows), {'point': 1166, 'rectangle': 49})
        self.assertEqual(len({(r['checkpoint_pointer'], r['pointer']) for r in rows}), 1215)
        phases = ('aircraft-present', 'sortie-east', 'sortie-return')
        fuel = [r for r in rows if r['label'] in ('20/20', '19/20', '18/20')]
        self.assertEqual([(r['checkpoint'], r['label'], r['bounds']) for r in fuel],
                         [(phase, value, [45, 712, 75, 721]) for phase, value in zip(phases, ('20/20', '19/20', '18/20'), strict=True)])
        sorties = [r for r in rows if r.get('actor', {}).get('native_slot') == 55 and r['label'] == 'Laser Penetrator']
        self.assertEqual([(r['checkpoint'], r['point']) for r in sorties], [
            ('first-gaian-air-notice', [19, 67]), ('gallery', [19, 67]),
            ('aircraft-present', [19, 67]), ('sortie-east', [21, 67]), ('sortie-return', [19, 67]),
        ])
        later, = [r for r in rows if r['checkpoint'] == 'MY2531-separate-home-readback']
        self.assertEqual((later['actor']['native_slot'], later['point'], later['fields']), (47, [19, 67], ['x', 'y']))


if __name__ == '__main__':
    unittest.main()
