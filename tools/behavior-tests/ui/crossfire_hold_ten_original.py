#!/usr/bin/env python3
"""Measure original Hold 10 Turns, its stored countdown and actual reactivation."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_game_map_preferences_original as prefs
from ui import crossfire_workshop_upgrade_original as native
from ui import scout_patrol_locations_original as patrol


CASES = Path(__file__).with_name("cases") / "crossfire-hold-ten.json"
SETUP, SMALL = prefs.setup, prefs.small
SCOUT_RECORD = 0x00952828
HOLD_WORD_OFFSET = 28
PRIORITIES = ("EXPLORE", "DISCOVER", "BUILD", "CONQUER")
PRIORITY_BANDS = ((164, 181), (186, 203), (208, 228), (230, 250))
FOCUS_FILL = {(120, 164, 212), (104, 140, 196)}
ROW_FILL = FOCUS_FILL | {(103, 91, 181), (28, 80, 99)}
KEYS = {
    "hold": "shift+h", "hold-indefinite": "h", "activate": "a", "turn": "Return", "skip": "space",
}


def hold_word(driver, scout):
    """Read the observed signed word in the original Scout's own vehicle record."""
    memory = prefs.original.NativeMemory(driver)
    try:
        raw = memory.read(memory.address(SCOUT_RECORD), 52)
    finally:
        memory.close()
    if (struct.unpack_from("<hh", raw[:4]) != (scout["x"], scout["y"])
            or (raw[14], raw[17]) != (scout["owner"], scout["order_code"])):
        raise ProtocolError("Original timed Hold vehicle record differs from the Scout identity")
    return struct.unpack_from("<h", raw, HOLD_WORD_OFFSET)[0]


def priority_rows(image):
    rows = []
    for label, (top, bottom) in zip(PRIORITIES, PRIORITY_BANDS, strict=True):
        bounds = prefs.spatial.measure_bounds(image, (130, top, 650, bottom), lambda pixel: pixel in ROW_FILL)
        left, _, right, _ = bounds
        focused = any(image.getpixel((x, (top + bottom) // 2)) in FOCUS_FILL for x in range(left, right))
        rows.append({"label": label, "bounds": bounds, "focused": focused})
    if [row["label"] for row in rows if row["focused"]] != ["EXPLORE"]:
        raise SETUP.VisionError("Original research priorities default focus has not settled")
    return rows


def research_dialog(image, vision, name):
    if name == "about":
        title = SETUP.text(image, vision, (300, 246, 500, 265), SETUP.BLUE, "ABOUT RESEARCH")
        ok_box, face_box = (365, 338, 442, 354), (130, 334, 669, 357)
    else:
        title = SETUP.text(image, vision, (270, 92, 570, 114), SETUP.BLUE, "CONFIRM RESEARCH PRIORITIES")
        ok_box, face_box = (365, 258, 442, 278), (130, 258, 669, 278)
    glyph = SETUP.text(image, vision, ok_box, SETUP.DARK, "OK")
    face = prefs.spatial.measure_bounds(image, face_box, lambda pixel: pixel in ROW_FILL)
    result = {"title": title, "ok": {"label": glyph["label"], "bounds": face, "glyph_bounds": glyph["bounds"]}}
    if name == "priorities":
        result["rows"] = priority_rows(image)
    return result


def observe(driver, image, vision, step):
    current = native.read_native(driver)
    world = current["world"]
    scout = next(actor for actor in world["units"] if actor["runtime_id"] == 0)
    if (world["turn"], scout["order_code"], current["map_selection"]["unit_runtime_id"]) != (
            step["turn"], step["order"], step["selected"]):
        raise SETUP.VisionError(f"Original timed Hold has not reached {step['id']}")
    if (scout["owner"], scout["prototype_id"], scout["x"], scout["y"], scout["movement_spent"]) != (1, 2, 19, 67, 0):
        raise ProtocolError("Original timed Hold moved or replaced the guarded Scout")
    word = hold_word(driver, scout)
    if word != step["word"]:
        raise SETUP.VisionError("Original timed Hold countdown has not settled")
    if [player["id"] for player in world["players"]] != list(range(1, 8)):
        raise ProtocolError("Original timed Hold lost a faction slot")
    preferences, _ = prefs.read_state(driver)
    if preferences["pause_at_end"] != step.get("paused", True):
        raise SETUP.VisionError("Original Pause at End of Turn has not settled")
    dialog = step.get("dialog")
    game_preferences = step.get("preferences")
    if current["modal_state"] != int(dialog is not None or game_preferences is not None):
        raise SETUP.VisionError("Original timed Hold modal has not settled")
    paint = {}
    if dialog is not None:
        paint["dialog"] = research_dialog(image, vision, dialog)
    elif game_preferences is not None:
        paint["preferences"] = prefs.observe(driver, image, vision, {"page": "game", "checked": game_preferences})
    else:
        paint["hud"] = SETUP.read_map(image, vision)
        paint["mission_year"] = SETUP.text(image, vision, (561, 558, 674, 577), {(60, 148, 124)},
                                          f"MISSION YEAR {2100 + world['turn']}")
    camera, selected, _ = patrol.anchors.camera_and_selection(driver, world)
    if selected != [int(step["selected"] >= 0), step["selected"]]:
        raise SETUP.VisionError("Original timed Hold selection has not settled")
    return {
        "id": step["id"], "world": world, "energy": current["energy"], "native_camera_fields": camera,
        "native_selection": current["map_selection"], "pause_at_end": preferences["pause_at_end"],
        "scout_order": {"label": "Scout Patrol", "tile_xy": [scout["x"], scout["y"]],
                        "order_code": scout["order_code"], "signed_word_at_offset_28": word},
        **paint,
    }


def act(driver, action, prior):
    if action in KEYS:
        prefs.original.base.raw_key(driver, KEYS[action])
    elif action == "research-ok":
        SETUP.click(driver, prior["dialog"]["ok"]["glyph_bounds"])
    elif action:
        previous = prior.get("preferences") if prior else None
        prefs.perform(driver, action, previous)


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(SETUP.SIZE):
        raise ProtocolError("Expected compact original timed Hold viewport")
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
        if prefs.original.native(driver) != SETUP.baselines()[0]:
            raise ProtocolError("Original timed Hold differs from the pinned opening")
        trace = []
        for step in spec["steps"]:
            act(driver, step.get("action"), trace[-1] if trace else None)
            path = folder / f'{step["id"]}.png'
            trace.append(SETUP.settle(driver, vision, path, lambda image: observe(driver, image, vision, step)))
        if SMALL.device(driver) != desktop:
            raise ProtocolError("Original timed Hold changed the display")
        metadata = dict(driver.metadata, contract=case["algorithm"], map_sha256=sha256(terrain).hexdigest(),
                        ocr_model_sha256=vision.model_sha256, ocr_version=vision.version)
        return metadata, {"space": prefs.spatial.VIEWPORT_SPACE, "size": list(SETUP.SIZE),
                          "desktop": desktop, "trace": trace}


def fingerprint():
    sources = (Path(__file__), CASES, Path(patrol.anchors.__file__))
    dependencies = prefs.fingerprint() + native.fingerprint()
    return sha256(b"".join(path.read_bytes() for path in sources) + dependencies.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected declared original timed Hold input")
    args.artifacts.mkdir(parents=True, exist_ok=True)
    initial = fingerprint()
    reference = None
    outcomes = []
    for case in request["cases"]:
        folder = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, folder)
        if reference is not None and metadata != reference:
            raise ProtocolError("Original timed Hold runtime changed between cases")
        reference = metadata
        outcomes.append({"id": case["id"], "status": "ok", "output": output})
    if initial != fingerprint():
        raise ProtocolError("Original timed Hold recorder changed during capture")
    write_response(dict(reference, adapter_sha256=initial), outcomes)


if __name__ == "__main__":
    main()
