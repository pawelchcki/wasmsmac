#!/usr/bin/env python3
"""Measure actual original Standard and Full Zoom menu commands on a compact display."""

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
from state_trace import original
from ui import crossfire_map_zoom_original as relative
from ui import original_audio_monitor as sink
from ui import spatial
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-map-zoom-presets.json"
PREVIOUS = UI / "observations/smacx-gog-2.0-crossfire-map-zoom.json"
CONTRACT = "ui.crossfire_map_zoom_presets.v1"
compact, setup, small = relative.compact, relative.setup, relative.small
zoom_anchor = relative.large_zoom.anchor
SCENE_SCOPE = (142, 0, 800, 342)
LAND = {(79, 41, 41), (113, 61, 49), (122, 65, 51), (104, 56, 47)}
GRID = {(13, 28, 48)}
NAME = {(16, 228, 0)}
OWNED_MARKER = {(0, 235, 0)}
SCOUT = {zoom_anchor.SCOUT_HIGHLIGHT_COLOR}
CAMERA_LEVELS = {
    0: ((96, 48), (10, 58), (0, 0)),
    -6: ((64, 32), (6, 54), (0, 0)),
    16: ((200, 100), (14, 62), (0, 0)),
    -14: ((8, 4), (38, 4), (320, 113)),
}


def fingerprint():
    digest = sha256(relative.fingerprint().encode())
    for source in (Path(__file__), CASES, PREVIOUS):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def original_visibility(driver, identities, expect_frame, image):
    widgets = compact.widget_projection(driver, identities, "world-map")
    rect = widgets["world-map"]["native_bounds"]
    paint = compact.optional_bounds(image, rect, compact.WHITE)
    if (paint is not None) != expect_frame:
        raise VisionError("original World Map frame has not settled after the preset")
    if paint:
        x1, y1, x2, y2 = paint
        if not all(image.getpixel((x, y)) in compact.WHITE for x, y in (
            (x1 + 1, y1), (x2 - 2, y1), (x1, y2 - 2), (x2 - 1, y2 - 2),
        )):
            raise VisionError("original World Map frame does not show its painted corners")
    return {"label": "World Map", "frame_bounds": paint, "native_bounds": rect,
            "terrain_bounds": relative.bounds(image, rect, compact.LAND)}


def labels(image, vision, name, scale):
    bands = setup.paint.color_bands(image, SCENE_SCOPE, NAME, gap=0)
    if scale == -14:
        if bands:
            raise VisionError("original Full Zoom Out still paints city labels")
        return None, None
    matches = []
    for band in bands:
        try:
            if zoom_anchor.read_name(image, vision, band) == name.upper():
                matches.append(band)
        except VisionError:
            continue
    if len(matches) != 1:
        raise VisionError("original preset map does not yet paint the unique native home name")
    label = matches[0]
    left, _, right, bottom = label
    project = setup.text(image, vision, (left - 10, bottom, right + 10, bottom + 15), NAME)
    allowed = {"(GOV: FORMERS)", "{GOV: FORMERS)"} if scale == -6 else {"(GOV: FORMERS)"}
    if project["label"] not in allowed:
        raise VisionError("original preset Formers label has not settled")
    project["label"] = "(GOV: FORMERS)"
    return label, project


def scene(image, vision, base, unit, name, scale):
    city_name, project = labels(image, vision, name, scale)
    scout = compact.optional_bounds(image, SCENE_SCOPE, SCOUT)
    if scale == -14:
        if scout is not None:
            raise VisionError("original Full Zoom Out still paints the normal Scout highlight")
        grid = relative.bounds(image, SCENE_SCOPE, GRID)
        marker = relative.bounds(image, tuple(grid), OWNED_MARKER)
        if (marker[2] - marker[0], marker[3] - marker[1]) != (4, 4):
            raise VisionError("original Full Zoom Out marker has not settled")
        overview_marker = {"label": "Full Zoom Out green marker", "bounds": marker}
        grid_paint = {"label": "Full Zoom Out main grid", "bounds": grid}
    else:
        if scout is None or scout[2] - scout[0] > 32 or scout[3] - scout[1] > 64:
            raise VisionError("original preset Scout highlight has not settled")
        overview_marker = grid_paint = None

    terrain = relative.bounds(image, SCENE_SCOPE, LAND)
    return {"terrain": {"label": "Main visible terrain", "bounds": terrain,
                        "clipped": any(extent == edge for extent, edge in zip(terrain, SCENE_SCOPE, strict=True))},
            "zoomed_out_grid": grid_paint, "zoomed_out_marker": overview_marker,
            "base_label": {"label": name.upper(), "id": base["id"], "tile_xy": [base["x"], base["y"]],
                           "tile_offset_bytes": base["tile_offset_bytes"], "bounds": city_name,
                           "visible": city_name is not None},
            "scout_highlight": {"label": "Scout Patrol highlight", "id": unit["id"], "tile_xy": [unit["x"], unit["y"]],
                                "tile_offset_bytes": unit["tile_offset_bytes"], "bounds": scout,
                                "visible": scout is not None},
            "production_label": project, "hud": compact.read_hud(image, vision)}


def observe(driver, image, vision, step, expected, ids, widget_ids):
    state = compact.registry.hud.map_state(driver)
    if (state["world"], state["owner_energy"]) != (expected["world"], expected["owner_energy"]):
        raise ProtocolError("original compact zoom preset changed the observed world")
    view = step["view"]
    native = {"mode": state["active_mode"], "unit_runtime_id": state["active_unit_runtime_id"],
              "modal_state": state["modal_state"]}
    wanted = {"mode": 1, "unit_runtime_id": 0, "modal_state": int(view == "map-menu")}
    if native != wanted:
        raise VisionError("original compact preset menu or selection has not settled")
    world = state["world"]
    base, unit, name, camera = zoom_anchor.native_scene(driver, world, ids.state(world, "core"))
    zoom = step["zoom"]
    observed = tuple(tuple(camera[key]) for key in ("pixels_per_tile_xy", "top_left_tile_xy", "pixel_origin_xy"))
    if camera["zoom_factor"] != zoom or camera["target_tile_xy"] != [19, 67] or observed != CAMERA_LEVELS[zoom]:
        raise VisionError("original compact zoom preset camera has not settled")
    menu_region = image.crop((4, 181, 133, 345))
    colors = menu_region.getcolors(menu_region.width * menu_region.height)
    menu_open = sum(count for count, rgb in colors if rgb in relative.menu.HEADER_BACKGROUND) > 2000
    if menu_open != (view != "map"):
        raise VisionError("original compact preset parent menu has not settled")
    menu = None if view == "map" else relative.painted_menu(image, vision, view == "map-menu")
    scenery = None if view == "map-menu" else scene(image, vision, base, unit, name, zoom)
    return {"native_selection": native, "camera": camera, "menu": menu, "scene": scenery,
            "world_map": original_visibility(driver, widget_ids, step["overview"], image)}


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("original compact zoom presets require a physical 800×600 X display")
    previous, = read_json(PREVIOUS)["observations"]
    baseline = previous["output"]
    stable_cascade = next(point["menu"] for point in baseline["trace"] if point["id"] == "map-menu")
    with ExitStack() as close:
        audio = close.enter_context(sink.private_sink(folder))
        driver = small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = audio["PULSE_SERVER"]
        driver.env["PULSE_SINK"] = sink.SINK
        vision = setup.MenuVision()
        close.callback(vision.close)
        display = small.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        small.launch_original(driver, spec["video_mode"])
        setup.start_world(driver, vision, folder, spec["seed"])
        compact.move_pointer(driver, compact.NEUTRAL)
        opened = compact.registry.hud.map_state(driver)
        world = opened["world"]
        reserves = compact.energy.read_savings(driver)
        if (world, reserves) != (baseline["world"], baseline["energy_reserves"]):
            raise ProtocolError("original compact presets differ from the frozen relative zoom opening")
        trace, ids, widget_ids = [], original.Identity(world), {}
        for step in spec["steps"]:
            action = relative.perform(driver, step, trace[-1], world) if trace else None
            identity = step["id"]
            point = setup.settle(driver, vision, folder / f"{identity}.png",
                                 lambda image: observe(driver, image, vision, step, opened, ids, widget_ids))
            if compact.energy.read_savings(driver) != reserves:
                raise ProtocolError(f"original compact zoom preset changed a guarded treasury at {identity}")
            if step["view"] == "map-menu" and point["menu"] != stable_cascade:
                raise ProtocolError("original compact preset Map menu differs from its frozen geometry")
            trace.append({"id": identity, "action": action, **point})
        if small.device(driver) != display:
            raise ProtocolError("original display changed during compact preset navigation")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), ocr_version=vision.version,
                        ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "world": world, "energy_reserves": reserves, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("expected the declared original compact zoom preset case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-map-zoom-presets-800-", dir=args.artifacts))
    print(f"Private original compact zoom preset captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("original compact zoom preset recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px Map zoom preset capture failed: {error}")
