#!/usr/bin/env python3
"""Trace original compact Headquarters scrap restrictions through both commands."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_facility_help_viewport_original as facility
from ui import classic_scenario_vehicle_viewport_original as hud
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-headquarters-scrap-viewport.json"
CITY_PREFIX = facility.PREFIX
CLASSIC, CYCLE, UI_MENU = facility.CLASSIC, facility.cycle, facility.MENU
CAMERA = [30, 20]
CHOICES = {"focus-all": 3, "focus-local": 2}


def fingerprint():
    digest = sha256(facility.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, Path(hud.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def restriction(image, ocr):
    text, bounds = facility.datalinks.compact.text, facility.datalinks.paint.paint
    lines = (
        ((353, 242, 640, 257), "HEADQUARTERS CANNOT BE SCRAPPED AND RECYCLED,"),
        ((353, 259, 640, 274), "THOUGH YOU MAY RELOCATE YOUR HEADQUARTERS BY"),
        ((353, 275, 640, 291), "BUILDING ONE AT ANOTHER BASE."),
    )
    measured = [{"label": f"Restriction line {index}", "bounds": text(
        image, ocr, area, {UI_MENU.BLUE}, label)["bounds"]}
        for index, (area, label) in enumerate(lines, 1)]
    return {"title": text(image, ocr, (290, 210, 506, 231), {UI_MENU.BLUE}, "OPERATIONS DIRECTOR"),
            "title_frame_bounds": bounds(image, (139, 201, 661, 236), {UI_MENU.OUTLINE}),
            "illustration_bounds": CYCLE.VIEW.spatial.measure_bounds(
                image, (145, 234, 345, 355), lambda pixel: pixel not in facility.sale.ART_BACKGROUND),
            "body_frame_bounds": bounds(image, (349, 231, 665, 301), {UI_MENU.OUTLINE}),
            "body_lines": measured,
            "scrap_allowed": False, "alternative": "Build Headquarters at another base",
            "ok": UI_MENU.button(image, ocr, (152, 367, 649, 392), (379, 373, 417, 388), "OK")}


def city(image, ocr, base):
    return {"facility": facility.facility(image, ocr), "city_view": CYCLE.city_view(image, ocr, base, "SUPPORT")}


def returned_map(image, ocr, base, prior, bases):
    view = CYCLE.locator.paint(image, ocr, {"view": "map", "caption_slot": base["slot"]}, prior, bases)
    painter = hud.Paint(image, ocr)
    hud.campaign(painter)
    return {**view, "campaign": painter.location()}


def action_control(before, action):
    if action == "headquarters":
        return before["facility"]["headquarters"]
    if action in CHOICES:
        return before["menu"]["choices"][CHOICES[action]]
    if action == "confirm":
        return before["menu"]["ok"]
    if action == "dismiss":
        return before["notice"]["ok"]
    control, = [row for row in before["city_view"]["elements"] if row["id"] == "close-city"]
    return control


def observe(driver, ocr, folder, spec, prefix, world, bases, memory):
    trace = []
    for step in spec["steps"]:
        phase, view = step["id"], step["view"]
        pointer = None
        if trace:
            control = action_control(trace[-1]["locations"], step["action"])
            pointer = CYCLE.center(control["bounds"])
            driver.click(*pointer)

        def read(image):
            camera = CYCLE.locator.camera.read_camera(memory)
            if camera["target_tile_xy"] != CAMERA:
                raise VisionError("Original Headquarters scrap check changed the camera")
            if view == "city":
                paint = city(image, ocr, bases[0])
            elif view == "menu":
                paint = {"menu": facility.menu(image, ocr, step["focus"])}
            elif view == "notice":
                paint = {"notice": restriction(image, ocr)}
            else:
                paint = returned_map(image, ocr, bases[3], prefix, bases)
            return {**paint, "camera": camera}

        location = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
            raise ProtocolError(f"Original Headquarters scrap check changed the native world at {phase}")
        point = {"id": phase, "locations": location}
        if pointer:
            point["input_viewport_point"] = pointer
        trace.append(point)
    indexed = {point["id"]: point["locations"] for point in trace}
    if (indexed["all-notice"] != indexed["local-notice"] or indexed["city-start"] != indexed["all-returned"]
            or indexed["city-start"] != indexed["local-returned"]):
        raise ProtocolError("Original local and all-bases Headquarters restriction outcomes differ")
    return trace


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    prefix_suite = read_json(CYCLE.CASES)
    prefix_case, = prefix_suite["cases"]
    matched = validate_observations(read_json(CITY_PREFIX), prefix_suite)[prefix_case["id"]]
    prefix = {**prefix_case["input"], "steps": prefix_case["input"]["steps"][:spec["prefix_checkpoints"]]}
    prior = read_json(CYCLE.locator.CASES)["cases"][0]["input"]
    if spec["viewport"] != list(CYCLE.locator.startup.SIZE):
        raise ProtocolError("Expected the original Classic physical 800×600 viewport")
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, _, _ = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        bases = {base["slot"]: base for base in world["bases"]}
        if canonical(world) != canonical(matched["world"]):
            raise ProtocolError("Original Headquarters scrap check has a different source world")
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original Headquarters scrap check source copy already exists")
        shutil.copyfile(source, copy)
        CYCLE.locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(CYCLE.locator.camera.native.ClassicMemory(driver)))
        observed = CYCLE.trace_city_cycle(driver, ocr, compact, prefix, prior, world, bases, memory)
        if canonical(observed) != canonical(matched["trace"][:len(observed)]):
            raise ProtocolError("Original Headquarters scrap check differs from the frozen city prefix")
        trace = observe(driver, ocr, compact, spec, prior, world, bases, memory)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original Headquarters scrap check changed its private source save")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {"space": CYCLE.VIEW.spatial.VIEWPORT_SPACE, "size": spec["viewport"],
                       "source": {"case": prefix_case["id"], "matched_city_checkpoints": len(observed)},
                       "world": world, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Classic Headquarters scrap attempts")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-headquarters-scrap-", dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original Headquarters scrap recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
