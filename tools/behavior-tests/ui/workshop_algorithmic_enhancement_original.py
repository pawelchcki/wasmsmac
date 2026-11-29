#!/usr/bin/env python3
"""Record original Algorithmic Enhancement on a real Hive headquarters mission."""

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
from state_trace import diplomacy_live_original as diplomacy
from state_trace import first_contact_original as contact
from state_trace import probe_infiltration_original as probe
from state_trace import probe_sabotage_original as sabotage
from state_trace import workshop_carrier_deck_original as carrier
from ui import live_combat_original as battle
from ui import spatial
from ui import workshop_artillery_target_original as previous
from ui import workshop_police_chassis_eligibility_original as abilities
from ui.vision import VisionError

CASE = Path(__file__).with_name("cases") / "design-workshop-algorithmic-enhancement.json"
START, CONTROLS = previous.START, previous.CONTROLS
GUN, SPECIAL = previous.gun, previous.SPECIAL
STOCK, WORKSHOP = GUN.STOCK, GUN.COPTER.workshop
element, bounds, measured = previous.element, previous.bounds, GUN.measured
VIEWPORT = (1024, 768)
HOME, HIVE, STAGING = (19, 67), (1, 3), (1, 5)
ENHANCED, BASIC = 127, 6
TEAM = 7
RECIPE = {"chassis_id": 1, "weapon_id": 21, "armor_id": 0, "reactor_id": 1}
PROBE_NAME = {BASIC: "Probe Team", ENHANCED: "Enhanced Rover Probe Team"}
ENHANCED_FLAG = 0x10000000
ENHANCED_RECIPE = {"slot": ENHANCED, "name": PROBE_NAME[ENHANCED], **RECIPE, "ability_flags": ENHANCED_FLAG,
                   "stored_cost": 4, "prototyped": True, "obsolete_for_player": False}
BASIC_RECIPE = {"slot": BASIC, "name": PROBE_NAME[BASIC], **RECIPE, "ability_flags": 0,
                "stored_cost": 3, "prototyped": False, "obsolete_for_player": False}
TECHS = ["PlaNets", "Mobile", "NanoMin"]
CAPTIONS = {
    "mission": "OPERATIONS DIRECTOR",
    "caution": "OPERATIONS DIRECTOR",
    "scope": "OPERATIONS DIRECTOR",
    "virus": "OPERATIONS DIRECTOR",
    "promotion": "OPERATIONS DIRECTOR",
    "loss": "OPERATIONS DIRECTOR",
    "vendetta": "HIVE - NONCOMMITTAL",
}


def fingerprint():
    digest = sha256((previous.fingerprint() + sabotage.fingerprint() + carrier.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASE, Path(abilities.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare_source(driver, fixture):
    game = driver.work / "game"
    for path in (game / "maps").iterdir():
        if path.is_file() and path.suffix.lower() == ".mp":
            path.unlink()
    terrain = START.base.arid_map()
    (game / "maps/PLANET.MP").write_bytes(terrain)
    if fixture["technologies"] != TECHS or fixture["source_unit_bonus"] != BASIC:
        raise ProtocolError("Original Algorithmic Enhancement scenario needs the declared private Gaian inputs")
    changes = GUN.COPTER.prepare_source(driver, fixture["technologies"])
    final = probe.source_bonus(game, {"faction": "GAIANS", "faction_starting_unit_id": fixture["source_unit_bonus"]})
    return {"map_sha256": sha256(terrain).hexdigest(), "gaian_tech_fixture": changes,
            "gaian_effective_source_sha256": final}


def native(driver):
    state, _ = previous.editor.all_native(driver, {})
    world = state["world"]
    camera, selection, _ = previous.patrol.anchors.camera_and_selection(driver, world)
    state["camera"] = {
        "target_tile_xy": camera[1:3], "top_left_tile_xy": camera[3:5],
        "pixel_origin_xy": camera[5:7], "zoom_factor": camera[0],
        "pixels_per_tile_xy": [camera[7], camera[9]], "pixels_per_half_tile_xy": [camera[8], camera[10]],
    }
    if camera[0] == 0 and camera[7:] == [96, 48, 48, 24]:
        x = camera[5] + ((STAGING[0] - camera[3]) % world["map"]["width"]) * camera[8]
        y = camera[6] + (STAGING[1] - camera[4]) * camera[10]
        if 0 <= x < VIEWPORT[0] and 0 <= y < 510:
            state["staging_viewport_point"] = [x, y]
    if state["map_selection"] != {"mode": selection[0], "unit_runtime_id": selection[1]}:
        raise VisionError("Independent original selection readers sampled different states")
    state["diplomacy"] = diplomacy.native_diplomacy(driver)
    state["production"] = sabotage.base_production(driver, {"bases": [
        {"id": row["runtime_id"], "native_slot": row["runtime_id"], "owner": row["owner"]}
        for row in world["bases"]
    ]})["bases"]
    memory = START.NativeMemory(driver)
    try:
        state["tile_anchors"] = GUN.FLIGHT.native_helpers.read_tiles(memory, (HOME, STAGING, HIVE))
        state["probe"] = None
        actor = next((u for u in world["units"] if u["runtime_id"] == TEAM), None)
        if actor is not None:
            units = probe.first.units
            address = memory.address(units.UNIT_TABLE + units.UNIT_STRIDE * TEAM)
            raw = memory.read(address, units.UNIT_STRIDE)
            state["probe"] = {"native_morale": raw[36], "visibility_mask": raw[39], "probe_action": raw[44],
                              "probe_sabotage": raw[45], "home_native_slot": struct.unpack_from("<h", raw, 46)[0]}
    finally:
        memory.close()
    return state


def assert_state(step, state, baseline, variant, authored):
    view, name = step["view"], step["id"]
    world = state["world"]
    if [row["id"] for row in world["players"]] != list(range(1, 8)) or world["turn"] != 1:
        raise ProtocolError("Original Probe Team route lost its MY2101 seven-faction scenario")
    if state["modal_state"] != (2 if view == "ability" else int(view in {
       "workshop", "warning", "scenario", "creator", "contact", *CAPTIONS,
    })):
        raise VisionError("Original Workshop Probe modal state has not settled")
    if state["editor"] != {"active": step.get("editor", False), "used": step.get("editor_used", False)}:
        raise VisionError("Original Scenario Editor flag differs")
    if state["workshop_open"] != (view in {"workshop", "ability"}):
        raise VisionError("Original Workshop lifecycle differs")
    if baseline is None:
        if BASIC_RECIPE not in state["prototypes"]:
            raise ProtocolError("Original stock Probe Team recipe differs")
        if (world["players"][0]["owned_tech_ids"], len(world["units"]), len(world["bases"])) != (
            [5, 6, 32, 42], 7, 7
        ):
            raise ProtocolError("Original Workshop Probe opening tech, actor or base guard differs")
        return

    roster = list(baseline["prototypes"])
    if authored:
        roster.append(ENHANCED_RECIPE)
        roster.sort(key=lambda row: row["slot"])
    if state["prototypes"] != roster:
        raise VisionError(f"Original committed Probe roster differs at {name}")
    expected_draft = step.get("draft")
    if expected_draft:
        slot, chassis, equipment, flag = expected_draft
        draft = {"slot": slot, "chassis_id": chassis, "weapon_id": equipment,
                 "armor_id": 0, "reactor_id": 1, "ability_flags": flag, "custom_name": ""}
    else:
        draft = None
    if state["draft"] != draft:
        raise VisionError(f"Original Workshop Probe draft has not settled at {name}")

    expected_world = deepcopy(baseline["world"])
    if "probe_tile" in step and step["probe_tile"] is not None:
        x, y = step["probe_tile"]
        expected_world["units"].append({
            "runtime_id": TEAM, "owner": 1, "x": x, "y": y, "prototype_id": variant,
            "prototype_name": PROBE_NAME[variant], "damage": 0, "order_code": 0,
            "movement_spent": step.get("movement_spent", 0), "work": 0, "home_base_id": -1,
        })
    if world != expected_world or state["energy"] != baseline["energy"] or state["cities"] != baseline["cities"]:
        raise VisionError(f"Original {name} differs from the guarded scenario with only its Probe changed")
    expected_bases = deepcopy(baseline["production"])
    if step.get("disabled_facility"):
        expected_bases[1]["facility_ids"].remove(step["disabled_facility"])
        expected_bases[1]["state_flags"] = state["production"][1]["state_flags"]
    if state["production"] != expected_bases:
        raise VisionError(f"Original {name} differs from the declared facility and production transition")
    if "tile" in step and state["camera"]["target_tile_xy"] != step["tile"]:
        raise VisionError("Original native camera target does not match the chosen tile")
    if "selection" in step and state["map_selection"]["unit_runtime_id"] != step["selection"]:
        raise VisionError(f"Original {name} has a different selected actor")


def workshop_paint(driver, frame, image, vision, step):
    ocr = vision.vision
    window, controls = WORKSHOP.geometry.measure_open(driver, frame, vision)
    elements = [element("workshop", "window", "Design Workshop", window["client_bounds"], "native-rect")]
    for key, control in controls.items():
        box = control["painted_bounds"]
        if key in WORKSHOP.geometry.geometry.BUTTONS:
            left, top, right, bottom = box
            label = measured(image, ocr, f"{key}-label", (left+3, top+2, right-3, bottom-2),
                             SPECIAL.BLACK, key, key.upper())
            role = "button"
            elements.append(label)
        else:
            role = "option"
        elements.append(element(key, role, key.replace("-", " ").upper(), box, "native-rect-and-paint", "workshop"))
    elements.extend(WORKSHOP.workshop_footer(image, ocr))
    quote = step["quote"]
    lines = step["preview"]
    if len(lines) == 2:
        regions = ((375, 203, 648, 225), (449, 225, 576, 241))
        cost_area = (455, 241, 569, 258)
    else:
        regions = ((375, 202, 651, 224),)
        cost_area = (455, 225, 569, 244)
    for index, (label, area) in enumerate(zip(lines, regions, strict=True)):
        elements.append(measured(image, ocr, f"preview-name-{index}", area, STOCK.WORKSHOP_TEXT, "workshop", label))
    elements.append(measured(image, ocr, "draft-cost", cost_area, STOCK.WORKSHOP_TEXT, "workshop", f"COST: {quote}"))
    return {"cost_minerals": quote, "preview_name": " ".join(lines)}, elements


def ability_paint(image, vision, step):
    records = abilities.ability_picker(image, vision.vision)
    options = [row for row in records if row["role"] == "option"]
    cost, = [row for row in records if row["id"] == "option-1-cost"]
    if ([row["label"] for row in options] != ["NO SPECIAL ABILITY", "ALGORITHMIC ENHANCEMENT: HALVES PROBE TEAM FAILURE"]
            or [row["row"] for row in options if row["selected"]] != [step["focus"]]
            or cost["label"] != "COST: 1"):
        raise VisionError("Original Algorithmic Enhancement eligibility, cost or focus has not settled")
    return {"add_on_cost": 1, "focus": step["focus"]}, records


def menu_options(vision, image, view, focus):
    configurations = {
        "mission": ([357 + 22 * i for i in range(6)], probe.MISSIONS),
        "caution": ([429, 451], ("ABORT MISSION", "I AM QUITE AWARE OF THAT")),
        "scope": ([429, 451], ("JUST STIR THINGS UP IN THERE", "HAVE A SPECIFIC TARGET IN MIND")),
    }
    centers, labels = configurations.get(view, ((), ()))
    items = []
    for index, (y, label) in enumerate(zip(centers, labels, strict=True)):
        scope = (184, y - 8, 550, y + 10)
        glyph = label.removeprefix("I ") if view == "caution" and index == 1 else label
        row = sabotage.menu_choice(vision, image, y, glyph, index == focus)
        identity = f"mission-option-{index}"
        items.extend((
            element(identity, "option", label, row["bounds"], "painted-control", "mission-dialog",
                    selected=row["selected"]),
            element(f"{identity}-glyph", "text", label, bounds(image, scope, sabotage.BLACK),
                    "glyph-pixels", identity),
        ))
        if view == "scope":
            box = ((365, y - 6, 544, y + 10), (397, y - 6, 544, y + 10))[index]
            chances = sabotage.odds(vision, image, box)
            items.append(element(f"{identity}-odds", "text", ", ".join(f"{n}%" for n in chances),
                                 bounds(image, box, sabotage.BLACK), "glyph-pixels", identity,
                                 percentages=chances))
    return items


def mission_dialog(image, vision, step):
    view = step["view"]
    mission = view == "mission"
    caption_area = (403, 188, 625, 212) if mission else (345, 257, 675, 279)
    caption = CAPTIONS[view]
    ocr = vision.vision
    found = sabotage.contrast(vision, image, caption_area, dark=False)
    if found != caption:
        raise VisionError(f"Original Probe dialogue expected {caption}, read {found!r}")
    shell_area = (154, 179, 872, 554) if mission else (153, 252, 873, 554)
    frame_palette = {(73, 108, 61), (80, 104, 104)}
    elements = [
        element("mission-dialog", "dialog", caption, bounds(image, shell_area, frame_palette), "painted-outline"),
        dict(sabotage.text_element(image, "mission-caption", caption, caption_area), parent="mission-dialog"),
    ]
    first_y = 214 if mission else 286
    photo_x = 176 if view != "vendetta" else 174
    photo_right = 379 if view != "vendetta" else 311
    photo_bottom = first_y + (156 if view == "vendetta" else 124)
    photo = spatial.measure_bounds(image, (photo_x, first_y, photo_right, photo_bottom),
                                   lambda p: p[0] >= 65 and p[0] > p[2] + 8)
    illustration = "Chairman Yang portrait" if view == "vendetta" else "Probe Team operation illustration"
    elements.append(element("illustration", "image", illustration, photo, "painted-illustration", "mission-dialog"))
    first_x = 381 if view != "vendetta" else 315
    messages = step["message"]
    for index, fragment in enumerate(messages):
        top = (first_y + 1 if mission else 291) + index * 20
        region = (first_x, top, 846, top + (20 if mission else 18))
        label = (sabotage.contrast(vision, image, region, dark=False) if mission
                 else GUN.common.text(image, region, SPECIAL.BLUE, ocr))
        if fragment not in label:
            raise VisionError(f"Original {view} body expected {fragment!r}, read {label!r}")
        elements.append(element(f"message-{index}", "text", label,
                                bounds(image, region, battle.DIALOG_INK),
                                "glyph-pixels", "mission-dialog"))
    elements.extend(menu_options(vision, image, view, step.get("focus")))
    if mission:
        controls = (("ok", (180, 485, 509, 510)), ("cancel", (511, 485, 841, 510)))
    elif view == "vendetta":
        controls = (("ok", (181, 456, 842, 484)),)
    elif view in ("caution", "scope"):
        controls = (("ok", (180, 468, 842, 497)),)
    else:
        controls = (("ok", (180, 417, 842, 448)),)
    for name, scope in controls:
        rendered = probe.dark_control(vision, image, scope, name.upper())
        elements.extend((
            element(name, "button", name.upper(), rendered["bounds"], "painted-control", "mission-dialog"),
            element(f"{name}-glyph", "text", name.upper(), rendered["glyph_bounds"], "glyph-pixels", name),
        ))
    odds = [entry["percentages"] for entry in elements if "percentages" in entry]
    if odds and odds != step["percentages"]:
        raise VisionError(f"Original Probe mission displays percentages {odds}")
    return {"percentages": odds, "focus": step.get("focus")}, elements


def create_picker(image, vision, step):
    if step["id"] == "first-creator-scroll":
        # The intermediate scroll page's narrow MK3 type is read ambiguously
        # by the general chooser. Its visible faces and text ink are measured
        # by the original row palettes while the next page pins the result.
        ocr = vision.vision
        title = WORKSHOP.glyph(image, ocr, "create-title", (366, 237, 655, 258),
                               SPECIAL.BLUE, "create-dialog")
        if title["label"] != "SELECT TYPE OF UNIT TO CREATE":
            raise VisionError("Original Create Unit scroll page is absent")
        items = [element("create-dialog", "dialog", title["label"],
                         bounds(image, (155, 230, 869, 544), {SPECIAL.OUTLINE}), "painted-outline"), title]
        for index in range(12):
            top = 269 + index * 19
            if image.getpixel((797, top + 7)) not in spatial.CONTROL_FILL:
                break
            box = (169, top, 832, top + 18)
            identity = f"create-option-{index}"
            items.extend((
                element(identity, "option", None, bounds(image, box, spatial.CONTROL_FILL),
                        "painted-control", "create-dialog"),
                element(f"{identity}-label", "text", None,
                        bounds(image, (176, top + 1, 451, top + 17), {SPECIAL.BLACK}),
                        "glyph-pixels", identity),
            ))
        for i, key in enumerate(("all", "player", "morale", "ok", "cancel")):
            left = 170 + i * 137
            items.extend(GUN.sea.painted_button(image, ocr, f"create-{key}",
                                               (left, 508, left + 135, 533), "create-dialog"))
    else:
        items = carrier.unit_chooser(image, vision, step.get("selected"))["elements"]
    palette = {(53, 61, 115), (17, 50, 79)}
    up = bounds(image, (831, 270, 851, 291), palette)
    down = bounds(image, (831, 475, 851, 496), palette)
    track = [min(up[0], down[0]), up[3], max(up[2], down[2]), down[1]]
    if image.getpixel(((track[0] + track[2]) // 2, track[3] - 4)) != (0, 0, 0):
        raise VisionError("Original Create Unit scrollbar track is not exposed")
    items.append(element("scroll-track", "scrollbar", "Create Unit scroll track", track,
                         "between-painted-scroll-controls", "create-dialog"))
    return items


def map_paint(image, vision, step, state, variant):
    ocr = vision.vision
    records = previous.gun.menu_button(image, ocr)
    if step.get("minimap"):
        records.append(element("minimap", "map", "Global map",
                               bounds(image, (779, 598, 1015, 720), {(80, 65, 51)}),
                               "painted-map"))
    if step.get("hud_tile"):
        contents = f"({step['hud_tile'][0]},{step['hud_tile'][1]})"
        records.append(measured(image, ocr, "tile-coordinates", (181, 675, 238, 695),
                                GUN.common.GREEN, None, contents))
    if step["id"] in ("active-probe", "resolved") and state["map_selection"]["unit_runtime_id"] == TEAM:
        if variant == ENHANCED:
            rows = ((638, "ENHANCED ROVER"), (654, "PROBE TEAM"))
        else:
            rows = ((638, "PROBE TEAM"),)
        for i, (top, label) in enumerate(rows):
            region = (8, top, 134, top + 16)
            read = GUN.common.text(image, region, GUN.common.GREEN, ocr)
            if read != label and (read, label) != ("PROHE TEAM", "PROBE TEAM"):
                raise VisionError(f"Original Probe map label differs: {read!r}")
            records.append(element(f"probe-label-{i}", "text", label,
                                   bounds(image, region, {GUN.common.GREEN}), "glyph-pixels"))
    return records


def paint(driver, frame, image, vision, reader, step, state, variant):
    view = step["view"]
    if view == "workshop":
        return workshop_paint(driver, frame, image, vision, step)
    if view == "ability":
        return ability_paint(image, vision, step)
    if view == "warning":
        return {}, previous.notice(image, vision.vision, "warning", step["focus"])
    if view == "root":
        return {}, previous.gun.menu_paint(image, reader, "menu")
    if view == "scenario":
        return {}, previous.scenario_paint(image, reader)
    if view == "creator":
        return {}, create_picker(image, vision, step)
    if view == "contact":
        prompt = battle.read_incoming_call(vision, image)
        if prompt["selected"] != step["focus"] or not all(expected in actual for expected, actual in
                zip(contact.CHOICES, prompt["entries"], strict=True)):
            raise VisionError("Original Hive first-contact choices differ")
        return {"focus": prompt["selected"]}, prompt["locations"]["elements"]
    if view in CAPTIONS:
        return mission_dialog(image, vision, step)
    return {}, map_paint(image, vision, step, state, variant)


def observe(driver, frame, vision, reader, step, baseline, variant, authored):
    previous_point, failure, state = None, None, None
    deadline = time.monotonic() + 36
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state = native(driver)
            assert_state(step, state, baseline, variant, authored)
            with vision.Image.open(frame) as source:
                image = source.convert("RGB")
            if image.size != VIEWPORT:
                raise ProtocolError("Original Algorithmic Enhancement requires a physical 1024×768 viewport")
            readings, elements = paint(driver, frame, image, vision, reader, step, state, variant)
            point = {"id": step["id"], "input": step["input"], "view": step["view"], "readouts": readings,
                     **state, "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size),
                                            "elements": elements}}
            if point == previous_point:
                return point
            previous_point = point
        except (VisionError, ValueError) as issue:
            previous_point, failure = None, issue
        time.sleep(.19)
    if state is not None:
        frame.with_suffix(".native-diagnostic.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f"Original Algorithmic Enhancement phase {step['id']} did not settle: {failure}")


def capture(args, directory, case):
    configuration = case["input"]
    fixture, variant = configuration["fixture"], configuration["variant"]
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = GUN.IngameMenuVision()
        stack.callback(reader.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        source = prepare_source(driver, fixture)
        START.setup(driver, observer, vision, directory, fixture["seed"])
        baseline = None
        trace = []
        authored = False
        for step in configuration["steps"]:
            if "target" in step:
                GUN.COPTER.check_input(trace[-1], step)
            CONTROLS.send_control(driver, step["input"])
            if step["view"] == "workshop":
                CONTROLS.send_control(driver, ["move", 26, 32])
            authored = authored or step["id"] == "apply-algorithmic"
            point = observe(driver, directory / f"{step['id']}.png", vision, reader, step, baseline, variant, authored)
            trace.append(point)
            if baseline is None:
                baseline = point
            (directory / "private-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        if not authored:
            raise ProtocolError("Original Probe route needs its real Workshop Apply")
        metadata = dict(driver.metadata, **source, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"viewport_size": trace[0]["locations"]["size"], "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASE)):
        raise ProtocolError("Expected the declared original Algorithmic Enhancement pair")
    fingerprint_before = fingerprint()
    results, metadata = [], None
    args.artifacts.mkdir(parents=True, exist_ok=True)
    for case in request["cases"]:
        path = Path(tempfile.mkdtemp(prefix=f"algorithmic-{case['input']['variant']}-", dir=args.artifacts))
        print(f"Private original Algorithmic Enhancement artifacts: {path}", file=sys.stderr, flush=True)
        reference, output = capture(args, path, case)
        if metadata is not None and reference != metadata:
            raise ProtocolError("The original Probe Team comparison used a different runtime or source")
        metadata = reference
        results.append({"id": case["id"], "status": "ok", "output": output})
    if fingerprint() != fingerprint_before:
        raise ProtocolError("Original Algorithmic Enhancement source changed during capture")
    write_response(dict(metadata, contract=request["cases"][0]["algorithm"], adapter_sha256=fingerprint_before), results)


if __name__ == "__main__":
    main()
