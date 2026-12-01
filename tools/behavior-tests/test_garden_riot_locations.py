"""Verify Garden campaign index rows against the normalized original source."""

import json
from pathlib import Path
import unittest

from state_trace.garden_riot_locations import SOURCE, garden_riot_locations


def resolve(document, pointer):
    for token in pointer[1:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        document = document[int(key)] if isinstance(document, list) else document[key]
    return document


class GardenRiotLocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parent
        cls.document = json.loads((root / SOURCE).read_text())
        cls.rows = list(garden_riot_locations(root, ("point", "rectangle")))

    def test_exact_pointers_cover_each_stage_and_all_native_actors(self):
        self.assertEqual(len(self.rows), 973)
        self.assertEqual(len({(row["checkpoint_pointer"], row["pointer"]) for row in self.rows}), 973)
        by_stage = {}
        for row in self.rows:
            stage = resolve(self.document, row["checkpoint_pointer"])
            self.assertEqual((row["checkpoint"], row["viewport_sha256"]), (stage["id"], stage["viewport_sha256"]))
            value = row["point"] if row["kind"] == "point" else row["bounds"]
            self.assertEqual(resolve(self.document, row["pointer"]), value)
            self.assertNotIn("repeat", row)
            if "actor" in row:
                by_stage.setdefault(row["checkpoint_pointer"], []).append(row)
        self.assertEqual(len(by_stage), 18)
        for path, rows in by_stage.items():
            stage = resolve(self.document, path)
            world = self.document["worlds"][stage["world"]]["native"]
            expected = {(kind, actor["owner"], actor["runtime_id"], actor["x"], actor["y"])
                        for series, kind in (("bases", "base"), ("units", "unit")) for actor in world[series]}
            actual = {(row["actor"]["kind"], row["actor"]["owner_slot"], row["actor"]["native_slot"], *row["point"])
                      for row in rows}
            self.assertEqual(actual, expected)

    def test_replay_camera_and_rival_actor_diverge_without_relabeling_primary(self):
        rows = [row for row in self.rows if row["checkpoint"] == "riots-ended"]
        ended = {row["branch"]: row for row in rows if row["kind"] == "rectangle"}
        self.assertEqual(set(ended), {"primary", "fresh-save-replay"})
        for branch, row in ended.items():
            self.assertEqual(row["bounds"], [293, 589, 575, 598])
            self.assertEqual(row["pointer"], f"/painted_ended/{branch}/notice/bounds")
        camera, = (row for row in rows if row["label"] == "Camera target tile")
        self.assertEqual((camera["branch"], camera["point"], camera["pointer"]),
                         ("fresh-save-replay", [17, 63], "/separate_save_replay/native_camera/target_tile"))
        primary, = (row for row in self.rows if row["label"] == "Camera target tile" and row["branch"] == "primary")
        self.assertEqual((primary["checkpoint"], primary["point"]), ("rover-home-readback", [19, 67]))
        rival = {row["branch"]: row["point"] for row in rows if row.get("actor", {}).get("native_slot") == 16}
        self.assertEqual(rival, {"primary": [26, 8], "fresh-save-replay": [22, 6]})

    def test_hud_control_uses_one_measured_projection(self):
        menu, = (row for row in self.rows if row["kind"] == "rectangle" and row["label"] == "menu")
        self.assertEqual(menu["pointer"], "/primary/12/paint/observed/painted_hud/painted_controls/menu")
        self.assertEqual(menu["viewport_size"], [1024, 768])
        self.assertEqual(sum(row["kind"] == "rectangle" for row in self.rows), 208)

    def test_native_hidden_and_offscreen_widget_locations_keep_visibility(self):
        hidden = [row for row in self.rows if row.get('element_state', {}).get('subtree_visible') is False]
        self.assertEqual(len(hidden), 173)
        offscreen = [row['bounds'] for row in hidden if row['bounds'][1] >= 768]
        self.assertEqual(offscreen, [[0, 854, 139, 1022], [886, 868, 1024, 1024], [896, 985, 1017, 1003]])
