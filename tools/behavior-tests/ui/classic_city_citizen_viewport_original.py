#!/usr/bin/env python3
"""Measure the original Classic Bunker 118 citizen assignment at 800×600."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from PIL import ImageChops

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_city_viewport_original as city
from ui import classic_datalinks_viewport_original as startup
from ui import classic_hotseat_dogpile_viewport_original as compact
from ui import classic_hotseat_dogpile_world_original as native
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-city-citizen-viewport.json"
PRIOR = UI / "observations/smac-gog-classic-city-viewport.json"
classic, Paint = startup.classic, compact.Paint
TARGET = 3
CITY_REGION = (207, 34, 594, 229)
CHOOSER_REGION = (180, 208, 622, 388)
CITY_PALETTE = {(49, 78, 44), (35, 59, 34)}
WORKER_FRAME = (224, 192, 96)
DOCTOR_FRAME = (235, 235, 216)
NUTRIENT, MINERAL, ENERGY = (116, 156, 56), (144, 184, 228), (224, 156, 28)
FIELD_OFFSETS = {
    "worked_tile_mask": 120,
    "specialist_count": 124,
    "specialist_type_word": 132,
    "nutrients_intake": 172,
    "minerals_intake": 176,
    "nutrients_surplus": 204,
    "minerals_surplus": 208,
    "raw_word_256": 256,
}
# These are the values of the independently observed compact Bunker profile,
# checked against the original paint and live Classic records at each step.
ALLOCATION = {
    "initial-worker": (32769, 0, 0, 3, 1, 1, 1, 0),
    "doctor": (1, 1, 1, 2, 1, 0, 1, 2),
    "reopened-worker": (65537, 0, 1, 3, 2, 1, 2, 0),
    "explicit-worker": (5, 0, 1, 3, 3, 1, 3, 0),
}


def fingerprint():
    digest = sha256(startup.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, PRIOR, city.CASES, Path(city.__file__),
                 Path(native.__file__), Path(compact.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def allocation(profile):
    return dict(zip(FIELD_OFFSETS, ALLOCATION[profile], strict=True))


def read_allocations(driver, world):
    with ExitStack() as close:
        memory = native.ClassicMemory(driver)
        close.callback(memory.close)
        records = []
        for expected in world["bases"]:
            slot = expected["slot"]
            raw = memory.image(native.BASE_TABLE + slot * native.BASE_STRIDE, native.BASE_STRIDE)
            identity = struct.unpack_from("<hhB", raw)
            if identity != (expected["x"], expected["y"], expected["owner"]) or raw[6] != expected["population"]:
                raise ProtocolError("Original Classic city identity changed during allocation readback")
            fields = {name: struct.unpack_from("<I", raw, offset)[0] for name, offset in FIELD_OFFSETS.items()}
            records.append({"slot": slot, "owner": expected["owner"], "name": expected["name"],
                            "x": expected["x"], "y": expected["y"], **fields})
        return records


def changed_bounds(image, earlier, region):
    bounds = ImageChops.difference(image, earlier).crop(region).getbbox()
    if not bounds:
        return None
    return [value + region[index % 2] for index, value in enumerate(bounds)]


def city_view(image, ocr, profile, tab):
    inherited = city.read_city(image, ocr, tab)
    p = Paint(image, ocr)
    values = allocation(profile)
    doctor = bool(values["specialist_count"])
    caption = "Doctor" if doctor else "Worker"
    color = DOCTOR_FRAME if doctor else WORKER_FRAME
    p.add("citizen-portrait", "button", caption, (266, 457, 308, 511), {color},
          "painted-portrait-frame", "inhabitants")
    if doctor and WORKER_FRAME in set(image.crop((268, 459, 307, 508)).getdata()):
        raise VisionError("Original Classic Doctor portrait frame has not settled")
    p.add("inhabitants-side-icon", "image", "Inhabitants side icon", (482, 456, 537, 511),
          {(136, 12, 12), (224, 44, 20), (232, 84, 84)}, "painted-icon", "inhabitants")
    for key, y, ink, balance_ink, intake, surplus, consumed in (
        ("nutrients", 263, NUTRIENT, (184, 192, 96), values["nutrients_intake"], values["nutrients_surplus"], 2),
        ("minerals", 284, MINERAL, (176, 212, 235), values["minerals_intake"], values["minerals_surplus"], 0),
        ("energy", 305, ENERGY, (232, 212, 140), 1, 1, 0),
    ):
        p.text(key + "-flow", f"{intake:03d}-{consumed:03d}", (340, y, 398, y + 18),
               ink, "resources")
        p.text(key + "-surplus", f"+{surplus:03d}", (612, y, 650, y + 18),
               balance_ink, "resources")
    growth = "GROWTH: -STAGNANT-" if doctor else "GROWTH: 17 TURNS"
    p.text("growth", growth, (75, 121, 190, 137), (68, 100, 160), verify=False)
    if tab == "PSYCH":
        p.add("psych-citizen", "image", caption, (203, 32, 237, 75),
              {color}, "painted-portrait-frame", "psych-content")
        p.text("psych-modifier", "UNMODIFIED", (461, 40, 560, 66), (235, 235, 235), "psych-content")
    inherited["elements"].extend(p.elements)
    inherited["citizen"] = caption
    inherited["flows"] = {
        "nutrients": [values["nutrients_intake"], 2, values["nutrients_surplus"]],
        "minerals": [values["minerals_intake"], 0, values["minerals_surplus"]],
        "energy": [1, 0, 1],
    }
    return inherited


def chooser(image, ocr, underlay, focused):
    p = Paint(image, ocr)
    outer = changed_bounds(image, underlay, CHOOSER_REGION)
    if not outer:
        raise VisionError("Original Classic citizen chooser has no original exterior paint")
    p.put("dialog", "dialog", "Select a Job for This Citizen", outer, "painted-difference")
    p.frame("inset", "Citizen chooser inset", (188, 220, 614, 383), "dialog", CITY_PALETTE)
    p.text("title", "SELECT A JOB FOR THIS CITIZEN", (275, 229, 526, 250), parent="inset", alternates=("SELECT & JOB FOR THIS CITIZEN",))
    p.lines("Citizen choice note", (197, 258, 601, 292), 2, "inset",
            {0: "BASES SMALLER THAN SIZE 5", 1: "DOCTORS"})
    p.option("worker", "WORKER", (200, 300, 597, 320), focused == "Worker", "inset", label_right=269)
    p.option("doctor", "DOCTOR", (200, 322, 597, 342), focused == "Doctor", "inset", label_right=270)
    p.text("doctor-effect", "+2 PSYCH", (539, 324, 596, 340), (0, 0, 0), "doctor")
    p.button("ok", "OK", (200, 349, 398, 372), "inset")
    p.button("cancel", "CANCEL", (400, 349, 598, 372), "inset")
    return {**p.location(), "selected_job": focused}


def map_after_close(image, ocr):
    p = Paint(image, ocr)
    p.text("base-label", "BUNKER 118", (391, 226, 475, 245), (137, 166, 166))
    p.text("project", "(GOV: SCOUT PATROL)", (372, 241, 490, 258), (137, 166, 166))
    p.text("mission", "MISSION YEAR 2169", (560, 558, 675, 573), compact.hud.TEAL_TEXT)
    p.text("energy", "ENERGY: 91", (560, 573, 675, 589), compact.hud.TEAL_TEXT, alternates=("ENEROY: 91",))
    return p.location()


def observe_route(driver, ocr, folder, source_world, config):
    prior, = validate_observations(read_json(PRIOR), read_json(city.CASES)).values()
    guard = {point["id"]: point for point in prior["trace"]}
    base = next(record for record in source_world["bases"] if record["slot"] == TARGET)
    if (base["name"], base["owner"], base["population"], base["project_name"]) != (
        "Bunker 118", 5, 1, "Scout Patrol"
    ):
        raise ProtocolError("Original Classic city does not match the Bunker 118 fixture")
    trace, resource_phases = [], []
    initial_records = None

    def observe(stage, reader, *args, profile=None, input_point=None):
        nonlocal initial_records
        locations = startup.settled(driver, ocr, folder, stage, reader, ocr, *args)
        world = classic.saved.scenario.state(driver)
        if world != source_world:
            raise ProtocolError(f"Original Classic Conquer world changed at {stage}")
        point = {"id": stage, "locations": locations, "world": world}
        if input_point is not None:
            point["input_viewport_point"] = input_point
        if profile is not None:
            records = read_allocations(driver, world)
            if initial_records is None:
                initial_records = records
            for initial, record in zip(initial_records, records, strict=True):
                expected = dict(initial, **allocation(profile)) if record["slot"] == TARGET else initial
                if record != expected:
                    raise ProtocolError(f"Original Classic allocation differs at {stage}: {record}")
            point["allocations"] = records
        if locations.get("selected_tab") == "RESOURCE":
            resource_phases.append(point)
        trace.append(point)
        return locations

    def click(locations, key):
        target, = (item for item in locations["elements"] if item["id"] == key)
        startup.click(driver, target["bounds"])

    def read_city(stage, profile, tab="RESOURCE", input_point=None):
        return observe(stage, city_view, profile, tab, profile=profile, input_point=input_point)

    def open_city(stage, profile, point):
        startup.stock.click(driver, (0, 0, *startup.SIZE), point, double=True)
        return read_city(stage, profile, input_point=point)

    def job(phase, previous, prior_stage, profile, choice, commit):
        with ocr.Image.open(folder / f"{prior_stage}.png") as frame:
            underlay = frame.convert("RGB")
        click(previous, "citizen-portrait")
        modal = observe(f"{phase}-chooser", chooser, underlay, previous["citizen"], profile=profile)
        click(modal, choice.lower())
        draft = observe(f"{phase}-draft", chooser, underlay, choice, profile=profile)
        click(draft, "ok" if commit else "cancel")

    map_start = observe("map-loaded", classic.original_map.read_hud, False, False)
    if map_start["elements"] != guard["map-loaded"]["locations"]["elements"]:
        raise ProtocolError("Original Classic compact loaded map differs from prior city evidence")
    worker = open_city("worker-city", "initial-worker", config["city_pick"])
    previous = guard["city-open"]["locations"]
    matches_stock_city = (worker["elements"][:len(previous["elements"])] == previous["elements"]
                          and worker["queue_rows"] == previous["queue_rows"])
    if not matches_stock_city or source_world != guard["city-open"]["world"]:
        raise ProtocolError("Original Classic compact stock city differs from prior evidence")
    job("doctor-cancel", worker, "worker-city", "initial-worker", "Doctor", False)
    worker = read_city("doctor-canceled", "initial-worker")
    job("doctor-confirm", worker, "doctor-canceled", "initial-worker", "Doctor", True)
    doctor = read_city("doctor-city", "doctor")
    click(doctor, "psych-tab")
    psych = read_city("doctor-psych", "doctor", "PSYCH")
    click(psych, "resource-tab")
    doctor = read_city("doctor-resource-return", "doctor")
    click(doctor, "close-city")
    observe("doctor-map", map_after_close, profile="doctor")
    worker = open_city("worker-city-reopened", "reopened-worker", config["reopen_pick"])
    job("doctor-again", worker, "worker-city-reopened", "reopened-worker", "Doctor", True)
    doctor = read_city("doctor-again", "doctor")
    job("worker-confirm", doctor, "doctor-again", "doctor", "Worker", True)
    read_city("worker-assigned", "explicit-worker")

    with ocr.Image.open(folder / "doctor-city.png") as frame:
        underlay = frame.convert("RGB")
    for phase in resource_phases:
        path = folder / f"{phase['id']}.png"
        with ocr.Image.open(path) as frame:
            marker = changed_bounds(frame.convert("RGB"), underlay, CITY_REGION)
        if bool(marker) != (phase["locations"]["citizen"] == "Worker"):
            raise VisionError(f"Original Classic worked tile marker contradicts visible job at {phase['id']}")
        if marker:
            phase["locations"]["elements"].append(compact.paint.element(
                "worked-tile-marker", "indicator", "Worked tile marker", marker, "painted-difference", "central-view"
            ))
        phase["locations"]["worked_marker_bounds"] = marker
    return trace


def capture(args, folder, config):
    origin, target = folder / "source", folder / "compact"
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = classic.controls.vision.MenuVision()
        close.callback(ocr.close)
        source, source_trace, source_count, source_meta = classic.source_save.source_capture(args, ocr, origin, config)
        driver = classic.viewport.classic_800(args.assets, args.wine, target)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / classic.original_map.FILE
        if copy.exists():
            raise ProtocolError("Original Classic compact fixture already contains the Conquer save")
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, copy)
        startup.load_conquer(driver, ocr, target)
        trace = observe_route(driver, ocr, target, source_trace[-1]["world"], config)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original Classic citizen assignment changed the private Conquer save")
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        "space": compact.spatial.VIEWPORT_SPACE,
        "size": list(startup.SIZE),
        "source": {"case": config["source_case"], "launch_checkpoints": source_count,
                   "save_checkpoints": len(source_trace), "bytes_preserved": True,
                   "executable_sha256": source_meta["executable_sha256"]},
        "compact_city_sha256": sha256(PRIOR.read_bytes()).hexdigest(),
        "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Classic citizen-assignment case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-citizen-800-", dir=args.artifacts))
    metadata, output = capture(args, folder, case["input"])
    (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint()),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
