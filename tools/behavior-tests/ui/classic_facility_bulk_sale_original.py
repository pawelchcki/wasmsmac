#!/usr/bin/env python3
"""Trace the original Classic two-city Recycling Tanks scrap in compact view."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_facility_help_viewport_original as help_view
from ui import classic_headquarters_scrap_viewport_original as scrap
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_scenario_base_facilities_original as facilities
from ui import crossfire_scenario_editor_viewport_original as editor
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-facility-bulk-sale.json"
CLASSIC, CYCLE, MENU = help_view.CLASSIC, help_view.cycle, help_view.MENU
TEXT, BOUNDS = help_view.datalinks.compact.text, help_view.datalinks.paint.paint
BLACK, BLUE = {help_view.sale.base.edit.BLACK}, {MENU.BLUE}
TANKS = "RECYCLING TANKS"
INITIAL_FLAGS = [2, 0, 0, 0, 0, 2]
FACILITY_BYTE = 140
TANKS_BIT = 8
EDIT_BOX = (605, 230, 731, 252)
FACILITY_BOX = (605, 57, 717, 77)
BUSINESS = ("NEVER MIND.", "CONSULT DATALINKS.", "SCRAP AND RECYCLE.",
            "SCRAP AND RECYCLE RECYCLING TANKS AT ALL BASES.")
CASH_CHOICES = ("NEVER MIND.", "SCRAP AND RECYCLE.")


def fingerprint():
    digest = sha256((scrap.fingerprint() + facilities.fingerprint() + editor.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASES, Path(native.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def flags(memory, installed):
    expected = [value | TANKS_BIT if slot in installed else value for slot, value in enumerate(INITIAL_FLAGS)]
    actual = [memory.image(native.BASE_TABLE + native.BASE_STRIDE * slot + FACILITY_BYTE, 1)[0]
              for slot in range(len(expected))]
    if actual != expected:
        raise VisionError(f"Original Recycling Tanks flags differ at {actual}, expected {expected}")
    return actual


def focused_rows(image, ocr, labels, first, focus):
    rows = []
    for index, label in enumerate(labels):
        top = first + 22 * index
        active = image.getpixel((635, top + 9)) in MENU.SELECTED
        if active != (index == focus):
            raise VisionError(f"Original sale choice focus differs at {label}")
        glyph = TEXT(image, ocr, (155, top + 1, 643, top + 18), BLACK, label)
        rows.append({"id": f"choice-{index}", "label": label, "selected": active,
                     "glyph_bounds": glyph["bounds"], "bounds": BOUNDS(
                         image, (152, top, 645, top + 20), MENU.SELECTED if active else MENU.NORMAL)})
    return rows


def market(image, ocr, confirmation, focus):
    if confirmation:
        title = TEXT(image, ocr, (316, 190, 493, 203), BLUE, "OPERATIONS DIRECTOR")
        rows = focused_rows(image, ocr, CASH_CHOICES, 343, focus)
        first = TEXT(image, ocr, (354, 216, 626, 233), BLUE)
        second = TEXT(image, ocr, (354, 234, 490, 251), BLUE)
        if (first["label"].replace("RECYCLINA", "RECYCLING") !=
                "SCRAP ALL 2 OF OUR RECYCLING TANKS FACILITIES" or
                second["label"].replace("ENERAY", "ENERGY") != "FOR 40 ENERGY CREDITS?"):
            raise VisionError(f"Original bulk sale offer differs at {first['label']!r}, {second['label']!r}")
        top = 393
        result = {"facility_count": 2, "offered_energy": 40, "offer_lines": [
            {"label": "Facility count line", "bounds": first["bounds"]},
            {"label": "Energy offer line", "bounds": second["bounds"]},
        ]}
    else:
        title = TEXT(image, ocr, (292, 167, 509, 184), BLUE, f"FACILITY {TANKS}")
        rows = focused_rows(image, ocr, BUSINESS, 317, focus)
        top = 415
        result = {}
    result.update(title=title, choices=rows, ok=MENU.button(
        image, ocr, (150, top - 1, 646, top + 23), (380, top + 1, 417, top + 18), "OK"))
    return result


def inventory(image, ocr, base, focus, installed):
    title = TEXT(image, ocr, (248, 157, 552, 177), BLUE, f"EDIT FACILITIES ({base['name'].upper()})")
    rows = []
    for index, label in enumerate(facilities.NAMES):
        top = 188 + index * 19
        active = image.getpixel((520, top + 7)) in MENU.SELECTED
        if active != (index == focus):
            raise VisionError(f"Original facility inventory focus differs at {label}")
        ink = TEXT(image, ocr, (142, top + 1, 520, top + 15), BLACK)
        normalized = ink["label"].replace("’", "'").replace("ENERAY", "ENERGY")
        if normalized != label:
            raise VisionError(f"Original facility inventory expects {label}, reads {normalized}")
        row = {"id": f"facility-{index}", "label": label, "selected": active, "glyph_bounds": ink["bounds"],
               "bounds": BOUNDS(image, (138, top, 641, top + 16), MENU.SELECTED if active else MENU.NORMAL)}
        if label == TANKS:
            status = TEXT(image, ocr, (532, top + 1, 639, top + 15), BLACK)
            expected = "PRESENT" if installed else "AVAILABLE"
            if status["label"] != expected:
                raise VisionError(f"Original Recycling Tanks status differs at {status['label']!r}")
            row["status"] = status
        rows.append(row)
    buttons = {name.lower(): MENU.button(image, ocr, box, ink, name) for name, box, ink in (
        ("TOGGLE", (136, 422, 399, 445), (231, 425, 310, 443)),
        ("DONE", (400, 422, 661, 445), (500, 425, 562, 442)),
    )}
    return {"title": title, "rows": rows, "buttons": buttons}


def city(image, ocr, base, editing, built):
    read = CYCLE.city_view(image, ocr, base, "RESOURCE")
    surfaces = read["elements"]
    edit = editor.compact.optional_bounds(image, EDIT_BOX, CYCLE.CITY.PLATE)
    if bool(edit) != editing:
        raise VisionError("Original Edit Base is visible in the wrong mode")
    if editing:
        surfaces.extend(editor.control(image, ocr, "edit-base", "EDIT BASE", EDIT_BOX))
    glyph = editor.compact.optional_bounds(image, FACILITY_BOX, {(59, 111, 128)})
    if bool(glyph) != built:
        raise VisionError("Original city Recycling Tanks visibility differs")
    if built:
        read["recycling_tanks"] = TEXT(image, ocr, FACILITY_BOX, {(59, 111, 128)}, TANKS)
    read["editor_visible"] = editing
    return read


def map_view(image, ocr, energy):
    result = CLASSIC.settling.read_map(image, ocr, 2169)
    painter = scrap.hud.Paint(image, ocr)
    painter.text("energy", f"ENERGY: {energy}", (560, 573, 675, 589), scrap.hud.hud.TEAL_TEXT,
                 alternates=(f"ENEROY: {energy}",))
    result["campaign"] = painter.location()
    return result


def center_from(view, action):
    if "elements" in view and any(item["id"] == action for item in view["elements"]):
        control, = [item for item in view["elements"] if item["id"] == action]
    elif action == "zoom":
        control = view["locator"]["zoom"]
    elif action == "edit-facilities":
        control, = [item for item in view["edit_menu"] if item["label"] == "EDIT BASE FACILITIES"]
    elif "inventory" in view:
        control = (view["inventory"]["rows"][2] if action == "tanks"
                   else view["inventory"]["buttons"][action])
    elif action == "recycling-tanks":
        control = view["recycling_tanks"]
    else:
        modal = view["market"]
        control = modal["ok"] if action == "ok" else modal["choices"][int(action[-1])]
    return CYCLE.center(control["bounds"])


def locator_view(image, ocr):
    selection = help_view.cycle.locator.locator
    row = help_view.cycle.locator.text(
        image, ocr, (165, 126, 320, 143), selection.BLACK, "BUNKER 118")
    if image.getpixel((636, 132)) not in selection.SELECTED:
        raise VisionError("Original bulk sale Base Locator did not select Bunker 118")
    return {"bunker": row, "zoom": MENU.button(image, ocr, (398, 188, 481, 212), (408, 193, 472, 209), "ZOOM")}


def observe(driver, ocr, folder, spec, prefix_locations, world, bases, memory):
    trace = []
    for step in spec["steps"]:
        phase, action, view = step["id"], step["action"], step["view"]
        pointer = None
        if action.startswith("ctrl+"):
            subprocess.run(["xdotool", "key", "--clearmodifiers", action], env=driver.env, check=True, timeout=10)
        else:
            pointer = center_from(trace[-1]["locations"] if trace else prefix_locations, action)
            driver.click(*pointer)

        def read(image):
            camera = CYCLE.locator.camera.read_camera(memory)
            if camera["target_tile_xy"] != [30, 20]:
                raise VisionError("Original bulk sale camera left Bunker 118")
            base = bases[step.get("city", 3)]
            installed = step["installed"]
            if view == "map":
                paint = map_view(image, ocr, step.get("energy", 91))
            elif view == "warning":
                paint = {"elements": editor.warning(image, ocr, step["focus"])}
            elif view == "locator":
                paint = {"locator": locator_view(image, ocr)}
            elif view == "city":
                paint = city(image, ocr, base, step.get("editing", False), base["slot"] in installed)
            elif view == "edit-menu":
                paint = {"edit_menu": editor.edit_base_menu(image, ocr)}
            elif view == "inventory":
                paint = {"inventory": inventory(image, ocr, base, step["focus"], base["slot"] in installed)}
            else:
                paint = {"market": market(image, ocr, view == "offer", step["focus"])}
            return {**paint, "camera": camera, "native_facility_bytes": flags(memory, installed)}

        location = CLASSIC.settling.settle(driver, ocr, folder / f"{phase}.png", read)
        if canonical(CLASSIC.saved.scenario.state(driver)) != canonical(world):
            raise ProtocolError(f"Original bulk sale changed a guarded actor at {phase}")
        point = {"id": phase, "locations": location}
        if pointer:
            point["input_viewport_point"] = pointer
        trace.append(point)
    return trace


def capture(args, folder, spec):
    source_dir, compact = folder / "source", folder / "compact"
    source_dir.mkdir()
    compact.mkdir()
    suite = read_json(CYCLE.CASES)
    source_case, = suite["cases"]
    baseline = validate_observations(read_json(scrap.CITY_PREFIX), suite)[source_case["id"]]
    prefix = {**source_case["input"], "steps": source_case["input"]["steps"][:spec["prefix_checkpoints"]]}
    prior = read_json(CYCLE.locator.CASES)["cases"][0]["input"]
    if spec["viewport"] != list(CYCLE.locator.startup.SIZE):
        raise ProtocolError("Expected the physical original Classic 800×600 viewport")
    with ExitStack() as close:
        ocr = close.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        source, source_trace, _, _ = CLASSIC.source_save.source_capture(args, ocr, source_dir, prior)
        world = source_trace[-1]["world"]
        if canonical(world) != canonical(baseline["world"]):
            raise ProtocolError("Original bulk sale world differs from the matched city route")
        bases = {base["slot"]: base for base in world["bases"]}
        driver = CLASSIC.viewport.classic_800(args.assets, args.wine, compact)
        close.callback(driver.close)
        copy = driver.executable.parent / "saves" / CLASSIC.original_map.FILE
        copy.parent.mkdir(exist_ok=True)
        if copy.exists():
            raise ProtocolError("Original bulk sale source copy already exists")
        shutil.copyfile(source, copy)
        CYCLE.locator.startup.load_conquer(driver, ocr, compact)
        memory = close.enter_context(closing(CYCLE.locator.camera.native.ClassicMemory(driver)))
        observed = CYCLE.trace_city_cycle(driver, ocr, compact, prefix, prior, world, bases, memory)
        if canonical(observed) != canonical(baseline["trace"][:len(observed)]):
            raise ProtocolError("Original bulk sale city prefix differs")
        trace = observe(driver, ocr, compact, spec, observed[-1]["locations"], world, bases, memory)
        if copy.read_bytes() != source.read_bytes():
            raise ProtocolError("Original bulk sale source save changed")
        reference = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return reference, {"space": CYCLE.VIEW.spatial.VIEWPORT_SPACE, "size": spec["viewport"], "world": world,
                       "source": {"case": source_case["id"], "matched_city_checkpoints": len(observed)},
                       "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original two-city facility sale")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-facility-bulk-sale-", dir=args.artifacts))
    before = fingerprint()
    metadata, result = capture(args, folder, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original bulk sale recorder changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
