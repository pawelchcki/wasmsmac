"""Asset-free tests for observed private campaign event differences."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import unittest

from state_trace import original_campaign_events as events
import test_original_campaign_grid as grid_fixtures


def entry(year, tiles=(), units=(), project=1, waiting=(), tech=(), target=-1, alive=True):
    bases = [dict(runtime_id=slot, owner=owner, x=x, y=y) for x, y, slot, owner in tiles]
    queues = [dict(tile=[b["x"], b["y"]], owner=b["owner"], project=project, waiting=list(waiting)) for b in bases]
    players = [dict(id=1, owned_tech_ids=list(tech), research_target=target, alive=alive)]
    return dict(year=year, state=dict(native=dict(bases=bases, units=list(units), players=players), queues=queues))


def compare(before, after, seen=(), actor_slots=False):
    return list(events.changes(before, after, ("campaign/prior.private.json", "campaign/current.private.json"),
                               set(seen), actor_slots))


class OriginalCampaignEventTests(unittest.TestCase):
    def test_city_events_use_tiles_when_slots_reorder_or_are_reused(self):
        before = entry(2101, tiles=[(0, 0, 1, 1), (2, 0, 2, 2)])
        after = entry(2102, tiles=[(4, 0, 1, 3), (2, 0, 8, 1)])
        rows = {row["event"]: row for row in compare(before, after)}
        self.assertEqual(set(rows), {"city-absent", "city-first-seen", "city-owner-changed"})
        self.assertEqual(rows["city-absent"]["after"]["pointer"], "/state/native/bases")
        self.assertIsNone(rows["city-absent"]["after"]["value"])
        self.assertEqual(rows["city-first-seen"]["tile"], [4, 0])
        change = rows["city-owner-changed"]
        self.assertEqual((change["tile"], change["space"]), ([2, 0], "original-map-tile"))
        self.assertEqual((change["before"]["value"]["owner"], change["after"]["value"]["owner"]), (2, 1))
        self.assertEqual(change["pointer"], "/state/native/bases/1")
        self.assertEqual(compare(before, entry(2102, tiles=[(0, 0, 7, 1), (2, 0, 8, 2)])), [])
        self.assertIn("city-reappeared", {row["event"] for row in compare(before, after, seen=[(4, 0)])})

    def test_queue_and_faction_fields_point_to_exact_observed_values(self):
        before = entry(2101, tiles=[(2, 0, 2, 2)], project=1, waiting=[2], tech=[7, 4], target=12)
        after = entry(2102, tiles=[(2, 0, 8, 2)], project=-1, waiting=[8, 2], tech=[9, 7], target=-1, alive=False)
        rows = {row["event"]: row for row in compare(before, after)}
        self.assertEqual(len(rows), 5)
        project = rows["city-project-changed"]
        self.assertEqual((project["pointer"], project["before"]["value"], project["after"]["value"]),
                         ("/state/queues/0/project", 1, -1))
        self.assertEqual(rows["city-waiting-changed"]["after"]["value"], [8, 2])
        tech = rows["faction-research-ownership-changed"]
        self.assertEqual((tech["pointer"], tech["added_technology_ids"], tech["removed_technology_ids"]),
                         ("/state/native/players/0/owned_tech_ids", [9], [4]))
        self.assertEqual(tech["after"]["value"], [9, 7])
        self.assertEqual(rows["faction-research-target-changed"]["after"]["value"], -1)
        self.assertIs(rows["faction-alive-changed"]["after"]["value"], False)
        reordered = deepcopy(before)
        reordered["year"] = 2102
        reordered["state"]["native"]["players"][0]["owned_tech_ids"].reverse()
        self.assertEqual(compare(before, reordered), [])

    def test_actor_slot_records_independent_observed_values_only_on_opt_in(self):
        before = entry(2101, units=[dict(runtime_id=4, owner=2, prototype_id=6, x=0, y=0)])
        after = entry(2102, units=[dict(runtime_id=4, owner=1, prototype_id=2, x=2, y=0)])
        self.assertEqual(compare(before, after), [])
        row, = compare(before, after, actor_slots=True)
        self.assertEqual((row["event"], row["identity_scope"], row["native_slot"]),
                         ("raw-actor-slot-change", "raw-slot-observation", 4))
        self.assertEqual(row["before"]["value"]["owner"], 2)
        self.assertEqual(row["after"]["value"]["owner"], 1)
        self.assertEqual(row["after"]["pointer"], "/state/native/units/0")
        self.assertNotIn("cause", row)

    def test_checkpoint_filters_a_verified_owner_only_synthetic_scope(self):
        fixture = grid_fixtures.OriginalCampaignGridTests("test_full_scope_summary_and_staggered_filter")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        first, second = fixture.turn(1), fixture.turn(2)
        for payload in (first, second):
            for player in payload["state"]["native"]["players"]:
                player["alive"] = True
        second["state"]["native"]["players"][2]["alive"] = False
        for payload in (first, second):
            fixture.write(f"my{payload['year']}.private.json", payload)
        output = StringIO()
        with redirect_stdout(output):
            status = events.main(["--root", str(fixture.root), "--checkpoint", "MY2102",
                                  "--event", "faction-alive-changed"])
        row = json.loads(output.getvalue())
        self.assertEqual(status, 0)
        self.assertEqual((row["year"], row["owner_slot"], row["source"], row["pointer"]),
                         (2102, 3, "campaign/my2102.private.json", "/state/native/players/2/alive"))
        _, first_rows = events.lookup(fixture.root, checkpoint=2101)
        self.assertEqual(first_rows, [])
        fixture.saved.write_bytes(b"synthetic mutated save")
        with self.assertRaisesRegex(ValueError, "Save Game bytes"):
            events.lookup(fixture.root, checkpoint=2102)
