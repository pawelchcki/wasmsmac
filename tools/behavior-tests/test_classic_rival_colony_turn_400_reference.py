"""Verify stock original production follow-through and the exact fourth-century cadence."""

import unittest

from test_classic_rival_colony_turn_180_reference import cities
from test_classic_rival_colony_turn_370_reference import ContinuingReportCadence


class ClassicRivalColonyTurn400Tests(ContinuingReportCadence, unittest.TestCase):
    end_turn = 400
    file = 'RIVALMON.SAV'
    file_sha256 = '48bc45afe8b35abfeed762577e5c1a353a670aca948b79aab71261f425213fe0'
    expected_minerals = list(range(38,49))

    def test_observed_queue_and_actor_follow_through(self):
        phases = {key:{p['year']:p for p in points} for key,points in self.record['measured_rival_city_phases'].items()}
        distribution = phases['morgan_distribution']
        self.assertEqual([(distribution[y]['city']['project'],distribution[y]['city']['minerals']) for y in range(2498,2502)],
                         [(-34,131),(260,149),(-34,119),(-34,136)])
        solarfex = phases['morgan_solarfex']
        for year, project, minerals in ((2494,265,92),(2495,-3,1),(2500,6,21),(2501,256,25)):
            city = solarfex[year]['city']
            self.assertEqual((city['tile'],city['owner'],city['project'],city['minerals']),([44,56],4,project,minerals))
        self.assertFalse(any(u['prototype']==265 for u in solarfex[2494]['home_actors']))
        artillery, = [u for u in solarfex[2495]['home_actors'] if u['prototype']==265]
        self.assertEqual((artillery['tile'],artillery['owner'],artillery['home']),([44,56],4,37))
        great = phases['great_collective']
        self.assertEqual([(great[y]['city']['project'],great[y]['city']['minerals']) for y in (2492,2493)],
                         [(391,23),(393,5)])
        defender, = [u for u in great[2493]['home_actors'] if u['prototype']==391]
        self.assertEqual((defender['tile'],defender['owner'],defender['home']),([66,34],6,17))

    def test_rival_ownership_and_native_census_at_four_hundred(self):
        self.assertEqual(self.record['observed_city_ownership_changes'],[])
        self.assertEqual(self.record['original_informational_notices'],[])
        self.assertEqual(self.record['new_rival_sites'],[])
        for turn in self.turns.values():
            self.assertEqual((turn['all_factions'][1]['cities'],turn['all_factions'][1]['units']),([],[]))
            self.assertEqual(cities(turn)[(66,34)]['owner'],6)
        last = self.turns[2501]
        self.assertEqual(len(cities(last)),38)
        self.assertEqual(sum(len(x['units']) for x in last['all_factions'])+len(last['neutral_units']),165)
