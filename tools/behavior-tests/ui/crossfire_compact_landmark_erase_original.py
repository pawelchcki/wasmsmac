#!/usr/bin/env python3
"""Measure the original compact Erase Landmark choices and their effects."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import crossfire_compact_landmark_original as prior
from ui import resign_locations_original as dialog


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-compact-landmark-erase.json"
PREFIX = UI / "observations/smacx-gog-2.0-crossfire-compact-landmark.json"
SETUP, SMALL = prior.SETUP, prior.SMALL
MENUS, LANDMARK = prior.menus, prior.landmark
QUESTION_MASK = "47fb6b0a22139c4cbc8f98e1a8788fac5ae6b503d9c22e2ed2ba7f4b9eb79811"
VIEW_COMMAND = "53a09c6d43d70e4176d72ac3d267b8f47800203a790f6d49862bdf99b1d05c43"


def confirmation(image, vision, marker, expected_choice):
    caption = SETUP.text(image, vision, (308, 96, 490, 110), {dialog.BLUE}, "OPERATIONS DIRECTOR")
    question, mask = MENUS.glyph(image, (180, 124, 618, 139), {dialog.BLUE})
    if mask != QUESTION_MASK:
        raise SETUP.VisionError("Original erase question for TRACE PEAK has not settled")
    choices = []
    for label, top in (("NO", 147), ("YES", 169)):
        active = image.getpixel((610, top + 9)) in dialog.SELECTED
        if active != (label == expected_choice):
            raise SETUP.VisionError("Original erase choice has not settled")
        area = (179, top, 618, top + 19)
        ink = (181, top + 3, 242, top + 17)
        if dialog.text(image, ink, dialog.BLACK, vision).rstrip(".") != label:
            raise SETUP.VisionError(f"Original erase choice does not paint {label}")
        choices.append({"label": label, "selected": active,
                        "bounds": prior.bounds(image, area, dialog.SELECTED if active else dialog.NORMAL),
                        "glyph_bounds": prior.bounds(image, ink, {dialog.BLACK})})
    return {
        "caption": caption,
        "caption_frame_bounds": prior.bounds(image, (173, 91, 626, 115), prior.FRAME),
        "prompt": {"label": f'ERASE THE LANDMARK "{marker}"?', "bounds": question, "mask_sha256": mask},
        "choice_frame_bounds": prior.bounds(image, (173, 119, 626, 193), prior.FRAME),
        "choices": choices,
        "ok": dialog.control(image, vision, (179, 196, 618, 218), (380, 199, 417, 215), "OK"),
    }


def fingerprint():
    files = (Path(__file__), CASES, PREFIX)
    digest = sha256(prior.fingerprint().encode())
    for source in files:
        digest.update(source.read_bytes())
    return digest.hexdigest()


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE) or sha256(PREFIX.read_bytes()).hexdigest() != spec["prefix_sha256"]:
        raise ProtocolError("Expected the pinned original compact landmark prefix")
    suite = read_json(prior.CASES)
    prefix_case, = suite["cases"]
    prefix = validate_observations(read_json(PREFIX), suite)[prefix_case["id"]]
    opening = prefix_case["input"]
    menu = read_json(MENUS.CASES)["cases"][0]["input"]["transcript"]["map"]
    menu[0] = dict(menu[0], label="MOVE UNITS", caption_sha256=VIEW_COMMAND)
    with ExitStack() as cleanup:
        prefs = prior.prefs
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
            raise ProtocolError("Original compact landmark world or viewport differs from its frozen prefix")
        ids = prefs.original.Identity(world)
        tiles, relations = prefix["world_locations"], prefix["relationships"]
        previous = None
        for step, expected in zip(opening["steps"], prefix["trace"], strict=True):
            pointer = prior.act(driver, step, previous)
            previous = SETUP.settle(driver, vision, folder / f'prefix-{step["id"]}.png', lambda image: prior.observe(
                driver, image, vision, step, opening, world, ids, tiles, relations, pointer))
            if canonical(previous) != canonical(expected):
                raise ProtocolError(f'Original compact landmark prefix differs at {step["id"]}')

        def observe(image, step, pointer):
            if step["view"] in ("confirm", "commands"):
                native = LANDMARK.native_controls(driver, world, ids)
                if LANDMARK.census.tiles_at_checkpoint(driver, world["map"]) != tiles:
                    raise ProtocolError("Original erasure changed the tile census")
                if LANDMARK.diplomacy.native_diplomacy(driver)["relationships"] != relations:
                    raise ProtocolError("Original erasure changed guarded faction relations")
                expected = {**prefix["trace"][-1]["native"], "modal": 1}
                if canonical(native) != canonical(expected):
                    raise SETUP.VisionError("Original erasure native state has not settled")
                if step["view"] == "confirm":
                    paint = {"dialog": confirmation(image, vision, step["marker"], step["choice"])}
                else:
                    paint = MENUS.paint(image, vision, {"root": True, "cascade": "map", "heading": "map"}, {"map": menu})
                result = {"id": step["id"], "native": native, "paint": paint}
                if pointer:
                    result["input_viewport_point"] = pointer
                return result
            return prior.observe(driver, image, vision, step, opening, world, ids, tiles, relations, pointer)

        trace = []
        for step in spec["steps"]:
            if step.get("action") == "erase":
                rows = previous["paint"]["menu"]["cascade"]["rows"]
                command, = [row for row in rows if row.get("label") == "ERASE LANDMARK"]
                pointer = prior.click(driver, command["glyph_bounds"])
            else:
                pointer = prior.act(driver, step, previous)
            previous = SETUP.settle(driver, vision, folder / f'{step["id"]}.png',
                                    lambda image: observe(image, step, pointer))
            trace.append(previous)
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original erasure changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {
            "space": prior.prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE), "desktop": desktop,
            "root_original_sha256": spec["prefix_sha256"], "root_original_checkpoints": len(prefix["trace"]),
            "world": world, "target_tile": prefix["target_tile"], "trace": trace,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared compact landmark erase input")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="compact-landmark-erase-", dir=args.artifacts))
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != fingerprint():
        raise ProtocolError("Original compact landmark erase recorder changed during capture")
    write_response(dict(metadata, adapter_sha256=initial), [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
