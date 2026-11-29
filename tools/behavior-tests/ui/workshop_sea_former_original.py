#!/usr/bin/env python3
"""Trace an original armored Sea Former's authoring, production and Kelp Farm."""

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
from ui import ingame_menu_locations_original as menu
from ui import spatial
from ui import workshop_copter_recovery_original as recovery
from ui import workshop_copter_sortie_original as common
from ui import workshop_naval_launch_original as naval
from ui import workshop_obsolete_original as obsolete
from ui.vision import VisionError


CASES = Path(__file__).with_name("cases") / "design-workshop-sea-former.json"
COAST = naval.coastal
START = naval.STARTUP
C = common.copter
SPECIAL = COAST.special
OWNER = "1"
KELP_ITEM = 0x8000
DESIGN = {**naval.contract.SHIP, "name": "Sea Formers", "weapon_id": 18, "stored_cost": 5}
WORK_TURNS = {"start-kelp-farm": (2, 4), "work-year-2103": (4, 3), "work-year-2104": (6, 2),
              "work-year-2105": (6, 2)}
STAGE_DRAFT = {"open-workshop": (17, 0), "open-equipment": (17, 0),
               "choose-terraforming-unit": (18, 0), "open-armor": (18, 0),
               "choose-synthmetal": (18, 1), "apply-sea-former": (18, 1)}
INITIAL_ENERGY = {**common.INITIAL_ENERGY, OWNER: 261}
FUNDING_END = "pay-former-hurry"
WORK_MENU = ("former-menu", "terraform-menu", "work-menu", "research", "kelp-complete")


def fingerprint():
    digest = sha256((naval.fingerprint() + common.fingerprint() + recovery.fingerprint()).encode("ascii"))
    for path in (Path(__file__), CASES, Path(menu.__file__), Path(menu.glyphs.__file__), Path(obsolete.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare(driver, fixture):
    if fixture["added_starting_technologies"] != COAST.contract.FIXTURE["added_starting_technologies"]:
        raise ProtocolError("Original coastal Sea Former starting tech fixture differs")
    start = common.hurry.social.prepare_game(driver, "ecology")
    COAST.prepare_source(driver)
    path, = [p for p in (driver.work / "game").iterdir() if p.name.casefold() == "gaians.txt"]
    raw = path.read_bytes()
    marker = b"ENERGY, 100"
    bonus = fixture["added_starting_energy_bonus"]
    if raw.count(marker) != 1 or bonus != 250:
        raise ProtocolError("Original coastal Sea Former requires the declared starting-credit bonus")
    changed = raw.replace(marker, f"ENERGY, {bonus}".encode("ascii"))
    path.write_bytes(changed)
    terrain = COAST.coastal_map()
    (driver.work / "game/maps/PLANET.MP").write_bytes(terrain)
    return {"map_sha256": sha256(terrain).hexdigest(), "gaian_source": {
        "original_sha256": start["gaian_original_sha256"], "overridden_sha256": sha256(changed).hexdigest(),
    }}


def actual_state(driver, screen):
    state, designs = naval.live_state(driver, "production-picker" if screen == "picker" else "map")
    state["energy"] = common.hurry.native_state(driver)[1]["energy"]
    tiles = COAST.world_locations.tiles_at_checkpoint(driver, state["world"]["map"])
    columns = tiles["tile_columns"]
    indexes = {tuple(row[1:3]): row for row in tiles["tiles"] if tuple(row[1:3]) in (naval.BASE_XY, naval.WATER_XY)}
    for loc in state["tile_anchors"]:
        raw = indexes[tuple(loc["xy"])]
        for field in ("climate", "territory_owner_slot", "items", "landmarks"):
            loc[field] = raw[columns.index(field)]
    return state, [row for row in designs if row["slot"] != DESIGN["slot"]], tiles


def painted_button(image, ocr, identity, area, parent=None):
    left, top, right, bottom = common.bounds(image, area, spatial.CONTROL_FILL)
    label = SPECIAL.glyph(image, ocr, identity + "-label", (left + 4, top + 2, right - 4, bottom - 2),
                          SPECIAL.BLACK, identity)
    return [common.element(identity, "button", label["label"], [left, top, right, bottom], "painted-control", parent),
            label]


def design_paint(image, vision, screen, state):
    render, locations = COAST.locate(image, vision, screen, state)
    elements = locations["elements"]
    if screen == "workshop":
        ocr = vision.vision
        elements.extend(painted_button(image, ocr, "apply", (242, 488, 349, 510), "workshop"))
        elements.extend(painted_button(image, ocr, "done", (242, 514, 349, 536), "workshop"))
    return render, elements


def production_paint(image, ocr, picker):
    options = picker["items"]
    followed = [(o["native_id"], o["details"]) for o in options if o["label"] == "Sea Formers"]
    if followed != [(68, ["31 turns", "0-2-4"]), (66, ["23 turns", "0-1-4"])]:
        raise VisionError("Original City Change does not distinguish its two Sea Formers")
    selected = picker["selected_index"]
    records, painted_focus = [], []
    title_inks = obsolete.PICKER.TITLE_COLORS | {(218, 134, 119)}
    for index in range(20):
        option = options[index] if index < len(options) else None
        key = f"option-{index}"
        area = naval.native_cell_region(index)
        x, y, right, _ = area
        focused = image.getpixel((x + 5, y + 2)) == naval.WHITE
        if focused:
            painted_focus.append(index)
        title_area = (x + 3, y + 5, right - 2, y + 23)
        has_title = any(ink in title_inks for _, ink in image.crop(title_area).getcolors())
        if has_title != (option is not None):
            raise VisionError("Original City Change card title presence differs from the native list")
        records.append(common.element(key, "option", option["label"].upper() if option else None,
                       common.bounds(image, area, naval.picker.CARD_EDGE), "painted-frame", "picker",
                       selected=focused, native_id=option["native_id"] if option else None,
                       painted_title_visible=has_title))
        if focused and option is not None:
            records.append(common.element("focus-outline", "selection-highlight", option["label"].upper(),
                           common.bounds(image, area, {naval.WHITE}), "painted-highlight", "picker"))
        if index in (7, 8):
            records.append(common.measured_text(image, ocr, f"{key}-title", title_area, (232, 212, 140),
                                                key, "SEA FORMERS"))
            records.append(common.measured_text(image, ocr, f"{key}-turns", (x + 2, y + 81, right - 2, y + 94),
                                                naval.picker.DETAIL_COLOR, key, option["details"][0].upper()))
            stats = common.bounds(image, (x + 2, y + 94, right - 2, y + 107), {naval.picker.DETAIL_COLOR})
            records.append(common.element(f"{key}-stats", "text", option["details"][1], stats,
                                          "native-text-and-glyphs", key))
    if painted_focus != [selected]:
        raise VisionError("Original City Change painted focus differs from the native index")
    records.extend(painted_button(image, ocr, "ok", (511, 505, 614, 526), "picker"))
    records.extend(painted_button(image, ocr, "cancel", (614, 505, 719, 526), "picker"))
    return {"selected": selected}, naval.geometry.grouped(records, "Measured city production", "picker")


def city_paint(image, ocr, state):
    elements = C.workshop.city_layout(image, ocr)
    credits = state["energy"][OWNER]
    turns = 7 if state["human_base"]["project_id"] == 1 else 0 if credits == 41 else 31
    name = "FORMERS" if turns == 7 else "SEA FORMERS"
    fields = (
        ("active-project", (10, 637, 132, 655), (53, 61, 115), name),
        ("project-turns", (28, 724, 113, 744), (68, 100, 160), f"TURNS: {turns}"),
        ("credits", (224, 471, 260, 488), COAST.STOCK.WORKSHOP_TEXT, str(credits)),
    )
    elements.extend(common.measured_text(image, ocr, key, box, ink, None, expected)
                    for key, box, ink, expected in fields)
    return {"project": name, "turns": turns, "credits": credits}, elements


def hurry_paint(image, ocr, focus):
    records = common.hurry.dialog_header(image, ocr, (194, 283, 829, 488), (204, 293, 821, 323), (398, 298, 625, 316))
    if records[2]["label"] != "OPERATIONS DIRECTOR":
        raise VisionError("Original Sea Formers Hurry heading differs")
    for index, (area, expected) in enumerate((
        ((208, 324, 814, 346), "GAIA'S LANDING CAN COMPLETE SEA FORMERS RAPIDLY AT AN ENERGY COST OF 220. WE HAVE"),
        ((209, 346, 815, 368), "261 ENERGY CREDITS IN RESERVE."),
    ), 1):
        records.append(common.measured_text(image, ocr, f"quote-line-{index}", area, SPECIAL.BLUE, "dialog", expected))
    for index, (top, expected) in enumerate(zip((376, 398, 420),
            ("NEVER MIND.", "SPEND 220 ENERGY CREDITS.", "MAKE PARTIAL PAYMENT."), strict=True)):
        key = f"quote-option-{index}"
        label = common.measured_text(image, ocr, key + "-label", (213, top + 3, 460, top + 20),
                                     SPECIAL.BLACK, key, expected)
        selected = image.getpixel((800, top + 8)) in common.hurry.CHOICE_SELECTED
        if selected != (focus == index):
            raise VisionError("Original Sea Formers Hurry focus differs")
        records.extend((common.element(key, "option", expected,
                        common.bounds(image, (207, top - 1, 814, top + 21), spatial.CONTROL_FILL),
                        "painted-control", "dialog", selected=selected), label))
    records.extend(painted_button(image, ocr, "quote-ok", (207, 448, 815, 472), "dialog"))
    return {"full_cost_energy": 220, "available_energy": 261, "selected": focus}, records


def menu_paint(image, reader, screen):
    if screen == "research":
        painted = {"headers": menu.header_locations(image, reader.headers(image)),
                   "menu_bounds": common.bounds(image, (4, 345, 134, 512), menu.HEADER_BACKGROUND),
                   "child": None}
    else:
        painted = menu.observe(image, reader)
    root, child = painted["menu_bounds"], painted["child"]
    if len(painted["headers"]) != 9 or bool(child) != (screen == "terraform-menu"):
        raise VisionError("Original Sea Former menu lifecycle has not settled")
    elements = [common.element("root-menu", "panel", "Menu", root, "painted-inset-bounds")]
    for header in painted["headers"]:
        identity = f"menu-{header['index']}"
        elements.extend((
            common.element(identity, "option", header["label"], header["bounds"], "painted-control",
                           "root-menu", selected=header["active"]),
            common.element(identity + "-label", "text", header["label"], header["glyph_bounds"],
                           "glyph-pixels", identity),
        ))
    if child is not None:
        if (child["parent_index"], child["rows"][0].get("label")) != (5, "CULTIVATE KELP FARM (4 TURNS)"):
            raise VisionError("Original Sea Former Terraform menu has a different first action")
        elements.append(common.element("terraform", "panel", "Terraform", child["bounds"], "painted-control"))
        for row in child["rows"]:
            key = f"terrain-row-{row['index']}"
            label = row.get("label")
            if label is None:
                elements.append(common.element(key, "separator", None, row["bounds"], "painted-control", "terraform"))
                continue
            elements.extend((
                common.element(key, "option", label, row["bounds"], "painted-control",
                               "terraform", enabled=row["tone"] == "light"),
                common.element(key + "-label", "text", label, row["glyph_bounds"], "glyph-pixels", key),
            ))
            if row["right_glyph_bounds"] is not None:
                elements.append(common.element(key + "-shortcut", "text", None, row["right_glyph_bounds"],
                                              "glyph-pixels", key))
    return elements


def map_paint(image, vision, reader, step, state):
    identity, screen, ocr = step["id"], step["screen"], vision.vision
    green, teal = common.GREEN, common.TEAL
    main = "map-hud"
    menu_area = (7, 529, 122, 552)
    face = common.bounds(image, menu_area, {(57, 50, 18), (51, 19, 7), (136, 69, 28), (161, 86, 15)})
    items = [common.element("menu-button", "button", "MENU", face, "painted-face-or-label", main)]
    if screen in ("former-map", *WORK_MENU) or identity == "hold-scout":
        items.extend(dict(row, parent=main) if row["id"] == "turn-button" else row
                     for row in common.refuel.painted_turn(image, ocr))
    turns_left = WORK_TURNS[identity][1] if identity in WORK_TURNS else None
    work = turns_left is not None
    landed = identity == "produce-sea-former"
    completion = screen == "kelp-complete"
    active_unit = screen != "map"
    if active_unit:
        fields = [
            ("unit-name", (12, 638, 132, 653), green, "SEA FORMERS"),
            ("unit-stats", (12, 654, 133, 668), green, "(0-2-4)"),
            ("home-base", (12, 668, 133, 682), green, "GAIA'S LANDING"),
            ("unit-order", (12, 696, 133, 710), green, "CULTIVATE KELP FARM" if work else "NO ORDERS"),
            ("mission-year", (784, 725, 902, 742), teal, f"MISSION YEAR {2100 + step['turn']}"),
        ]
        if work or completion:
            fields.append(("movement-status", (12, 682, 132, 696), (255, 0, 0), "ALREADY MOVED"))
        else:
            fields.append(("moves", (12, 682, 132, 696), green, f"MOVES: {4 if landed else 3}"))
        if work:
            fields.append(("work-turns", (12, 710, 133, 725), common.YELLOW, f"TURNS TO GO: {turns_left}"))
        if screen != "research":
            fields.extend((
                ("world-city-name", (429, 328, 596, 343), naval.MAP_NAME, "GAIA'S LANDING"),
                ("world-city-project", (429, 343, 596, 357), naval.MAP_NAME, "(SEA FORMERS)"),
            ))
        if screen != "terraform-menu":
            fields.append(("tile-coordinates", (185, 678, 236, 696), green, "(19,67)" if landed else "(21,67)"))
            if not landed:
                fields.extend((
                    ("water-kind", (144, 621, 238, 636), green, "OCEAN SHELF"),
                    ("water-depth", (144, 635, 238, 651), green, "DEPTH: 488M"),
                ))
        if completion:
            fields.append(("kelp-improvement", (144, 650, 238, 665), green, "KELP FARM"))
        if landed:
            fields.append(("birth-notice", (291, 586, 580, 603), teal, "GAIA'S LANDING BUILDS SEA FORMERS."))
        items.extend(common.measured_text(image, ocr, key, box, ink, main, text) for key, box, ink, text in fields)
        items.append(dict(recovery.owner_balance(image, ocr, state["energy"][OWNER]), parent=main))
    items = naval.geometry.grouped(items, "Measured sea-work map HUD", main)
    if screen in WORK_MENU:
        items.extend(menu_paint(image, reader, screen))
    if screen == "research":
        items.extend(recovery.upgrade.research_locations(image, ocr))
    return {"work_turns_remaining": turns_left, "kelp_caption": completion} if active_unit else None, items


def render(image, vision, reader, step, state):
    if image.size != C.VIEWPORT:
        raise ProtocolError("Original Sea Former requires a physical 1024×768 viewport")
    screen, ocr = step["screen"], vision.vision
    if screen in ("workshop", "weapon", "armor"):
        return design_paint(image, vision, screen, state)
    if screen == "picker":
        return production_paint(image, ocr, state["picker"])
    if screen == "city":
        return city_paint(image, ocr, state)
    if screen == "quote":
        return hurry_paint(image, ocr, int(step["id"] == "focus-full-former-payment"))
    return map_paint(image, vision, reader, step, state)


def verify_state(state, step, trace):
    identity, turn = step["id"], step["turn"]
    world, city = state["world"], state["human_base"]
    if (world["turn"], state["modal_state"], state["base_name"]) != (turn, step["modal"], "Gaia's Landing"):
        raise VisionError(f"Original Sea Former stage has not reached the expected modal at {identity}")
    if world["players"][0]["owned_tech_ids"] != [1, 6, 36]:
        raise ProtocolError("Original coastal Sea Former starting technology readback differs")
    parts = STAGE_DRAFT.get(identity)
    draft = None if parts is None else {"slot": 68, "chassis_id": 3, "weapon_id": parts[0], "armor_id": parts[1],
                                        "reactor_id": 1, "ability_flags": 0, "custom_name": ""}
    designed = identity == "apply-sea-former" or any(row["id"] == "apply-sea-former" for row in trace)
    if (state["draft"], state["workshop_open"], state["design"]) != (draft, draft is not None, DESIGN if designed else None):
        raise VisionError(f"Original authoring design or draft differs at {identity}")
    project = 68 if any(row["id"] == "confirm-authored-former" for row in trace) or (
        identity == "confirm-authored-former") else 1
    funded = identity == FUNDING_END or any(row["id"] == FUNDING_END for row in trace)
    minerals = turn - 1 if turn > 1 else 40 if funded else 9
    if (city["project_id"], city["raw_minerals"], state["queue_size"]) != (project, minerals, 0):
        raise VisionError(f"Original Sea Former city project, stock or queue differs at {identity}")
    if turn == 1:
        energy = {**INITIAL_ENERGY, OWNER: 41 if funded else 261}
    elif turn == 2:
        energy = {**common.BIRTH_ENERGY, OWNER: 42}
    elif turn == 3:
        energy = {**common.AWAY_ENERGY, OWNER: 43}
    elif turn == 4:
        energy = {**recovery.HOME_ENERGY, OWNER: 44}
    else:
        energy = {**recovery.REPAIRED_ENERGY, OWNER: 45 if identity == "dismiss-sea-research" else 44}
    if state["energy"] != energy:
        raise VisionError(f"Original Sea Former all-faction reserves differ at {identity}")
    actors = [row for row in world["units"] if row["owner"] == 1 and row["prototype_id"] == 68]
    launched = turn > 1 and identity != "produce-sea-former"
    job = WORK_TURNS.get(identity)
    completed = identity == "dismiss-sea-research"
    spent = 0 if identity == "work-year-2105" else 12 if job or completed else 3 if launched else 0
    before_birth = turn == 1
    if before_birth:
        expected_actors = []
        selected = -1 if identity == "hold-scout" else 0
    else:
        expected_actors = [{
            "runtime_id": 7, "owner": 1, "home_base_id": 0, "prototype_id": 68, "prototype_name": "Sea Formers",
            "x": 21 if launched else 19, "y": 67,
            "damage": 0, "order_code": 4 if job else 0, "work": job[0] if job else 0, "movement_spent": spent,
        }]
        selected = -1 if job or completed else 7
    if actors != expected_actors or state["map_selection"] != {"mode": int(selected != -1), "unit_runtime_id": selected}:
        raise VisionError(f"Original Sea Former native actor or selection differs at {identity}")
    home, water = state["tile_anchors"]
    if (home["xy"], home["contour"], home["base_present"], water["xy"], water["contour"], water["region"],
        water["base_present"], water["vehicle_present"], bool(water["items"] & KELP_ITEM), state["garrison"]) != (
        [19, 67], 64, True, [21, 67], 50, 65, False, launched, completed,
        [0, 7] if identity == "produce-sea-former" else [0],
    ):
        raise VisionError(f"Original Sea Former coast, occupancy, or Kelp improvement differs at {identity}")
    if identity in ("open-production", "focus-authored-former"):
        focus = 6 if identity == "open-production" else 7
        if state["picker"]["selected_index"] != focus:
            raise VisionError("Original production focus differs")
    if trace and turn == trace[-1]["world"]["turn"]:
        previous = trace[-1]["world"]
        expected_world = deepcopy(previous)
        if identity in ("confirm-authored-former", FUNDING_END):
            next(row for row in expected_world["bases"] if row["owner"] == 1).update(project_id=project,
                                                                                     raw_minerals=minerals)
        if identity == "hold-scout":
            next(row for row in expected_world["units"] if row["runtime_id"] == 0)["order_code"] = 2
        if identity in ("launch-sea-former", "start-kelp-farm", "dismiss-sea-research"):
            next(row for row in expected_world["units"] if row["runtime_id"] == 7).update(expected_actors[0])
        if completed:
            next(row for row in expected_world["players"] if row["id"] == 1)["research_target"] = 0
        if world != expected_world:
            raise VisionError(f"Original Sea Former input changed unrelated world state at {identity}")


def observe(driver, frame, vision, reader, step, trace, baseline_designs):
    previous, failure = None, None
    deadline = time.monotonic() + 36
    state = None
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state, designs, tiles = actual_state(driver, step["screen"])
            if baseline_designs is not None and designs != baseline_designs:
                raise ProtocolError("Original Sea Former changed a preexisting design row")
            verify_state(state, step, trace)
            with vision.Image.open(frame) as raw:
                image = raw.convert("RGB")
            readouts, elements = render(image, vision, reader, step, state)
            point = {"id": step["id"], "input": step["input"], "screen": step["screen"], "readouts": readouts,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements},
                     **state}
            if point == previous:
                return point, designs, tiles
            previous = point
        except (VisionError, ValueError) as error:
            previous, failure = None, error
        time.sleep(.25)
    if state is not None:
        frame.with_suffix(".private-native.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f'Original Sea Former checkpoint {step["id"]} did not settle: {failure}')


def capture(args, directory, spec):
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        sources = prepare(driver, spec["fixture"])
        START.setup(driver, observer, vision, directory, spec["fixture"]["seed"])
        trace, baseline_designs = [], None
        for step in spec["steps"]:
            identity, control = step["id"], step["input"]
            if "target" in step:
                C.check_input(trace[-1], step)
            if control == "hold":
                START.timing.hold_units(driver)
                naval.PRODUCTION.opening.wait_turn_complete(driver, vision, directory / "held-scout.png")
            elif control == "turn2":
                naval.PRODUCTION.opening.next_turn(driver, vision, directory, identity, 2)
            else:
                COAST.COMPONENT.send_control(driver, control)
            if identity == FUNDING_END:
                COAST.COMPONENT.send_control(driver, ("move", 26, 32))
            if identity.startswith("work-year-"):
                time.sleep(2)
            point, designs, tiles = observe(driver, directory / f"{identity}.png", vision, reader, step,
                                            trace, baseline_designs)
            if baseline_designs is None:
                baseline_designs = designs
                water = {tuple(row[1:3]) for row in tiles["tiles"] if row[4] < 60}
                if water != COAST.shallows() or any(row[4] != 50 for row in tiles["tiles"] if row[4] < 60):
                    raise ProtocolError("Original Sea Former coastal shelf differs from its declared starting map")
            trace.append(point)
            (directory / "private-sea-former-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **sources, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared coastal Sea Former case")
    initial = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="sea-former-", dir=args.artifacts))
    print(f"Private original Sea Former artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case["input"])
    if fingerprint() != initial:
        raise ProtocolError("Original Sea Former adapter changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=initial),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
