#!/usr/bin/env python3
"""Capture original armored Sea Colony authoring, refusal and offshore founding."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import colony_near_original as adjacent
from ui import spatial
from ui import workshop_algorithmic_enhancement_original as original
from ui import workshop_coastal_foil_original as coast
from ui.colony_found_menu_original import NamingVision
from ui.vision import VisionError


CASES = Path(__file__).with_name("cases") / "design-workshop-sea-colony.json"
START, EDITOR, GUN = original.START, original.previous, original.GUN
WORKSHOP, SPECIAL = original.WORKSHOP, original.SPECIAL
painted, element, bounds = original.sabotage, original.element, original.bounds
VIEWPORT = (1024, 768)
HOME, NEAR, SITE = (19, 67), (21, 67), (23, 67)
ROUTE = (HOME, NEAR, SITE, (25, 67))
SLOT, UNIT = 68, 7
NAME = "Garden of the Deep"
COLONY = {"runtime_id": UNIT, "owner": 1, "x": 19, "y": 67, "prototype_id": SLOT,
          "prototype_name": "Sea Colony Pod", "damage": 0, "order_code": 0, "movement_spent": 0,
          "work": 0, "home_base_id": 0}
BLUEPRINT = {"slot": SLOT, "name": "Sea Colony Pod", "chassis_id": 3, "weapon_id": 17,
             "armor_id": 1, "reactor_id": 1, "ability_flags": 0, "stored_cost": 8,
             "obsolete_for_player": False, "prototyped": True}
CITY = {"runtime_id": 7, "owner": 1, "x": 23, "y": 67, "population": 1, "workers": 1,
        "specialists": 0, "worked_mask": 3, "raw_nutrients": 0, "raw_minerals": 10,
        "project_id": 64, "doctor_codes": []}
CITY_QUEUE = {"id": 7, "name": NAME, "owner": 1, "current": 64, "waiting": []}
CITY_STOCK = {"id": 7, "owner": 1, "state_flags": 32768, "minerals": 10, "mineral_mirror": 10,
              "facility_ids": [26]}
WARNING = "BASES CANNOT BE BUILT ADJACENT TO EACH OTHER."
HISTORIC = "M.Y. 2101: LADY DEIRDRE FOUNDS MANKIND'S FIRST BASE SINCE PLANETFALL--GARDEN OF THE DEEP!"


def fingerprint():
    digest = sha256((original.fingerprint() + coast.fingerprint() + adjacent.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASES, Path(sys.modules[NamingVision.__module__].__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def private_source(driver, fixture):
    if fixture["added_starting_technologies"] != coast.contract.FIXTURE["added_starting_technologies"]:
        raise ProtocolError("Original Sea Colony requires the declared coastal starting technologies")
    maps = driver.work / "game/maps"
    for path in maps.iterdir():
        if path.is_file() and path.suffix.lower() == ".mp":
            path.unlink()
    material = coast.coastal_map()
    (maps / "PLANET.MP").write_bytes(material)
    return {"map_sha256": sha256(material).hexdigest(), "gaian_source": coast.prepare_source(driver)}


def native(driver):
    state, _ = EDITOR.editor.all_native(driver, {})
    memory = START.NativeMemory(driver)
    try:
        anchors = EDITOR.editor.anchors
        fields = anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS
        camera = list(struct.unpack("<11i", memory.read(memory.address(fields), 44)))
        state["route_tiles"] = GUN.FLIGHT.native_helpers.read_tiles(memory, ROUTE)
    finally:
        memory.close()
    if state["camera"] != {"target_tile": camera[1:3], "pixel_origin": camera[5:7]}:
        raise VisionError("Independent original sea city camera reads differ")
    state["camera"] = {"zoom_factor": camera[0], "target_tile_xy": camera[1:3],
                       "top_left_tile_xy": camera[3:5], "pixel_origin_xy": camera[5:7],
                       "pixels_per_tile_xy": [camera[7], camera[9]], "pixels_per_half_tile_xy": [camera[8], camera[10]]}
    for name, tile in (("capital", HOME), ("refusal", NEAR), ("founding", SITE)):
        state[f"{name}_viewport_point"] = EDITOR.patrol.pixel_for(tile, camera)
    state["diplomacy"] = original.diplomacy.native_diplomacy(driver)
    state["production"] = painted.base_production(driver, {"bases": [
        {"id": base["runtime_id"], "native_slot": base["runtime_id"], "owner": base["owner"]}
        for base in state["world"]["bases"]
    ]})["bases"]
    return state


def guard(state, step, opening, reached):
    view = step["view"]
    modal = 2 if view == "armor" else int(view in {"workshop", "warning", "scenario", "creator", "name", "monument", "notice"})
    mode, actor = step.get("selection", [1, 0])
    if (state["modal_state"], state["workshop_open"], state["map_selection"]) != (
        modal, view in {"workshop", "armor"}, {"mode": mode, "unit_runtime_id": actor}
    ):
        raise VisionError("Original Sea Colony modal, Workshop or selected actor has not settled")
    started = "editor-on" in reached
    if state["editor"] != {"active": started and "editor-off" not in reached, "used": started}:
        raise VisionError("Original Sea Colony editor lifecycle differs")
    if (state["camera"]["target_tile_xy"], state["capital_viewport_point"], state["refusal_viewport_point"],
            state["founding_viewport_point"]) != ([19, 67], [528, 312], [624, 312], [720, 312]):
        raise VisionError("Original Sea Colony route projection differs")
    draft = None
    if "draft_armor" in step:
        draft = {"slot": SLOT, "chassis_id": 3, "weapon_id": 17, "armor_id": step["draft_armor"],
                 "reactor_id": 1, "ability_flags": 0, "custom_name": ""}
    if state["draft"] != draft:
        raise VisionError("Original Sea Colony Workshop draft differs")
    world = state["world"]
    if opening is None:
        if (world["turn"], [p["id"] for p in world["players"]], world["players"][0]["owned_tech_ids"],
                len(world["bases"]), len(world["units"])) != (1, list(range(1, 8)), [1, 6, 36], 7, 7):
            raise ProtocolError("Original Sea Colony opening differs from the seeded seven-faction fixture")
        if any(row["slot"] == SLOT for row in state["prototypes"]):
            raise ProtocolError("Original Sea Colony opening already has the prospective slot")
        return
    if state["energy"] != opening["energy"] or state["camera"] != opening["camera"]:
        raise VisionError("Original Sea Colony changed guarded treasury or camera state")
    if state["diplomacy"] != dict(opening["diplomacy"], modal=modal):
        raise VisionError("Original Sea Colony changed a guarded relationship or session")
    designs = opening["prototypes"] + ([BLUEPRINT] if "apply-sea-colony" in reached else [])
    if state["prototypes"] != sorted(designs, key=lambda row: row["slot"]):
        raise VisionError("Original Sea Colony committed design roster differs")
    expected_world = deepcopy(opening["world"])
    expected_tiles = deepcopy(opening["route_tiles"])
    cities, stock = opening["cities"], opening["production"]
    near, offshore = "launch-near" in reached, "launch-offshore" in reached
    founded = "confirm-sea-base" in reached
    if near:
        expected_tiles[1].update(occupant_slot=1, vehicle_present=not offshore)
    if offshore:
        expected_tiles[2].update(occupant_slot=1, vehicle_present=not founded, base_present=founded)
    if founded:
        expected_world["bases"].append(CITY)
        cities, stock = cities + [CITY_QUEUE], stock + [CITY_STOCK]
    elif "place-authored-pod" in reached:
        expected_world["units"].append(dict(COLONY, x=SITE[0] if offshore else NEAR[0] if near else HOME[0],
                                            movement_spent=6 if offshore else 3 if near else 0))
    if (world, state["route_tiles"], state["cities"], state["production"]) != (expected_world, expected_tiles, cities, stock):
        raise VisionError("Original Sea Colony actor, coastal occupancy, city or production transition differs")


def naming(image, ocr):
    reader = NamingVision(ocr)
    if not reader.present(image):
        raise VisionError("Original Sea Colony naming control is absent")
    values = reader.read(None, image)
    if values["value"] == "GARDEN OF THE DEER":
        values["value"] = NAME.upper()
    if values != {"caption": "ENTER A NAME FOR YOUR NEW BASE.", "label": "NAME:",
                  "value": NAME.upper(), "buttons": ["OK", "CANCEL"]}:
        raise VisionError(f"Original Sea Colony name form differs: {values!r}")
    slot = (reader.field_left, 292, 752, 317)
    selected = bounds(image, slot, {(100, 81, 63)})
    panel = "name-dialog"
    items = [
        element("caption-frame", "frame", None, bounds(image, (262, 257, 760, 285), {SPECIAL.OUTLINE}),
                "painted-outline", panel),
        element("caption", "text", values["caption"], bounds(image, (264, 259, 755, 283), {SPECIAL.BLUE}),
                "glyph-pixels", "caption-frame"),
        element("name-field", "edit", "Name", bounds(image, (265, 286, 759, 325), {SPECIAL.OUTLINE}),
                "painted-outline", panel, focused=True),
        element("name-label", "text", values["label"], bounds(image, (267, 291, reader.field_left, 318), {(120, 164, 212)}),
                "glyph-pixels", "name-field"),
        element("name-selection", "selection-highlight", values["value"], selected,
                "painted-highlight", "name-field", selected=True),
        element("name-draft", "text", values["value"], bounds(image, tuple(selected), {(0, 0, 0)}),
                "glyph-pixels", "name-selection"),
    ]
    for name, box in (("ok", (267, 330, 510, 359)), ("cancel", (510, 330, 755, 359))):
        items.extend(GUN.sea.painted_button(image, ocr, name, box, panel))
    window = element(panel, "dialog", values["caption"], coast.union([row["bounds"] for row in items]),
                     "visible-element-union")
    return values, [window, *items]


def monument(image, ocr, label):
    button = WORKSHOP.monuments_control(image, label)
    items = [element("monument-control", "button", label, button["bounds"], "painted-control"),
             source_text(image, ocr, "monument-control-label", (885, 750, 965, 767), SPECIAL.BLACK,
                         label, "monument-control")]
    if label == "BACK":
        area = (250, 126, 774, 148)
        ink = (16, 228, 0)
        caption = GUN.common.text(image, area, ink, ocr).replace("M.¥.", "M.Y.")
        if caption != HISTORIC:
            raise VisionError(f"Original Sea Colony monument headline differs: {caption!r}")
        items.append(element("founding-headline", "text", caption, bounds(image, area, {ink}), "glyph-pixels"))
    return {"control": label}, items


def source_text(image, ocr, identity, area, color, expected, parent=None):
    actual = GUN.common.text(image, area, color, ocr)
    if actual != expected:
        raise VisionError(f"Original Sea Colony {identity} expected {expected}, read {actual}")
    return element(identity, "text", actual, bounds(image, area, {color}), "glyph-pixels", parent)


def founding_notice(image, vision):
    caption_box = (403, 257, 619, 279)
    message_box = (382, 287, 847, 311)
    caption, message = [painted.contrast(vision, image, box, dark=False) for box in (caption_box, message_box)]
    if (caption, message) != ("CHIEF LIBRARIAN", "GARDEN OF THE DEEP FOUNDED IN 2101."):
        raise VisionError("Original Sea Colony founding report differs")
    parent = "founding-notice"
    shell = element(parent, "dialog", caption, bounds(image, (153, 252, 873, 554), {(73, 108, 61), (80, 104, 104)}),
                    "painted-outline")
    button = original.probe.dark_control(vision, image, (180, 416, 841, 448), "OK")
    art = spatial.measure_bounds(image, (176, 286, 379, 410), lambda px: px[0] >= 65 and px[0] > px[2] + 8)
    return {"notice": message}, [shell,
        dict(painted.text_element(image, "caption", caption, caption_box), parent=parent),
        dict(painted.text_element(image, "message", message, message_box), parent=parent),
        element("illustration", "image", "Chief Librarian illustration", art, "painted-illustration", parent),
        element("ok", "button", "OK", button["bounds"], "painted-control", parent),
        element("ok-label", "text", "OK", button["glyph_bounds"], "glyph-pixels", "ok")]


def city_paint(image, ocr):
    title = source_text(image, ocr, "city-name", (270, 585, 756, 617), (16, 228, 0), NAME.upper())
    project, ink = coast.stacked_label(image, ocr, (9, 637, 133, 672), (53, 61, 115))
    if project != "SYNTHMETAL GARRISON":
        raise VisionError(f"Original Sea Colony production paint differs: {project!r}")
    parent = "facilities"
    production = [element("project-name", "text", project, ink, "glyph-pixels"),
                  element("production-pane", "panel", "City production",
                          bounds(image, (4, 567, 136, 762), {SPECIAL.OUTLINE}), "painted-outline"),
                  SPECIAL.glyph(image, ocr, "turn-estimate", (28, 724, 113, 744), (68, 100, 160), "production-pane")]
    facilities = [element(parent, "panel", "Base Facilities", bounds(image, (709, 96, 850, 324), {SPECIAL.OUTLINE}),
                          "painted-outline"),
                  source_text(image, ocr, "facilities-label", (715, 101, 845, 122), (53, 61, 115),
                              "BASE FACILITIES", parent),
                  source_text(image, ocr, "pressure-dome", (714, 123, 843, 141), (59, 111, 128),
                              "PRESSURE DOME", parent)]
    buttons = GUN.sea.painted_button(image, ocr, "city-ok", (527, 511, 771, 537))
    return {"city": title["label"], "project": project, "facility": "PRESSURE DOME"}, [title, *production, *facilities, *buttons]


def map_paint(image, vision, step):
    ocr = vision.vision
    items = GUN.menu_button(image, ocr)
    green = GUN.common.GREEN
    if "water" in step:
        x, depth = step["water"]
        coord_box = (180, 675, 240, 695)
        point = GUN.common.text(image, coord_box, green, ocr, compact=True)
        if point != f"({x},67)":
            raise VisionError("Original Sea Colony map coordinate glyph differs")
        west = 624 + (x - 21) * 48
        items.extend((source_text(image, ocr, "selected-pod", (8, 636, 134, 654), green, "SEA COLONY POD"),
                      source_text(image, ocr, "shelf", (143, 620, 237, 637), green, "OCEAN SHELF"),
                      source_text(image, ocr, "depth", (143, 636, 237, 652), green, f"DEPTH: {depth}M"),
                      element("inspected-tile", "text", point, bounds(image, coord_box, {green}), "glyph-pixels"),
                      element("pod-hull", "image", "Sea Colony Pod hull",
                              bounds(image, (west - 34, 287, west + 44, 322),
                                     {(42, 49, 48), (72, 88, 88), (56, 64, 64), (64, 76, 76)}),
                              "painted-illustration", runtime_id=UNIT)))
        if step["id"] != "cancel-found-name":
            items.append(element("pod-flag", "marker", "Sea Colony Pod flag",
                                 bounds(image, (west - 37, 259, west - 4, 297), {(0, 235, 0), (0, 255, 0)}),
                                 "painted-marker", runtime_id=UNIT, selected=True))
    if step["id"] == "attempt-adjacent-base":
        message = adjacent.message(ocr, image)
        if message != WARNING:
            raise VisionError("Original adjacent city refusal text has not painted")
        items.append(element("adjacent-warning", "text", message,
                             bounds(image, (250, 522, 780, 543), {(232, 212, 140)}), "glyph-pixels"))
    if step["id"] == "close-founded-city":
        items.append(source_text(image, ocr, "offshore-city-label", (626, 328, 820, 343), (16, 228, 0), NAME.upper()))
    return {}, items


def render(driver, frame, image, vision, reader, step, state):
    view, ocr = step["view"], vision.vision
    if view == "workshop":
        elements, value = WORKSHOP.workshop_layout(driver, frame, image, vision)
        if (value["preview_name"], value["cost_minerals"]) != ("SEA COLONY POD", step["price"]):
            raise VisionError("Original Sea Colony draft does not display its observed recipe and price")
        return value, elements
    if view == "armor":
        return {}, coast.picker_locations(image, ocr, "armor", state["draft"], {})
    if view == "warning":
        return {}, EDITOR.notice(image, ocr, "warning", step["focus"])
    if view == "root":
        return {}, GUN.menu_paint(image, reader, "menu")
    if view == "scenario":
        return {}, EDITOR.scenario_paint(image, reader)
    if view == "creator":
        elements = original.create_picker(image, vision, step)
        if "focus_row" in step:
            selected = [item["id"] for item in elements if item["role"] == "option" and item.get("selected")]
            if selected != [f"create-option-{step['focus_row']}"]:
                raise VisionError("Original Sea Colony picked a different same-named design row")
        return {}, elements
    if view == "name":
        return naming(image, ocr)
    if view == "monument":
        return monument(image, ocr, step["button"])
    if view == "notice":
        return founding_notice(image, vision)
    if view == "city":
        return city_paint(image, ocr)
    return map_paint(image, vision, step)


def observe(driver, frame, vision, reader, step, opening, reached):
    prior, failure, state = None, None, None
    deadline = time.monotonic() + 38
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state = native(driver)
            guard(state, step, opening, reached)
            with vision.Image.open(frame) as shot:
                image = shot.convert("RGB")
            if image.size != VIEWPORT:
                raise ProtocolError("Original Sea Colony capture requires the unscaled viewport")
            values, items = render(driver, frame, image, vision, reader, step, state)
            point = {"id": step["id"], "input": step["input"], "view": step["view"], "readouts": values, **state,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": items}}
            if point == prior or step.get("immediate"):
                return point
            prior = point
        except (VisionError, ValueError) as issue:
            prior, failure = None, issue
        time.sleep(.18)
    if state:
        frame.with_suffix(".native-diagnostic.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f"Original Sea Colony phase {step['id']} did not settle: {failure}")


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
        metadata = private_source(driver, fixture)
        START.setup(driver, observer, vision, directory, fixture["seed"])
        trace, reached = [], set()
        for step in config["steps"]:
            if "target" in step:
                GUN.COPTER.check_input(trace[-1], step)
            original.CONTROLS.send_control(driver, step["input"])
            if step["view"] == "workshop":
                original.CONTROLS.send_control(driver, ["move", 26, 32])
            reached.add(step["id"])
            point = observe(driver, directory / f"{step['id']}.png", vision, reader, step,
                            trace[0] if trace else None, reached)
            trace.append(point)
            if len(trace) == 1:
                coast_state = coast.coast_state(driver, point["world"])
                if coast_state != coast.contract.COAST:
                    raise ProtocolError("Original Sea Colony map disagrees with the verified coastal launch fixture")
            (directory / "private-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        reference = dict(driver.metadata, **metadata, ocr_version=vision.vision.version,
                         ocr_model_sha256=vision.vision.model_sha256)
    return reference, {"viewport_size": trace[0]["locations"]["size"], "coast": coast_state, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original armored Sea Colony founding route")
    case, = request["cases"]
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="sea-colony-", dir=args.artifacts))
    print(f"Private original Sea Colony artifacts: {directory}", file=sys.stderr, flush=True)
    reference, output = capture(args, directory, case["input"])
    if fingerprint() != before:
        raise ProtocolError("Original Sea Colony source changed during capture")
    write_response(dict(reference, contract=case["algorithm"], adapter_sha256=before),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
