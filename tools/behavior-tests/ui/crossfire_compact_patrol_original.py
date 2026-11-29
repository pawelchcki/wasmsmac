#!/usr/bin/env python3
"""Measure the original compact Patrol cursor, drag, commitment and route display."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_map_grid_original as grid
from ui import original_xfixes_cursor as xcursor
from ui import scout_patrol_locations_original as patrol


CASES = Path(__file__).with_name("cases") / "crossfire-compact-patrol.json"
WIDE_REFERENCE = CASES.parent.parent / "observations" / "smacx-gog-2.0-scout-patrol-locations.json"
SETUP, SMALL = prefs.setup, prefs.small
TARGET_INK = {(219, 205, 22), (113, 103, 15), (143, 140, 18),
              (193, 173, 26), (82, 66, 12), (235, 232, 62)}
GREEN = (0, 255, 0)


def targeting_cursor(image, point):
    x, y = point
    pixels = {
        (px, py) for px in range(max(0, x - 18), min(image.width, x + 20))
        for py in range(max(0, y - 18), min(image.height, y + 20))
        if image.getpixel((px, py)) in TARGET_INK
    }
    if not pixels:
        return None
    label = "Original Patrol targeting cursor"
    result = grid.paint_mask(label, pixels)
    left, top, right, bottom = result["bounds"]
    result["clipped"] = left == 0 or top == 0 or right == image.width or bottom == image.height
    result["anchor_viewport_point"] = point
    return result


def route_ink(image, start, end):
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy
    return {
        (x, y)
        for y in range(min(sy, ey) - 4, max(sy, ey) + 4)
        for x in range(min(sx, ex) - 6, max(sx, ex) + 5)
        if abs((x - sx) * dy - (y - sy) * dx) <= 2 * abs(dy) and image.getpixel((x, y)) == GREEN
    }


def observe(driver, image, vision, reader, phase, pointers, expected, start, end):
    world, camera, selected, relations = patrol.read_state(driver)
    if (world, camera, selected, relations) != expected:
        raise SETUP.VisionError(f"Original compact Patrol native state has not settled at {phase}")
    native_cursor = reader.read(SETUP.SIZE)
    if native_cursor["hotspot_viewport_point"] != pointers[phase]:
        raise SETUP.VisionError("Original Patrol pointer position has not settled")
    software = targeting_cursor(image, pointers[phase])
    aiming = phase in ("patrol-mode", "drag-preview")
    if bool(software) != aiming or native_cursor["visible"] == aiming:
        raise SETUP.VisionError("Original Patrol software and X server cursor states have not settled")
    preview = patrol.measure_arrow(image, start, end) if phase == "drag-preview" else None
    if phase == "route-accepted" and route_ink(image, start, end):
        raise SETUP.VisionError("Green Patrol route still drawn before Show Patrol Orders")
    scout = next(actor for actor in world["units"] if actor["runtime_id"] == 0)
    return {
        "id": phase, "selected": selected, "native_camera_fields": camera,
        "scout": {**scout, "tile_xy": [scout["x"], scout["y"]]},
        "x_cursor": native_cursor, "targeting_cursor": software, "route_preview": preview,
        "hud": SETUP.read_map(image, vision),
        "turn": world["turn"],
    }


def display_frames(driver, vision, reader, folder, spec, expected, start, end):
    required = {(tuple(row["bounds"]), row["ink_pixel_count"]) for row in spec["display_frames"]}
    observed = {}
    deadline = time.monotonic() + spec["display_sampling_seconds"]
    for index in range(80):
        if time.monotonic() >= deadline:
            break
        path = folder / f"show-orders-{index:02}.png"
        driver.snapshot(path)
        with vision.Image.open(path) as shot:
            if shot.size != SETUP.SIZE:
                raise ProtocolError("Original Patrol screenshot size changed")
            image = shot.convert("RGB")
        ink = route_ink(image, start, end)
        if ink:
            xs, ys = zip(*ink)
            signature = ((min(xs), min(ys), max(xs) + 1, max(ys) + 1), len(ink))
            if signature in required:
                point = observe(driver, image, vision, reader, "show-patrol-orders",
                                     {"show-patrol-orders": end}, expected, start, end)
                observed[signature] = {
                    "label": "Committed Patrol route paint", "bounds": list(signature[0]),
                    "ink_pixel_count": signature[1], "start_viewport_point": start, "destination_viewport_point": end,
                }
                if set(observed) == required:
                    point["route_frames"] = [observed[signature] for signature in sorted(required)]
                    return point
        time.sleep(.1)
    raise ProtocolError(f"Original Show Patrol Orders did not draw both observed footprints: {sorted(observed)}")


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected compact original Patrol viewport")
    wide = read_json(WIDE_REFERENCE)
    wide_route, = validate_observations(wide, read_json(patrol.CASES)).values()
    far, = [phase for phase in wide_route["trace"] if phase["id"] == "far-endpoint"]
    if wide["repeat"] != 2 or [far["world"]["units"][0][axis] for axis in ("x", "y")] != spec["destination_tile"]:
        raise ProtocolError("Expected the verified original far-endpoint transition")
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(prefs.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env.update(PULSE_SERVER=audio["PULSE_SERVER"], PULSE_SINK=prefs.sink.SINK)
        vision = prefs.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = prefs.original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        SMALL.launch_original(driver, spec["video_mode"])
        SETUP.start_world(driver, vision, folder, spec["seed"])
        reader = cleanup.enter_context(xcursor.connect(driver.env["DISPLAY"]))
        opening = patrol.read_state(driver)
        world, camera, selected, relations = opening
        if world != SETUP.baselines()[0] or selected != [1, 0]:
            raise ProtocolError("Compact Patrol differs from the pinned original opening")
        start, end = (patrol.pixel_for(spec[key], camera) for key in ("start_tile", "destination_tile"))
        parked = spec["parked_point"]
        pointers = {"opening": parked, "patrol-mode": parked, "drag-preview": end, "route-accepted": end}
        preferences, _ = prefs.read_state(driver)
        if preferences["pause_at_end"]:
            raise ProtocolError("Original compact Patrol route requires Pause at End of Turn off")
        accepted = far["world"], camera, far["selected"], far["diplomacy"]

        def collect(phase, expected):
            path = folder / f"{phase}.png"
            return SETUP.settle(driver, vision, path, lambda image: observe(
                driver, image, vision, reader, phase, pointers, expected, start, end))

        patrol.mouse(driver, "mousemove", *parked)
        points = [collect("opening", opening)]
        patrol.original.base.raw_key(driver, "p")
        points.append(collect("patrol-mode", opening))
        patrol.mouse(driver, "mousemove", "--sync", *start, "mousedown", 1)
        try:
            time.sleep(.25)
            patrol.mouse(driver, "mousemove", "--sync", *end)
            points.append(collect("drag-preview", opening))
        finally:
            patrol.mouse(driver, "mouseup", 1)
        points.append(collect("route-accepted", accepted))
        patrol.original.base.raw_key(driver, "shift+p")
        points.append(display_frames(driver, vision, reader, folder, spec, accepted, start, end))
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original Patrol route changed the display")
        reference = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                         ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return reference, {
            "space": prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
            "opening_world": world, "accepted_world": far["world"],
            "diplomacy": {"opening": relations, "accepted": far["diplomacy"]},
            "pause_at_end": preferences["pause_at_end"], "trace": points,
        }


def fingerprint():
    sources = (Path(__file__), CASES, Path(patrol.__file__), patrol.CASES, WIDE_REFERENCE, Path(xcursor.__file__))
    dependencies = prefs.fingerprint() + grid.fingerprint() + patrol.anchors.fingerprint() + patrol.market.fingerprint()
    return sha256(b"".join(path.read_bytes() for path in sources) + dependencies.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected declared original compact Patrol input")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="patrol-display-", dir=args.artifacts))
    initial = fingerprint()
    reference, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError("Original compact Patrol recorder changed during capture")
    write_response(dict(reference, adapter_sha256=initial), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
