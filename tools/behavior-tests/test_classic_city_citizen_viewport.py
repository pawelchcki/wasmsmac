"""Verify original compact Classic citizen changes without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name("ui")
CASE = "classic-bunker-118-citizen-assignment-at-800-by-600"
CASES = UI / "cases/classic-city-citizen-viewport.json"
RECORD = UI / "observations/smac-gog-classic-city-citizen-viewport.json"
ADAPTER = UI / "classic_city_citizen_viewport_original.py"
PRIOR = UI / "observations/smac-gog-classic-city-viewport.json"
CLASSIC = "0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01"
ADAPTER_SHA256 = "6b8e0bf29c785fbbfd536720617f947aa01a5b7fbe4554d43c34aa8a2a9b349c"
FINGERPRINT = "09fe47985e88fcbf1535e6779efc581ddc509d4cdc42849f4ebec3ef9ecb859a"


class ClassicCityCitizenViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.phases = {point["id"]: point for point in cls.output["trace"]}

    def layout(self, phase):
        return self.phases[phase]["locations"]

    def elements(self, phase):
        return {entry["id"]: entry for entry in self.layout(phase)["elements"]}

    def target(self, phase):
        target, = (record for record in self.phases[phase]["allocations"] if record["slot"] == 3)
        return target

    def test_exact_repeat_and_independent_original_source(self):
        metadata = self.record["reference"]
        self.assertEqual(self.record["repeat"], 2)
        self.assertEqual(metadata["kind"], "original-executable")
        self.assertEqual(metadata["executable_sha256"], CLASSIC)
        self.assertEqual(metadata["engine_version"], "wine-11.20")
        self.assertEqual(metadata["contract"], self.cases["cases"][0]["algorithm"])
        self.assertEqual(metadata["adapter_sha256"], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual((self.output["size"], self.output["space"]), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output["compact_city_sha256"], sha256(PRIOR.read_bytes()).hexdigest())
        self.assertEqual(self.output["source"], {
            "case": "classic-conquer-rover-fresh-save-resume", "launch_checkpoints": 7, "save_checkpoints": 5,
            "bytes_preserved": True, "executable_sha256": CLASSIC,
        })
        self.assertEqual(list(self.phases), [
            "map-loaded", "worker-city", "doctor-cancel-chooser", "doctor-cancel-draft", "doctor-canceled",
            "doctor-confirm-chooser", "doctor-confirm-draft", "doctor-city", "doctor-psych", "doctor-resource-return",
            "doctor-map", "worker-city-reopened", "doctor-again-chooser", "doctor-again-draft", "doctor-again",
            "worker-confirm-chooser", "worker-confirm-draft", "worker-assigned",
        ])

    def test_actual_job_choice_focus_and_cancel(self):
        chooser = self.elements("doctor-cancel-chooser")
        for key, bounds in (
            ("dialog", [181, 214, 618, 385]), ("worker", [200, 300, 597, 319]),
            ("doctor", [200, 322, 597, 341]), ("ok", [201, 350, 397, 370]),
            ("cancel", [401, 350, 597, 370]),
        ):
            self.assertEqual(chooser[key]["bounds"], bounds)
        self.assertEqual(chooser["doctor-effect"]["label"], "+2 PSYCH")
        self.assertEqual(len([name for name in chooser if name.startswith("Citizen choice note-line-")]), 2)
        for phase, job in (
            ("doctor-cancel-chooser", "Worker"), ("doctor-cancel-draft", "Doctor"),
            ("doctor-confirm-chooser", "Worker"), ("doctor-confirm-draft", "Doctor"),
            ("doctor-again-chooser", "Worker"), ("doctor-again-draft", "Doctor"),
            ("worker-confirm-chooser", "Doctor"), ("worker-confirm-draft", "Worker"),
        ):
            options = [entry for entry in self.elements(phase).values() if entry["role"] == "option"]
            self.assertEqual([entry["label"] for entry in options], ["WORKER", "DOCTOR"])
            self.assertEqual([entry["label"] for entry in options if entry["selected"]], [job.upper()])
            self.assertEqual(self.layout(phase)["selected_job"], job)
        self.assertEqual(self.layout("doctor-canceled"), self.layout("worker-city"))
        self.assertEqual(self.target("doctor-canceled"), self.target("worker-city"))
        self.assertEqual(self.target("doctor-confirm-draft"), self.target("worker-city"))
        self.assertEqual(self.target("worker-confirm-draft"), self.target("doctor-city"))

    def test_all_player_world_and_other_five_allocations_stay_fixed(self):
        world = self.phases["map-loaded"]["world"]
        self.assertEqual((len(world["players"]), len(world["bases"]), len(world["units"]),
                          len(world["focus_tiles"])), (7, 6, 9, 3))
        base, = (record for record in world["bases"] if record["slot"] == 3)
        self.assertEqual((base["name"], base["owner"], base["population"], base["project_name"], base["waiting_count"]),
                         ("Bunker 118", 5, 1, "Scout Patrol", 0))
        non_target = [record for record in self.phases["worker-city"]["allocations"] if record["slot"] != 3]
        self.assertEqual(len(non_target), 5)
        for phase, point in self.phases.items():
            self.assertEqual(point["world"], world, phase)
            if phase != "map-loaded":
                self.assertEqual(len(point["allocations"]), 6, phase)
                self.assertEqual([record for record in point["allocations"] if record["slot"] != 3], non_target, phase)

    def test_doctor_assignment_and_original_automatic_reassignment(self):
        fields = ("worked_tile_mask", "specialist_count", "specialist_type_word", "nutrients_intake", "minerals_intake",
                  "nutrients_surplus", "minerals_surplus")
        for phase, expected in (
            ("worker-city", (0x8001, 0, 0, 3, 1, 1, 1)),
            ("doctor-city", (0x1, 1, 1, 2, 1, 0, 1)),
            ("worker-city-reopened", (0x10001, 0, 1, 3, 2, 1, 2)),
            ("worker-assigned", (0x5, 0, 1, 3, 3, 1, 3)),
        ):
            target = self.target(phase)
            self.assertEqual(tuple(target[key] for key in fields), expected, phase)
            job = "Doctor" if target["specialist_count"] else "Worker"
            self.assertEqual(self.elements(phase)["citizen-portrait"]["label"], job)
            self.assertEqual(self.layout(phase)["flows"]["nutrients"], [expected[3], 2, expected[5]])
            self.assertEqual(self.layout(phase)["flows"]["minerals"], [expected[4], 0, expected[6]])
            self.assertEqual(self.layout(phase)["flows"]["energy"], [1, 0, 1])
        for phase in ("doctor-psych", "doctor-resource-return", "doctor-map", "doctor-again"):
            self.assertEqual(self.target(phase), self.target("doctor-city"), phase)
        self.assertEqual(self.elements("doctor-psych")["psych-citizen"]["bounds"], [205, 35, 235, 73])
        self.assertEqual(self.elements("doctor-psych")["psych-modifier"]["label"], "UNMODIFIED")
        self.assertEqual(self.elements("doctor-map")["mission"]["label"], "MISSION YEAR 2169")
        self.assertEqual(self.elements("doctor-map")["energy"]["label"], "ENERGY: 91")

    def test_worked_native_mask_and_measured_viewport_marker_remain_distinct(self):
        all_locations = list(walk_geometry(self.output, ("rectangle", "point")))
        markers = [(stage, space, value) for kind, _, label, stage, space, value in all_locations
                   if kind == "rectangle" and label == "Worked tile marker"]
        self.assertEqual(markers, [
            ("worker-city", VIEWPORT_SPACE, [545, 147, 563, 165]),
            ("doctor-canceled", VIEWPORT_SPACE, [545, 147, 563, 165]),
            ("worker-city-reopened", VIEWPORT_SPACE, [440, 195, 477, 214]),
            ("worker-assigned", VIEWPORT_SPACE, [486, 122, 525, 145]),
        ])
        for phase in ("doctor-city", "doctor-resource-return", "doctor-again"):
            self.assertIsNone(self.layout(phase)["worked_marker_bounds"])
        viewport_points = [(stage, value) for kind, _, _, stage, space, value in all_locations
                           if kind == "point" and space == VIEWPORT_SPACE]
        self.assertEqual(viewport_points, [("worker-city", [528, 163]), ("worker-city-reopened", [434, 201])])
        self.assertEqual(sum(kind == "point" and space == MAP_TILE for kind, _, _, _, space, _ in all_locations), 324)
        self.assertEqual(sum(entry[0] == "rectangle" for entry in all_locations), 478)
        for kind, _, _, stage, space, value in all_locations:
            if kind == "rectangle":
                self.assertEqual(space, VIEWPORT_SPACE, stage)
                left, top, right, bottom = value
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (stage, value))


if __name__ == "__main__":
    unittest.main()
