#!/usr/bin/env python3
"""Trace a real original Classic Monolith discovery through Explore Automatically."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_explore_viewport_original as explore


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-explore-monolith.json"
PREFIX = UI / "observations/smac-gog-classic-explore-viewport.json"
CLASSIC, NATIVE, STARTUP = explore.CLASSIC, explore.native, explore.startup
CELLS = (explore.ORIGIN, (26, 18), explore.TARGET, (29, 17))
EXPECTED_PATH = [{"tile_xy": [26, 20], "moves_spent": 0},
                 {"tile_xy": [26, 18], "moves_spent": 3},
                 {"tile_xy": [28, 18], "moves_spent": 6}]


def fingerprint():
    digest = sha256(explore.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, explore.CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def tile_fields(driver):
    with closing(NATIVE.ClassicMemory(driver)) as memory:
        width, height, pointer = (memory.word(address)
                                  for address in (NATIVE.MAP_WIDTH, NATIVE.MAP_HEIGHT, NATIVE.MAP_POINTER))
        if (width, height) != (48, 48) or not pointer:
            raise ProtocolError("Original Monolith case has unexpected staggered map dimensions")
        result = []
        for point in CELLS:
            offset = NATIVE.tile_offset(*point, width, height)
            record = memory.read(pointer + offset, NATIVE.TILE_BYTES)
            result.append({"tile_xy": list(point), "offset": offset, "byte_at_2": record[2],
                           "item_word": struct.unpack_from("<I", record, 8)[0],
                           "word_at_32": struct.unpack_from("<I", record, 32)[0]})
        return result


def notice(image, ocr):
    p = explore.Paint(image, ocr)
    colors = {explore.group.editor.OUTLINE}
    p.frame("notice", "Operations Director notice", (143, 86, 656, 347), colors=colors)
    p.text("title", "OPERATIONS DIRECTOR", (289, 91, 514, 116), parent="notice")
    p.frame("body", "Monolith discovery pane", (348, 118, 650, 237), "notice", colors)
    p.lines("Monolith discovery", (350, 118, 647, 235), 1, "body",
            {0: "WE HAVE FOUND A MYSTERIOUS MONOLITH"})
    art = explore.vehicle.stock.spatial.measure_bounds(image, (148, 119, 349, 240), lambda rgb: max(rgb) >= 32)
    p.put("illustration", "image", "Monolith notice illustration", art, "painted-art", "notice")
    p.button("ok", "OK", (149, 320, 650, 345), "notice")
    explore.campaign(p, 91)
    return {**p.location(), "discovery": "Monolith"}


def map_view(image, ocr, reselected):
    h = explore.hud
    p = explore.Paint(image, ocr)
    explore.campaign(p, 91)
    p.text("rover", "UNITY ROVER", (34, 469, 109, 486), h.GREEN_TEXT)
    p.text("home", "IRONHOLM" if reselected else "BUNKER 118", (11, 505, 84, 516),
           h.GREEN_TEXT, alternates=("LRONHOLM", "LRONHELM") if reselected else ())
    p.text("orders", "NO ORDERS", (10, 527, 128, 542), h.GREEN_TEXT)
    for key, label, box in (
        ("unit-pane", "Selected unit pane", (4, 400, 138, 596)),
        ("tile-pane", "Selected map tile pane", (138, 400, 242, 533)),
        ("stack", "Selected tile occupants", (138, 533, 546, 597)),
    ):
        p.frame(key, label, box, colors={h.GREEN_OUTLINE})
    selected = explore.TARGET if reselected else (28, 22)
    text = explore.group.paint.text(image, (197, 511, 229, 529), h.GREEN_TEXT, ocr, compact=True)
    if text != f"{selected[0]},{selected[1]}":
        raise explore.VisionError(f"Original Monolith route tile caption has not settled at {text!r}")
    p.text("tile", f"({selected[0]},{selected[1]})", (183, 510, 239, 529), h.GREEN_TEXT, verify=False)
    if reselected:
        p.text("movement", "ALREADY MOVED", (11, 515, 126, 532), explore.vehicle.RED,
               alternates=("ALREAGY MOVED",))
        p.text("elevation", "ELEV: 170M", (140, 451, 235, 466), h.GREEN_TEXT)
        p.text("terrain", "FLAT & MOIST", (140, 465, 236, 479), h.GREEN_TEXT)
        p.text("monolith", "MONOLITH", (140, 478, 212, 490), h.GREEN_TEXT,
               alternates=("MONCLITH", "MENCLITH"))
        p.add("explorer-markings", "image", "Reselected Rover sprite markings", (397, 182, 472, 226),
              {explore.SPRITE_WHITE}, "painted-unit")
        p.add("selected-card", "selection", "Reselected Rover card", (143, 539, 208, 587),
              {(28, 80, 99)}, "painted-selection", "stack", selected=True)
    else:
        p.text("moves", "MOVES: 1", (11, 517, 91, 528), h.GREEN_TEXT)
        p.add("explorer-markings", "image", "Explorer sprite markings", (400, 100, 461, 123),
              {explore.SPRITE_WHITE}, "painted-unit")
        p.add("explorer-bar", "indicator", "Explorer map status bar", (401, 76, 412, 102),
              {(0, 255, 0)}, "painted-status")
    return {**p.location(), "tile_xy": list(selected)}


def capture_stage(driver, ocr, folder, phase, reader, expected):
    locations = STARTUP.settled(driver, ocr, folder, phase, reader, ocr)
    world = CLASSIC.saved.scenario.state(driver)
    if world != expected:
        raise ProtocolError(f"Original Monolith route actor projection differs at {phase}")
    paths, tiles = explore.travel.native_observe(driver, world, CELLS[:3])
    return {"id": phase, "locations": locations, "world": world, "waypoints": paths, "tiles": tiles,
            "exploration_flags": explore.exploration_flags(driver, world)}


def route(driver, ocr, folder, initial, spec, accepted):
    prefix = []

    def match(phase, reader):
        checkpoint = capture_stage(driver, ocr, folder, phase, reader, initial)
        if canonical(checkpoint) != canonical(accepted[len(prefix)]):
            raise ProtocolError(f"Original Monolith route differs from the accepted Explore prefix at {phase}")
        prefix.append(checkpoint)
        return checkpoint["locations"]

    start = match("loaded-map", lambda image, vision: explore.baseline.map_view(image, vision, False))
    CLASSIC.saved.first.press(driver, ["Tab"] * 4)
    match("unspent-field-rover", explore.field_rover)
    menu, = (row for row in start["elements"] if row["id"] == "menu")
    STARTUP.click(driver, menu["bounds"])
    root = match("action-headings", lambda image, _ocr: explore.vehicle.root_menu(image))
    action, = (row for row in root["headers"] if row["label"] == "ACTION")
    STARTUP.click(driver, action["bounds"])
    command = match("explore-command", explore.actions)
    element, = (row for row in command["elements"] if row["id"] == command["explore_command"])
    before = tile_fields(driver)
    seed = spec["rng_seed_before_explore"]
    receipt = explore.travel.seed_before_turn(driver, folder, seed)
    movement = explore.sample_dispatch(driver, folder, element["bounds"])
    if movement != EXPECTED_PATH:
        raise ProtocolError("Original Monolith Rover sampled path differs from its actual pilot")
    moved = explore.explored_world(initial)
    found = capture_stage(driver, ocr, folder, "monolith-notice", notice, moved)
    found["movement"] = movement
    found["tile_fields"] = tile_fields(driver)
    destination = next(row for row in found["tile_fields"] if row["tile_xy"] == list(explore.TARGET))
    if destination["item_word"] != 0x10103002:
        raise ProtocolError(f"Original Monolith destination item word differs at {destination['item_word']:#010x}")
    ok, = (row for row in found["locations"]["elements"] if row["id"] == "ok")
    STARTUP.click(driver, ok["bounds"])
    applied = capture_stage(
        driver, ocr, folder, "notice-acknowledged", lambda image, vision: map_view(image, vision, False), moved)
    applied["tile_fields"] = tile_fields(driver)
    mark, = (row for row in applied["locations"]["elements"] if row["id"] == "explorer-markings")
    x, y = spec["reselect_point"]
    left, top, right, bottom = mark["bounds"]
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError("Original Monolith reselect point falls outside the measured Rover sprite")
    driver.click(x, y)
    selected = capture_stage(
        driver, ocr, folder, "rover-reselected", lambda image, vision: map_view(image, vision, True), moved)
    selected["input_viewport_point"] = [x, y]
    selected["tile_fields"] = tile_fields(driver)
    if found["tile_fields"] != applied["tile_fields"] or applied["tile_fields"] != selected["tile_fields"]:
        raise ProtocolError("Original Monolith tile did not survive acknowledgement and reselection")
    return before, [found, applied, selected], receipt


def capture(args, folder, spec):
    origin, compact = folder / "source", folder / "compact"
    origin.mkdir()
    compact.mkdir()
    original_suite = read_json(explore.CASES)
    original_case, = original_suite["cases"]
    matched = validate_observations(read_json(PREFIX), original_suite)[original_case["id"]]
    if spec["viewport"] != list(STARTUP.SIZE):
        raise ProtocolError("Expected the original physical 800×600 viewport")

    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, _, _ = CLASSIC.source_save.source_capture(args, ocr, origin, original_case["input"])
        driver = close.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        path = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        if path.exists():
            raise ProtocolError("Original Monolith save destination already exists")
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, path)
        STARTUP.load_conquer(driver, ocr, compact)
        before, trace, receipt = route(driver, ocr, compact, stages[-1]["world"], spec, matched["trace"][:4])
        if path.read_bytes() != save.read_bytes():
            raise ProtocolError("Original Monolith route changed the private source save")
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        "space": explore.vehicle.stock.spatial.VIEWPORT_SPACE, "size": spec["viewport"],
        "source": {"case": original_case["id"], "matched_explore_checkpoints": 4},
        "rng": {"seed": spec["rng_seed_before_explore"], "readback": receipt},
        "before_discovery": before, "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    cases = read_json(CASES)
    if load_request() != probe_request(cases):
        raise ProtocolError("Expected the declared original compact Monolith discovery")
    case, = cases["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    folder = Path(tempfile.mkdtemp(prefix="classic-monolith-800-", dir=args.artifacts))
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original Monolith recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
