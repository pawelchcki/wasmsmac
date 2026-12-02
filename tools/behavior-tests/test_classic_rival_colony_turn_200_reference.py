"""Verify original Classic turn-200 production and sampled rival city transfers."""

import unittest

from original_locations import MAP_TILE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn200Tests(CadenceSlice,unittest.TestCase):
    end_turn=200
    file='RIVALKOI.SAV'
    file_sha256='2994d39bdedec6c85641d5c17cede28ff4c1c276db27440dc9ba66265a869b5b'
    expected_minerals=list(range(30,41))
    first_actor=None

    def test_two_successive_owner_changes_at_the_holy_fire(self):
        tile=(24,44)
        for year,owner,population,project,minerals in ((2292,6,1,391,0),(2293,3,1,192,0),
                                                       (2294,6,2,391,0),(2301,6,2,391,21)):
            with self.subTest(year=year):
                city=cities(self.turns[year])[tile]
                self.assertEqual((city['name'],city['owner'],city['population'],city['project'],city['minerals']),
                                 ('The Holy Fire',owner,population,project,minerals))
        for year in (2292,2293):
            self.assertFalse(any(row['tile']==list(tile) for player in self.turns[year]['all_factions'] for row in player['units']))
        row,=(a for a in self.turns[2294]['all_factions'][5]['units'] if a['tile']==list(tile))
        self.assertEqual((row['prototype_name'],row['prototype'],row['home']),('Laser Infantry',390,10))

    def test_ironholm_owner_change_with_sampled_new_local_roster(self):
        tile=(7,61)
        for year,owner,pop,project,stock in ((2296,5,2,324,7),(2297,6,1,391,0),(2301,6,1,391,8)):
            c=cities(self.turns[year])[tile]
            self.assertEqual((c['name'],c['owner'],c['population'],c['project'],c['minerals']),
                             ('Ironholm',owner,pop,project,stock))
        actors=[unit for faction in self.turns[2297]['all_factions'] for unit in faction['units'] if unit['tile']==list(tile)]
        self.assertEqual(len(actors),8)
        self.assertEqual({(unit['owner'],unit['prototype']) for unit in actors},{(6,395)})
        rows=[row for row in campaign_locations(ROOT,('point',)) if row['case']==self.case and row['space']==MAP_TILE]
        for year,point,owner in ((2293,[24,44],3),(2294,[24,44],6),(2297,[7,61],6)):
            self.assertTrue(any(row['checkpoint']==f'MY{year}' and row['point']==point and row['actor']['kind']=='base' and
                                row['actor']['owner_slot']==owner for row in rows))
