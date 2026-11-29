#!/usr/bin/env python3
"""Trace two separate ordinary facility sales in one original Classic turn."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_facility_bulk_sale_original as bulk
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-facility-local-sales.json"
PREFIX = UI / "observations/smac-gog-classic-facility-bulk-sale.json"
CLASSIC, CYCLE = bulk.CLASSIC, bulk.CYCLE


def fingerprint():
    digest = sha256(bulk.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def local_offer(image, ocr, focus):
    text = bulk.TEXT
    text(image, ocr, (367, 214, 630, 233), bulk.BLUE, "SCRAPPED AND RECYCLED, THE RECYCLING TANKS")
    increase = text(image, ocr, (351, 232, 610, 250), bulk.BLUE, "WOULD INCREASE OUR ENERGY RESERVES BY 20")
    credits = text(image, ocr, (352, 251, 407, 269), bulk.BLUE, "CREDITS.")
    amount = text(image, ocr, (585, 233, 608, 250), bulk.BLUE, "20")
    return {
        "title": text(image, ocr, (316, 190, 493, 203), bulk.BLUE, "OPERATIONS DIRECTOR"),
        "facility_count": 1,
        "offered_energy": int(amount["label"]),
        "amount_glyph": amount,
        "offer_lines": [
            {"label": "Local facility line", "bounds": bulk.BOUNDS(image, (352, 214, 630, 233), bulk.BLUE)},
            {"label": "Energy increase line", "bounds": increase["bounds"]},
            {"label": "Credits line", "bounds": credits["bounds"]},
        ],
        "choices": bulk.focused_rows(image, ocr, bulk.CASH_CHOICES, 343, focus),
        "ok": bulk.MENU.button(image, ocr, (150, 392, 646, 416), (380, 394, 417, 411), "OK"),
    }


def observe(driver, ocr, folder, spec, previous, world, bases, memory):
    trace = []
    for step in spec["steps"]:
        phase, action, view = step["id"], step["action"], step["view"]
        point = bulk.center_from(previous, action)
        driver.click(*point)

        def read(image):
            camera = CYCLE.locator.camera.read_camera(memory)
            if camera["target_tile_xy"] != [30, 20]:
                raise VisionError("Original local facility sale changed the Bunker 118 map camera")
            base = bases[step["city"]]
            installed = step["installed"]
            if view == "city":
                paint = bulk.city(image, ocr, base, False, base["slot"] in installed)
            elif view == "context":
                paint = {"market": bulk.market(image, ocr, False, step["focus"])}
            elif view == "offer":
                paint = {"market": local_offer(image, ocr, step["focus"])}
            else:
                paint = bulk.map_view(image, ocr, step["energy"])
            return {**paint, "camera": camera, "native_facility_bytes": bulk.flags(memory, installed)}

        previous = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
            raise ProtocolError(f"Original local facility sale changed a guarded actor at {phase}")
        trace.append({"id": phase, "locations": previous, "input_viewport_point": point})
    return trace


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    bulk_suite = read_json(bulk.CASES)
    bulk_case, = bulk_suite["cases"]
    matched_bulk = validate_observations(read_json(PREFIX), bulk_suite)[bulk_case["id"]]
    bulk_steps = bulk_case["input"]["steps"][:spec["matched_bulk_checkpoints"]]
    if bulk_steps[-1]["id"] != "offer-canceled":
        raise ProtocolError("The local sale must start after the unchanged original bulk cancellation")
    cycle_suite = read_json(CYCLE.CASES)
    cycle_case, = cycle_suite["cases"]
    matched_cycle = validate_observations(read_json(bulk.scrap.CITY_PREFIX), cycle_suite)[cycle_case["id"]]
    cycle_steps = cycle_case["input"]["steps"][:bulk_case["input"]["prefix_checkpoints"]]
    if spec["viewport"] != list(CYCLE.locator.startup.SIZE):
        raise ProtocolError("Expected a physical original Classic 800×600 viewport")
    prior = read_json(CYCLE.locator.CASES)["cases"][0]["input"]

    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, _, _ = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        if any(canonical(world) != canonical(reference["world"]) for reference in (matched_cycle, matched_bulk)):
            raise ProtocolError("Original local sale source world differs from the matched fixture")
        bases = {base["slot"]: base for base in world["bases"]}
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original local sale source copy already exists")
        shutil.copyfile(source, copy)
        CYCLE.locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(CYCLE.locator.camera.native.ClassicMemory(driver)))
        cycle_trace = CYCLE.trace_city_cycle(driver, ocr, compact, {"steps": cycle_steps}, prior, world, bases, memory)
        if canonical(cycle_trace) != canonical(matched_cycle["trace"][:len(cycle_steps)]):
            raise ProtocolError("Original local sale city prefix differs")
        bulk_trace = bulk.observe(
            driver, ocr, compact, {"steps": bulk_steps}, cycle_trace[-1]["locations"], world, bases, memory)
        if canonical(bulk_trace) != canonical(matched_bulk["trace"][:len(bulk_steps)]):
            raise ProtocolError("Original local sale bulk preparation and cancellation prefix differs")
        trace = observe(driver, ocr, compact, spec, bulk_trace[-1]["locations"], world, bases, memory)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original local sale changed the private source save")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)

    return reference, {"space": CYCLE.VIEW.spatial.VIEWPORT_SPACE, "size": spec["viewport"], "world": world,
                       "source": {"case": bulk_case["id"], "matched_bulk_checkpoints": len(bulk_trace)},
                       "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original two-local-sale case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-facility-local-sales-", dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original local facility sale recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
