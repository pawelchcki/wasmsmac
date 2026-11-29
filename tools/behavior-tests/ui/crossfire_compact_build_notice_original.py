#!/usr/bin/env python3
"""Trace original compact build-notice navigation and message erasure."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import base_window_widget_tree_original as city_tree
from ui import crossfire_hold_ten_original as hold
from ui import crossfire_workshop_upgrade_original as city
from ui import landmark_locations_original as map_scene
from ui import lower_hud_widget_tree_original as hud
from ui import resign_locations_original as popup


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-compact-build-notice.json"
PREFIX = UI / "observations/smacx-gog-2.0-crossfire-hold-ten.json"
PREFIX_SHA = "7ea5a94c0cc4f0e6c2056813c906cc82cc5d74a3c352f6f226e9b3a68201bf6b"
BUILD_SCOPE = (444, 419, 479, 431)
BUILD_COLOR = {(60, 148, 124)}
CHOICE_COLOR = {(176, 212, 235)}
SETUP, SMALL, PREFS = hold.SETUP, hold.SMALL, hold.prefs
CITY, AWAY = [19, 67], [21, 67]
WIDGETS = ("message-control", "information-control")


def fingerprint():
    digest = sha256((hold.fingerprint() + city.fingerprint() + hud.fingerprint() + map_scene.fingerprint()).encode())
    for path in (Path(__file__), CASES, PREFIX, Path(popup.__file__), Path(city_tree.__file__),
                 Path(city_tree.map_windows.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def controls(driver, identities, visible):
    widgets = {row["id"]: row for row in hud.read_tree(driver, identities) if row["id"] in WIDGETS}
    if widgets.keys() != set(WIDGETS) or any(row["subtree_visible"] != visible for row in widgets.values()):
        raise SETUP.VisionError("Original lower HUD message controls have not settled")
    return {key: {name: row[name] for name in ("id", "kind", "local_visible", "subtree_visible", "local_bounds",
                                                   "viewport_bounds")} for key, row in widgets.items()}


def build_notice(image, vision, visible):
    if visible:
        caption = SETUP.text(image, vision, BUILD_SCOPE, BUILD_COLOR, "BUILDS")
        return {**caption, "base_name": "Gaia's Landing", "project_built": "Formers", "tile_xy": CITY}
    if any(pixel in BUILD_COLOR for pixel in image.crop(BUILD_SCOPE).getdata()):
        raise SETUP.VisionError("Original Message Window still shows the build caption")
    return None


def message_choices(image, vision):
    choices = {}
    for caption, face, ink in (
        ("ZOOM TO MESSAGE", (460, 424, 583, 446), (472, 428, 575, 440)),
        ("ZOOM AND ERASE", (460, 450, 583, 474), (472, 455, 575, 467)),
    ):
        glyph = SETUP.text(image, vision, ink, CHOICE_COLOR, caption)
        choices[caption] = {"label": caption, "glyph_bounds": glyph["bounds"],
                            "bounds": popup.bounds(image, face, popup.NORMAL | popup.SELECTED)}
    return choices


def click(driver, box):
    left, top, right, bottom = box
    point = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*point)
    return point


def camera_state(words):
    return {"zoom_factor": words[0], "target_tile_xy": words[1:3], "top_left_tile_xy": words[3:5],
            "pixel_origin_xy": words[5:7], "pixels_per_tile_xy": [words[7], words[9]],
            "pixels_per_half_tile_xy": [words[8], words[10]]}


def city_widgets(driver):
    memory = city_tree.startup.NativeMemory(driver)
    registry = city_tree.registry
    try:
        root = memory.address(city_tree.picker.BASE_WINDOW)
        map_root = memory.address(city_tree.map_windows.MAP_ROOT)
        if (memory.word(root), memory.word(root + registry.WIN_PARENT)) != (
                memory.address(city_tree.BASE_CLASS), map_root):
            raise ProtocolError("Original build notice has an unexpected city-window owner or class")
        button = memory.address(city_tree.BUTTON_CLASS)

        def identify(address, parent, index):
            if address == root:
                return "city", "base-window"
            if memory.word(address) == button:
                name = city_tree.BUTTONS.get(address - root) if parent == "city" else None
                return name or f"{parent}/child-{index}", "flat-button"
            return None

        return registry.collect(memory, root, identify)
    finally:
        memory.close()


def record_actions(driver, vision, folder, spec, original):
    stable = city.map_state(original)
    world = stable["world"]
    tiles = map_scene.census.tiles_at_checkpoint(driver, world["map"])
    relationships = map_scene.diplomacy.native_diplomacy(driver)["relationships"]
    former, = [actor for actor in world["units"] if actor["runtime_id"] == 7]
    base = city.gaian_base(original)
    if (world["turn"], [former["x"], former["y"]], former["owner"], former["prototype_id"],
            base["project_id"]) != (8, CITY, 1, 1, 0):
        raise ProtocolError("Original Formers build and subsequent Colony Pod project differ")
    steps = (
        ("formers-built", None, CITY, 1, "map", True),
        ("pan-away", "pan", AWAY, 0, "map", False),
        ("view-information", "information-control", AWAY, 0, "map", False),
        ("view-messages", "message-control", AWAY, 0, "map", True),
        ("notice-choices", "notice", AWAY, 0, "choices", True),
        ("city-zoomed", "zoom", CITY, 0, "city", False),
        ("city-closed", "close-city", CITY, 0, "map", spec["retained"]),
        ("return-to-messages", "message-control", CITY, 0, "map", spec["retained"]),
    )
    widget_ids, trace = {}, []

    def observe(image, phase, target, mode, view, notice_visible, pointer):
        current = hold.native.read_native(driver)
        camera, selection, _ = hold.patrol.anchors.camera_and_selection(driver, current["world"])
        camera = camera_state(camera)
        if canonical(city.map_state(current)) != canonical(stable):
            raise ProtocolError(f"Original message action changed a guarded actor or city at {phase}")
        if (map_scene.census.tiles_at_checkpoint(driver, world["map"]) != tiles or
                map_scene.diplomacy.native_diplomacy(driver)["relationships"] != relationships):
            raise ProtocolError(f"Original message action changed terrain or faction relations at {phase}")
        if (camera["target_tile_xy"], selection, current["map_selection"], current["modal_state"]) != (
                target, [mode, 7], {"mode": mode, "unit_runtime_id": 7}, int(view == "choices")):
            raise SETUP.VisionError(f"Original message camera, selection, or popup is settling at {phase}")
        nodes = city_widgets(driver)
        city_shown = nodes[0]["subtree_visible"]
        if city_shown != (view == "city"):
            raise SETUP.VisionError("Original base-window visibility has not settled")
        widgets = controls(driver, widget_ids, not city_shown)
        result = {"id": phase, "camera": camera, "map_selection": current["map_selection"],
                  "modal": current["modal_state"], "native_controls": widgets, "native_city_visible": city_shown}
        if city_shown:
            result.update(city=city.city_paint(image, vision, "COLONY POD"), native_city=nodes)
        elif view == "choices":
            result["notice_fragment"] = {"label": "BUILDS", "bounds": popup.bounds(image, BUILD_SCOPE, BUILD_COLOR),
                                         "clipped": True, "tile_xy": CITY}
            result["choices"] = message_choices(image, vision)
        else:
            result["notice"] = build_notice(image, vision, notice_visible)
            result["hud"] = SETUP.read_map(image, vision)
        if pointer:
            result["input_viewport_point"] = pointer
        return result

    for phase, action, target, mode, view, notice_visible in steps:
        pointer = None
        if action == "pan":
            PREFS.original.base.raw_key(driver, "BackSpace")
            time.sleep(.4)
            pointer = [528, 216]
            driver.click(*pointer)
        elif action in WIDGETS:
            pointer = click(driver, trace[-1]["native_controls"][action]["viewport_bounds"])
        elif action == "notice":
            pointer = click(driver, trace[-1]["notice"]["bounds"])
        elif action == "zoom":
            pointer = click(driver, trace[-1]["choices"][spec["choice"]]["glyph_bounds"])
        elif action == "close-city":
            PREFS.original.base.raw_key(driver, "Escape")
        trace.append(SETUP.settle(driver, vision, folder / f"{phase}.png", lambda image: observe(
            image, phase, target, mode, view, notice_visible, pointer)))
    return {"world": world, "treasuries": stable["energy"], "cities": stable["cities"], "trace": trace}


def capture(args, case, folder, prefix_case, expected):
    spec, opening = case["input"], prefix_case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected physical 800×600 for the original build notice")
    with ExitStack() as cleanup:
        audio = cleanup.enter_context(PREFS.sink.private_sink(folder))
        driver = SMALL.start_small(args, folder)
        cleanup.callback(driver.close)
        driver.env.update(PULSE_SERVER=audio["PULSE_SERVER"], PULSE_SINK=PREFS.sink.SINK)
        vision = PREFS.MenuVision()
        cleanup.callback(vision.close)
        desktop = SMALL.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = PREFS.original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        SMALL.launch_original(driver, opening["video_mode"])
        SETUP.start_world(driver, vision, folder, opening["seed"])
        previous = None
        for step, frozen in zip(opening["steps"][:14], expected[:14], strict=True):
            hold.act(driver, step.get("action"), previous)
            previous = SETUP.settle(driver, vision, folder / f'build-prefix-{step["id"]}.png',
                                    lambda image: hold.observe(driver, image, vision, step))
            if canonical(previous) != canonical(frozen):
                raise ProtocolError(f'Original build notice prefix differs at {step["id"]}')
        states = record_actions(driver, vision, folder, spec, hold.native.read_native(driver))
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original build notice changed the declared display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
    return metadata, {"space": PREFS.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
                      "source_case": prefix_case["id"], "source_checkpoints": 14, "source_sha256": PREFIX_SHA, **states}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or sha256(PREFIX.read_bytes()).hexdigest() != PREFIX_SHA:
        raise ProtocolError("Expected the declared original build notice routes and frozen natural build")
    suite = read_json(hold.CASES)
    prefix = suite["cases"][0]
    expected = validate_observations(read_json(PREFIX), suite)[prefix["id"]]["trace"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    initial = fingerprint()
    observations, reference = [], None
    for case in request["cases"]:
        folder = Path(tempfile.mkdtemp(prefix=f'{case["id"]}-', dir=args.artifacts))
        metadata, result = capture(args, case, folder, prefix, expected)
        if reference is not None and reference != metadata:
            raise ProtocolError("Original Message Window branches used different runtimes")
        reference = metadata
        observations.append({"id": case["id"], "status": "ok", "output": result})
    if initial != fingerprint():
        raise ProtocolError("Original build notice recorder changed during capture")
    write_response(dict(reference, adapter_sha256=initial), observations)


if __name__ == "__main__":
    main()
