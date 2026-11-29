#!/usr/bin/env python3
"""Measure original compact landmark draft, Cancel and same-tile renaming."""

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
from ui import crossfire_ingame_menu_viewport_original as menus
from ui import landmark_locations_original as landmark


CASES = Path(__file__).with_name("cases") / "crossfire-compact-landmark.json"
SETUP, SMALL = prefs.setup, prefs.small
FRAME = landmark.FRAME
DRAFT = landmark.DRAFT_COLOR
SELECTION = (100, 81, 63)
NAME_INK = {(255, 255, 255)}
LABEL_SCOPE = (370, 226, 490, 250)
FIELD_SCOPE = (224, 126, 341, 144)
FACE = {(103, 91, 181), (28, 80, 99), (120, 164, 212), (104, 140, 196)}
COMMANDS = {0: "MOVE UNITS", 17: "NAME LANDMARK", 18: "ERASE LANDMARK"}


def bounds(image, region, colors):
    return prefs.spatial.measure_bounds(image, region, lambda pixel: pixel in colors)


def commands(image, vision):
    body = menus.child_surface(image)
    if body is None or body[3] - body[1] != 14 * 24:
        raise SETUP.VisionError("Original View-mode Map command list has not settled")
    left, top, right, _ = body
    rows = {}
    for index, label in COMMANDS.items():
        y = top + 14 * index
        box = (left + 10, y + 1, left + 163, y + 14)
        for tone in ("light", "dark"):
            try:
                glyph = SETUP.text(image, vision, box, menus.INK[tone], label)
                break
            except SETUP.VisionError:
                continue
        else:
            raise SETUP.VisionError(f"Original View-mode command {label} has not settled")
        rows[label] = {"label": glyph["label"], "bounds": [left, y, right, y + 14],
                       "glyph_bounds": glyph["bounds"], "tone": tone}
    return {
        "hud": SETUP.read_map(image, vision),
        "map_headers": menus.root_headers(image, "map"),
        "command_list_bounds": body,
        "commands": rows,
    }


def draft_geometry(image, step, shapes):
    selected = step.get("selected", False)
    field = image.crop(FIELD_SCOPE)
    has_selection = SELECTION in field.getdata()
    if selected != has_selection:
        raise SETUP.VisionError("Original landmark text selection has not settled")
    if selected:
        selection = bounds(image, FIELD_SCOPE, {SELECTION})
        search, ink = selection, {(0, 0, 0)}
    else:
        selection = None
        x1, y1, x2, y2 = FIELD_SCOPE
        caret = next((x for x in range(x1, x2) if
                      sum(image.getpixel((x, y)) == DRAFT for y in range(y1, y2)) >= 14), x2)
        search, ink = (x1, 129, caret, 140), {DRAFT}
    if "draft" not in step:
        if search[0] < search[2] and any(pixel in ink for pixel in image.crop(search).getdata()):
            raise SETUP.VisionError("Original blank landmark field still contains glyphs")
        return None, None
    if search[0] >= search[2]:
        raise SETUP.VisionError("Original landmark draft glyphs have not settled")
    glyph_bounds, signature = menus.glyph(image, search, ink)
    label = step["draft"]
    if signature != shapes[label]:
        raise SETUP.VisionError(f"Original landmark field paint differs for {label}")
    return {"label": label, "bounds": glyph_bounds, "mask_sha256": signature}, selection


def name_dialog(image, vision, step, shapes):
    draft, selection = draft_geometry(image, step, shapes)
    buttons = {}
    for label, face, glyph in (
        ("OK", (150, 156, 398, 183), (256, 160, 323, 177)),
        ("CANCEL", (401, 156, 650, 183), (460, 160, 570, 177)),
    ):
        caption = SETUP.text(image, vision, glyph, SETUP.DARK, label)
        buttons[label.lower()] = {"label": label, "bounds": bounds(image, face, FACE),
                                  "glyph_bounds": caption["bounds"]}
    return {
        "caption": SETUP.text(image, vision, (245, 89, 556, 112), SETUP.BLUE, "ENTER NAME FOR LANDMARK"),
        "field_label": SETUP.text(image, vision, (176, 127, 221, 141), {DRAFT}, "NAME:"),
        "field_frame_bounds": bounds(image, (170, 116, 627, 153), FRAME),
        "draft": draft, "selection_bounds": selection, "buttons": buttons,
    }


def observe(driver, image, vision, step, spec, world, ids, tiles, relationships, pointer):
    state = landmark.native_controls(driver, world, ids)
    if landmark.census.tiles_at_checkpoint(driver, world["map"]) != tiles:
        raise ProtocolError("Original landmark route changed the tile census")
    if landmark.diplomacy.native_diplomacy(driver)["relationships"] != relationships:
        raise ProtocolError("Original landmark route changed guarded all-player relations")
    target = [step.get("target_x", spec["target_tile"][0]), spec["target_tile"][1]]
    marker = step.get("marker")
    expected = [{"slot": 0, "tile": target, "label": marker}] if marker else []
    view = step["view"]
    if (state["landmarks"] != expected or state["mode"] != step.get("mode", 0) or state["cursor"] != target
            or state["camera"]["target_tile_xy"] != target or state["modal"] != int(view in ("commands", "name"))):
        raise SETUP.VisionError("Original compact landmark native state has not settled")
    if view == "commands":
        paint = commands(image, vision)
    elif view == "name":
        paint = {"dialog": name_dialog(image, vision, step, spec["text_shapes"])}
    else:
        paint = menus.paint(image, vision, {"root": view == "parent"}, {})
        if view == "map":
            if marker:
                paint["marker"] = {**SETUP.text(image, vision, LABEL_SCOPE, NAME_INK, marker), "tile_xy": target}
            elif any(pixel in NAME_INK for pixel in image.crop(LABEL_SCOPE).getdata()):
                raise SETUP.VisionError("Original unnamed tile still has white landmark paint")
    point = {"id": step["id"], "native": state, "paint": paint}
    if pointer:
        point["input_viewport_point"] = pointer
    return point


def click(driver, box):
    left, top, right, bottom = box
    point = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*point)
    return point


def act(driver, step, previous):
    if key := step.get("key"):
        prefs.original.base.raw_key(driver, key)
    if text := step.get("type"):
        subprocess.run(["xdotool", "type", "--clearmodifiers", text], env=driver.env, check=True, timeout=10)
    if point := step.get("click"):
        driver.click(*point)
        return point
    if action := step.get("action"):
        prior = previous["paint"]
        if action == "menu":
            return click(driver, prior["hud"]["menu"]["bounds"])
        if action == "header":
            row, = [item for item in prior["menu"]["headers"] if item["id"] == "map"]
            return click(driver, row["glyph_bounds"])
        if action == "name":
            return click(driver, prior["commands"]["NAME LANDMARK"]["glyph_bounds"])
        return click(driver, prior["dialog"]["buttons"][action]["glyph_bounds"])
    return None


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected original compact landmark viewport")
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
            raise ProtocolError("Original compact landmark differs from the pinned opening")
        ids = prefs.original.Identity(world)
        tiles = landmark.census.tiles_at_checkpoint(driver, world["map"])
        target, = (row for row in tiles["tiles"] if row[1:3] == spec["target_tile"])
        tile = dict(zip(tiles["tile_columns"], target, strict=True))
        if tile["territory_owner_slot"] != 1 or tile["items"] & 3 or not tile["visibility_mask"] & 2:
            raise ProtocolError("Original landmark target is not an empty visible Gaian tile")
        relations = landmark.diplomacy.native_diplomacy(driver)["relationships"]
        trace = []
        for step in spec["steps"]:
            pointer = act(driver, step, trace[-1] if trace else None)
            frame = folder / f'{step["id"]}.png'
            trace.append(SETUP.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, spec, world, ids, tiles, relations, pointer)))
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original compact landmark changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {
            "space": prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
            "world": world, "world_locations": tiles, "relationships": relations,
            "target_tile": tile, "trace": trace,
        }


def fingerprint():
    dependencies = prefs.fingerprint() + menus.fingerprint() + landmark.fingerprint()
    return sha256(Path(__file__).read_bytes() + CASES.read_bytes() + dependencies.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact landmark input")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="compact-landmark-", dir=args.artifacts))
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError("Original compact landmark recorder changed during capture")
    write_response(dict(metadata, adapter_sha256=initial), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
