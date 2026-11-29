"""Verify original Classic compact Workshop tooltip geometry and lifecycle offline."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASES = UI / "cases/classic-workshop-compact-tooltips.json"
RECORD = UI / "observations/smac-gog-classic-workshop-compact-tooltips.json"
SOURCE_CASES = UI / "cases/classic-conquer-save-resume.json"
SOURCE_RECORD = UI / "observations/smac-gog-classic-conquer-save-resume.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"


class ClassicWorkshopCompactTooltipsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.original, = validate_observations(cls.record, cls.suite).values()
        cls.trace = {row["id"]: row for row in cls.original["trace"]}
        cls.source, = validate_observations(read_json(SOURCE_RECORD), read_json(SOURCE_CASES)).values()

    def elements(self, stage):
        return {item["id"]: item for item in self.trace[stage]["locations"]["elements"]}

    def test_fresh_classic_source_and_all_faction_world_guards(self):
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(self.record["reference"]["executable_sha256"], CLASSIC)
        self.assertEqual(self.record["reference"]["contract"], "ui.classic_workshop_compact_tooltips.v1")
        self.assertEqual((self.original["space"], self.original["size"]), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.original["source"], {
            "case": "classic-conquer-rover-fresh-save-resume", "executable_sha256": CLASSIC,
            "launch_checkpoints": 7, "save_checkpoints": 5, "bytes_preserved": True,
        })
        self.assertEqual([row["id"] for row in self.original["prefix"]],
                         ["title", "load-focused", "load-selected"])
        steps = self.suite["cases"][0]["input"]["steps"]
        self.assertEqual(list(self.trace), [step["id"] for step in steps])
        world = self.source["trace"][4]["world"]
        self.assertEqual((len(world["bases"]), len(world["units"]), len(world["players"])), (6, 9, 7))
        bunker = world["bases"][3]
        self.assertEqual((bunker["name"], bunker["project"], bunker["minerals"], bunker["waiting_count"]),
                         ("Bunker 118", 2, 0, 0))
        self.assertEqual([row["world"] for row in self.trace.values()], [world] * len(steps))

    def test_root_components_have_bounded_tooltip_absence(self):
        for stage, identity, bounds in (
            ("hover-chassis", "chassis", [131, 4, 236, 95]),
            ("hover-weapon", "weapon", [131, 98, 236, 189]),
            ("hover-shielding", "armor", [131, 192, 236, 283]),
            ("hover-draft-weapon", "weapon", [131, 98, 236, 189]),
        ):
            hover = self.trace[stage]["hover"]
            self.assertEqual((hover["samples"], hover["tooltip_visible"], hover["stable_markers"]),
                             (7, False, ["title", "status"]))
            target, = self.elements(stage).values()
            self.assertEqual((target["source_id"], target["bounds"], target["measurement"]),
                             (identity, bounds, "baseline-painted-target"))

    def test_action_tooltips_replace_and_clear_in_original_viewport(self):
        for stage, target, text, frame, glyphs, overlap, focus in (
            ("hover-apply", "apply", "APPLY: APPLY CHANGES BUT DO NOT EXIT SCREEN.",
             [57, 307, 310, 321], [60, 310, 304, 320], [], [131, 321, 236, 341]),
            ("move-apply-to-done", "done", "ACCEPT THIS UNIT DESIGN",
             [119, 333, 247, 347], [122, 336, 244, 346], ["apply"], [136, 347, 236, 367]),
            ("move-done-to-cancel", "cancel", "CANCEL UNIT DESIGN",
             [561, 333, 669, 347], [565, 336, 666, 346], ["retire"], [563, 347, 667, 367]),
            ("hover-draft-cancel", "cancel", "CANCEL UNIT DESIGN",
             [561, 333, 669, 347], [565, 336, 666, 346], ["retire"], [563, 347, 667, 367]),
        ):
            elements = self.elements(stage)
            tip, line, highlight = (elements[key] for key in ("tooltip", "tooltip-line-1", "hover-highlight"))
            self.assertTrue(self.trace[stage]["hover"]["tooltip_visible"])
            self.assertEqual((tip["target"], tip["label"], tip["bounds"], tip["overlaps"]),
                             (target, text, frame, overlap))
            self.assertEqual((line["parent"], line["bounds"]), ("tooltip", glyphs))
            self.assertEqual((highlight["bounds"], highlight["selected"]), (focus, True))

        leave = self.trace["leave-action-controls"]
        self.assertEqual(leave["pointer_viewport_point"], [780, 370])
        self.assertFalse(leave["hover"]["tooltip_visible"])
        self.assertEqual(self.elements("leave-action-controls"), {})

    def test_labeled_and_unlabeled_picker_cells_highlight_without_popup(self):
        initial = [item for item in self.elements("weapon-picker").values()
                   if item["role"] == "option" and item["parent"] == "body"]
        self.assertEqual(len(initial), 20)
        self.assertEqual([item["label"] for item in initial if item["available"]],
                         ["HAND WEAPONS", "LASER", "PARTICLE IMPACTOR", "COLONY MODULE"])
        for stage, identity, label, bounds in (
            ("hover-laser", "weapon-0-1", "LASER", [240, 5, 343, 94]),
            ("hover-unlabeled", "weapon-1-3", None, [456, 99, 559, 188]),
            ("hover-colony", "weapon-2-4", "COLONY MODULE", [564, 193, 667, 282]),
        ):
            state = self.trace[stage]["hover"]
            self.assertEqual((state["highlighted_cell"], state["tooltip_visible"]), (identity, False))
            target, fill = (self.elements(stage)[key] for key in ("hover-target", "weapon-hover-fill"))
            self.assertEqual((target["source_id"], target["label"], target["available"]),
                             (identity, label, label is not None))
            self.assertEqual((fill["parent"], fill["bounds"], fill["highlighted"]), ("hover-target", bounds, True))

    def test_in_place_cancel_dismisses_tooltip_and_reopen_restores_scout(self):
        colony = self.trace["select-colony"]["locations"]
        self.assertEqual((colony["draft"]["name"], colony["draft"]["cost_minerals"], colony["selected_roster"]),
                         ("COLONY POD", 27, "* SCOUT"))
        start, returned = (self.trace[stage] for stage in ("hover-draft-cancel", "cancel-at-pointer"))
        self.assertEqual(start["pointer_viewport_point"], [617, 358])
        self.assertEqual(returned["pointer_viewport_point"], start["pointer_viewport_point"])
        self.assertEqual(returned["hover"], {
            "samples": 7, "tooltip_visible": False, "stable_markers": ["city-name", "project-name"],
            "baseline_checkpoint": "production-open",
            "chooser": {"selected_index": 0, "project": "SCOUT PATROL", "turns": 9},
        })
        self.assertEqual(self.elements("cancel-at-pointer")["workshop"]["bounds"], [297, 332, 397, 351])
        self.assertEqual(self.trace["workshop-reopen"]["locations"], self.trace["workshop-open"]["locations"])
        self.assertEqual(self.elements("reopened-clear"), {})
        self.assertFalse(self.trace["reopened-clear"]["hover"]["tooltip_visible"])

    def test_viewport_and_native_tile_geometry_is_indexable(self):
        entries = list(walk_geometry(self.original, ("rectangle", "point")))
        geometry = [entry for entry in entries if entry[4] == VIEWPORT_SPACE]
        self.assertEqual(sum(entry[0] == "rectangle" for entry in geometry), 683)
        stages = {*self.trace, *(row["id"] for row in self.original["prefix"])}
        for kind, _, _, stage, _, coordinates in geometry:
            self.assertIn(stage, stages)
            if kind == "rectangle":
                left, top, right, bottom = coordinates
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        pointers = [entry for entry in geometry if entry[0] == "point"]
        self.assertEqual(len(pointers), 14)
        self.assertTrue(any(entry[3] == "cancel-at-pointer" and entry[5] == [617, 358] for entry in pointers))
        tiles = [entry for entry in entries if entry[0] == "point" and entry[4] == MAP_TILE]
        self.assertEqual(len(tiles), 378)


if __name__ == "__main__":
    unittest.main()
