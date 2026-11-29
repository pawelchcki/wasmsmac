#!/usr/bin/env python3
"""Observe an original Workshop Field Gun firing on a localized Hive Scout."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import diplomacy_live_original as diplomacy
from state_trace import first_contact_original as contact
from state_trace import workshop_clean_support_original as creator
from ui import live_combat_original as battle
from ui import map_hud_locations_original as hud
from ui import scout_patrol_locations_original as patrol
from ui import spatial
from ui import workshop_heavy_artillery_original as gun
from ui import workshop_two_base_upgrade_original as editor
from ui.vision import VisionError

CASES = Path(__file__).with_name("cases") / "design-workshop-artillery-target.json"
PRIOR = CASES.parent.parent / "observations/smacx-gog-2.0-design-workshop-heavy-artillery.json"
PRIOR_SHA = "6a5fbedbdd9c7955c84c715f1242893811c14eae580735144961bd1bdd1890f2"
START, CONTROLS = gun.START, gun.COPTER.COMPONENT
SPECIAL = gun.SPECIAL
element, bounds = gun.element, gun.bounds
FOCUS = gun.COPTER.aircraft.abilities.SELECTED_FILL
TARGET = [21, 67]
TARGET_ACTOR = {"runtime_id": 8, "owner": 2, "x": 21, "y": 67, "prototype_id": 2,
                "prototype_name": "Scout Patrol", "damage": 0, "order_code": 0,
                "movement_spent": 0, "work": 0, "home_base_id": -1}
MODALS = {"editor-warning", "scenario", "create", "owner", "contact", "action", "vendetta"}
TRUCE = 0xC801000C
VENDETTA = (0xC8008158, 0xC8008138)
OWNER_ROWS = ("ALIENS", "GAIANS", "HIVE", "UNIVERSITY", "MORGANITES", "SPARTANS", "BELIEVERS", "PEACEKEEPERS")


def measured(image, ocr, identity, area, ink, parent, expected):
    aliases = {"YES": "YOS", "PRONOUNCE VENDETTA!": "PRONOUNCEVENDETTAL"}
    if expected not in aliases:
        return gun.measured(image, ocr, identity, area, ink, parent, expected)
    actual = gun.common.text(image, area, ink, ocr, compact=True)
    if actual not in ("".join(expected.split()), aliases[expected]):
        raise VisionError(f"Original {identity} differs: {actual!r}")
    return element(identity, "text", expected, bounds(image, area, {ink}), "glyph-pixels", parent)


def fingerprint():
    digest = sha256(gun.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, PRIOR, Path(creator.__file__), Path(contact.__file__),
                 Path(editor.__file__), Path(battle.__file__), Path(diplomacy.__file__),
                 Path(patrol.__file__), Path(patrol.anchors.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def native(driver, step, baseline):
    state, _ = editor.all_native(driver, {})
    camera, selection, _ = patrol.anchors.camera_and_selection(driver, state["world"])
    diplomacy_state = diplomacy.native_diplomacy(driver)
    flight, _ = gun.FLIGHT.live_state(driver, "map")
    state["camera"] = {
        **state["camera"], "target_tile_xy": camera[1:3], "top_left_tile_xy": camera[3:5],
        "pixel_origin_xy": camera[5:7], "zoom_factor": camera[0],
        "pixels_per_tile_xy": [camera[7], camera[9]], "pixels_per_half_tile_xy": [camera[8], camera[10]],
    }
    state["target_viewport_point"] = patrol.pixel_for(TARGET, camera)
    state["tile_anchors"] = flight["tile_anchors"]
    state["diplomacy"] = diplomacy_state
    state["selection"] = {"mode": selection[0], "unit_runtime_id": selection[1]}
    if state["world"] != flight["world"] or state["map_selection"] != state["selection"]:
        raise VisionError("Independent original actor observers sampled different boundaries")
    if baseline is None:
        return state
    screen = step["screen"]
    relationship = step.get("relationship")
    placed = step.get("placed", False)
    fired = relationship == "vendetta"
    world = deepcopy(baseline["world"])
    if placed:
        world["units"].append(dict(TARGET_ACTOR))
    if fired:
        next(actor for actor in world["units"] if actor["runtime_id"] == 7)["movement_spent"] = 3
    if state["world"] != world:
        raise VisionError(f"Original {step['id']} differs from the guarded all-player world")
    used = step["id"] not in ("editor-warning", "focus-editor-consent")
    if state["editor"] != {"active": step.get("editor", False), "used": used}:
        raise VisionError("Original Scenario Editor flag has not settled")
    if state["modal_state"] != int(screen in MODALS):
        raise VisionError("Original modal state has not settled")
    if any(state[key] != baseline[key] for key in ("cities", "energy", "prototypes", "workshop_open", "draft")):
        raise ProtocolError("Original target route changes an unrelated project, treasury or prototype")
    tiles = deepcopy(gun.TILES)
    if placed:
        tiles[1].update(occupant_slot=2, vehicle_present=True)
    if state["tile_anchors"] != tiles:
        raise VisionError("Original home or target tile occupancy differs")
    expected_relations = deepcopy(baseline["diplomacy"]["relationships"])
    if placed:
        expected_relations["player:1"]["last_spoke"][2] = 2
    if relationship:
        forward, reverse = VENDETTA if fired else (TRUCE, TRUCE)
        expected_relations["player:1"]["status"][2] = forward
        expected_relations["player:2"]["status"][1] = reverse
    if fired:
        expected_relations["player:1"]["native_counter"][2] = 50
    if diplomacy_state["relationships"] != expected_relations:
        raise VisionError("Original diplomatic fields differ from the observed contact or Vendetta transition")
    if fired and selection != [0, -1]:
        raise VisionError("Original Field Gun selection still active after firing")
    if screen in ("gun", "action", "blocked", "aim", "vendetta") and selection != [1, 7]:
        raise VisionError("Original Field Gun is no longer the selected active actor")
    if screen == "contact" and (diplomacy_state["session"], diplomacy_state["peer_slot"]) != (1, 2):
        raise VisionError("Original Hive first-contact channel has not opened")
    return state


def shell(image, search, identity, label, palette):
    return element(identity, "dialog", label, bounds(image, search, palette), "painted-frame")


def choices(image, ocr, parent, labels, regions, focus):
    items = []
    for index, (name, region) in enumerate(zip(labels, regions, strict=True)):
        key = f"option-{index}"
        left, top, right, bottom = box = bounds(image, region, spatial.CONTROL_FILL)
        selected = image.getpixel((right - 7, (top + bottom) // 2)) in FOCUS
        if selected != (index == focus):
            raise VisionError(f"Original {parent} focus has not settled")
        items.extend((element(key, "option", name, box, "painted-control", parent, selected=selected),
                      measured(image, ocr, f"{key}-label", (left + 4, top + 1, right - 4, bottom - 1),
                               SPECIAL.BLACK, key, name)))
    return items


def notice(image, ocr, kind, focus):
    blue, black = SPECIAL.BLUE, SPECIAL.BLACK
    if kind == "warning":
        parent = "editor-consent"
        frame = shell(image, (176, 241, 847, 559), parent, "Scenario Editor", {(73, 108, 61), (80, 104, 104)})
        items = [frame, measured(image, ocr, "caption", (367, 260, 658, 280), blue, parent, "SCENARIO EDITOR")]
        for index, (top, label) in enumerate((
            (291, "USE OF THE SCENARIO EDITOR IS CONSIDERED CHEATING AND WILL BE PERMANENTLY MARKED ON"),
            (310, "YOUR GAME SCORE. ACTIVATE EDITOR?"),
        )):
            items.append(measured(image, ocr, f"message-{index}", (211, top, 814, top + 18), blue, parent, label))
        items.extend(choices(image, ocr, parent, ("NO", "YES"), [(208, top, 812, top + 22) for top in (339, 361)], focus))
        items.extend(gun.sea.painted_button(image, ocr, "ok", (210, 389, 812, 415), parent))
        return items
    parent = "vendetta"
    rows = [(180, top, 844, top + 22) for top in (419, 441)]
    return [
        shell(image, (148, 241, 878, 560), parent, "Pronounce Vendetta",
              {(73, 108, 61), (80, 104, 104)}),
        measured(image, ocr, "caption", (412, 261, 618, 281), blue, parent, "PROTOCOL DIRECTOR"),
        element("faction-emblem", "image", "Human Hive emblem",
                bounds(image, (173, 282, 383, 413), {(212, 24, 24), (255, 0, 0), (232, 212, 140)}),
                "painted-emblem", parent),
        measured(image, ocr, "message-first", (387, 289, 845, 309), blue, parent,
                 "DO YOU WISH TO PRONOUNCE VENDETTA UPON CHAIRMAN YANG OF THE"),
        measured(image, ocr, "message-second", (387, 309, 459, 329), blue, parent, "HIVE?"),
        *choices(image, ocr, parent, ("CANCEL ACTION.", "PRONOUNCE VENDETTA!"), rows, focus),
        *gun.sea.painted_button(image, ocr, "ok", (180, 469, 845, 494), parent),
    ]


def owner_picker(image, ocr, focus):
    parent = "select-faction"
    box = (184, 243, 844, 524)
    return [
        shell(image, box, parent, "Select A Faction", {(49, 78, 44), (80, 104, 104)}),
        measured(image, ocr, "caption", (422, 262, 607, 283), SPECIAL.BLUE, parent, "SELECT A FACTION"),
        *choices(image, ocr, parent, OWNER_ROWS,
                 [(208, 294 + 22 * i, 812, 316 + 22 * i) for i in range(len(OWNER_ROWS))], focus),
        *gun.sea.painted_button(image, ocr, "ok", (208, 485, 510, 508), parent),
        *gun.sea.painted_button(image, ocr, "cancel", (512, 485, 815, 508), parent),
    ]


def scenario_paint(image, reader):
    painted = gun.menu.observe(image, reader)
    child = painted["child"]
    if child is None or child["parent_index"] != 6:
        raise VisionError("Original Scenario Editor cascade is not visible")
    controls = [element("scenario", "panel", "Scenario", child["bounds"], "painted-frame")]
    for row in child["rows"]:
        key, label = f"scenario-row-{row['index']}", row.get("label")
        controls.append(element(key, "option" if label else "separator", label, row["bounds"], "painted-control",
                                "scenario", enabled=row.get("tone") == "light"))
        if label:
            controls.append(element(f"{key}-label", "text", label, row["glyph_bounds"], "glyph-pixels", key))
            if row["right_glyph_bounds"] is not None:
                controls.append(element(f"{key}-shortcut", "text", None, row["right_glyph_bounds"], "glyph-pixels",
                                        key))
    create, = [item for item in controls if item["role"] == "option" and item["label"].startswith("CREATE UNIT")]
    if not create["enabled"]:
        raise VisionError("Original editor command is unavailable")
    return controls


def map_paint(image, ocr, step, state):
    items = gun.menu_button(image, ocr)
    if "tile" in step:
        x, y = step["tile"]
        items.append(measured(image, ocr, "view-coordinates", (183, 676, 238, 695), gun.common.GREEN, None, f"({x},{y})"))
    if step["screen"] == "gun":
        items.extend((measured(image, ocr, "selected-field-gun", (12, 637, 134, 654), gun.common.GREEN, None, "FIELD GUN"),
                      measured(image, ocr, "available-move", (12, 696, 134, 709), gun.common.GREEN, None, "MOVES: 1")))
    if step["screen"] == "settled":
        items.extend((
            measured(image, ocr, "mission-year-label", (500, 584, 584, 601), gun.common.GREEN, None, "MISSION YEAR:"),
            measured(image, ocr, "mission-year", (581, 584, 612, 601), (184, 192, 96), None, "2102"),
        ))
    if step["screen"] in ("map", "gun", "editor-map", "settled") and step.get("placed"):
        x, y = state["target_viewport_point"]
        marker_box = (x - 25, y - 50, x + 7, y - 25)
        # The miniature animates. The faction standard's blue inset remains measurable when shown.
        if step["screen"] in ("map", "gun"):
            items.append(element("hive-standard", "marker", "Hive Scout standard",
                                 bounds(image, marker_box, {(0, 0, 255)}),
                                 "painted-faction-marker", tile_xy=TARGET, runtime_id=8))
    return items


def cards(image, ocr):
    panels = [element(key, "panel", label, hud.frame(image, box, hud.DARK_OUTLINE), "painted-frame")
              for key, label, box in (
                  ("source", "Field Gun", (263, 578, 511, 749)),
                  ("defender", "Hive Scout Patrol", (512, 578, 763, 749)),
              )]
    green, blue, teal = (16, 228, 0), (0, 97, 235), gun.common.TEAL
    for key, box, ink, parent, label in (
        ("source-name", (290, 652, 382, 675), green, "source", "FIELD GUN"),
        ("defender-name", (517, 652, 746, 675), blue, "defender", "HIVE SCOUT PATROL"),
        ("source-weapon", (385, 601, 506, 617), teal, "source", "LASER: 2"),
        ("source-morale", (385, 615, 509, 632), teal, "source", "VERY GREEN (+): -25%"),
        ("defender-armor", (632, 600, 757, 616), teal, "defender", "NO ARMOR: 1"),
        ("defender-morale", (632, 614, 756, 631), teal, "defender", "DISCIPLINED: +0%"),
        ("defender-terrain", (632, 630, 758, 643), teal, "defender", "OPEN GROUND +50%"),
        ("source-strength-label", (386, 644, 441, 658), teal, "source", "STRENGTH:"),
        ("defender-strength-label", (632, 644, 686, 658), teal, "defender", "STRENGTH:"),
    ):
        panels.append(measured(image, ocr, key, box, ink, parent, label))
    strengths = ((184, 192, 96), (212, 208, 116))
    for actor, box in (("source", (437, 644, 470, 658)), ("defender", (681, 644, 715, 658))):
        palette = set(image.crop(box).getdata())
        ink = next((color for color in strengths if color in palette), None)
        if ink is None:
            raise VisionError(f"Original {actor} strength digits have not painted")
        panels.append(measured(image, ocr, f"{actor}-strength", box, ink, actor, "1.50"))
    return panels


def paint(image, vision, reader, step, state):
    screen, ocr = step["screen"], vision.vision
    if screen == "editor-warning":
        return notice(image, ocr, "warning", step["focus"])
    if screen == "scenario":
        return scenario_paint(image, reader)
    if screen == "create":
        return creator.create_layout(image, vision, False, step.get("focus"))["elements"]
    if screen == "owner":
        return owner_picker(image, ocr, step["focus"])
    if screen == "contact":
        prompt = battle.read_incoming_call(vision, image)
        if prompt["selected"] != step["focus"] or not all(expected in actual for expected, actual in
                zip(contact.CHOICES, prompt["entries"], strict=True)):
            raise VisionError("Original Hive contact choices or focus differ")
        return prompt["locations"]["elements"]
    if screen == "vendetta":
        return notice(image, ocr, "vendetta", step["focus"])
    if screen == "combat":
        return cards(image, ocr)
    if screen in ("map", "editor-map", "gun", "settled"):
        return map_paint(image, ocr, step, state)
    items = gun.menu_paint(image, reader, "action" if screen == "action" else "menu")
    if screen == "blocked":
        items.append(element("blocked", "cursor", "Blocked aiming pointer",
                             bounds(image, (174, 5, 226, 58), {(212, 24, 24), (196, 20, 20), (136, 12, 12)}),
                             "painted-pointer"))
    if screen == "aim":
        x, y = state["target_viewport_point"]
        box = bounds(image, (x - 17, y - 17, x + 18, y + 18), {(212, 24, 24)})
        if not (box[0] < x < box[2] and box[1] < y < box[3] and (box[2]-box[0], box[3]-box[1]) == (31, 31)):
            raise VisionError("Original aiming pointer has not settled at the verified occupied tile projection")
        items.append(element("reticle", "cursor", "Artillery aim on Hive Scout", box, "painted-pointer", tile_xy=TARGET))
    return items


def observe(driver, frame, vision, reader, step, actual, baseline):
    previous, last_error = None, None
    deadline = time.monotonic() + 37
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state = native(driver, step, baseline)
            with vision.Image.open(frame) as source:
                image = source.convert("RGB")
            if image.size != gun.COPTER.VIEWPORT:
                raise ProtocolError("Original artillery target route requires 1024×768")
            elements = paint(image, vision, reader, step, state)
            point = {"id": step["id"], "screen": step["screen"], "input": actual, **state,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements}}
            if point == previous:
                return point
            previous = point
        except (VisionError, ValueError) as issue:
            previous, last_error = None, issue
        time.sleep(.14)
    raise ProtocolError(f"Original artillery target {step['id']} did not settle: {last_error}")


def confirm_combat(driver, directory, vision, reader, step, action, baseline):
    # The original combat cards may close before the ordinary key driver returns.
    # Capture actual framebuffer samples during input, then read settled native fields.
    def frames():
        deadline = time.monotonic() + 2.8
        paths = []
        while time.monotonic() < deadline:
            frame = directory / f"confirmation-frame-{len(paths):02d}.png"
            driver.snapshot(frame)
            paths.append(frame)
            time.sleep(.05)
        return paths

    with ThreadPoolExecutor(max_workers=1) as sampler:
        stream = sampler.submit(frames)
        CONTROLS.send_control(driver, action)
        samples = stream.result()
    last_error = None
    for frame in samples:
        with vision.Image.open(frame) as source:
            image = source.convert("RGB")
        if image.size != gun.COPTER.VIEWPORT:
            raise ProtocolError("Original artillery combat sample changed physical resolution")
        try:
            elements = paint(image, vision, reader, step, {})
        except VisionError as issue:
            last_error = issue
            continue
        state = native(driver, step, baseline)
        return {"id": step["id"], "screen": step["screen"], "input": action, **state,
                "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements},
                "paint_phase": "sampled-during-confirmation"}
    raise ProtocolError(f"No original combat card sample passed in {len(samples)} framebuffer frames: {last_error}")


def prefix_source(spec):
    if sha256(PRIOR.read_bytes()).hexdigest() != PRIOR_SHA:
        raise ProtocolError("The frozen original Field Gun prefix changed")
    suite = read_json(gun.CASES)
    prior = validate_observations(read_json(PRIOR), suite)[spec["prefix_case"]]
    case = next(case for case in suite["cases"] if case["id"] == spec["prefix_case"])
    return case["input"], prior


def capture(args, directory, spec):
    spec_fixture = spec["fixture"]
    source, accepted = prefix_source(spec_fixture)
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = gun.IngameMenuVision()
        stack.callback(reader.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        settings = source["fixture"]
        map_source = gun.common.hurry.social.prepare_game(driver, "ecology")
        gaia_source = gun.COPTER.prepare_source(driver, settings["added_starting_technologies"])
        START.setup(driver, observer, vision, directory, settings["seed"])
        prefix, designs = [], None
        for step, expected in zip(source["steps"], accepted["trace"], strict=True):
            gun.drive(driver, vision, directory, step, prefix)
            point, designs = gun.observe(driver, directory / f"prefix-{step['id']}.png",
                                         vision, reader, step, prefix, designs)
            if point != expected or designs != accepted["other_designs"]:
                raise ProtocolError(f"Original Field Gun prefix diverged at {step['id']}")
            prefix.append(point)
            if step["id"] == spec_fixture["prefix_through"]:
                break
        if len(prefix) != 21 or spec_fixture["target_tile"] != TARGET:
            raise ProtocolError("Original target recorder requires the verified birth prefix and local target")
        baseline = native(driver, {}, None)
        if baseline["world"] != prefix[-1]["world"] or baseline["tile_anchors"] != gun.TILES:
            raise ProtocolError("Original Field Gun guard changed before enabling Scenario Editor")
        trace = []
        for step in spec["steps"]:
            action = step["input"]
            if action in ("move-target", "click-target"):
                target = trace[-1]["target_viewport_point"]
                action = ["move", *target] if action == "move-target" else target
            if "target" in step:
                gun.COPTER.check_input(trace[-1], {**step, "input": action})
            if step["screen"] == "combat":
                point = confirm_combat(driver, directory, vision, reader, step, action, baseline)
            else:
                CONTROLS.send_control(driver, action)
                point = observe(driver, directory / f"{step['id']}.png", vision, reader, step, action, baseline)
            trace.append(point)
            (directory / "private-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **map_source, gaian_composed_fixture=gaia_source,
                        artillery_birth_prefix_sha256=PRIOR_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {
        "verified_birth_prefix": [point["id"] for point in prefix],
        "viewport_size": trace[0]["locations"]["size"],
        "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original occupied-target artillery case")
    adapter = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="artillery-target-", dir=args.artifacts))
    print(f"Private original artillery target artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case["input"])
    if fingerprint() != adapter:
        raise ProtocolError("Original occupied-target adapter changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=adapter),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
