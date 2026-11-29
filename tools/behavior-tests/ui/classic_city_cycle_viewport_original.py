#!/usr/bin/env python3
"""Trace the original Classic city arrows and tab selection at 800×600."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_multibase_locator_viewport_original as locator
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-city-cycle-viewport.json"
PREFIX = UI / "observations/smac-gog-classic-multibase-locator-viewport.json"
CLASSIC, CITY = locator.CLASSIC, locator.city
VIEW = CITY.controls
ARROWS = (
    ("previous-base", "Previous Base", (265, 416, 290, 452)),
    ("next-base", "Next Base", (512, 416, 535, 452)),
)


def center(bounds):
    left, top, right, bottom = bounds
    return [(left + right) // 2, (top + bottom) // 2]


def fingerprint():
    digest = sha256(locator.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, locator.CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def city_view(image, ocr, base, expected_tab):
    painter = VIEW.Painter(image, ocr)
    painter.glyph("city-name", base["name"].upper(), (291, 418, 511, 450),
                  CITY.saved.first.OWNED_LABEL, "city-title", verify=True)
    for identity, label, search in (
        ("city-title", "City title panel", (255, 400, 543, 454)),
        ("facilities", "Facilities pane", (598, 29, 737, 258)),
        ("resources", "Resource flows", (203, 257, 737, 328)),
        ("production", "Production pane", (3, 398, 138, 594)),
        ("inhabitants", "Inhabitants pane", (255, 452, 539, 516)),
        ("support", "Forces supported", (551, 396, 799, 596)),
        ("city-units", "Units present", (243, 530, 542, 594)),
    ):
        painter.panel(identity, label, search)
    selected = []
    for label, x in zip(CITY.TAB_LABELS, (204, 334, 464), strict=True):
        active = image.getpixel((x + 6, 244)) in CITY.original_city.city.SELECTED_TAB
        if active:
            selected.append(label)
        CITY.control(painter, f"{label.lower()}-tab", label, (x, 232, x + 130, 256),
                     (x + 17, 235, x + 113, 252), active)
    if selected != [expected_tab]:
        raise VisionError(f"Original city tab is {selected}, expected {expected_tab}")
    if expected_tab == "PSYCH":
        bounds = VIEW.spatial.measure_bounds(image, (202, 34, 595, 228),
                                             lambda pixel: pixel not in VIEW.FILL)
        painter.elements.append(VIEW.paint.element("psych-content", "group", "Psych content",
                                                   bounds, "painted-content"))
    else:
        painter.panel("central-view", "City central view", (198, 29, 600, 258))
    for identity, label, search in ARROWS:
        painter.add(identity, "button", label, search, CITY.PLATE, "painted-control", "city-title")
    CITY.control(painter, "rename", "RENAME", (225, 352, 408, 375), (270, 355, 363, 374))
    CITY.control(painter, "close-city", "OK", (408, 352, 590, 375), (482, 355, 519, 375))
    if base["project_name"] is not None:
        painter.glyph("project-name", base["project_name"].upper(), (15, 467, 129, 491),
                      VIEW.DARK_TEXT, "production", verify=True)
    return {"city": {"slot": base["slot"], "name": base["name"], "population": base["population"],
                     "tile_xy": [base["x"], base["y"]], "native_project": base["project"],
                     "minerals": base["minerals"], "supported_unit_slots": base["supported_unit_slots"]},
            "selected_tab": expected_tab, "elements": painter.elements}


def trace_city_cycle(driver, ocr, folder, spec, prior, world, bases, memory):
    trace = []
    for step in spec["steps"]:
        phase, action = step["id"], step["action"]
        pointer = None
        if action in {"Enter", "ctrl+b"}:
            locator.interact(driver, {"key": action}, None)
        else:
            before = trace[-1]["locations"]
            if action == "zoom":
                bounds = before["locator"]["buttons"]["zoom"]["bounds"]
            else:
                control, = [item for item in before["elements"] if item["id"] == action]
                bounds = control["bounds"]
            pointer = center(bounds)
            driver.click(*pointer)

        def read(image):
            camera = locator.camera.read_camera(memory)
            if camera["target_tile_xy"] != step["camera"]:
                raise VisionError(f"Original city-cycle camera is settling at {phase}")
            if action == "Enter":
                view = CLASSIC.original_map.read_hud(image, ocr, False, False)
            elif action == "ctrl+b":
                view = {"locator": locator.panel(image, ocr, prior["profiles"]["initial"], 3, bases)}
            elif action == "close-city":
                view = locator.paint(image, ocr, {"view": "map", "caption_slot": step["caption_slot"]}, prior, bases)
            else:
                view = city_view(image, ocr, bases[step["city_slot"]], step["tab"])
            return {"camera": camera, **view}

        location = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
            raise ProtocolError(f"Original city browsing changed a recorded actor at {phase}")
        point = {"id": phase, "locations": location}
        if pointer:
            point["input_viewport_point"] = pointer
        trace.append(point)
    return trace


def capture(args, folder, spec):
    prior_suite = read_json(locator.CASES)
    prior_case, = prior_suite["cases"]
    matched = validate_observations(read_json(PREFIX), prior_suite)[prior_case["id"]]
    prior = prior_case["input"]
    if spec["viewport"] != list(locator.startup.SIZE):
        raise ProtocolError("Expected the physical original Classic 800×600 viewport")
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, launches, metadata = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        if canonical(world) != canonical(matched["world"]):
            raise ProtocolError("Original three-city world differs from the frozen Base Locator route")
        bases = {base["slot"]: base for base in world["bases"]}
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original city-cycle save copy already exists")
        shutil.copyfile(source, copy)
        locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(locator.camera.native.ClassicMemory(driver)))
        trace = trace_city_cycle(driver, ocr, compact, spec, prior, world, bases, memory)
        if [row["locations"] for row in trace[:2]] != [row["locations"] for row in matched["trace"][:2]]:
            raise ProtocolError("Original city-cycle map and Base Locator prefix differ")
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original city browsing changed the private source save")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {"space": VIEW.spatial.VIEWPORT_SPACE, "size": spec["viewport"],
                       "source": {"case": prior_case["id"], "matched_locator_checkpoints": 2,
                                  "launch_checkpoints": launches, "save_checkpoints": len(source_trace),
                                  "executable_sha256": metadata["executable_sha256"]},
                       "world": world, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Classic city-cycle action sequence")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-city-cycle-", dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original city-cycle recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
