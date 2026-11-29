#!/usr/bin/env python3
"""Trace original compact Headquarters context and Consult Datalinks."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_city_cycle_viewport_original as cycle
from ui import classic_datalinks_viewport_original as datalinks
from ui import classic_sell_facility_original as sale
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-facility-help-viewport.json"
PREFIX = UI / "observations/smac-gog-classic-city-cycle-viewport.json"
CLASSIC, MENU = cycle.CLASSIC, sale.base.edit.editor
HQ, CATEGORY = "HEADQUARTERS", "BASE FACILITIES"
OPTIONS = ("NEVER MIND.", "CONSULT DATALINKS.", "SCRAP AND RECYCLE.",
           "SCRAP AND RECYCLE HEADQUARTERS AT ALL BASES.")
BEFORE = "facility-in-city"


def fingerprint():
    digest = sha256((cycle.fingerprint() + datalinks.fingerprint() + sale.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASES, cycle.CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def facility(image, ocr):
    heading = datalinks.compact.text(image, ocr, (603, 37, 732, 57), {(53, 61, 115)}, CATEGORY)
    glyph = cycle.VIEW.paint.text(image, (605, 57, 705, 76), (59, 111, 128), ocr, compact=True)
    if glyph not in {"HEADQUARTERS", "HEADAUARTERS"}:
        raise VisionError(f"Original city facility label differs at {glyph!r}")
    return {"heading": heading, "headquarters": {"label": HQ, "bounds": datalinks.paint.paint(
        image, (605, 57, 705, 76), {(59, 111, 128)})}}


def menu(image, ocr, focus):
    text, bounds = datalinks.compact.text, datalinks.paint.paint
    rows = []
    for index, label in enumerate(OPTIONS):
        top = 317 + 22 * index
        selected = image.getpixel((635, top + 9)) in MENU.SELECTED
        if selected != (index == focus):
            raise VisionError(f"Original Headquarters menu selection differs for {label}")
        glyph = text(image, ocr, (155, top + 1, 643, top + 18), {sale.base.edit.BLACK}, label)
        rows.append({"label": label, "selected": selected, "glyph_bounds": glyph["bounds"],
                     "bounds": bounds(image, (152, top, 645, top + 20), MENU.SELECTED if selected else MENU.NORMAL)})
    return {"title": text(image, ocr, (292, 169, 513, 187), {MENU.BLUE}, f"FACILITY {HQ}"),
            "title_frame_bounds": bounds(image, (139, 154, 660, 188), {MENU.OUTLINE}),
            "body_frame_bounds": bounds(image, (349, 188, 664, 307), {MENU.OUTLINE}),
            "illustration_bounds": cycle.VIEW.spatial.measure_bounds(
                image, (145, 190, 345, 309), lambda pixel: pixel not in sale.ART_BACKGROUND),
            "choices": rows, "ok": MENU.button(image, ocr, (150, 414, 646, 438), (380, 418, 417, 432), "OK")}


def article(image, ocr):
    ui, paint = datalinks.compact, datalinks.paint
    categories = ui.categories(image, ocr)
    if [row["label"] for row in categories if row["selected"]] != [CATEGORY]:
        raise VisionError("Original Consult Datalinks did not focus Base Facilities")
    library = datalinks.library(image, ocr, CATEGORY, 11, "AEROSPACE COMPLEX")
    if library["rows"][11]["label"] != HQ:
        raise VisionError("Original Consult Datalinks did not select Headquarters")
    footer = {name: ui.button(image, ocr, area) for name, area in (
        ("back", (150, 331, 400, 359)), ("exit", (401, 331, 652, 359)),
    )}
    if [button["label"] for button in footer.values()] != ["BACK", "EXIT"]:
        raise VisionError("Original Datalinks footer labels differ")
    return {"categories": categories, "library": library, "footer": footer, "article": {
        "title": ui.text(image, ocr, (240, 7, 768, 31), paint.BLUE_TITLE, HQ),
        "bounds": paint.paint(image, (233, 0, 781, 329), paint.OUTLINE),
        "illustration_bounds": paint.paint(image, (256, 39, 371, 171), {(220, 172, 52)}),
        "text_lines": datalinks.bands(image, (240, 31, 767, 322), ui.CONTENT_TEXT, "Headquarters article"),
    }}


def observe(driver, ocr, folder, spec, world, base, memory):
    trace = []
    for step in spec["steps"]:
        phase = step["id"]
        pointer = None
        if trace:
            preceding = trace[-1]["locations"]
            action = step["action"]
            if action == "facility":
                control = preceding["facilities"]["headquarters"]
            elif action == "consult":
                control = preceding["menu"]["choices"][1]
            elif action == "confirm":
                control = preceding["menu"]["ok"]
            else:
                control = preceding["datalinks"]["footer"]["exit"]
            pointer = cycle.center(control["bounds"])
            driver.click(*pointer)

        def read(image):
            camera = cycle.locator.camera.read_camera(memory)
            if camera["target_tile_xy"] != [30, 20]:
                raise VisionError("Original facility help changed the map camera")
            if phase in {BEFORE, "city-returned"}:
                paint = {"city_view": cycle.city_view(image, ocr, base, "SUPPORT"), "facilities": facility(image, ocr)}
            elif phase in {"facility-menu", "consult-focused"}:
                paint = {"menu": menu(image, ocr, int(phase == "consult-focused"))}
            else:
                paint = {"datalinks": article(image, ocr)}
            return {**paint, "camera": camera}

        location = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
            raise ProtocolError(f"Original facility help changed the recorded native world at {phase}")
        point = {"id": phase, "locations": location}
        if pointer:
            point["input_viewport_point"] = pointer
        trace.append(point)
    if trace[0]["locations"] != trace[-1]["locations"]:
        raise ProtocolError("Original Datalinks Exit did not restore the same city display")
    return trace


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    prior = read_json(cycle.locator.CASES)["cases"][0]["input"]
    prefix_suite = read_json(cycle.CASES)
    source_case, = prefix_suite["cases"]
    matched = validate_observations(read_json(PREFIX), prefix_suite)[source_case["id"]]
    prefix = {**source_case["input"], "steps": source_case["input"]["steps"][:spec["prefix_checkpoints"]]}
    if spec["viewport"] != list(cycle.locator.startup.SIZE):
        raise ProtocolError("Expected the original physical Classic 800×600 viewport")
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, _, _ = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        bases = {base["slot"]: base for base in world["bases"]}
        if canonical(world) != canonical(matched["world"]):
            raise ProtocolError("Original facility help has a different source world")
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original facility help source copy already exists")
        shutil.copyfile(source, copy)
        cycle.locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(cycle.locator.camera.native.ClassicMemory(driver)))
        observed = cycle.trace_city_cycle(driver, ocr, compact, prefix, prior, world, bases, memory)
        if canonical(observed) != canonical(matched["trace"][:len(observed)]):
            raise ProtocolError("Original facility help differs from the frozen six-step city prefix")
        trace = observe(driver, ocr, compact, spec, world, bases[0], memory)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original facility help changed its private source save")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {"space": cycle.VIEW.spatial.VIEWPORT_SPACE, "size": spec["viewport"],
                       "source": {"case": source_case["id"], "matched_city_checkpoints": len(observed)},
                       "world": world, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Classic facility help route")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-facility-help-", dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original facility help recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
