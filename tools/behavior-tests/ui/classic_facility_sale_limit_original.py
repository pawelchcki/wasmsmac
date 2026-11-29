#!/usr/bin/env python3
"""Trace the original same-city facility sale limit in both orders."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_facility_local_sales_original as local
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-facility-sale-limit.json"
BULK_PREFIX = UI / "observations/smac-gog-classic-facility-bulk-sale.json"
bulk, CLASSIC, CYCLE = local.bulk, local.CLASSIC, local.CYCLE
TANKS, COMMONS = bulk.TANKS, "RECREATION COMMONS"
FACILITY_BITS = {TANKS: 8, COMMONS: 64}
FACILITY_COLOR = {(59, 111, 128)}
LOCAL_CHOICES = ("NEVER MIND.", "CONSULT DATALINKS.", "SCRAP AND RECYCLE.")
BUNKER_SLOT = 3


def fingerprint():
    digest = sha256(local.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, BULK_PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def masks(memory, expected):
    native = bulk.native
    actual = [
        memory.image(native.BASE_TABLE + native.BASE_STRIDE * slot + bulk.FACILITY_BYTE, 1)[0]
        for slot in range(len(bulk.INITIAL_FLAGS))
    ]
    wanted = bulk.INITIAL_FLAGS.copy()
    wanted[BUNKER_SLOT] = expected
    if actual != wanted:
        raise VisionError(f"Original facility masks differ at {actual}, expected {wanted}")
    return actual


def city(image, ocr, base, editing, mask):
    view = CYCLE.city_view(image, ocr, base, "RESOURCE")
    edit = bulk.editor.compact.optional_bounds(image, bulk.EDIT_BOX, CYCLE.CITY.PLATE)
    if bool(edit) != editing:
        raise VisionError("Original Edit Base is present in the wrong mode")
    if editing:
        view["elements"].extend(bulk.editor.control(image, ocr, "edit-base", "EDIT BASE", bulk.EDIT_BOX))
    names = [name for name, bit in FACILITY_BITS.items() if mask & bit]
    items = {}
    for index, name in enumerate(names):
        top = 57 + index * 14
        items[name] = bulk.TEXT(image, ocr, (605, top, 725, top + 14), FACILITY_COLOR, name)
    if bulk.editor.compact.optional_bounds(image, (605, 57 + 14 * len(names), 725, 92), FACILITY_COLOR):
        raise VisionError("Original Bunker facility list contains additional paint")
    return {**view, "facilities": items, "editor_visible": editing}


def inventory(image, ocr, base, focus, installed):
    view = bulk.inventory(image, ocr, base, focus, True)
    label = "PRESENT" if installed else "NOT AVAILABLE"
    view["rows"][5]["status"] = bulk.TEXT(image, ocr, (532, 284, 639, 298), bulk.BLACK, label)
    return view


def context(image, ocr, name, focus):
    if name == TANKS:
        return bulk.market(image, ocr, False, focus)
    choices = (*LOCAL_CHOICES, f"SCRAP AND RECYCLE {name} AT ALL BASES.")
    return {"title": bulk.TEXT(image, ocr, (277, 166, 529, 185), bulk.BLUE, f"FACILITY {name}"),
            "choices": bulk.focused_rows(image, ocr, choices, 317, focus),
            "ok": bulk.MENU.button(image, ocr, (150, 414, 646, 438), (380, 416, 417, 433), "OK")}



def offer(image, ocr, name, focus):
    if name == TANKS:
        return local.local_offer(image, ocr, focus)
    text = bulk.TEXT
    text(image, ocr, (367, 214, 644, 234), bulk.BLUE, "SCRAPPED AND RECYCLED, THE RECREATION")
    reserves = text(image, ocr, (352, 232, 646, 251), bulk.BLUE, "COMMONS WOULD INCREASE OUR ENERGY RESERVES")
    credits = text(image, ocr, (352, 250, 461, 270), bulk.BLUE, "BY 20 CREDITS.")
    amount = text(image, ocr, (373, 250, 391, 267), bulk.BLUE, "20")
    return {
        "title": text(image, ocr, (316, 190, 493, 203), bulk.BLUE, "OPERATIONS DIRECTOR"),
        "facility_count": 1,
        "offered_energy": int(amount["label"]),
        "amount_glyph": amount,
        "offer_lines": [
            {"label": "Local facility line", "bounds": bulk.BOUNDS(image, (352, 214, 644, 234), bulk.BLUE)},
            {"label": "Energy increase line", "bounds": reserves["bounds"]},
            {"label": "Credits line", "bounds": credits["bounds"]},
        ],
        "choices": bulk.focused_rows(image, ocr, bulk.CASH_CHOICES, 343, focus),
        "ok": bulk.MENU.button(image, ocr, (150, 392, 646, 416), (380, 394, 417, 411), "OK"),
    }


def notice(image, ocr):
    first = bulk.TEXT(image, ocr, (353, 240, 642, 258), bulk.BLUE,
                      "ONLY ONE BASE FACILITY PER TURN CAN BE SCRAPPED")
    second = bulk.TEXT(image, ocr, (353, 259, 450, 275), bulk.BLUE, "AND RECYCLED.")
    return {
        "title": bulk.TEXT(image, ocr, (290, 210, 506, 231), bulk.BLUE, "OPERATIONS DIRECTOR"),
        "body_lines": [{"label": "One-facility limit", "bounds": first["bounds"]},
                       {"label": "Restriction continuation", "bounds": second["bounds"]}],
        "sales_per_base_turn": 1,
        "ok": bulk.MENU.button(image, ocr, (152, 367, 649, 392), (379, 373, 417, 388), "OK"),
    }


def click_point(previous, action):
    if action == "commons-row":
        return CYCLE.center(previous["inventory"]["rows"][5]["bounds"])
    if action == "notice-ok":
        return CYCLE.center(previous["notice"]["ok"]["bounds"])
    if action in FACILITY_BITS:
        return CYCLE.center(previous["facilities"][action]["bounds"])
    return bulk.center_from(previous, action)


def observe(driver, ocr, folder, steps, previous, world, bunker, memory):
    trace = []
    for step in steps:
        phase, action, view = step["id"], step["action"], step["view"]
        point = None
        if action.startswith("ctrl+"):
            subprocess.run(["xdotool", "key", "--clearmodifiers", action], env=driver.env, check=True, timeout=10)
        else:
            point = click_point(previous, action)
            driver.click(*point)

        def read(image):
            camera = CYCLE.locator.camera.read_camera(memory)
            if camera["target_tile_xy"] != [30, 20]:
                raise VisionError("Original same-city sale changed the Bunker 118 map camera")
            if view == "city":
                paint = city(image, ocr, bunker, step.get("editing", False), step["mask"])
            elif view == "map":
                paint = bulk.map_view(image, ocr, step.get("energy", 91))
            elif view == "locator":
                paint = {"locator": bulk.locator_view(image, ocr)}
            elif view == "edit-menu":
                paint = {"edit_menu": bulk.editor.edit_base_menu(image, ocr)}
            elif view == "inventory":
                paint = {"inventory": inventory(image, ocr, bunker, step["focus"], bool(step["mask"] & 64))}
            elif view == "context":
                paint = {"market": context(image, ocr, step["facility"], step["focus"])}
            elif view == "offer":
                paint = {"market": offer(image, ocr, step["facility"], step["focus"])}
            else:
                paint = {"notice": notice(image, ocr)}
            return {**paint, "camera": camera, "native_facility_bytes": masks(memory, step["mask"])}

        previous = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
            raise ProtocolError(f"Original same-city sale changed a guarded actor at {phase}")
        row = {"id": phase, "locations": previous}
        if point:
            row["input_viewport_point"] = point
        trace.append(row)
    return trace


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    bulk_suite = read_json(bulk.CASES)
    bulk_case, = bulk_suite["cases"]
    matched_bulk = validate_observations(read_json(BULK_PREFIX), bulk_suite)[bulk_case["id"]]
    bulk_steps = bulk_case["input"]["steps"][:spec["matched_bulk_checkpoints"]]
    if bulk_steps[-1]["id"] != "bunker-installed":
        raise ProtocolError("Original same-city sale must use the matched installed Bunker 118")
    cycle_suite = read_json(CYCLE.CASES)
    cycle_case, = cycle_suite["cases"]
    matched_cycle = validate_observations(read_json(bulk.scrap.CITY_PREFIX), cycle_suite)[cycle_case["id"]]
    cycle_steps = cycle_case["input"]["steps"][:bulk_case["input"]["prefix_checkpoints"]]
    if spec["viewport"] != list(CYCLE.locator.startup.SIZE):
        raise ProtocolError("Expected the physical original Classic 800×600 viewport")
    prior = read_json(CYCLE.locator.CASES)["cases"][0]["input"]

    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, _, _ = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        if any(canonical(world) != canonical(reference["world"]) for reference in (matched_cycle, matched_bulk)):
            raise ProtocolError("Original same-city sale world differs from its fixture")
        bases = {base["slot"]: base for base in world["bases"]}
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original same-city sale source copy already exists")
        shutil.copyfile(source, copy)
        CYCLE.locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(CYCLE.locator.camera.native.ClassicMemory(driver)))
        cycle_trace = CYCLE.trace_city_cycle(driver, ocr, compact, {"steps": cycle_steps}, prior, world, bases, memory)
        if canonical(cycle_trace) != canonical(matched_cycle["trace"][:len(cycle_steps)]):
            raise ProtocolError("Original same-city sale city prefix differs")
        bulk_trace = bulk.observe(
            driver, ocr, compact, {"steps": bulk_steps}, cycle_trace[-1]["locations"], world, bases, memory)
        if canonical(bulk_trace) != canonical(matched_bulk["trace"][:len(bulk_steps)]):
            raise ProtocolError("Original same-city sale Bunker installation prefix differs")
        trace = observe(driver, ocr, compact, spec["steps"], bulk_trace[-1]["locations"], world, bases[BUNKER_SLOT], memory)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original same-city sale changed its private saved source")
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
        raise ProtocolError("Expected the declared original same-city sale comparisons")
    args.artifacts.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    results, reference = [], None
    for case in request["cases"]:
        folder = Path(tempfile.mkdtemp(prefix="classic-facility-sale-limit-", dir=args.artifacts))
        metadata, result = capture(args, folder, case["input"])
        if reference is not None and metadata != reference:
            raise ProtocolError("Original same-city sale cases used different reference identities")
        reference = metadata
        results.append({"id": case["id"], "status": "ok", "output": result})
    if fingerprint() != before:
        raise ProtocolError("Original same-city sale recorder changed during capture")
    write_response(dict(reference, contract=request["cases"][0]["algorithm"], adapter_sha256=before), results)


if __name__ == "__main__":
    main()
