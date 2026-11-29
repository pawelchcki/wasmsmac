#!/usr/bin/env python3
"""Trace the original local facility sale restriction across an actual year change."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_facility_sale_limit_original as limit
from ui import classic_group_go_turn_viewport_original as turn
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-facility-sale-reset.json"
LIMIT = UI / "observations/smac-gog-classic-facility-sale-limit.json"
LIMIT_CASE_ID = "classic-bunker-one-local-facility-sale-tanks-first-800"
bulk, CLASSIC, CYCLE = limit.bulk, limit.CLASSIC, limit.CYCLE


def fingerprint():
    digest = sha256((limit.fingerprint() + turn.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASES, limit.CASES, LIMIT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def campaign(painter, year, energy):
    painter.text("year", f"MISSION YEAR {year}", (560, 558, 675, 573), turn.hud.TEAL_TEXT)
    painter.text("energy", f"ENERGY: {energy}", (560, 573, 675, 589), turn.hud.TEAL_TEXT,
                 alternates=(f"ENEROY: {energy}",))


def map_view(image, ocr, year, energy, end_button=False):
    painter = turn.Paint(image, ocr)
    campaign(painter, year, energy)
    if end_button:
        turn.end_button(painter)
    return painter.location()


def warning(image, ocr, yes, energy):
    p = turn.Paint(image, ocr)
    p.frame("warning", "Operations Director warning", (207, 88, 591, 237), colors={turn.editor.OUTLINE})
    p.text("title", "OPERATIONS DIRECTOR", (294, 92, 506, 116), parent="warning")
    p.frame("choices", "End Turn message and choices", (231, 119, 568, 210), "warning", {turn.editor.OUTLINE})
    p.lines("End Turn warning", (239, 120, 560, 159), 2, "choices", {0: "HAVE NOT YET MOVED"})
    p.option("cancel", "CANCEL.", (239, 163, 558, 184), not yes, "choices", label_right=321)
    p.option("yes", "YES, END THE TURN.", (239, 185, 558, 206), yes, "choices", label_right=365)
    p.button("ok", "OK", (238, 211, 559, 236), "warning")
    campaign(p, 2169, energy)
    turn.end_button(p)
    return {**p.location(), "selected": "yes" if yes else "cancel"}


def settled_world(driver):
    previous = CLASSIC.saved.scenario.state(driver)
    for _ in range(8):
        time.sleep(.25)
        world = CLASSIC.saved.scenario.state(driver)
        if world == previous:
            return world
        previous = world
    raise ProtocolError("Original new-year world did not settle")


def observe(driver, ocr, folder, spec, initial, memory):
    trace, receipt = [], None
    previous = None
    year_world = None
    for step in spec["steps"]:
        phase, view = step["id"], step["view"]
        action = step.get("action")
        point = None
        if action == "ctrl+b":
            subprocess.run(["xdotool", "key", "--clearmodifiers", action], env=driver.env, check=True, timeout=10)
        elif action:
            if step.get("seed_before"):
                receipt = turn.seed_before_turn(driver, folder, spec["rng_seed_before_end_turn"])
            point = limit.click_point(previous, action)
            driver.click(*point)

        def read(image):
            camera = CYCLE.locator.camera.read_camera(memory)
            if phase in {"renewed-bunker", "commons-sold", "map-credited"} and camera["target_tile_xy"] != [30, 20]:
                raise VisionError("Original renewed Bunker 118 city camera has not settled")
            if view == "map":
                paint = map_view(image, ocr, step["year"], step["energy"], phase == "before-year")
            elif view == "warning":
                paint = warning(image, ocr, step["focus"] == "yes", step["energy"])
            elif view == "locator":
                paint = {"locator": bulk.locator_view(image, ocr)}
            elif view == "city":
                base = next(row for row in year_world["bases"] if row["slot"] == limit.BUNKER_SLOT)
                paint = limit.city(image, ocr, base, False, step["mask"])
            elif view == "context":
                paint = {"market": limit.context(image, ocr, limit.COMMONS, step["focus"])}
            else:
                paint = {"market": limit.offer(image, ocr, limit.COMMONS, step["focus"])}
            return {**paint, "camera": camera, "native_facility_bytes": limit.masks(memory, step["mask"])}

        previous = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        world = settled_world(driver) if phase == "year-advanced" else CLASSIC.saved.scenario.state(driver)
        if phase == "year-advanced":
            year_world = world
            if [player["slot"] for player in year_world["players"]] != list(range(1, 8)):
                raise ProtocolError("Original year boundary lost a faction slot")
        elif canonical(world) != canonical(year_world if year_world is not None else initial):
            raise ProtocolError(f"Original same-city year reset changed guarded actors at {phase}")
        actors = {(row["x"], row["y"]) for row in world["units"] + world["bases"]}
        waypoints, tiles = turn.native_observe(driver, world, sorted(actors))
        row = {"id": phase, "locations": previous, "world": world, "waypoints": waypoints, "tiles": tiles}
        if point:
            row["input_viewport_point"] = point
        trace.append(row)
    if receipt is None or year_world is None:
        raise ProtocolError("Original local facility sale did not deliver the declared next-year route")
    return trace, receipt


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    bulk_suite = read_json(bulk.CASES)
    bulk_case, = bulk_suite["cases"]
    matched_bulk = validate_observations(read_json(limit.BULK_PREFIX), bulk_suite)[bulk_case["id"]]
    limit_suite = read_json(limit.CASES)
    limit_case = next(case for case in limit_suite["cases"] if case["id"] == LIMIT_CASE_ID)
    matched_limit = validate_observations(read_json(LIMIT), limit_suite)[limit_case["id"]]
    bulk_steps = bulk_case["input"]["steps"][:limit_case["input"]["matched_bulk_checkpoints"]]
    cycle_suite = read_json(CYCLE.CASES)
    cycle_case, = cycle_suite["cases"]
    matched_cycle = validate_observations(read_json(bulk.scrap.CITY_PREFIX), cycle_suite)[cycle_case["id"]]
    cycle_steps = cycle_case["input"]["steps"][:bulk_case["input"]["prefix_checkpoints"]]
    if spec["viewport"] != list(CYCLE.locator.startup.SIZE):
        raise ProtocolError("Expected the original physical Classic 800×600 viewport")
    prior = read_json(CYCLE.locator.CASES)["cases"][0]["input"]

    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, _, _ = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        if any(canonical(world) != canonical(r["world"]) for r in (matched_cycle, matched_bulk, matched_limit)):
            raise ProtocolError("Original sale reset source world differs from the matched fixtures")
        bases = {base["slot"]: base for base in world["bases"]}
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original sale reset source copy already exists")
        shutil.copyfile(source, copy)
        CYCLE.locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(CYCLE.locator.camera.native.ClassicMemory(driver)))
        cycle_trace = CYCLE.trace_city_cycle(driver, ocr, compact, {"steps": cycle_steps}, prior, world, bases, memory)
        if canonical(cycle_trace) != canonical(matched_cycle["trace"][:len(cycle_steps)]):
            raise ProtocolError("Original sale reset city setup differs")
        bulk_trace = bulk.observe(
            driver, ocr, compact, {"steps": bulk_steps}, cycle_trace[-1]["locations"], world, bases, memory)
        if canonical(bulk_trace) != canonical(matched_bulk["trace"][:len(bulk_steps)]):
            raise ProtocolError("Original sale reset initial editor setup differs")
        prefix = limit.observe(
            driver, ocr, compact, limit_case["input"]["steps"], bulk_trace[-1]["locations"],
            world, bases[limit.BUNKER_SLOT], memory)
        if canonical(prefix) != canonical(matched_limit["trace"]):
            raise ProtocolError("Original sale reset differs from the verified first sale and same-city denial")
        continued = compact / "next-year"
        continued.mkdir()
        trace, receipt = observe(driver, ocr, continued, spec, world, memory)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original sale reset changed the private source save")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)

    return reference, {"space": CYCLE.VIEW.spatial.VIEWPORT_SPACE, "size": spec["viewport"],
                       "source": {"case": limit_case["id"], "matched_limit_checkpoints": len(prefix)},
                       "rng_readback": receipt, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Classic facility sale reset")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-facility-sale-reset-", dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original sale reset recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
