#!/usr/bin/env python3
"""Record original Classic three-city Base Locator choices and camera positions."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import read_json
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import base_locator_locations_original as locator
from ui import classic_city_viewport_original as city
from ui import classic_datalinks_viewport_original as startup
from ui import classic_map_camera_original as camera
from ui import resign_locations_original as colors
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-multibase-locator-viewport.json"
CLASSIC = startup.classic
CONTROLS = (
    ("sort-name", "Sort Name", "SORT: NA..."),
    ("sort-size", "Sort Size", "SORT: SIZE"),
    ("sort-distance", "Sort Distance", "SORT: DIST"),
    ("zoom", "Zoom", "ZOOM"),
    ("ok", "OK", "OK"),
    ("cancel", "Cancel", "CANCEL"),
)
MAP_CAPTIONS = {0: (381, 231, 485, 247), 3: (397, 229, 472, 243)}


def text(image, ocr, area, color, label, alternate=None):
    read = locator.glyph(image, ocr, area, color)
    if read["text"] != label and read["text"] != alternate:
        raise VisionError(f"Original locator glyph {read['text']!r} differs from {label!r}")
    return {"label": label, "bounds": read["bounds"]}


def match_row(image, ocr, row, base, distance, show_size, selected):
    top = 125 + row * 19
    name = base["name"].upper()
    active = image.getpixel((636, top + 7)) in locator.SELECTED
    if active != selected:
        raise VisionError(f"Original locator focus has not settled on the expected row at {top}")
    stats = f"DISTANCE: {distance}"
    size = base["population"]
    if show_size:
        stats += f", SIZE: {size}"
    range_text = text(image, ocr, (465, top + 2, 637, top + 16), locator.BLACK, stats)
    result = {
        "index": row, "slot": base["slot"], "label": name, "selected": active,
        "bounds": colors.bounds(image, (158, top, 640, top + 16), locator.SELECTED if active else colors.NORMAL),
        "name": text(image, ocr, (165, top + 2, 320, top + 16), locator.BLACK,
                     name, "LRONHOLM" if name == "IRONHOLM" else None),
        "distance": distance, "range": range_text, "tile_xy": [base["x"], base["y"]],
    }
    if show_size:
        result["distance_text"] = {"label": f"DISTANCE: {distance}", "bounds": colors.bounds(
            image, (516, top + 2, 589, top + 16), {locator.BLACK})}
        result["size"] = size
        result["size_text"] = {"label": f"SIZE: {size}", "bounds": colors.bounds(
            image, (592, top + 2, 637, top + 16), {locator.BLACK})}
    return result


def panel(image, ocr, profile, selected, bases):
    buttons = {}
    for index, (identity, label, caption) in enumerate(CONTROLS):
        x = 164 + index * 80
        ink = text(image, ocr, (x + 2, 193, x + 74, 207), locator.BLACK, caption)
        buttons[identity] = {"label": label, "painted_caption": caption, "glyph_bounds": ink["bounds"],
                             "bounds": colors.bounds(image, (x - 2, 190, x + 76, 210), locator.FACE)}
    slots = profile["slots"]
    rows = [match_row(image, ocr, row, bases[slot], distance, profile.get("show_size", False), slot == selected)
            for row, (slot, distance) in enumerate(zip(slots, profile["distances"], strict=True))]
    frames = {name: colors.bounds(image, area, {(49, 78, 44)}) for name, area in (
        ("title_frame_bounds", (152, 89, 647, 116)), ("list_frame_bounds", (151, 120, 645, 183)))}
    return {"title": text(image, ocr, (307, 96, 487, 111), locator.TITLE_COLOR, "SELECT BASE TO FIND"),
            **frames, "rows": rows, "buttons": buttons}


def paint(image, ocr, step, spec, bases):
    if step["view"] == "locator":
        return {"locator": panel(image, ocr, spec["profiles"][step["profile"]], step["selected"], bases)}
    if step["view"] == "city":
        return city.read_city(image, ocr, "RESOURCE")
    if "caption_slot" not in step:
        return CLASSIC.original_map.read_hud(image, ocr, False, False)
    slot = step["caption_slot"]
    original = bases[slot]
    city_name = original["name"].upper()
    return {
        **CLASSIC.settling.read_map(image, ocr, 2169),
        "base_caption": {**text(image, ocr, MAP_CAPTIONS[slot], next(iter(camera.OWNED)), city_name,
                                "SOARTA COMMAND" if slot == 0 else None),
                         "city_slot": slot, "tile_xy": [original["x"], original["y"]]},
    }


def interact(driver, step, previous):
    if key := step.get("key"):
        if key == "ctrl+b":
            subprocess.run(["xdotool", "key", "--clearmodifiers", key], env=driver.env, check=True, timeout=10)
        else:
            driver.key(key)
        return None
    shown = previous["locations"]["locator"]
    if action := step.get("control"):
        bounds = shown["buttons"][action]["bounds"]
    else:
        selected, = [row for row in shown["rows"] if row["slot"] == step["select_slot"]]
        bounds = selected["name"]["bounds"]
    left, top, right, bottom = bounds
    pointer = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*pointer)
    return pointer


def fingerprint():
    digest = sha256((startup.fingerprint() + camera.fingerprint()).encode())
    for path in (Path(__file__), CASES, Path(locator.__file__), Path(colors.__file__), Path(city.__file__),
                 Path(city.original_city.__file__), Path(city.controls.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    if spec["viewport"] != list(startup.SIZE):
        raise ProtocolError("Expected the physical 800×600 original Base Locator")
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, launch_count, metadata = CLASSIC.source_save.source_capture(args, ocr, source_dir, spec)
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Isolated original Base Locator already has its private source save")
        shutil.copyfile(source, copy)
        startup.load_conquer(driver, ocr, compact)
        world = source_trace[-1]["world"]
        bases = {base["slot"]: base for base in world["bases"]}
        if {slot for slot, base in bases.items() if base["owner"] == 5} != {0, 2, 3}:
            raise ProtocolError("Classic three-city Base Locator source ownership differs")
        memory = camera.native.ClassicMemory(driver)
        close.callback(memory.close)
        trace = []
        for step in spec["steps"]:
            pointer = interact(driver, step, trace[-1] if trace else None)

            def read(image):
                native_camera = camera.read_camera(memory)
                if native_camera["target_tile_xy"] != step["camera"]:
                    raise VisionError("Original locator camera has not settled")
                return {"camera": native_camera, **paint(image, ocr, step, spec, bases)}

            locations = CLASSIC.settling.settle(driver, ocr, compact / f'{step["id"]}.png', read)
            if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
                raise ProtocolError(f'Original Classic locator changed a recorded actor at {step["id"]}')
            point = {"id": step["id"], "locations": locations}
            if pointer:
                point["input_viewport_point"] = pointer
            trace.append(point)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original Classic locator changed the private save")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {
        "space": CLASSIC.controls.spatial.VIEWPORT_SPACE, "size": list(startup.SIZE),
        "source": {"case": spec["source_case"], "launch_checkpoints": launch_count,
                   "save_checkpoints": len(source_trace), "executable_sha256": metadata["executable_sha256"]},
        "world": world, "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Classic three-city Base Locator case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-multibase-locator-", dir=args.artifacts))
    before = fingerprint()
    metadata, output = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original Classic locator recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
