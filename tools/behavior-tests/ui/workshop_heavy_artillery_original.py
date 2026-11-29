#!/usr/bin/env python3
"""Record the installed original's Heavy Artillery design, production and first fire."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import first_city_hurry_full_original as full_hurry
from ui import ingame_menu_locations_original as menu
from ui import spatial
from ui import workshop_copter_sortie_original as common
from ui import workshop_sea_former_original as sea
from ui.crossfire_workshop_rename_original import FIELD_SELECTION
from ui.ingame_menu_vision import IngameMenuVision
from ui.vision import VisionError

CASES = Path(__file__).with_name("cases") / "design-workshop-heavy-artillery.json"
START, COPTER, FLIGHT = common.START, common.copter, common.flight
SPECIAL, STOCK = COPTER.SPECIAL, COPTER.STOCK
SLOT, ABILITY = 64, 32768
READY_DESIGN = {"slot": SLOT, "name": "Laser Battery", "chassis_id": 0, "weapon_id": 1,
                "armor_id": 0, "reactor_id": 1, "ability_flags": ABILITY, "stored_cost": 2,
                "obsolete_for_player": False, "prototyped": True}
NAME = "Field Gun"
INITIAL = {str(i): amount for i, amount in enumerate((111, 10, 10, 110, 10, 10, 10), 1)}
NEXT_YEAR = {str(i): amount for i, amount in enumerate((80, 10, 11, 111, 11, 11, 11), 1)}
DRAFT = {"slot": 65, "chassis_id": 0, "weapon_id": 1, "armor_id": 0, "reactor_id": 1,
         "ability_flags": 0, "custom_name": ""}
ACTOR = {"runtime_id": 7, "owner": 1, "x": 19, "y": 67, "prototype_id": SLOT,
         "prototype_name": NAME, "damage": 0, "order_code": 0, "movement_spent": 0,
         "work": 0, "home_base_id": 0}
TILES = [
    {"xy": [19, 67], "contour": 64, "region": 1, "occupant_slot": 1,
     "base_present": True, "vehicle_present": True},
    {"xy": [21, 67], "contour": 64, "region": 1, "occupant_slot": 0,
     "base_present": False, "vehicle_present": False},
]
element, bounds = common.element, common.bounds
PANE = "field-hud"


def measured(image, ocr, identity, area, ink, parent, expected):
    aliases = {"city-project-label": {"{FIELDGUN)"}}
    if identity not in aliases:
        return common.measured_text(image, ocr, identity, area, ink, parent, expected)
    actual = common.text(image, area, ink, ocr, compact=True)
    if actual not in {"".join(expected.split()), *aliases[identity]}:
        raise VisionError(f"Original {identity} glyphs differ: {actual!r}")
    return element(identity, "text", expected, bounds(image, area, {ink}), "glyph-pixels", parent)


def fingerprint():
    digest = sha256((common.fingerprint() + sea.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASES, Path(menu.__file__), Path(full_hurry.__file__),
                 Path(spatial.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def native(driver, step, trace, initial_designs):
    name, screen = step["id"], step["screen"]
    prior = {item["id"] for item in trace}
    state, designs = FLIGHT.live_state(driver, screen)
    world, amounts = common.hurry.native_state(driver)
    stripped = {**state["world"], "units": [
        {key: value for key, value in row.items() if key != "home_base_id"} for row in state["world"]["units"]
    ]}
    city = state["human_base"]
    if world != stripped or (amounts["modal_state"], amounts["project_id"], amounts["raw_minerals"]) != (
        state["modal_state"], city["project_id"], city["raw_minerals"]
    ):
        raise VisionError("Independent original world readers sampled different states")
    state["energy"] = amounts["energy"]

    def reached(identity):
        return name == identity or identity in prior

    applied = reached("apply-artillery-design")
    design = {**READY_DESIGN, "name": NAME} if applied else READY_DESIGN
    state["design"] = next((row for row in designs if row["slot"] == SLOT), None)
    others = [row for row in designs if row["slot"] != SLOT]
    if state["design"] != design or any(row["slot"] == 65 for row in designs):
        raise VisionError("Original same-recipe Apply did not reuse exactly the observed committed slot")
    if initial_designs is not None and others != initial_designs:
        raise VisionError("Original artillery route changed another design row")

    open_workshop = screen in ("workshop", "ability", "name")
    modal = 2 if screen in ("ability", "name") else int(screen in ("workshop", "production-picker", "quote", "action"))
    draft = dict(DRAFT) if open_workshop else None
    if draft is not None:
        if reached("choose-heavy-artillery"):
            draft["ability_flags"] = ABILITY
        if reached("confirm-artillery-name"):
            draft["custom_name"] = NAME
        if applied:
            draft["slot"] = SLOT
    born = reached("produce-field-gun")
    paid = reached("pay-field-gun-hurry")
    held = reached("hold-original-scout")
    fired = screen == "result"
    selection = (0, -1) if fired or (held and not born) else (1, 7) if born else (1, 0)
    project = SLOT if reached("confirm-field-gun-production") else 1
    minerals = 1 if born else 16 if paid else 9
    amounts = NEXT_YEAR if born else {**INITIAL, "1": 79} if paid else INITIAL
    state_fields = (state["workshop_open"], state["modal_state"], state["draft"], state["queue_size"],
                    state["tile_anchors"], state["garrison"], state["map_selection"], state["energy"])
    expected = (open_workshop, modal, draft, 0, TILES, [0, 7] if born else [0],
                {"mode": selection[0], "unit_runtime_id": selection[1]}, amounts)
    if state_fields != expected or (world["turn"], city["project_id"], city["raw_minerals"]) != (
        2 if born else 1, project, minerals
    ):
        raise VisionError(f"Original native phase differs at {name}")

    units = [row for row in state["world"]["units"] if row["prototype_id"] == SLOT]
    if units != ([{**ACTOR, "movement_spent": 3 if fired else 0}] if born else []):
        raise VisionError("Original Field Gun actor, tile or move expenditure differs")
    players = world["players"]
    if ([row["id"] for row in players], players[0]["owned_tech_ids"]) != (list(range(1, 8)), [3, 6, 22]):
        raise VisionError("Original all-player roster or declared Gaian starting tech differs")
    if trace and state["world"]["turn"] == trace[-1]["world"]["turn"]:
        wanted = deepcopy(trace[-1]["world"])
        next(row for row in wanted["bases"] if row["owner"] == 1).update(project_id=project, raw_minerals=minerals)
        if held:
            next(row for row in wanted["units"] if row["runtime_id"] == 0)["order_code"] = 2
        if fired:
            next(row for row in wanted["units"] if row["runtime_id"] == 7)["movement_spent"] = 3
        if state["world"] != wanted:
            raise VisionError(f"Original {name} changed a different native actor, city or player field")
    return state, others


def ability_paint(image, ocr, focus):
    outer = SPECIAL.dialog_outline(image, (191, 312, 833, 455))
    _, top, _, bottom = outer
    elements = [
        element("ability", "dialog", "Select Special Ability", outer, "painted-outline"),
        element("heading", "panel", "Heading", bounds(image, (204, top + 4, 820, top + 32),
                {SPECIAL.OUTLINE}), "painted-frame", "ability"),
        measured(image, ocr, "heading-label", (406, top + 9, 618, top + 30), SPECIAL.BLUE, "heading",
                 "SELECT SPECIAL ABILITY"),
    ]
    rows = list(COPTER.NESTED.runs(range(top + 35, bottom - 28),
                lambda y: image.getpixel((213, y)) in spatial.CONTROL_FILL, (15, 17)))
    if len(rows) != 2:
        raise VisionError("Original Heavy Artillery picker has a different row count")
    elements.append(element("choices", "list", "Ability choices",
                    bounds(image, (207, rows[0][0] - 4, 815, rows[-1][1] + 3), {SPECIAL.OUTLINE}),
                    "painted-frame", "ability"))
    for index, ((start, stop), label) in enumerate(zip(rows, ("NO SPECIAL ABILITY", "HEAVY ARTILLERY: BOMBARDS"),
                                                       strict=True)):
        key = f"ability-option-{index}"
        selected = image.getpixel((213, start)) in COPTER.aircraft.abilities.SELECTED_FILL
        if selected != (index == focus):
            raise VisionError("Original Heavy Artillery picker focus differs")
        elements.extend((element(key, "option", label, bounds(image, (208, start, 813, stop), spatial.CONTROL_FILL),
                         "painted-control", "choices", selected=selected),
                         measured(image, ocr, f"{key}-label", (214, start, 620, stop),
                                  SPECIAL.BLACK, key, label)))
        if index == 1:
            elements.append(measured(image, ocr, "ability-cost", (620, start + 1, 809, stop), SPECIAL.BLACK,
                                     key, "COST: 0 (DEFENSE+SPEED-2"))
    elements.extend(sea.painted_button(image, ocr, "ability-ok", (208, bottom - 34, 511, bottom - 6), "ability"))
    elements.extend(sea.painted_button(image, ocr, "ability-cancel", (511, bottom - 34, 815, bottom - 6), "ability"))
    return {"focus": focus, "add_on_cost": 0}, elements


class HiddenCaret(VisionError):
    """The original name entry caret is in its off phase."""


def name_paint(image, ocr, value):
    outer = SPECIAL.dialog_outline(image, (164, 320, 859, 450))
    mark = (120, 164, 212)
    items = [
        element("name-dialog", "dialog", "Unit name", outer, "painted-outline"),
        element("name-heading", "panel", "Name prompt", bounds(image, (174, 333, 850, 359), {SPECIAL.OUTLINE}),
                "painted-frame", "name-dialog"),
        measured(image, ocr, "name-heading-label", (357, 337, 662, 356), SPECIAL.BLUE, "name-heading",
                 "WHAT SHALL WE CALL THIS UNIT TYPE?"),
        element("name-field", "field", "Name", bounds(image, (177, 364, 846, 399), {SPECIAL.OUTLINE}),
                "painted-frame", "name-dialog", focused=True),
        measured(image, ocr, "name-label", (180, 370, 230, 391), mark, "name-field", "NAME:"),
    ]
    area = (229, 369, 843, 392)
    if value:
        columns = [x for x in range(area[0], area[2])
                   if all(image.getpixel((x, y)) == mark for y in range(372, 387))]
        if not columns:
            raise HiddenCaret("Waiting for the original name insertion caret to relight")
        if len(columns) != 1:
            raise VisionError("Original name editor has multiple candidate caret columns")
        x, = columns
        items.extend((measured(image, ocr, "name-text", (230, 370, x, 390), mark, "name-field", value),
                      element("name-caret", "caret", "Name insertion caret",
                              bounds(image, (x, 369, x + 1, 392), {mark}), "painted-caret",
                              "name-field", focused=True)))
    else:
        left, top, right, bottom = selection = bounds(image, area, {FIELD_SELECTION})
        items.extend((element("name-selection", "selection", "Selected Laser Battery",
                              selection, "painted-selection", "name-field", selected=True),
                      measured(image, ocr, "default-name", (left + 2, top + 2, right - 1, bottom - 1),
                               SPECIAL.BLACK, "name-selection", "LASER BATTERY")))
    items.extend(sea.painted_button(image, ocr, "name-ok", (179, 409, 510, 432), "name-dialog"))
    items.extend(sea.painted_button(image, ocr, "name-cancel", (512, 409, 842, 432), "name-dialog"))
    return {"value": value or "LASER BATTERY", "selected_default": not value}, items


def city_paint(image, ocr, state):
    selected = state["human_base"]["project_id"] == SLOT
    credits = state["energy"]["1"]
    project, turns = (NAME.upper() if selected else "FORMERS"), 0 if credits == 79 else 7
    items = COPTER.workshop.city_layout(image, ocr)
    for key, area, ink, label in (
        ("active-project", (10, 637, 132, 655), (53, 61, 115), project),
        ("project-turns", (28, 724, 113, 744), (68, 100, 160), f"TURNS: {turns}"),
        ("credits", (224, 471, 260, 488), STOCK.WORKSHOP_TEXT, str(credits)),
    ):
        items.append(measured(image, ocr, key, area, ink, None, label))
    items.extend(sea.painted_button(image, ocr, "city-ok", (526, 511, 771, 537)))
    return {"project": project, "estimated_turns": turns, "credits": credits}, items


def picker_paint(image, ocr, picker, focus):
    field = {"native_id": SLOT, "label": NAME, "details": ["7 turns", "(2)-1-1"]}
    if picker["selected_index"] != focus or picker["items"][:1] != [field]:
        raise VisionError("Original Change focus or Field Gun offer differs")
    options = {"selected_index": focus, "options": picker["items"]}
    return {"offer": field, "focus": focus}, COPTER.workshop.production_layout(image, ocr, options)


def menu_paint(image, reader, screen):
    painted = menu.observe(image, reader)
    if len(painted["headers"]) != 9 or bool(painted["child"]) != (screen == "action"):
        raise VisionError("Original map menu lifecycle has not settled")
    elements = [element("root-menu", "panel", "Menu", painted["menu_bounds"], "painted-frame")]
    for row in painted["headers"]:
        key = f"menu-{row['index']}"
        elements.extend((element(key, "option", row["label"], row["bounds"], "painted-control",
                                 "root-menu", selected=row["active"]),
                         element(f"{key}-label", "text", row["label"], row["glyph_bounds"], "glyph-pixels", key)))
    child = painted["child"]
    if child is None:
        return elements
    fire = child["rows"][1]
    if (child["parent_index"], fire.get("label"), fire.get("tone")) != (4, "LONG RANGE FIRE", "light"):
        raise VisionError("Original Action menu lacks the enabled Long Range Fire")
    elements.append(element("action-menu", "panel", "Action", child["bounds"], "painted-frame", "menu-4"))
    for row in child["rows"]:
        key, label = f"action-row-{row['index']}", row.get("label")
        if label is None:
            elements.append(element(key, "separator", None, row["bounds"], "painted-control", "action-menu"))
            continue
        elements.append(element(key, "option", label, row["bounds"], "painted-control",
                                "action-menu", enabled=row["tone"] == "light"))
        glyph = row["glyph_bounds"]
        shortcut = row["right_glyph_bounds"]
        if shortcut is not None:
            color = next(tone for tone, description in reader.FONTS.items() if description == row["tone"])
            area = tuple(glyph[:2] + [shortcut[0], glyph[3]])
            glyph = bounds(image, area, {color})
            if row["index"] == 1:
                measured(image, reader.vision, "fire-shortcut", shortcut, color, key, "F")
            elements.append(element(f"{key}-shortcut", "text", "F" if row["index"] == 1 else None,
                                    shortcut, "glyph-pixels", key))
        elements.append(element(f"{key}-label", "text", label, glyph, "glyph-pixels", key))
    return elements


def field_paint(image, ocr, screen):
    fired = screen == "result"
    green, teal = common.GREEN, common.TEAL
    items = [
        measured(image, ocr, "unit-name", (12, 637, 134, 654), green, PANE, "FIELD GUN"),
        measured(image, ocr, "unit-stats", (12, 653, 135, 669), green, PANE, "((2)-1-1, ARTILLERY)"),
        measured(image, ocr, "unit-experience", (12, 668, 133, 682), green, PANE, "VERY GREEN (+)"),
        measured(image, ocr, "home-label", (12, 682, 134, 696), green, PANE, "GAIA'S LANDING"),
        measured(image, ocr, "moves", (12, 696, 134, 709), (255, 0, 0) if fired else green, PANE,
                 "ALREADY MOVED" if fired else "MOVES: 1"),
        measured(image, ocr, "orders", (12, 710, 132, 724), green, PANE, "NO ORDERS"),
        measured(image, ocr, "map-coordinates", (184, 678, 238, 696), green, PANE, "(19,67)"),
        measured(image, ocr, "mission-year", (784, 724, 903, 742), teal, PANE, "MISSION YEAR 2102"),
        dict(sea.recovery.owner_balance(image, ocr, 80), parent=PANE),
        measured(image, ocr, "production-notice", (292, 585, 612, 603), teal, PANE,
                 "GAIA'S LANDING BUILDS FIELD GUN."),
        dict(FLIGHT.map_city_label(image, ocr), parent=PANE, map_xy=[19, 67]),
        measured(image, ocr, "city-project-label", (450, 342, 629, 367), (16, 228, 0), PANE, "(FIELD GUN)"),
    ]
    if fired:
        items.append(measured(image, ocr, "bombardment-notice", (291, 603, 628, 623), teal, PANE,
                              "ARTILLERY BOMBARDMENT FAILED."))
        # Pure land within the former target region no longer bears a reticle.
        if any(pixel in {(137, 166, 166), (100, 124, 124)} for pixel in image.crop((605, 292, 647, 335)).getdata()):
            raise VisionError("Original fire result still shows the aiming reticle")
    return FLIGHT.geometry.grouped(items, "Measured original Field Gun HUD", PANE)


def workshop_paint(driver, frame, image, vision, state, expected_name):
    ocr = vision.vision
    quote = STOCK.read_render(image, 1, ocr)
    draft = state["draft"]
    status = "EXAMINING PREVIOUS DESIGN" if draft["slot"] == SLOT else "DESIGNING NEW UNIT (SLOT #2)"
    if quote != {"status": status, "preview_name": expected_name, "cost_minerals": 16}:
        raise VisionError(f"Original workshop quote differs: {quote}")
    layout = COPTER.workshop
    window, controls = layout.geometry.measure_open(driver, frame, vision)
    elements = [element("workshop", "window", "Design Workshop", window["client_bounds"], "native-rect")]
    for key, control in controls.items():
        box = control["painted_bounds"]
        if key in layout.geometry.geometry.BUTTONS:
            left, top, right, bottom = box
            elements.append(measured(image, ocr, f"{key}-label", (left + 3, top + 2, right - 3, bottom - 2),
                                     SPECIAL.BLACK, key, key.upper()))
            role, label = "button", key.upper()
        else:
            role, label = "option", key.replace("-", " ").upper()
        elements.append(element(key, role, label, box, "native-rect-and-paint", "workshop"))
    elements.extend(layout.workshop_footer(image, ocr))
    for key, box, label in (
        ("draft-name", (375, 202, 651, 224), expected_name),
        ("draft-cost", (455, 225, 569, 244), "COST: 16"),
        ("draft-stats", (450, 417, 600, 445), "(2)-1-1 ARTILLERY" if draft["ability_flags"] else "2-1-1"),
    ):
        elements.append(measured(image, ocr, key, box, STOCK.WORKSHOP_TEXT, "workshop", label))
    return quote, elements


def menu_button(image, ocr):
    box = bounds(image, (7, 529, 122, 552), {(57, 50, 18), (51, 19, 7), (136, 69, 28), (161, 86, 15)})
    return [
        element("map-menu", "button", "MENU", box, "painted-face"),
        measured(image, ocr, "map-menu-label", (16, 526, 105, 551), (228, 104, 24), "map-menu", "MENU"),
    ]


def render(driver, frame, image, vision, reader, step, state):
    screen, ocr = step["screen"], vision.vision
    if screen == "workshop":
        return workshop_paint(driver, frame, image, vision, state, step["name"])
    if screen == "ability":
        return ability_paint(image, ocr, step["focus"])
    if screen == "name":
        return name_paint(image, ocr, step["value"])
    if screen == "production-picker":
        return picker_paint(image, ocr, state["picker"], step["focus"])
    if screen == "city":
        return city_paint(image, ocr, state)
    if screen == "quote":
        return full_hurry.quote(image, ocr, step["focus"])
    if screen == "map":
        items = menu_button(image, ocr)
        if step["id"] == "hold-original-scout":
            items.extend(dict(element, parent=None) for element in common.refuel.painted_turn(image, ocr))
        return {}, items
    items = field_paint(image, ocr, screen)
    if screen == "field":
        items.extend(menu_button(image, ocr))
    if screen in ("menu", "action", "aim-blocked", "aim-map"):
        items.extend(menu_paint(image, reader, screen))
    if screen == "aim-blocked":
        outline = bounds(image, (174, 5, 226, 58), {(212, 24, 24), (196, 20, 20), (136, 12, 12)})
        items.append(element("blocked-pointer", "cursor", "Blocked targeting pointer", outline, "painted-pointer"))
    if screen == "aim-map":
        outline = bounds(image, (605, 292, 647, 335), {(137, 166, 166), (100, 124, 124), (212, 24, 24)})
        items.append(element("target-reticle", "cursor", "Artillery target reticle", outline, "painted-pointer"))
    result = "failed" if screen == "result" else None
    return {"moves_available": 0 if result else 1, "bombardment": result}, items


def observe(driver, frame, vision, reader, step, trace, baseline):
    previous, failure = None, None
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state, designs = native(driver, step, trace, baseline)
            with vision.Image.open(frame) as original:
                image = original.convert("RGB")
            if image.size != COPTER.VIEWPORT:
                raise ProtocolError("Original artillery requires a physical 1024×768 viewport")
            readouts, elements = render(driver, frame, image, vision, reader, step, state)
            check = {"id": step["id"], "screen": step["screen"], "input": step["input"], "readouts": readouts,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements},
                     **state}
            if check == previous:
                return check, designs
            previous = check
        except HiddenCaret as error:
            failure = error
        except (ValueError, VisionError) as error:
            previous, failure = None, error
        time.sleep(.12 if step["screen"] == "name" else .22)
    raise ProtocolError(f"Original artillery phase {step['id']} did not settle: {failure}")


def drive(driver, vision, directory, step, trace):
    control = step["input"]
    if "target" in step:
        COPTER.check_input(trace[-1], step)
    if control == "hold-units":
        START.timing.hold_units(driver)
        FLIGHT.PRODUCTION.opening.wait_turn_complete(driver, vision, directory / "held-ready.png")
    elif control == "turn-to-my2102":
        FLIGHT.PRODUCTION.opening.next_turn(driver, vision, directory, step["id"], 2)
    elif isinstance(control, list) and control[0] == "keys":
        for character in control[1:]:
            COPTER.COMPONENT.send_control(driver, character)
    else:
        COPTER.COMPONENT.send_control(driver, control)
    if step["screen"] in ("workshop", "city"):
        COPTER.COMPONENT.send_control(driver, ["move", 26, 32])


def capture(args, directory, spec):
    fixture = spec["fixture"]
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = IngameMenuVision()
        stack.callback(reader.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        if fixture["added_starting_energy_bonus"] != 100:
            raise ProtocolError("Original artillery requires the declared start-credit input")
        sources = common.hurry.social.prepare_game(driver, "ecology")
        source = COPTER.prepare_source(driver, fixture["added_starting_technologies"])
        START.setup(driver, observer, vision, directory, fixture["seed"])
        trace, designs = [], None
        for step in spec["steps"]:
            drive(driver, vision, directory, step, trace)
            check, designs = observe(driver, directory / f"{step['id']}.png", vision, reader, step, trace, designs)
            trace.append(check)
            (directory / "private-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **sources, gaian_composed_fixture=source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"other_designs": designs, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Heavy Artillery case")
    adapter = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="heavy-artillery-", dir=args.artifacts))
    print(f"Private original Heavy Artillery artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case["input"])
    if fingerprint() != adapter:
        raise ProtocolError("Original Heavy Artillery adapter changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=adapter),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
