#!/usr/bin/env python3
"""Record original Alien Crossfire's active mouse cursor around the map and its menus."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_map_context_viewport_original as context
from ui import crossfire_map_zoom_original as zoom
from ui import crossfire_workshop_upgrade_original as native
from ui import original_xfixes_cursor as xcursor


CASES = Path(__file__).with_name("cases") / "crossfire-cursor-viewport.json"
SETUP, SMALL = prefs.setup, prefs.small
CURSOR_SOURCE = "XFixesGetCursorImage on the original private X display"


def perform(driver, step, previous):
    op = step["action"]
    point = step["pointer"]
    if op == "escape":
        prefs.original.base.raw_key(driver, "Escape")
    elif op == "right-click":
        context.perform(driver, {"right_click": point}, None)
        return
    elif op == "open-action":
        left, top, right, bottom = previous["target"]["bounds"]
        if not (left <= point[0] < right and top <= point[1] < bottom):
            raise ProtocolError("Action input misses the original painted row")
        subprocess.run(["xdotool", "mousemove", "--sync", *map(str, point), "click", "1"],
                       env=driver.env, check=True, timeout=10)
        return
    subprocess.run(["xdotool", "mousemove", "--sync", *map(str, point)], env=driver.env, check=True, timeout=10)


def map_target(image, vision, target, actors):
    if target == "city-label":
        return prefs.read_map(image, vision, True)["base_label"]
    if target == "menu-label":
        white, black = {(255, 255, 255)}, {(0, 0, 0)}
        glyph = SETUP.text(image, vision, (33, 363, 90, 376), black, "MENU")
        tooltip = prefs.spatial.measure_bounds(image, (0, 344, 190, 364), lambda pixel: pixel in white)
        left, top, right, bottom = tooltip
        horizontal = ((x, y) for y in (top, bottom - 1) for x in range(left, right))
        vertical = ((x, y) for x in (left, right - 1) for y in range(top, bottom))
        if any(image.getpixel(point) not in white for edge in (horizontal, vertical) for point in edge):
            raise SETUP.VisionError("Original hovered HUD Menu tooltip border has not settled")
        caption = SETUP.text(image, vision, (left + 1, top + 1, right - 1, bottom - 1),
                             white, "ACTIVATE THE MAIN GAME MENU")
        return {**glyph, "hovered": True, "tooltip": {
            "label": caption["label"], "bounds": tooltip, "glyph_bounds": caption["bounds"],
            "viewport_edges": ["left"] if left == 0 else [],
        }}
    if target == "scout-highlight":
        base, unit, name, _ = actors
        return zoom.compact.paint_anchors(image, vision, base, unit, name, True)["scout_highlight"]
    return None


def observe(driver, image, vision, reader, step, world, identities, baseline, camera, transcripts):
    current = native.read_native(driver)
    if native.map_state(current) != baseline or prefs.original.native(driver) != world:
        raise ProtocolError("Cursor route changed the guarded original world")
    actors = zoom.large_zoom.anchor.native_scene(driver, world, identities.state(world, "core"))
    if actors[-1] != camera:
        raise ProtocolError("Cursor route changed the original camera")
    panel = step.get("panel")
    if current["modal_state"] != int(panel is not None):
        raise SETUP.VisionError("Original mouse target modal has not settled")
    cursor = reader.read(SETUP.SIZE)
    if cursor["hotspot_viewport_point"] != step["pointer"] or not cursor["visible"]:
        raise SETUP.VisionError("Original X pointer has not settled on the requested target")
    overlay = target = None
    if panel is not None:
        focused = step.get("focus")
        menu = context.context_menu(image, 529 if panel == "near" else 573, panel, transcripts[panel], focused)
        overlay = {key: menu[key] for key in ("heading", "bounds", "frame_bounds")}
        if focused is not None:
            target = menu["rows"][focused]
    else:
        target = map_target(image, vision, step.get("target"), actors)
    if target:
        x, y = cursor["hotspot_viewport_point"]
        left, top, right, bottom = target["bounds"]
        if not (left <= x < right and top <= y < bottom):
            raise SETUP.VisionError("Original pointer hotspot misses the observed target")
    return {
        "id": step["id"], "cursor": cursor, "overlay": overlay, "target": target,
        "camera": actors[-1], "native_modal": current["modal_state"],
        "native_selection": current["map_selection"],
    }


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected the original 800×600 cursor viewport")
    transcripts = read_json(context.CASES)["cases"][0]["input"]["transcripts"]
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
        world = prefs.original.native(driver)
        if world != SETUP.baselines()[0]:
            raise ProtocolError("Original cursor route differs from its pinned opening")
        identities = prefs.original.Identity(world)
        camera = zoom.large_zoom.anchor.native_scene(driver, world, identities.state(world, "core"))[-1]
        baseline = native.map_state(native.read_native(driver))
        reader = cleanup.enter_context(xcursor.connect(driver.env["DISPLAY"]))
        trace = []
        for step in spec["steps"]:
            perform(driver, step, trace[-1] if trace else None)
            frame = folder / f'{step["id"]}.png'
            trace.append(SETUP.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, reader, step, world, identities, baseline, camera, transcripts)))
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original cursor route changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version,
                        cursor_source=CURSOR_SOURCE)
        return metadata, {"space": prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
                          "world": world, "energy": baseline["energy"], "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the original compact mouse cursor route")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="compact-cursor-", dir=args.artifacts))
    metadata, output = capture(args, case, folder)
    sources = (Path(__file__), Path(xcursor.__file__), CASES, Path(context.__file__), context.CASES)
    dependencies = prefs.fingerprint() + context.menu.fingerprint() + zoom.fingerprint() + native.fingerprint()
    digest = sha256(b"".join(path.read_bytes() for path in sources) + dependencies.encode()).hexdigest()
    write_response(dict(metadata, adapter_sha256=digest), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
