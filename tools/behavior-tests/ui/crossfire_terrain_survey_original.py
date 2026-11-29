#!/usr/bin/env python3
"""Measure original compact Terrain Survey and the redraw from the flatten switch."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import world_locations_original as tiles
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_map_grid_original as grid
from ui import crossfire_map_zoom_original as zoom
from ui import crossfire_workshop_upgrade_original as native


CASES = Path(__file__).with_name("cases") / "crossfire-terrain-survey.json"
SETUP, SMALL = prefs.setup, prefs.small
SCOUT_SCOPE = (370, 140, 495, 235)
SCOUT_COLOR = zoom.large_zoom.anchor.SCOUT_HIGHLIGHT_COLOR
FLATTEN_MASK = 0x10000


def flags(driver):
    memory = prefs.original.NativeMemory(driver)
    try:
        more = memory.image_word(prefs.MORE_PREFERENCES)
    finally:
        memory.close()
    return {"show_base_names": bool(more & prefs.BASE_NAMES_MASK), "flattened_terrain": bool(more & FLATTEN_MASK)}


def indicators(image, vision, shown, base, scout):
    result = {}
    for key, region, label in prefs.MAP_LABELS:
        pixels = sum(pixel in prefs.MAP_LABEL_COLOR for pixel in image.crop(region).getdata())
        if bool(pixels) != shown:
            raise SETUP.VisionError(f"Original Terrain Survey has not settled for {label}")
        bounds = SETUP.text(image, vision, region, prefs.MAP_LABEL_COLOR, label)["bounds"] if shown else None
        result[key] = {"label": label, "visible": shown, "bounds": bounds, "ink_pixel_count": pixels,
                       "tile_xy": [base["x"], base["y"]], "entity_id": base["id"]}
    scout_box = zoom.compact.optional_bounds(image, SCOUT_SCOPE, {SCOUT_COLOR})
    if bool(scout_box) != shown:
        raise SETUP.VisionError("Original Terrain Survey Scout highlight has not settled")
    result["scout_highlight"] = {
        "label": "Scout Patrol highlight", "visible": shown, "bounds": scout_box,
        "tile_xy": [scout["x"], scout["y"]], "entity_id": scout["id"],
    }
    return result


def stable_crop(image, volatile_area):
    frame = image.crop(grid.MAP_SCOPE)
    left, top, right, bottom = volatile_area
    frame.paste((0, 0, 0), (left, top, right, bottom))
    return frame.tobytes()


def paint_difference(visible, surveyed):
    width, _ = grid.MAP_SCOPE[2:]
    changed = set()
    for index in range(0, len(visible), 3):
        if visible[index:index + 3] != surveyed[index:index + 3]:
            pixel = index // 3
            changed.add((pixel % width, pixel // width))
    return grid.paint_mask("Terrain Survey changed paint", changed)


def observe(driver, image, vision, step, spec, world, tile_census, ids, baseline, camera):
    current = native.read_native(driver)
    if native.map_state(current) != baseline or prefs.original.native(driver) != world:
        raise ProtocolError("Terrain Survey changed the guarded original world")
    if tiles.tiles_at_checkpoint(driver, world["map"]) != tile_census:
        raise ProtocolError("Terrain Survey changed the original tile census")
    base, scout, _, current_camera = zoom.large_zoom.anchor.native_scene(driver, world, ids.state(world, "core"))
    if current_camera != camera or current["modal_state"] != 0:
        raise ProtocolError("Terrain Survey changed the original camera or modal state")
    preferences = flags(driver)
    if preferences != {"show_base_names": True, "flattened_terrain": step.get("flatten", False)}:
        raise SETUP.VisionError("Original Terrain Survey preferences have not settled")
    shown = step["indicators"]
    point = {"id": step["id"], "camera": current_camera, "native_selection": current["map_selection"],
             "native_preferences": preferences, "indicators": indicators(image, vision, shown, base, scout),
             "hud": SETUP.read_map(image, vision)}
    return point, stable_crop(image, spec["volatile_paint_region"])


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected the original 800×600 Terrain Survey route")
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
        zoom.compact.move_pointer(driver, zoom.compact.NEUTRAL)
        world = prefs.original.native(driver)
        if world != SETUP.baselines()[0]:
            raise ProtocolError("Terrain Survey differs from the pinned original opening")
        tile_census = tiles.tiles_at_checkpoint(driver, world["map"])
        identities = prefs.original.Identity(world)
        camera = zoom.large_zoom.anchor.native_scene(driver, world, identities.state(world, "core"))[-1]
        baseline = native.map_state(native.read_native(driver))
        trace, frames = [], {}
        for step in spec["steps"]:
            if key := step.get("key"):
                prefs.original.base.raw_key(driver, key)
            if delay := step.get("wait_seconds"):
                time.sleep(delay)
            frame = folder / f'{step["id"]}.png'
            point, crop = SETUP.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, spec, world, tile_census, identities, baseline, camera))
            trace.append(point)
            frames[step["id"]] = crop
        opening, survey = frames["opening"], frames["terrain-survey"]
        for point in trace:
            identifier = point["id"]
            shown = point["indicators"]["base_label"]["visible"]
            if frames[identifier] != (opening if shown else survey):
                raise ProtocolError(f"Original Terrain Survey scoped paint differs at {identifier}")
        surveyed, = [point for point in trace if point["id"] == "terrain-survey"]
        surveyed["survey_paint_difference"] = paint_difference(opening, survey)
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original Terrain Survey changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {
            "space": prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
            "world": world, "world_locations": tile_census, "energy": baseline["energy"],
            "map_paint_scope_bounds": list(grid.MAP_SCOPE), "trace": trace,
        }


def fingerprint():
    sources = (Path(__file__), CASES)
    dependencies = prefs.fingerprint() + grid.fingerprint() + zoom.fingerprint() + native.fingerprint() + tiles.fingerprint()
    return sha256(b"".join(path.read_bytes() for path in sources) + dependencies.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Terrain Survey input")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="terrain-survey-", dir=args.artifacts))
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError("Original Terrain Survey recorder changed during capture")
    write_response(dict(metadata, adapter_sha256=initial), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
