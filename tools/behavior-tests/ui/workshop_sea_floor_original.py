#!/usr/bin/env python3
"""Measure genuine Sea Former height eligibility and work in the original game."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_deep_radar_original as camera
from ui import scout_patrol_locations_original as projection
from ui import spatial
from ui import workshop_mining_platform_original as mining
from ui import workshop_sea_former_original as sea
from ui import workshop_tidal_harness_original as tide
from ui.vision import VisionError

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases/design-workshop-sea-floor.json"
DOCUMENT = ROOT / "design-workshop-sea-floor.md"
START, COMMON, SPECIAL = sea.START, sea.common, sea.SPECIAL
SIZE = [1024, 768]
HOME, SHELF = (19, 67), (21, 67)
ADJACENCY = {HOME, SHELF, (20, 66), (20, 68), (22, 66), (22, 68), (23, 67), (21, 65), (21, 69)}
TECH = 59
UP = "TERRAFORM UP (12 TURNS)"
DOWN = "TERRAFORM DOWN (12 TURNS)"
WARNING = (232, 212, 140)
LATE_RECON_ROVER = {
    "slot": 321, "name": "Recon Rover", "chassis_id": 1, "weapon_id": 1, "armor_id": 0,
    "reactor_id": 1, "ability_flags": 0, "stored_cost": 2, "obsolete_for_player": False, "prototyped": True,
}


def fingerprint():
    digest = sha256((sea.fingerprint() + mining.fingerprint()).encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT, Path(camera.__file__), Path(projection.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def prepare(driver, fixture):
    original_fixture = {k: v for k, v in fixture.items() if k not in ("additional_starting_technology", "work_tile")}
    sources = sea.prepare(driver, original_fixture)
    path, = (p for p in (driver.work / "game").iterdir() if p.name.casefold() == "gaians.txt")
    prior = path.read_bytes()
    marker = b"TECH, Indust,"
    if prior.count(marker) != 1 or fixture["additional_starting_technology"] != "EnvEcon" or tuple(fixture["work_tile"]) != SHELF:
        raise ProtocolError("Original Sea Floor requires the declared coastal technology source and work site")
    update = prior.replace(marker, b"TECH, Indust, TECH, EnvEcon,")
    path.write_bytes(update)
    sources["gaian_source"].update(pre_extra_tech_sha256=sha256(prior).hexdigest(),
                                   overridden_sha256=sha256(update).hexdigest())
    return sources


def send(driver, control):
    sea.COAST.COMPONENT.send_control(driver, control)


def read_recorder_state(driver, screen):
    state, designs, table = sea.actual_state(driver, screen)
    terrain = [dict(zip(table["tile_columns"], row, strict=True))
               for row in table["tiles"] if tuple(row[1:3]) in ADJACENCY]
    return state, designs, terrain


def sample(driver, vision, path, read, timeout=30):
    deadline = time.monotonic() + timeout
    previous, diagnostic = None, None
    while time.monotonic() < deadline:
        driver.snapshot(path)
        try:
            with vision.Image.open(path) as source:
                image = source.convert("RGB")
                if list(image.size) != SIZE:
                    raise ProtocolError("Original Sea Floor viewport size changed")
                value = read(image)
            if value == previous:
                return value
            previous = value
        except (VisionError, ValueError) as error:
            previous, diagnostic = None, error
        time.sleep(.25)
    raise VisionError(f"Original Sea Floor checkpoint {path.stem} did not settle: {diagnostic}")


def inherited_prefix(driver, vision, menu, directory, source_steps, accepted):
    checkpoint = None
    trace, original_roster = [], None
    for step, original in zip(source_steps, accepted, strict=True):
        identity, control = step["id"], step["input"]
        if "target" in step:
            sea.C.check_input(checkpoint, step)
        if control == "hold":
            START.timing.hold_units(driver)
            sea.naval.PRODUCTION.opening.wait_turn_complete(driver, vision, directory / "held-scout.png")
        elif control == "turn2":
            sea.naval.PRODUCTION.opening.next_turn(driver, vision, directory, identity, 2)
        else:
            send(driver, control)
        if identity == sea.FUNDING_END:
            send(driver, ("move", 26, 32))

        expected = deepcopy(original)
        expected["world"]["players"][0]["owned_tech_ids"].append(TECH)
        excluded = set()
        if step["screen"] in ("picker", "terraform-menu"):
            excluded.add("locations")
        if step["screen"] == "picker":
            excluded.add("picker")

        def read(image):
            state, designs, terrain = read_recorder_state(driver, step["screen"])
            contents, elements = sea.render(image, vision, menu, step, state)
            checkpoint = {"id": identity, "input": step["input"], "screen": step["screen"], "readouts": contents,
                          "locations": layout(image, elements), **state}
            if ({k: v for k, v in checkpoint.items() if k not in excluded}
                    != {k: v for k, v in expected.items() if k not in excluded}):
                raise VisionError("Original Sea Floor added technology changed the inherited checkpoint")
            if step["screen"] == "picker":
                picker, baseline = checkpoint["picker"], expected["picker"]
                additions = [row for row in picker["items"] if row["native_id"] == 13]
                retained = [row for row in picker["items"] if row["native_id"] != 13]
                if (picker["selected_index"] != baseline["selected_index"] or retained != baseline["items"]
                        or additions != [{"native_id": 13, "label": "Tree Farm",
                                          "details": ["87 turns", "Econ/Psych/Forest"]}]):
                    raise VisionError("Original Sea Floor City Change differs beyond the observed Tree Farm offer")
            if original_roster is not None and designs != original_roster:
                raise VisionError("Original Sea Floor changed a pre-existing Workshop design")
            return checkpoint, designs, terrain

        checkpoint, designs, terrain = sample(driver, vision, directory / f"prior-{identity}.png", read)
        if original_roster is None:
            original_roster = designs
        trace.append(checkpoint)
        (directory / "production-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
    return trace, original_roster, terrain


def layout(image, elements):
    return {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements}


def item(checkpoint, name):
    found, = (row for row in checkpoint["locations"]["elements"] if row["label"] == name and row["role"] == "option")
    return found


def click(driver, element):
    left, top, right, bottom = element["bounds"]
    driver.click((left + right) // 2, (top + bottom) // 2)


def height_menu(image, reader):
    items = sea.menu_paint(image, reader, "terraform-menu")
    by_id = {row["id"]: row for row in items}
    for index, label, char, ink in ((6, UP, "]", [4, 15, 15]), (7, DOWN, "[", [15, 15, 4])):
        row = by_id[f"terrain-row-{index}"]
        shortcut = by_id[f"terrain-row-{index}-shortcut"]
        left, top, right, bottom = shortcut["bounds"]
        profile = [sum(image.getpixel((x, y)) == (176, 212, 235) for y in range(top, bottom))
                   for x in range(left, right)]
        if row["label"] != label or not row["enabled"] or profile != ink:
            raise VisionError("Original Sea Floor menu changed its height command or bracket glyph")
        shortcut["label"] = char
    return items


def refusal(image, ocr):
    scope = (167, 522, 860, 545)
    chunks = [COMMON.measured_text(image, ocr, "raise-fragment-" + str(index), box, WARNING, "raise-notice")
              for index, box in enumerate(((328, 524, 499, 542), (535, 524, 732, 542)))]
    if not chunks[0]["label"].startswith("RAISEDFURTHERWITHASEA-GOIN") or not chunks[1]["label"].startswith(
        "ALANDUNITINANADJACENTLANDSQUA"
    ):
        raise VisionError("Original Sea Floor raise refusal differs")
    notice = COMMON.element("raise-notice", "status", "Sea-going unit height refusal",
                            COMMON.bounds(image, scope, {WARNING}), "glyph-pixels", clipped=True)
    return [notice, *chunks]


def lower_quote(image, ocr, focus):
    group = "lower-quote"
    heading = "PLANETARY ECOLOGIST"
    items = [
        COMMON.element(group, "dialog", heading,
                       COMMON.bounds(image, (242, 251, 783, 545), {spatial.FRAME_GREEN}),
                       "painted-frame", clipped=True),
        COMMON.element("lower-heading", "panel", heading,
                       COMMON.bounds(image, (266, 259, 756, 284), {SPECIAL.OUTLINE}),
                       "painted-frame", group),
        COMMON.measured_text(image, ocr, "lower-title", (418, 261, 608, 280), SPECIAL.BLUE,
                             "lower-heading", heading),
        COMMON.element("lower-body", "panel", "Lowering quote",
                       COMMON.bounds(image, (265, 281, 757, 334), {SPECIAL.OUTLINE}),
                       "painted-frame", group),
    ]
    text_area = (270, 288, 748, 309)
    items.append(COMMON.measured_text(image, ocr, "cost-and-reserve", text_area, SPECIAL.BLUE, "lower-body",
                                     "IT WILL COST 36 CREDITS TO THIS AREA; OUR CURRENT RESERVES ARE 42"))
    items.append(COMMON.measured_text(image, ocr, "lower-verb", (437, 290, 478, 308), (132, 192, 200),
                                     "cost-and-reserve", "LOWER"))
    items.append(COMMON.measured_text(image, ocr, "reserve-continuation", (269, 310, 371, 331), SPECIAL.BLUE,
                                     "lower-body", "CREDITS."))
    for index, (identity, label, text_area) in enumerate((
        ("cancel", "CANCEL ACTION.", (274, 343, 374, 359)),
        ("expend", "EXPEND 36 CREDITS.", (274, 365, 412, 382)),
    )):
        top = 340 + 22 * index
        selected = image.getpixel((700, top + 10)) in COMMON.refuel.ACTIVATED
        if selected != (index == focus):
            raise VisionError("Original Sea Floor quote has unexpected option focus")
        items.append(COMMON.element(identity, "option", label,
                                    COMMON.bounds(image, (271, top, 750, top + 21), spatial.CONTROL_FILL),
                                    "painted-control", group, selected=selected))
        items.append(COMMON.measured_text(image, ocr, identity + "-label", text_area, SPECIAL.BLACK, identity, label))
    items.extend(sea.painted_button(image, ocr, "quote-ok", (270, 390, 750, 415), group))
    return items


def hud(image, ocr, step, state):
    green, teal = COMMON.GREEN, COMMON.TEAL
    section = "terrain-hud"
    text = [
        ("visible-year", (784, 725, 902, 742), teal, f"MISSION YEAR {2100 + step['turn']}"),
    ]
    mode = step["screen"]
    if mode == "completed":
        text.extend((
            ("tile-coordinates", (185, 678, 236, 696), green, "(19,67)"),
            ("water-kind", (144, 621, 238, 636), green, "OCEAN SHELF"),
            ("water-depth", (144, 635, 238, 651), green, "DEPTH: 864M"),
            ("current-unit", (12, 638, 133, 653), green, "SCOUT PATROL"),
        ))
    else:
        text.extend((
            ("tile-coordinates", (185, 678, 236, 696), green, "(21,67)"),
            ("water-kind", (144, 621, 238, 636), green, "OCEAN" if mode == "site" else "OCEAN SHELF"),
            ("water-depth", (144, 635, 238, 651), green, "DEPTH: 1188M" if mode == "site" else "DEPTH: 488M"),
            ("current-unit", (12, 638, 132, 653), green, "SEA FORMERS"),
            ("current-stats", (12, 654, 133, 668), green, "(0-2-4)"),
            ("home-base", (12, 668, 133, 682), green, "GAIA'S LANDING"),
            ("order", (12, 696, 133, 710), green, "TERRAFORM DOWN" if step["work"] else "NO ORDERS"),
        ))
        if step["work"] or mode == "site":
            text.append(("movement-status", (12, 682, 132, 696), (255, 0, 0), "ALREADY MOVED"))
        else:
            text.append(("moves", (12, 682, 132, 696), green, "MOVES: 3"))
        if step["work"]:
            text.extend((
                ("turns-caption", (12, 710, 100, 725), COMMON.YELLOW, "TURNS TO GO:"),
                ("turns-to-go", (102, 710, 133, 725), COMMON.YELLOW, str(13 - step["work"] // 2)),
            ))
    items = [COMMON.measured_text(image, ocr, identity, box, ink, section, label) for identity, box, ink, label in text]
    items.append(dict(sea.recovery.owner_balance(image, ocr, state["energy"]["1"]), parent=section))
    turn_button = COMMON.refuel.painted_turn(image, ocr)
    items.extend(dict(row, parent=section) if row["id"] == "turn-button" else row for row in turn_button)
    return sea.naval.geometry.grouped(items, "Measured original height-work HUD", section)


def paint(image, vision, reader, step, state):
    mode, ocr = step["screen"], vision.vision
    if mode == "breakthrough":
        return mining.breakthrough_paint(image, ocr, "mine-year-2109")[1]
    if mode in ("monument", "gallery"):
        return sea.C.workshop.monument_layout(image, ocr, "BACK" if mode == "monument" else "CLOSE")
    elements = hud(image, ocr, step, state)
    if mode in ("refusal", "ready"):
        elements.extend(sea.menu_paint(image, reader, "former-menu"))
        if mode == "refusal":
            elements.extend(refusal(image, ocr))
    elif mode == "terraform":
        elements.extend(height_menu(image, reader))
    elif mode in ("quote", "quote-pay"):
        elements.extend(lower_quote(image, ocr, int(mode == "quote-pay")))
    elif mode == "priorities":
        elements.extend(sea.recovery.upgrade.research_locations(image, ocr))
    elif mode == "work" and sea.menu.observe(image, reader)["headers"]:
        elements.extend(sea.menu_paint(image, reader, "former-menu"))
    return elements


def verify_state(state, terrain, step, previous, baseline):
    world = state["world"]
    year, mode = step["turn"], step["screen"]
    focus = step["selected"]
    if (world["turn"], state["modal_state"], state["map_selection"], state["energy"]["1"]) != (
        year, step["modal"], {"mode": int(focus == 7), "unit_runtime_id": focus}, step["energy"],
    ):
        raise VisionError("Original Sea Floor year, modal, selection or treasury has not settled")
    city = state["human_base"]
    if (state["design"], state["queue_size"], city["project_id"], city["raw_minerals"], city["x"], city["y"],
        city["owner"], city["population"]) != (sea.DESIGN, 0, 68, year - 1, *HOME, 1, 1):
        raise VisionError("Original Sea Floor city identity, production or design is outside the fixture")
    actor, = (row for row in world["units"] if row["runtime_id"] == 7)
    if (actor["x"], actor["y"], actor["owner"], actor["home_base_id"], actor["prototype_id"],
        actor["order_code"], actor["work"], actor["movement_spent"], actor["damage"]) != (
        *SHELF, 1, 0, 68, 21 if step["work"] else 0, step["work"], step["movement_spent"], 0,
    ):
        raise VisionError("Original Sea Floor location, actor or work is outside the observed profile")
    if len(terrain) != len(ADJACENCY) or not any(tile["x"] == HOME[0] and tile["y"] == HOME[1] for tile in terrain):
        raise ProtocolError("Original Sea Floor local tile census is incomplete")
    home, shelf = state["tile_anchors"]
    complete = mode in ("completed", "site")
    if (home["contour"], home["region"], home["base_present"], home["vehicle_present"],
        shelf["contour"], shelf["region"], shelf["base_present"], shelf["vehicle_present"]) != (
        42 if complete else 64, 65 if complete else 1, True, True,
        36 if complete else 50, 65, False, True,
    ):
        raise VisionError("Original Sea Floor contours or occupancy have not settled")
    if year == 2:
        expected = deepcopy(baseline["world"])
        if step["work"]:
            expected["units"][7].update(order_code=21, work=2, movement_spent=12)
        if world != expected or terrain != baseline["local_tiles"] or any(
            state["energy"][slot] != baseline["energy"][slot] for slot in ("2", "3", "4", "5", "6", "7")
        ):
            raise VisionError("Original Sea Floor same-year controls changed an unrelated state field")
    if mode == "site" and (world != previous["world"] or state["energy"] != previous["energy"]
                           or terrain != previous["local_tiles"]):
        raise VisionError("Inspecting the lowered site changed native world, treasury or terrain")


def capture(args, directory, spec):
    if sha256(tide.PREFIX.read_bytes()).hexdigest() != tide.PREFIX_SHA:
        raise ProtocolError("Original Sea Floor requires the frozen armored Sea Former input")
    route = read_json(sea.CASES)["cases"][0]["input"]
    accepted = read_json(tide.PREFIX)["observations"][0]["output"]["trace"]
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original Sea Floor needs at least 4 GiB of disposable scratch")
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = sea.menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = mining.MiningDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        sources = prepare(driver, spec["fixture"])
        START.setup(driver, observer, vision, directory, spec["fixture"]["seed"])
        prefix, designs, terrain = inherited_prefix(driver, vision, reader, directory, route["steps"][:21], accepted[:21])
        baseline = dict(prefix[-1], local_tiles=terrain)
        trace = []
        for step in spec["steps"]:
            identity, control = step["id"], step["control"]
            previous = trace[-1] if trace else baseline
            if control in ("raise", "lower", "terraform"):
                click(driver, item(previous, {"raise": UP, "lower": DOWN, "terraform": "TERRAFORM"}[control]))
            elif control == "site":
                driver.click(*previous["shelf_viewport_point"])
            else:
                send(driver, control)
            if step["turn"] > 2 and control is not None and step["screen"] in ("work", "breakthrough", "priorities", "completed"):
                time.sleep(2)

            def read(image):
                state, roster, terrain = read_recorder_state(driver, "map")
                additions = [row for row in roster if row not in designs]
                retained = [row for row in roster if row in designs]
                if retained != designs or additions != ([LATE_RECON_ROVER] if step["turn"] >= 11 else []):
                    raise VisionError("Original Sea Floor roster differs beyond its observed Recon Rover addition")
                verify_state(state, terrain, step, previous, baseline)
                view, focus, _ = camera.camera_and_selection(driver, state["world"])
                if focus != [state["map_selection"]["mode"], state["map_selection"]["unit_runtime_id"]]:
                    raise VisionError("Original Sea Floor camera and selected unit have not settled")
                return {"id": identity, "screen": step["screen"], "viewport_size": SIZE, **state,
                        "local_tiles": terrain, "new_design_rows": additions,
                        "pixel_origin_xy": view[5:7], "camera_fields": view,
                        "home_viewport_point": projection.pixel_for(HOME, view),
                        "shelf_viewport_point": projection.pixel_for(SHELF, view),
                        "locations": layout(image, paint(image, vision, reader, step, state))}

            try:
                point = sample(driver, vision, directory / f"{identity}.png", read, timeout=36)
            except VisionError:
                diagnostic = read_recorder_state(driver, "map")
                (directory / f"{identity}-blocked-native.json").write_text(json.dumps(diagnostic, indent=2) + "\n")
                raise
            trace.append(point)
            (directory / "height-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **sources, adapter_sha256=fingerprint(), sealed_sea_former_sha256=tide.PREFIX_SHA,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        output = {"production_prefix": prefix, "trace": trace}
        (directory / "completed-case.json").write_text(json.dumps({"reference": metadata, "output": output}, indent=2) + "\n")
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Undeclared original Sea Floor request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    case, = request["cases"]
    directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
    reference, output = capture(args, directory, case["input"])
    if fingerprint() != initial:
        raise ProtocolError("Original Sea Floor recorder inputs changed during capture")
    write_response(reference, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError) as error:
        print(f"Original Sea Floor trace failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
