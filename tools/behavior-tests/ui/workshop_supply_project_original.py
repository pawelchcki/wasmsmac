#!/usr/bin/env python3
"""Measure original Workshop Supply authoring and a real Secret Project contribution."""

import argparse
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import spatial
from ui import workshop_algorithmic_enhancement_original as source
from ui import workshop_coastal_foil_original as armor
from ui import workshop_obsolete_original as production
from ui.vision import VisionError


CASE = Path(__file__).with_name("cases") / "design-workshop-supply-project.json"
START, EDITOR, GUN = source.START, source.previous, source.GUN
STOCK, WORKSHOP, SPECIAL = source.STOCK, source.WORKSHOP, source.SPECIAL
painted, element, bounds = source.sabotage, source.element, source.bounds
VIEWPORT, HOME = (1024, 768), (19, 67)
TECHS = ["IndAuto", "Indust"]
DRAFT = {"reactor_id": 1, "ability_flags": 0, "custom_name": ""}
CRAWLER = {"slot": 5, "name": "Supply Crawler", "chassis_id": 0, "weapon_id": 20, "armor_id": 0,
           "reactor_id": 1, "ability_flags": 0, "stored_cost": 3, "obsolete_for_player": False, "prototyped": False}
SUPPLY = dict(CRAWLER, slot=127, name="Supply", armor_id=1, stored_cost=5, prototyped=True)
ACTOR = {"runtime_id": 7, "owner": 1, "x": 19, "y": 67, "prototype_id": 127,
         "prototype_name": "Supply", "damage": 0, "order_code": 0, "movement_spent": 0,
         "work": 0, "home_base_id": 0}
PROJECT = -72
PROJECT_NAME = "THE WEATHER PARADIGM"
PALETTE = {(73, 108, 61), (80, 104, 104)}


def fingerprint():
    digest = sha256((source.fingerprint() + armor.fingerprint() + production.fingerprint()).encode("ascii"))
    for dependency in (Path(__file__), CASE):
        digest.update(dependency.read_bytes())
    return digest.hexdigest()


def fixture_source(driver, fixture):
    if fixture["added_starting_technologies"] != TECHS:
        raise ProtocolError("Original Supply fixture has undeclared starting technologies")
    game = driver.work / "game"
    for path in (game / "maps").iterdir():
        if path.is_file() and path.suffix.lower() == ".mp":
            path.unlink()
    map_source = START.base.arid_map()
    (game / "maps/PLANET.MP").write_bytes(map_source)
    return {"gaian_source": GUN.COPTER.prepare_source(driver, TECHS), "map_sha256": sha256(map_source).hexdigest()}


def native(driver, step):
    view = step["view"]
    state, _ = EDITOR.editor.all_native(driver, {"screen": "change", "city": 0} if view == "production" else {})
    world = state["world"]
    camera, selected, _ = EDITOR.patrol.anchors.camera_and_selection(driver, world)
    if state["map_selection"] != {"mode": selected[0], "unit_runtime_id": selected[1]}:
        raise VisionError("Independent original Supply selection readers sampled different states")
    state["camera"] = {"target_tile_xy": camera[1:3], "top_left_tile_xy": camera[3:5],
                       "pixel_origin_xy": camera[5:7], "zoom_factor": camera[0],
                       "pixels_per_tile_xy": [camera[7], camera[9]], "pixels_per_half_tile_xy": [camera[8], camera[10]]}
    state["home_viewport_point"] = EDITOR.patrol.pixel_for(HOME, camera)
    state["diplomacy"] = source.diplomacy.native_diplomacy(driver)
    state["production"] = painted.base_production(driver, {"bases": [
        {"id": row["runtime_id"], "native_slot": row["runtime_id"], "owner": row["owner"]}
        for row in world["bases"]
    ]})["bases"]
    memory = START.NativeMemory(driver)
    try:
        state["home_tile"] = GUN.FLIGHT.native_helpers.read_tiles(memory, (HOME,))[0]
    finally:
        memory.close()
    return state


def guard(state, step, opening, reached):
    view = step["view"]
    expected_selection = step.get("selection", [1, 0])
    modal = 2 if view == "armor" else int(view in {"workshop", "production", "warning", "scenario", "creator", "offer"})
    if (state["modal_state"], state["workshop_open"], state["map_selection"]) != (
        modal, view in {"workshop", "armor"}, {"mode": expected_selection[0], "unit_runtime_id": expected_selection[1]}
    ):
        raise VisionError("Original Supply check is at a different view or active actor")
    started = "editor-on" in reached
    if state["editor"] != {"used": started, "active": started and "editor-off" not in reached}:
        raise VisionError("Original Supply editor lifecycle differs")
    if state["camera"]["target_tile_xy"] != list(HOME) or state["home_viewport_point"] != [528, 312]:
        raise VisionError("Original Supply comparison lost the declared city map projection")
    if "draft" in step:
        slot, weapon, shielding = step["draft"]
        wanted_draft = dict(DRAFT, slot=slot, chassis_id=0, weapon_id=weapon, armor_id=shielding)
    else:
        wanted_draft = None
    if state["draft"] != wanted_draft:
        raise VisionError("Original Supply Workshop draft does not agree with the observed recipe")
    if view == "production" and state["picker"]["selected_index"] != step["focus"]:
        raise VisionError("Original Supply City Change focus has not settled")
    world = state["world"]
    if opening is None:
        if ([row["id"] for row in world["players"]], world["players"][0]["owned_tech_ids"],
                world["turn"], len(world["units"]), len(world["bases"])) != (list(range(1, 8)), [1, 6, 46], 1, 7, 7):
            raise ProtocolError("Original Supply opening does not match the declared all-player fixture")
        if CRAWLER not in state["prototypes"] or any(row["slot"] == 127 for row in state["prototypes"]):
            raise ProtocolError("Original Supply opening has a different stock or already-authored design")
        if (state["cities"][0]["current"], state["cities"][0]["waiting"], state["production"][0]["minerals"]) != (1, [], 9):
            raise ProtocolError("Original Supply opening capital does not have Formers and nine minerals")
        return
    expected_designs = opening["prototypes"] + ([SUPPLY] if "apply-crawler" in reached else [])
    if state["prototypes"] != sorted(expected_designs, key=lambda item: item["slot"]):
        raise VisionError("Original Supply Apply changed a guarded design or lost the authored design")
    expected_world = deepcopy(opening["world"])
    expected_cities = deepcopy(opening["cities"])
    expected_production = deepcopy(opening["production"])
    if "commit-weather" in reached:
        expected_world["bases"][0]["project_id"] = PROJECT
        expected_cities[0]["current"] = PROJECT
        expected_production[0]["state_flags"] |= 0x80000000
    if "assign-supply" in reached:
        expected_world["bases"][0]["raw_minerals"] = 49
        expected_production[0].update(minerals=49, mineral_mirror=49)
    elif "place-supply" in reached:
        expected_world["units"].append(ACTOR)
    if (world, state["cities"], state["production"]) != (expected_world, expected_cities, expected_production):
        raise VisionError("Original unit, city stock, projects, queues or player transition differs")
    if any(state[key] != opening[key] for key in ("energy", "home_tile", "camera")):
        raise VisionError("Original Supply action changed another treasury, home tile or camera field")
    expected_diplomacy = dict(opening["diplomacy"], modal=modal)
    if state["diplomacy"] != expected_diplomacy:
        raise VisionError("Original Supply action changed a guarded faction relationship or session")


def contribution_paint(image, vision, focus):
    caption_box, body_box = (403, 257, 619, 279), (383, 287, 847, 310)
    caption = painted.contrast(vision, image, caption_box, dark=False)
    arrival = painted.contrast(vision, image, body_box, dark=False).replace("’", "'")
    if (caption, arrival) != ("OPERATIONS DIRECTOR", "OUR SUPPLY UNIT HAS ARRIVED AT GAIA'S LANDING."):
        raise VisionError("Original Supply arrival prompt differs")
    parent = "supply-dialog"
    items = [element(parent, "dialog", caption, bounds(image, (153, 252, 873, 554), PALETTE), "painted-outline")]
    for identity, box, text_box, label in (
        ("caption", (174, 256, 849, 285), caption_box, caption),
        ("arrival", (382, 285, 849, 338), body_box, arrival),
    ):
        panel = f"{identity}-frame"
        items.extend((element(panel, "frame", None, bounds(image, box, painted.PHOTO_FRAME), "painted-outline", parent),
                      dict(painted.text_element(image, identity, label, text_box), parent=panel)))
    photo = spatial.measure_bounds(image, (176, 286, 379, 410), lambda px: px[0] >= 65 and px[0] > px[2] + 8)
    items.append(element("illustration", "image", "Original operations illustration", photo,
                         "painted-illustration", parent))
    for index, (identity, y, prefix) in enumerate((("continue", 429, "CONTINUE MOVING."),
                                                    ("assign", 451, "ASSIGN TO SECRET PROJECT"))):
        row = painted.menu_choice(vision, image, y, prefix, index == focus)
        text_box = (184, y - 10, 824, y + 10)
        label = painted.contrast(vision, image, text_box, dark=True).replace("}", ")")
        if not label.startswith(prefix):
            raise VisionError(f"Original Supply prompt has an unexpected row: {label!r}")
        items.extend((element(identity, "option", label, row["bounds"], "painted-control", parent,
                              selected=row["selected"]),
                      element(f"{identity}-label", "text", label, row["glyph_bounds"], "glyph-pixels", identity)))
    choice = next(item["label"] for item in items if item["id"] == "assign")
    match = re.fullmatch(r"ASSIGN TO SECRET PROJECT \(THE WEATHER PARADIGM, (\d+) OF (\d+) MINERALS\)\.", choice)
    if match is None or [int(value) for value in match.groups()] != [9, 160]:
        raise VisionError(f"Original Supply assignment quote differs: {choice!r}")
    quote_box = (527, 444, 646, 462)
    quote = painted.contrast(vision, image, quote_box, dark=True)
    if quote != "9 OF 160 MINERALS":
        raise VisionError("Original Supply mineral quote was not independently located")
    items.append(element("project-mineral-quote", "text", quote, bounds(image, quote_box, painted.BLACK),
                         "glyph-pixels", "assign"))
    button = source.probe.dark_control(vision, image, (180, 468, 841, 497), "OK")
    items.extend((element("ok", "button", "OK", button["bounds"], "painted-control", parent),
                  element("ok-label", "text", "OK", button["glyph_bounds"], "glyph-pixels", "ok")))
    return {"selected": focus, "project_minerals": 9, "required_minerals": 160}, items


def city_paint(image, ocr, step):
    items = WORKSHOP.city_layout(image, ocr)
    active, turns = step["project"], step["turns"]
    project_ink = (53, 61, 115) if active == "FORMERS" else (235, 235, 235)
    title, box = armor.stacked_label(image, ocr, (10, 637, 132, 670), project_ink)
    if title != active:
        raise VisionError(f"Original Supply city project text is {title!r}")
    pane = "production-pane"
    items.extend((element(pane, "panel", "City production", bounds(image, (4, 567, 136, 762), {SPECIAL.OUTLINE}),
                          "painted-outline"),
                  element("project-name", "text", title, box, "glyph-pixels", pane),
                  source.measured(image, ocr, "turn-estimate", (28, 724, 113, 744), (68, 100, 160), pane,
                                  f"TURNS: {turns}")))
    for identity, region, palette in (
        ("project-icon", (12, 579, 130, 637), {(184, 192, 96), (232, 212, 140)} if active == "FORMERS" else {(173, 196, 192)}),
        ("mineral-grid", (15, 659, 130, 725), {(144, 184, 228), (231, 235, 231), (176, 212, 235), (235, 235, 235)}),
        ("stored-mineral-paint", (15, 659, 130, 725), {(231, 235, 231)}),
    ):
        items.append(element(identity, "indicator", None, bounds(image, region, palette), "painted-content", pane))
    return {"project": title, "estimated_turns": turns}, items


def production_paint(image, ocr, state):
    picker = production.PICKER
    options = state["options"]
    if [row["native_id"] for row in options] != [64, 2, 0, 1, 127, 5, 24, 69, 72, 73, 77]:
        raise VisionError("Original Supply production offer roster differs")
    parent = "picker"
    items = [element(parent, "panel", "City Change", bounds(image, (175, 68, 850, 500), picker.CARD_EDGE),
                     "painted-outline")]
    title_inks = picker.TITLE_COLORS | {(218, 134, 119)}
    for index in range(20):
        item = options[index] if index < len(options) else None
        identity = f"option-{index}"
        region = production.naval.native_cell_region(index)
        left, top, right, _ = region
        selected = image.getpixel((left + 5, top + 2)) == picker.FOCUS_COLOR
        if selected != (index == state["selected_index"]):
            raise VisionError("Original Supply production focus differs from the painted outline")
        title_region = (left + 3, top + 5, right - 2, top + 23)
        inks = Counter(color for color in image.crop(title_region).getdata() if color in title_inks)
        if bool(inks) != (item is not None):
            raise VisionError("Original Supply native and painted production offers disagree")
        label = item["label"].upper() if item else None
        items.append(element(identity, "option", label, bounds(image, region, picker.CARD_EDGE),
                             "painted-frame", parent, selected=selected, native_id=item["native_id"] if item else None))
        if not item:
            continue
        color = inks.most_common(1)[0][0]
        title_bounds = bounds(image, title_region, {color})
        if item["native_id"] in (72, 127):
            actual, _ = armor.stacked_label(image, ocr, title_region, color)
            if actual != label and (actual, label) != ("THE WEATHER PARADIGIR", PROJECT_NAME):
                raise VisionError(f"Original Supply handoff production label differs: {actual!r}")
        items.append(element(f"{identity}-label", "text", label, title_bounds, "native-text-and-glyphs", identity))
        if selected:
            items.append(element("focus-outline", "selection-highlight", label,
                                 bounds(image, region, {picker.FOCUS_COLOR}), "painted-highlight", identity))
        for number, text in enumerate(item["details"]):
            start, stop = ((81, 94), (94, 105))[number]
            detail = bounds(image, (left + 2, top + start, right - 2, top + stop), {picker.DETAIL_COLOR})
            items.append(element(f"{identity}-detail-{number}", "text", text, detail,
                                 "native-text-and-glyphs", identity))
    for name, region in picker.FOOTER:
        items.extend(GUN.sea.painted_button(image, ocr, name, region, parent))
    return items


def render(driver, frame, image, vision, reader, step, state):
    view, ocr = step["view"], vision.vision
    if view == "workshop":
        items, readings = WORKSHOP.workshop_layout(driver, frame, image, vision)
        if (readings["preview_name"], readings["cost_minerals"]) != (step["preview"], step["quote"]):
            raise VisionError("Original Supply Workshop price or painted name differs")
        glyph = next(item for item in items if item["id"] == "draft-cost")
        glyph["label"] = f"COST: {readings['cost_minerals']}"
        return readings, items
    if view == "armor":
        return {}, armor.picker_locations(image, ocr, "armor", state["draft"], {})
    if view == "city":
        return city_paint(image, ocr, step)
    if view == "production":
        return {}, production_paint(image, ocr, state["picker"])
    if view == "warning":
        return {}, EDITOR.notice(image, ocr, "warning", step["focus"])
    if view == "root":
        return {}, GUN.menu_paint(image, reader, "menu")
    if view == "scenario":
        return {}, EDITOR.scenario_paint(image, reader)
    if view == "creator":
        return {}, source.create_picker(image, vision, step)
    if view == "offer":
        return contribution_paint(image, vision, step["focus"])
    items = GUN.menu_button(image, ocr)
    if step.get("supply_hud"):
        items.append(source.measured(image, ocr, "selected-supply", (10, 637, 134, 654), GUN.common.GREEN,
                                     None, "SUPPLY"))
    return {}, items


def observe(driver, frame, vision, reader, step, opening, reached):
    prior, error, state = None, None, None
    deadline = time.monotonic() + 38
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state = native(driver, step)
            guard(state, step, opening, reached)
            with vision.Image.open(frame) as shot:
                image = shot.convert("RGB")
            if image.size != VIEWPORT:
                raise ProtocolError("Original Supply trace requires the physical 1024×768 viewport")
            readings, items = render(driver, frame, image, vision, reader, step, state)
            result = {"id": step["id"], "input": step["input"], "view": step["view"], **state, "readouts": readings,
                      "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": items}}
            if result == prior:
                return result
            prior = result
        except (VisionError, ValueError) as issue:
            prior, error = None, issue
        time.sleep(.18)
    if state:
        frame.with_suffix(".native-diagnostic.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f"Original Supply phase {step['id']} did not settle: {error}")


def capture(args, directory, config):
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = GUN.IngameMenuVision()
        stack.callback(reader.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        fixture = config["fixture"]
        provenance = fixture_source(driver, fixture)
        START.setup(driver, observer, vision, directory, fixture["seed"])
        trace, reached = [], set()
        for step in config["steps"]:
            if "target" in step:
                GUN.COPTER.check_input(trace[-1], step)
            source.CONTROLS.send_control(driver, step["input"])
            if step["view"] == "workshop":
                source.CONTROLS.send_control(driver, ["move", 26, 32])
            reached.add(step["id"])
            point = observe(driver, directory / f"{step['id']}.png", vision, reader, step,
                            trace[0] if trace else None, reached)
            trace.append(point)
            (directory / "private-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        reference = dict(driver.metadata, **provenance, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256)
    return reference, {"viewport_size": trace[0]["locations"]["size"], "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASE)):
        raise ProtocolError("Expected the declared original Weather Paradigm Supply input")
    case, = request["cases"]
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="supply-", dir=args.artifacts))
    print(f"Private original Workshop Supply artifacts: {directory}", file=sys.stderr, flush=True)
    reference, output = capture(args, directory, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original Supply recorder changed during capture")
    write_response(dict(reference, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
