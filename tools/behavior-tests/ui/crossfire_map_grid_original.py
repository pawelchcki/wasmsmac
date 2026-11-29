#!/usr/bin/env python3
"""Measure original compact map and base grid paint under both native switches."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_ingame_menu_viewport_original as menu
from ui import crossfire_map_zoom_original as zoom
from ui import crossfire_workshop_upgrade_original as native


CASES = Path(__file__).with_name("cases") / "crossfire-map-grid.json"
SETUP, SMALL = prefs.setup, prefs.small
MAP_SCOPE = (0, 0, 800, 342)
MAP_GRID_HIDE_BIT = 0x100
BASE_GRID_SHOW_BIT = 0x200
BASE_GRID_RGB = (255, 0, 0)
KEYS = {"toggle-map-grid": "ctrl+g", "toggle-base-grid": "ctrl+shift+g"}
MENU_ACTIONS = {
    "open-menu": {"input": "menu"},
    "close-menu": {"input": "menu"},
    "open-map": {"input": "header", "heading": "map"},
    "focus-map-grid": {"input": "hover", "row": 10},
    "click-map-grid": {"input": "row", "row": 10},
}
SELECTED_ROWS = (10, 11)


def map_preferences(driver):
    memory = prefs.original.NativeMemory(driver)
    try:
        word = memory.image_word(prefs.GAME_PREFERENCES)
    finally:
        memory.close()
    return {"map_grid_hidden_bit": bool(word & MAP_GRID_HIDE_BIT),
            "base_grid_shown_bit": bool(word & BASE_GRID_SHOW_BIT)}


def runs(pixels):
    """Turn observed pixel positions into disjoint half-open one-row rectangles."""
    rows = defaultdict(list)
    for x, y in pixels:
        rows[y].append(x)
    result = []
    for y, row in sorted(rows.items()):
        left = right = None
        for x in sorted(row):
            if right != x:
                if right is not None:
                    result.append([left, y, right, y + 1])
                left = x
            right = x + 1
        result.append([left, y, right, y + 1])
    return result


def paint_mask(label, pixels):
    if not pixels:
        raise ProtocolError(f"Original {label} sample has no observed ink")
    x, y = zip(*pixels)
    return {
        "label": label, "visible": True,
        "bounds": [min(x), min(y), max(x) + 1, max(y) + 1],
        "ink_pixel_count": len(pixels),
        "pixel_row_bounds": runs(pixels),
    }


def grid_paint(frames, image_factory, volatile_area):
    labels = ("grids-off", "map-grid-on", "both-grids-on", "base-grid-on", "grids-restored")
    width, height = MAP_SCOPE[2:]
    pixel_sets = []
    for state in labels:
        image = image_factory.frombytes("RGB", (width, height), frames[state])
        pixel_sets.append(list(image.getdata()))
    initial, map_only, both, base_only, restored = pixel_sets
    shared_map, both_red, base_red = set(), set(), set()
    map_palette = Counter()
    left, top, right, bottom = volatile_area
    samples = zip(initial, map_only, both, base_only, restored, strict=True)
    for index, (off, map_on, both_on, base_on, final) in enumerate(samples):
        x, y = index % width, index // width
        if left <= x < right and top <= y < bottom:
            continue
        if off != final:
            raise ProtocolError("Original terrain did not restore outside the declared varying paint")
        point = (x, y)
        if off != map_on and off == base_on and map_on == both_on:
            shared_map.add(point)
            map_palette[map_on] += 1
        if both_on == BASE_GRID_RGB:
            both_red.add(point)
        if base_on == BASE_GRID_RGB:
            base_red.add(point)
        if BASE_GRID_RGB in (off, map_on, final):
            raise ProtocolError("Original base grid red already occurs with the base grid disabled")
    shared = paint_mask("Map grid shared paint", shared_map)
    shared["paint_rgb_counts"] = [[*rgb, count] for rgb, count in sorted(map_palette.items())]
    both_base = paint_mask("Base grid red paint", both_red)
    return {
        "map-grid-on": {"map_grid": shared},
        "both-grids-on": {"map_grid": shared, "base_grid": both_base},
        "base-grid-on": {"base_grid": paint_mask("Base grid red paint", base_red)},
    }


def observe(driver, image, vision, step, world, ids, baseline, camera, transcript):
    current = native.read_native(driver)
    if native.map_state(current) != baseline or prefs.original.native(driver) != world:
        raise ProtocolError("Map grid route changed the guarded original world")
    current_camera = zoom.large_zoom.anchor.native_scene(driver, world, ids.state(world, "core"))[-1]
    if current_camera != camera:
        raise ProtocolError("Map grid route changed the original camera")
    recorded = map_preferences(driver)
    expected = {"map_grid_hidden_bit": not step["map_grid"], "base_grid_shown_bit": step["base_grid"]}
    if recorded != expected:
        raise SETUP.VisionError(f"Original native grid switches read {recorded}, expected {expected}")
    if current["modal_state"] != int("cascade" in step):
        raise SETUP.VisionError(f"Original native modal state has not settled from {current['modal_state']}")
    paint = menu.paint(image, vision, step, transcript)
    frame = None if paint["menu"] else image.crop(MAP_SCOPE).tobytes()
    return {"id": step["id"], "camera": current_camera, "native_preferences": recorded, **paint}, frame


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected the original compact map-grid viewport")
    transcript = read_json(menu.CASES)["cases"][0]["input"]["transcript"]
    focused_transcript = {**transcript, "map": list(transcript["map"])}
    focused_transcript["map"][10] = {
        **transcript["map"][10], "caption_sha256": spec["focused_map_caption_sha256"],
    }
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
        menu.root_map.move_pointer(driver, menu.root_map.NEUTRAL)
        world = prefs.original.native(driver)
        if world != SETUP.baselines()[0]:
            raise ProtocolError("Original map-grid route differs from its pinned opening")
        ids = prefs.original.Identity(world)
        camera = zoom.large_zoom.anchor.native_scene(driver, world, ids.state(world, "core"))[-1]
        baseline = native.map_state(native.read_native(driver))
        trace, frames = [], {}
        for step in spec["steps"]:
            action = step.get("action")
            input_event = None
            if action in MENU_ACTIONS:
                input_event = menu.choose(driver, MENU_ACTIONS[action], trace[-1])
            elif action in KEYS:
                prefs.original.base.raw_key(driver, KEYS[action])
            path = folder / f'{step["id"]}.png'
            active_transcript = focused_transcript if step.get("row") == 10 else transcript
            point, frame = SETUP.settle(driver, vision, path, lambda image: observe(
                driver, image, vision, step, world, ids, baseline, camera, active_transcript))
            if input_event:
                point["input_viewport_point"] = input_event["input_viewport_point"]
            trace.append(point)
            if frame is not None:
                frames[step["id"]] = frame
        ink = grid_paint(frames, vision.Image, spec["volatile_paint_region"])
        for point in trace:
            point["grid_paint"] = ink.get(point["id"], {})
            if point["menu"] and (cascade := point["menu"]["cascade"]):
                cascade["rows"] = [cascade["rows"][index] for index in SELECTED_ROWS]
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original map grid route changed the physical display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {
            "space": prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
            "world": world, "energy": baseline["energy"], "map_paint_scope_bounds": list(MAP_SCOPE),
            "scoped_off_paint_restored": True, "trace": trace,
        }


def fingerprint():
    sources = (Path(__file__), CASES)
    dependencies = prefs.fingerprint() + menu.fingerprint() + zoom.fingerprint() + native.fingerprint()
    return sha256(b"".join(path.read_bytes() for path in sources) + dependencies.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the original compact map-grid route")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="compact-map-grid-", dir=args.artifacts))
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError("Original map-grid recorder changed during capture")
    write_response(dict(metadata, adapter_sha256=initial), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
