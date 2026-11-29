#!/usr/bin/env python3
"""Measure adjacent naming and native slot compaction in original Alien Crossfire."""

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
CASES = UI / "cases/crossfire-compact-landmark-proximity.json"
SETUP, SMALL, MENUS = prior.SETUP, prior.SMALL, prior.menus
LANDMARK = prior.landmark
QUESTION_MASK = "88f757d853937a1c164d7b95e4923822cf281f5c58f0389b0db0456d050ea946"
LABEL_REGIONS = {
    (22, 66): {(21, 67): (322, 250, 445, 275)},
    (16, 68): {(21, 67): (595, 202, 750, 224), (16, 68): (365, 226, 501, 250)},
    (21, 67): {(21, 67): (365, 226, 501, 250), (16, 68): (125, 250, 265, 274)},
}


def confirmation(image, vision, expected_choice):
    dialog = erase.dialog
    question, mask = MENUS.glyph(image, (180, 124, 618, 139), {dialog.BLUE})
    if mask != QUESTION_MASK:
        raise SETUP.VisionError("Original erasure prompt does not show TRACE HOLLOW")
    choices = []
    for label, top in (("NO", 147), ("YES", 169)):
        active = image.getpixel((610, top + 9)) in dialog.SELECTED
        if active != (label == expected_choice):
            raise SETUP.VisionError("Original erasure choice focus has not settled")
        ink = (181, top + 3, 242, top + 17)
        if dialog.text(image, ink, dialog.BLACK, vision).rstrip(".") != label:
            raise SETUP.VisionError(f"Original erasure choice does not paint {label}")
        choices.append({"label": label, "selected": active,
                        "bounds": prior.bounds(image, (179, top, 618, top + 19),
                                               dialog.SELECTED if active else dialog.NORMAL),
                        "glyph_bounds": prior.bounds(image, ink, {dialog.BLACK})})
    return {
        "caption": SETUP.text(image, vision, (308, 96, 490, 110), {dialog.BLUE}, "OPERATIONS DIRECTOR"),
        "caption_frame_bounds": prior.bounds(image, (173, 91, 626, 115), prior.FRAME),
        "prompt": {"label": 'ERASE THE LANDMARK "TRACE HOLLOW"?', "bounds": question, "mask_sha256": mask},
        "choice_frame_bounds": prior.bounds(image, (173, 119, 626, 193), prior.FRAME),
        "choices": choices,
        "ok": dialog.control(image, vision, (179, 196, 618, 218), (380, 199, 417, 215), "OK"),
    }


def map_labels(image, vision, cursor, markers):
    expected = {tuple(marker["tile"]): marker for marker in markers}
    result = []
    for tile, region in LABEL_REGIONS[tuple(cursor)].items():
        marker = expected.pop(tile, None)
        if marker:
            paint = SETUP.text(image, vision, region, prior.NAME_INK, marker["label"])
            result.append({**paint, "native_slot": marker["slot"], "tile_xy": list(tile)})
        elif any(value in prior.NAME_INK for value in image.crop(region).getdata()):
            raise SETUP.VisionError("Original map still paints a label in a cleared region")
    if expected:
        raise ProtocolError("The original placement route has an unmeasured landmark")
    return result


def fingerprint():
    digest = sha256(erase.fingerprint().encode())
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE) or sha256(erase.PREFIX.read_bytes()).hexdigest() != spec["prefix_sha256"]:
        raise ProtocolError("Expected the pinned compact Landmark naming prefix")
    suite = read_json(prior.CASES)
    source_case, = suite["cases"]
    opening = source_case["input"]
    prefix = validate_observations(read_json(erase.PREFIX), suite)[source_case["id"]]
    prefs = prior.prefs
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
        SMALL.launch_original(driver, opening["video_mode"])
        SETUP.start_world(driver, vision, folder, opening["seed"])
        world = prefs.original.native(driver)
        if canonical(world) != canonical(prefix["world"]) or canonical(desktop) != canonical(prefix["desktop"]):
            raise ProtocolError("Original landmark proximity source state differs")
        identity = prefs.original.Identity(world)
        tiles, relations = prefix["world_locations"], prefix["relationships"]
        previous = None
        for step, expected in zip(opening["steps"], prefix["trace"], strict=True):
            pointer = prior.act(driver, step, previous)
            previous = SETUP.settle(driver, vision, folder / f'prefix-{step["id"]}.png', lambda image: prior.observe(
                driver, image, vision, step, opening, world, identity, tiles, relations, pointer))
            if canonical(previous) != canonical(expected):
                raise ProtocolError(f'Original landmark naming prefix differs at {step["id"]}')

        def read(image, step, pointer):
            live = LANDMARK.native_controls(driver, world, identity)
            if LANDMARK.census.tiles_at_checkpoint(driver, world["map"]) != tiles:
                raise ProtocolError("Original landmark placement changed the world tile census")
            if LANDMARK.diplomacy.native_diplomacy(driver)["relationships"] != relations:
                raise ProtocolError("Original landmark placement changed a guarded faction relation")
            markers = [dict(spec["markers"][name], slot=slot) for slot, name in enumerate(step["markers"])]
            view, cursor = step["view"], step["cursor"]
            if (live["landmarks"] != markers or live["cursor"] != cursor or
                    live["camera"]["target_tile_xy"] != cursor or live["mode"] != 0 or
                    live["modal"] != int(view in ("commands", "name", "confirm"))):
                raise SETUP.VisionError("Original landmark map, modal or native table has not settled")
            if view == "name":
                paint = {"dialog": prior.name_dialog(image, vision, step, opening["text_shapes"])}
            elif view == "confirm":
                paint = {"dialog": confirmation(image, vision, step["choice"])}
            elif view == "commands":
                paint = prior.commands(image, vision)
            else:
                paint = MENUS.paint(image, vision, {"root": view == "parent"}, {})
                if view == "map":
                    paint["markers"] = map_labels(image, vision, cursor, markers)
            result = {"id": step["id"], "native": live, "paint": paint}
            if pointer:
                result["input_viewport_point"] = pointer
            return result

        trace = []
        for step in spec["steps"]:
            if step.get("action") == "erase":
                target = previous["paint"]["commands"]["ERASE LANDMARK"]["glyph_bounds"]
                pointer = prior.click(driver, target)
            else:
                pointer = prior.act(driver, step, previous)
            previous = SETUP.settle(driver, vision, folder / f'{step["id"]}.png', lambda image: read(image, step, pointer))
            trace.append(previous)
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original landmark proximity changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
    return metadata, {
        "space": prior.prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
        "root_original_sha256": spec["prefix_sha256"], "root_original_checkpoints": len(prefix["trace"]),
        "world": world, "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact landmark proximity case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="compact-landmark-proximity-", dir=args.artifacts))
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError("Original landmark proximity recorder changed during capture")
    write_response(dict(metadata, adapter_sha256=initial), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
