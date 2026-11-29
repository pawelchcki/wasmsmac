#!/usr/bin/env python3
"""Record original Name and Erase selection beside two compact map landmarks."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import crossfire_compact_landmark_erase_original as erase
from ui import crossfire_compact_landmark_original as prior


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-compact-landmark-neighbors.json"
SETUP, SMALL, MENUS = prior.SETUP, prior.SMALL, prior.menus
LANDMARK, PREFS = prior.landmark, prior.prefs
SOURCE_SHA = "7b2809139e161fbc5ed00b7ac8eeb7c0e3499b2c9eeebffa542238c49f9e03d3"
LABELS = {
    (18, 66): {(21, 67): (520, 246, 637, 274), (18, 66): (365, 226, 501, 250)},
    (21, 67): {(21, 67): (365, 226, 501, 250), (18, 66): (231, 201, 344, 225)},
    (20, 66): {(21, 67): (432, 245, 550, 275), (18, 66): (276, 226, 395, 251)},
}
PEAK, BASIN = "TRACE PEAK", "TRACE BASIN"


def route(spec):
    plan, numbered = [], []
    for ordinal, placement in zip(("first", "second"), spec["placements"], strict=True):
        tile, label = placement["tile"], placement["label"]
        before = {"cursor": tile, "landmarks": numbered.copy()}
        numbered.append({"slot": len(numbered), "tile": tile, "label": label})
        after = {"cursor": tile, "landmarks": numbered.copy()}
        plan.extend([
            {"id": f"{ordinal}-tile", "view": "map", "click": placement["click"], **before},
            {"id": f"{ordinal}-parent", "view": "parent", "action": "menu", **before},
            {"id": f"{ordinal}-commands", "view": "commands", "action": "header", **before},
            {"id": f"{ordinal}-blank", "view": "name", "action": "name", **before},
            {"id": f"{ordinal}-added", "view": "parent", "type": label, "action": "ok", **after},
            {"id": f"{ordinal}-map", "view": "map", "action": "menu", **after},
        ])
    survivor, = [dict(marker, slot=0) for marker in numbered if marker["label"] == BASIN]
    middle = {"cursor": spec["shared_cursor"], "landmarks": numbered}
    cleared = {**middle, "landmarks": [survivor]}
    return plan + [
        {"id": "shared-cursor", "view": "map", "click": spec["shared_cursor_click"], **middle},
        {"id": "shared-parent", "view": "parent", "action": "menu", **middle},
        {"id": "shared-commands", "view": "commands", "action": "header", **middle},
        {"id": "selected-name", "view": "name", "action": "name", "draft": PEAK, "selected": True, **middle},
        {"id": "name-canceled", "view": "parent", "action": "cancel", **middle},
        {"id": "erase-commands", "view": "commands", "action": "header", **middle},
        {"id": "erase-default", "view": "confirm", "action": "erase", "choice": "NO", **middle},
        {"id": "erase-selected", "view": "confirm", "key": "Down", "choice": "YES", **middle},
        {"id": "removed-parent", "view": "parent", "key": "Return", **cleared},
        {"id": "surviving-label", "view": "map", "action": "menu", **cleared},
    ]


def labels(image, vision, cursor, landmarks):
    table = {tuple(marker["tile"]): marker for marker in landmarks}
    paint = []
    for tile, area in LABELS[tuple(cursor)].items():
        record = table.pop(tile, None)
        if record:
            result = SETUP.text(image, vision, area, prior.NAME_INK, record["label"])
            paint.append({**result, "tile_xy": record["tile"], "native_slot": record["slot"]})
        elif any(pixel in prior.NAME_INK for pixel in image.crop(area).getdata()):
            raise SETUP.VisionError("Original world still paints an unoccupied landmark region")
    if table:
        raise ProtocolError("The original landmark route has an unmeasured native label")
    return paint


def action(driver, step, previous):
    if step.get("action") in ("name", "erase"):
        rows = previous["paint"]["menu"]["cascade"]["rows"]
        control, = [row for row in rows if row.get("label") == f'{step["action"].upper()} LANDMARK']
        return prior.click(driver, control["glyph_bounds"])
    return prior.act(driver, step, previous)


def fingerprint():
    return sha256(erase.fingerprint().encode() + Path(__file__).read_bytes() + CASES.read_bytes()).hexdigest()


def start(driver, vision, folder, opening):
    maps = driver.work / "game/maps"
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == ".mp":
            path.unlink()
    terrain = PREFS.original.base.arid_map()
    (maps / "PLANET.MP").write_bytes(terrain)
    SMALL.launch_original(driver, opening["video_mode"])
    SETUP.start_world(driver, vision, folder, opening["seed"])
    return sha256(terrain).hexdigest()


def capture(args, case, folder, source, opening):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected physical 800×600 for the original neighboring landmarks")
    map_rows = read_json(MENUS.CASES)["cases"][0]["input"]["transcript"]["map"]
    map_rows[0] = dict(map_rows[0], label="MOVE UNITS", caption_sha256=erase.VIEW_COMMAND)
    with ExitStack() as cleanup:
        sound = cleanup.enter_context(PREFS.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env.update(PULSE_SERVER=sound["PULSE_SERVER"], PULSE_SINK=PREFS.sink.SINK)
        vision = PREFS.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        terrain = start(driver, vision, folder, opening)
        world = PREFS.original.native(driver)
        if canonical(world) != canonical(source["world"]) or canonical(desktop) != canonical(source["desktop"]):
            raise ProtocolError("Original opposing landmark placements have different openings")
        identities = PREFS.original.Identity(world)
        tiles, relationships = source["world_locations"], source["relationships"]
        previous = None
        for step, expected in zip(opening["steps"][:2], source["trace"][:2], strict=True):
            pointer = prior.act(driver, step, previous)
            previous = SETUP.settle(driver, vision, folder / f'opening-{step["id"]}.png', lambda image: prior.observe(
                driver, image, vision, step, opening, world, identities, tiles, relationships, pointer))
            if canonical(previous) != canonical(expected):
                raise ProtocolError(f'Original landmark opening differs at {step["id"]}')

        def read(image, step, pointer):
            state = LANDMARK.native_controls(driver, world, identities)
            if (LANDMARK.census.tiles_at_checkpoint(driver, world["map"]) != tiles or
                    LANDMARK.diplomacy.native_diplomacy(driver)["relationships"] != relationships):
                raise ProtocolError("Original landmark inputs changed a guarded terrain or relationship record")
            view, cursor = step["view"], step["cursor"]
            if (state["landmarks"] != step["landmarks"] or state["cursor"] != cursor or
                    state["camera"]["target_tile_xy"] != cursor or state["mode"] != 0 or
                    state["modal"] != int(view in ("name", "confirm", "commands"))):
                raise SETUP.VisionError("Original neighboring landmarks, selection, or modal have not settled")
            if view == "name":
                paint = {"dialog": prior.name_dialog(image, vision, step, opening["text_shapes"])}
            elif view == "confirm":
                paint = {"dialog": erase.confirmation(image, vision, PEAK, step["choice"])}
            elif view == "commands":
                paint = MENUS.paint(image, vision, {"root": True, "cascade": "map", "heading": "map"}, {"map": map_rows})
            else:
                paint = MENUS.paint(image, vision, {"root": view == "parent"}, {})
                if view == "map":
                    paint["labels"] = labels(image, vision, cursor, state["landmarks"])
            checkpoint = {"id": step["id"], "native": state, "paint": paint}
            if pointer:
                checkpoint["input_viewport_point"] = pointer
            return checkpoint

        trace = []
        for step in route(spec):
            pointer = action(driver, step, previous)
            previous = SETUP.settle(driver, vision, folder / f'{step["id"]}.png', lambda image: read(image, step, pointer))
            trace.append(previous)
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original neighboring landmark route changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=terrain,
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
    return metadata, {"space": PREFS.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
                      "opening_sha256": SOURCE_SHA, "opening_checkpoints": 2, "world": world, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or sha256(erase.PREFIX.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ProtocolError("Expected the declared neighboring landmark inputs and frozen opening")
    suite = read_json(prior.CASES)
    opening, = suite["cases"]
    source = validate_observations(read_json(erase.PREFIX), suite)[opening["id"]]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    initial = fingerprint()
    observations = []
    reference = None
    for case in request["cases"]:
        folder = Path(tempfile.mkdtemp(prefix=f'{case["id"]}-', dir=args.artifacts))
        metadata, output = capture(args, case, folder, source, opening["input"])
        if reference is not None and reference != metadata:
            raise ProtocolError("Original opposing placement orders used different reference runtimes")
        reference = metadata
        observations.append({"id": case["id"], "status": "ok", "output": output})
    if initial != fingerprint():
        raise ProtocolError("Original neighboring landmark recorder changed during capture")
    write_response(dict(reference, adapter_sha256=initial), observations)


if __name__ == "__main__":
    main()
