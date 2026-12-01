"""Asset-free tests for observed private campaign event differences."""

from contextlib import redirect_stderr, redirect_stdout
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


def compare(before, after, seen=(), actor_slots=False, design_slots=False):
    return list(events.changes(before, after, ("campaign/prior.private.json", "campaign/current.private.json"),
                               set(seen), actor_slots, design_slots))


def design(slot, **overrides):
    return dict(slot=slot, name="Design", chassis=0, weapon=1, armor=1, reactor=1, capacity=0,
                cost=2, abilities=0, obsolete=0, flags=3, prototyped=True) | overrides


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

    def test_research_progress_query_includes_ai_with_exact_original_counters(self):
        fixture = grid_fixtures.OriginalCampaignGridTests("test_full_scope_summary_and_staggered_filter")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        first, second = fixture.turn(1), fixture.turn(2)
        for payload in (first, second):
            for player in payload["state"]["native"]["players"]:
                player.update(alive=True, research_accumulated=50)
        second["state"]["native"]["players"][0]["research_accumulated"] = 56
        second["state"]["native"]["players"][1].update(research_accumulated=0, research_target=63)
        second["research_changes"]["2"]["target_after"] = 63
        for payload in (first, second):
            fixture.write(f"my{payload['year']}.private.json", payload)

        _, standard = events.lookup(fixture.root, checkpoint=2102)
        self.assertEqual([row["event"] for row in standard], ["faction-research-target-changed"])
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(events.main(["--root", str(fixture.root), "--checkpoint", "MY2102",
                                          "--event", events.RESEARCH_PROGRESS_EVENT]), 0)
        human, ai = map(json.loads, output.getvalue().splitlines())
        self.assertEqual((human["owner_slot"], human["is_human"], human["after"]["value"]), (1, True, 56))
        self.assertEqual((ai["owner_slot"], ai["is_human"], ai["target_before"], ai["target_after"]), (2, False, 0, 63))
        self.assertEqual(ai["before"], {
            "source": "campaign/my2101.private.json", "pointer": "/state/native/players/1/research_accumulated",
            "value": 50,
        })
        self.assertEqual(ai["after"], {
            "source": "campaign/my2102.private.json", "pointer": "/state/native/players/1/research_accumulated",
            "value": 0,
        })
        self.assertNotIn("cause", ai)

    def test_design_change_keeps_independent_source_rows_and_changed_fields(self):
        before, after = entry(2101), entry(2102)
        old = design(272)
        new = design(272, name="Revised Design", armor=2, obsolete=1, flags=1, prototyped=False)
        global_template = design(0)
        before["state"]["prototype_registry"] = [old, global_template]
        after["state"]["prototype_registry"] = [global_template, new]
        self.assertEqual(compare(before, after), [])
        row, = compare(before, after, design_slots=True)
        self.assertEqual((row["event"], row["native_slot"], row["owner_slot"], row["change"], row["identity_scope"]),
                         (events.DESIGN_EVENT, 272, 4, "changed", "raw-slot-observation"))
        self.assertEqual(row["changed_fields"], ["armor", "flags", "name", "obsolete", "prototyped"])
        self.assertEqual(row["recipe_changed_fields"], ["armor"])
        self.assertEqual(row["status_changed_fields"], ["flags", "obsolete", "prototyped"])
        self.assertEqual(row["before"], {
            "source": "campaign/prior.private.json", "pointer": "/state/prototype_registry/0", "value": old,
        })
        self.assertEqual(row["after"], {
            "source": "campaign/current.private.json", "pointer": "/state/prototype_registry/1", "value": new,
        })
        self.assertEqual((row["source"], row["pointer"]), (row["after"]["source"], row["after"]["pointer"]))
        self.assertTrue({"tile", "space", "cause"}.isdisjoint(row))

    def test_design_presence_changes_include_global_and_last_faction_blocks(self):
        before, after = entry(2101), entry(2102)
        before["state"]["prototype_registry"] = [design(511)]
        after["state"]["prototype_registry"] = [design(63)]
        appeared, disappeared = compare(before, after, design_slots=True)
        self.assertEqual((appeared["native_slot"], appeared["owner_slot"], appeared["change"]), (63, 0, "appeared"))
        self.assertEqual((disappeared["native_slot"], disappeared["owner_slot"], disappeared["change"]),
                         (511, 7, "disappeared"))
        for row, absent, present in ((appeared, "before", "after"), (disappeared, "after", "before")):
            self.assertEqual(row[absent]["pointer"], "/state/prototype_registry")
            self.assertIsNone(row[absent]["value"])
            self.assertEqual(row[present]["pointer"], "/state/prototype_registry/0")
            self.assertEqual(row[present]["value"]["slot"], row["native_slot"])

    def test_design_cli_opt_in_and_missing_registry_reject_requested_scope(self):
        fixture = grid_fixtures.OriginalCampaignGridTests("test_full_scope_summary_and_staggered_filter")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        first, second = fixture.turn(1), fixture.turn(2)
        for payload, designs in ((first, []), (second, [design(64)])):
            for player in payload["state"]["native"]["players"]:
                player["alive"] = True
            payload["state"]["prototype_registry"] = designs
            fixture.write(f"my{payload['year']}.private.json", payload)
        args = ["--root", str(fixture.root), "--checkpoint", "MY2102"]

        def invoke(flags):
            output = StringIO()
            with redirect_stdout(output):
                self.assertEqual(events.main([*args, *flags]), 0)
            return output.getvalue()

        self.assertEqual(invoke([]), "")
        explicit = invoke(["--include-design-slots"])
        self.assertEqual(invoke(["--event", events.DESIGN_EVENT]), explicit)
        appeared = json.loads(explicit)
        self.assertEqual((appeared["source"], appeared["pointer"], appeared["owner_slot"]),
                         ("campaign/my2102.private.json", "/state/prototype_registry/0", 1))
        del first["state"]["prototype_registry"]
        fixture.write("my2101.private.json", first)
        error = StringIO()
        with redirect_stderr(error), self.assertRaises(SystemExit) as failure:
            events.main([*args, "--event", events.DESIGN_EVENT])
        self.assertEqual(failure.exception.code, 1)
        self.assertIn("prototype_registry", error.getvalue())
        with self.assertRaisesRegex((ValueError, KeyError), "prototype_registry"):
            events.lookup(fixture.root, checkpoint=2101, design_slots=True)

    def test_malformed_registry_never_becomes_an_empty_snapshot(self):
        before, after = entry(2101), entry(2102)
        before["state"]["prototype_registry"] = []
        self.assertEqual(compare(before, after), [])
        with self.assertRaisesRegex(ValueError, "prototype_registry: campaign/current.private.json"):
            compare(before, after, design_slots=True)
        for bad in (None, {}, [design(True)], [design(512)], [design(64), design(64)]):
            after["state"]["prototype_registry"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(before, after, design_slots=True)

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
