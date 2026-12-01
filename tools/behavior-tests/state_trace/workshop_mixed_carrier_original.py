#!/usr/bin/env python3
"""Measure the original dual-ability Carrier Transport and mixed cargo lifecycle."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_carrier_deck_original as base
from state_trace import workshop_carrier_relocation_original as relocation
from state_trace import workshop_deep_radar_original as camera_reader
from state_trace import workshop_heavy_transport_original as full_menu
from state_trace import workshop_repair_bay_original as repair
from ui import scout_patrol_locations_original as projection
from ui import workshop_neural_abilities_original as neural
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-mixed-carrier.json"
DOCUMENT = DIRECTORY / "design-workshop-mixed-carrier.md"
SIZE = [1024, 768]
HOME, WATER, DESTINATION = base.HOME, base.WATER, relocation.DESTINATION
SCOUT, SHIP, JET = 0, base.SHIP, base.JET
MASK = base.CARRIER_DECK | (1 << 21)
TECH = [6, 15, 36, 39, 52]
DESIGN = {"slot": 127, "name": "Carrier Transport", "chassis_id": 3, "weapon_id": 19, "armor_id": 0,
          "reactor_id": 1, "ability_flags": MASK, "stored_cost": 5, "obsolete_for_player": False, "prototyped": True}
ABILITY_NAMES = ("NO SPECIAL ABILITY", "DEEP PRESSURE HULL: OPERATES UNDERWATER",
                 "CARRIER DECK: MOBILE AIRBASE", "REPAIR BAY: REPAIRS GROUND UNITS ON BOARD")
shared = base.shared
cargo = shared.amphib.cargo


def fingerprint():
    digest = sha256((relocation.fingerprint() + repair.fingerprint() + neural.fingerprint()).encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def prepare(game, fixture):
    if (fixture["added_starting_technologies"] != [*base.TECHS, "Neural"]
            or [tuple(fixture[key]) for key in ("home", "stack_water", "destination")] != [HOME, WATER, DESTINATION]):
        raise ProtocolError("Original mixed Carrier requires the declared axial locations and technology fixture")
    sources = base.source_fixture(game, {"gaian_added_technologies": base.TECHS})
    path, = (item for item in game.iterdir() if item.name.casefold() == "gaians.txt")
    prior = path.read_bytes()
    marker = b"TECH, Metal, SOCIAL,"
    if prior.count(marker) != 1:
        raise ProtocolError("Original mixed Carrier faction source differs")
    changed = prior.replace(marker, b"TECH, Metal, TECH, Neural, SOCIAL,")
    path.write_bytes(changed)
    return dict(sources, gaian_base_fixture_sha256=sources["gaian_fixture_sha256"],
                gaian_fixture_sha256=sha256(changed).hexdigest())


def projected_native(driver, state):
    view, chosen, _ = camera_reader.camera_and_selection(driver, state["world"])
    if chosen != state["selection"]:
        raise VisionError("Original mixed Carrier projection and selection have not settled")
    terrain = shared.tiles.tiles_at_checkpoint(driver, state["world"]["map"])
    tiles = [dict(zip(terrain["tile_columns"], row, strict=True))
             for row in terrain["tiles"] if tuple(row[1:3]) in (HOME, WATER, DESTINATION)]
    if {tile["contour"] for tile in tiles if (tile["x"], tile["y"]) != HOME} != {50}:
        raise ProtocolError("Original mixed Carrier left the declared shallow-water fixture")
    actors = {row["runtime_id"]: row for row in state["world"]["units"]}
    memory = shared.original.NativeMemory(driver)
    try:
        offset = shared.units.UNIT_TABLE + SCOUT * shared.units.UNIT_STRIDE + cargo.BOARDING_WORD_OFFSET
        scout_link, = struct.unpack("<h", memory.read(memory.address(offset), 2))
    finally:
        memory.close()
    points = {}
    for name, index in (("scout", SCOUT), ("ship", SHIP), ("aircraft", JET)):
        points[f"{name}_viewport_point"] = projection.pixel_for([actors[index]["x"], actors[index]["y"]], view)
    return dict(points, viewport_size=SIZE, pixel_origin_xy=view[5:7], camera_fields=view, tiles=tiles,
                boarding_words=dict(state["boarding_words"], **{str(SCOUT): scout_link}))


def input_control(driver, control):
    if isinstance(control, str):
        shared.keys.raw_key(driver, control)
    else:
        driver.click(*control)
    shared.pointer.move(driver, [20, 20])


def painted_control(checkpoint, identity):
    row, = (item for item in checkpoint["locations"]["elements"] if item["id"] == identity)
    left, top, right, bottom = row["bounds"]
    return (left + right) // 2, (top + bottom) // 2


def authored(driver, vision, directory, steps, opening, designs):
    trace = []
    for step in steps:
        phase, screen = step["id"], step["screen"]
        input_control(driver, step["control"])
        frame = directory / f"{phase}.png"

        def probe(source):
            image = source.convert("RGB")
            rows, draft = shared.trance.design_state(driver, True)
            expected_roster = [*designs, DESIGN] if step["slot"] == 127 else designs
            recipe = (5, 0, 0, 1) if phase == "open-workshop" else (3, 19, 0, 1)
            if (rows != expected_roster or draft != dict(zip(shared.trance.COMPONENTS, recipe, strict=True),
                    slot=step["slot"], ability_flags=step["abilities"], custom_name="")
                    or shared.clean.full_world(driver) != opening["world"]):
                raise VisionError("Original mixed Carrier Workshop draft, committed roster or world differs")
            if screen in ("first", "second"):
                items = neural.ability_picker(image, vision.vision)
                options = [row for row in items if row["role"] == "option"]
                want = ABILITY_NAMES if screen == "first" else (*ABILITY_NAMES[:2], ABILITY_NAMES[3])
                if ([row["label"] for row in options] != list(want)
                        or [row["row"] for row in options if row["selected"]] != [step["focus"]]):
                    raise VisionError("Original mixed Carrier picker choices or focus differ")
                render = None
            else:
                items, render = base.workshop_layout(driver, frame, image, vision)
                if phase != "open-workshop":
                    cards = neural.workshop_cards(image, vision.vision, render)
                    details = [row for row in cards if row["id"].startswith("ability-")
                               and row["id"] not in ("ability-1", "ability-2")]
                    for row in details:
                        row["label"] = row["label"].replace("CARRIER GECK", "CARRIER DECK")
                    items.extend(details)
                    wanted = {0: 24, 128: 32, MASK: 40}[step["abilities"]]
                    if render["cost_minerals"] != wanted:
                        raise VisionError("Original mixed Carrier mineral quote differs")
            return {"phase": phase, "draft": draft, "designs": rows, "render": render,
                    "locations": shared.trance.layout(image, items)}

        trace.append(vision.wait(driver, probe, frame, 28))
        (directory / "workshop-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
    return trace, trace[-1]["designs"]


def ship_hud(image, state, vision, count):
    ocr, green = vision.vision, shared.hud.GREEN_TEXT
    items = base.surface(image, state, vision)
    actor = state["world"]["units"][SHIP]
    expected = [
        ("ship-name", (8, 634, 136, 653), "CARRIER TRANSPORT"),
        ("stats-first", (8, 653, 136, 668), None),
        ("stats-second", (8, 667, 112, 682), "REPAIR)"),
        ("ship-rank", (8, 681, 112, 696), "GREEN"),
        ("ship-home", (8, 695, 113, 710), "GAIA'S LANDING"),
        ("ship-moves", (8, 709, 118, 723), f"MOVES: {3 - actor['movement_spent'] // 3}"),
        ("ship-orders", (8, 737, 123, 751), "NO ORDERS"),
    ]
    for identity, area, label in expected:
        reading = shared.research.glyph(image, ocr, identity, area, green, "map-unit-pane")
        if label is not None and reading["label"] != label:
            raise VisionError(f"Original mixed Carrier HUD expected {label}, read {reading['label']}")
        items.append(reading)
    for identity, area, label, compact, parent in (
        ("cargo", (8, 723, 113, 738), f"CARGO: {count}/2", False, "map-unit-pane"),
        ("tile-coordinates", (180, 673, 241, 698), f"({actor['x']},{actor['y']})", True, "map-tile-pane"),
    ):
        reading = text(image, area, green, ocr, compact=compact)
        if reading != label:
            raise VisionError(f"Original mixed Carrier HUD expected {label}, read {reading}")
        items.append(element(identity, "text", reading, bounds(image, area, {green}), "glyph-pixels", parent))
    if (actor["x"], actor["y"]) != HOME:
        for identity, area in (("tile-terrain", (143, 621, 239, 637)), ("tile-depth", (143, 637, 239, 652))):
            items.append(shared.research.glyph(image, ocr, identity, area, green, "map-tile-pane"))
    return items


def scout_hud(image, state, vision):
    ocr, green = vision.vision, shared.hud.GREEN_TEXT
    items = base.surface(image, state, vision)
    for key, area in (
        ("scout-name", (13, 634, 133, 653)), ("stats", (13, 653, 133, 668)),
        ("scout-rank", (9, 667, 133, 682)), ("scout-home", (9, 681, 133, 696)),
        ("scout-moves", (9, 695, 133, 710)), ("scout-orders", (9, 709, 133, 725)),
    ):
        items.append(shared.research.glyph(image, ocr, key, area, green, "map-unit-pane"))
    name, = (item for item in items if item["id"] == "scout-name")
    if name["label"] != "SCOUT PATROL":
        raise VisionError("Original mixed Carrier did not paint the Scout")
    return items


def action_menu(image, menu, action):
    items = full_menu.action_elements(image, menu, True)
    originals = [row for row in cargo.observe_menu(image, menu) if f"command-{action}" in row["id"]]
    selected = [row for row in originals if row["role"] == "option"]
    if len(selected) != 1 or selected[0]["tone"] != "light":
        raise VisionError("Original mixed Carrier does not paint the expected usable action")
    duplicate, = (row["id"] for row in items if row["role"] == "option" and row["label"] == selected[0]["label"])
    return [row for row in items if row["id"] != duplicate and row.get("parent") != duplicate] + originals


def activation(image, state, vision, names, focus, fuel):
    items = relocation.aircraft_hud(image, state, vision, fuel)["locations"]["elements"]
    skin, ocr = shared.SPECIAL, vision.vision
    y0 = 343 - 20 * (len(names) - 2)
    bottom = y0 + 40 * len(names)
    dialog = skin.dialog_outline(image, (190, 265, 834, 502))
    title = shared.research.glyph(image, ocr, "activate-title", (398, y0 - 39, 632, y0 - 10),
                                  skin.BLUE, "activate-dialog")
    if title["label"] != "SELECT UNIT TO ACTIVATE":
        raise VisionError("Original mixed Carrier has no activation dialog")
    items.extend((
        element("activate-dialog", "dialog", title["label"], dialog, "painted-outline"), title,
        element("activate-list", "list", "Units at sea",
                bounds(image, (205, y0 - 9, 817, bottom + 8), {skin.OUTLINE}), "painted-frame", "activate-dialog"),
    ))
    for index, expected in enumerate(names):
        y = y0 + index * 40
        identity = f"activate-{index}"
        caption = shared.research.glyph(image, ocr, identity + "-label", (264, y + 7, 599, y + 32),
                                       (120, 164, 212), identity)
        selected = sum(image.getpixel((x, y + 1)) == (116, 192, 160) for x in range(208, 264)) >= 45
        icon = shared.spatial.measure_bounds(image, (211, y + 1, 260, y + 38),
                                             lambda px: px not in {(0, 0, 0), (13, 18, 15), (116, 192, 160)})
        if caption["label"] != expected or selected != (index == focus):
            raise VisionError(f"Original mixed Carrier activation row differs: {caption['label']}")
        left, top, right, lower = caption["bounds"]
        items.extend((element(identity, "option", expected,
                              [min(icon[0], left), min(icon[1], top), max(icon[2], right), max(icon[3], lower)],
                              "visible-element-union", "activate-list", selected=selected),
                      element(identity + "-icon", "image", expected, icon, "painted-pixels", identity),
                      caption))
        if selected:
            items.append(element("activate-focus", "selection-highlight", expected,
                                 bounds(image, (208, y, 264, y + 40), {(116, 192, 160)}),
                                 "painted-highlight", identity))
    for row in skin.buttons(image, ocr, (
        ("ok", (208, bottom + 14, 511, bottom + 42), (332, bottom + 17, 382, bottom + 35)),
        ("cancel", (511, bottom + 14, 815, bottom + 42), (617, bottom + 17, 710, bottom + 35)),
    )):
        items.append(dict(row, parent="activate-dialog") if row["role"] == "button" else row)
    return items


def capture(args, case, directory):
    plan = case["input"]
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original mixed Carrier needs at least 4 GiB of disposable scratch")
    with ExitStack() as close:
        observer = shared.original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = shared.pods.ColonyVision()
        close.callback(vision.vision.close)
        menu = cargo.menus.glyphs.IngameMenuVision()
        close.callback(menu.vision.close)
        driver = shared.original.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        fixture = plan["fixture"]
        sources = prepare(driver.work / "game", fixture)
        shared.original.setup(driver, observer, vision, directory, fixture["seed"])
        opening = base.native(driver)
        if opening["world"]["players"][0]["owned_tech_ids"] != TECH:
            raise ProtocolError("Original mixed Carrier did not load the declared technology fixture")
        coast = shared.amphib.coast.coast_state(driver, opening["world"])
        old_designs, _ = shared.trance.design_state(driver, False)
        workshop, designs = authored(driver, vision, directory, plan["workshop_steps"], opening, old_designs)
        input_control(driver, (295, 524))
        shared.original.stable(driver, vision, directory / "workshop-done.png", 20, 1)
        if shared.clean.full_world(driver) != opening["world"] or shared.trance.design_state(driver, False)[0] != designs:
            raise ProtocolError("Original mixed Carrier Workshop altered the map or lost its design")
        input_control(driver, "ctrl+k")
        warnings = [vision.wait(driver, lambda im: shared.editor_warning(im, vision, 0),
                                directory / "editor-warning.png", 20)]
        input_control(driver, (229, 373))
        warnings.append(vision.wait(driver, lambda im: shared.editor_warning(im, vision, 1),
                                    directory / "editor-warning-yes.png", 20))
        input_control(driver, (510, 402))
        shared.original.stable(driver, vision, directory / "editor-on.png", 20, 1)
        ship, world = repair.place_unit(driver, vision, directory, "place-carrier", opening["world"],
                                       DESIGN["slot"], "CARRIER TRANSPORT", SHIP)
        jet, placed_world = repair.place_unit(driver, vision, directory, "place-needlejet", world,
                                             base.AIRCRAFT, "GUN NEEDLEJET", JET)
        world = deepcopy(placed_world)
        driver.click(24, 538)
        input_control(driver, "ctrl+k")

        mission = plan["mission"]
        trace = []
        links = {str(SCOUT): -1, str(SHIP): -1, str(JET): -1}
        names = ("GREEN GUN NEEDLEJET", "VERY GREEN (+) SCOUT PATROL", "GREEN CARRIER TRANSPORT")

        def point(phase, paint, selection):
            def render(image, state):
                if list(image.size) != SIZE:
                    raise ProtocolError("Original mixed Carrier viewport size changed")
                return {**projected_native(driver, state), "locations": shared.trance.layout(image, paint(image, state))}

            row = base.observe(driver, vision, directory, phase, 1, render, world)
            if (row["editor"] != {"active": False, "used": True}
                    or row["energy"] != opening["energy"] or row["native_minerals"] != opening["native_minerals"]
                    or row["selection"] != selection or row["boarding_words"] != links
                    or shared.trance.design_state(driver, False)[0] != designs):
                raise ProtocolError(f"Original mixed Carrier native guard differs at {phase}")
            trace.append(row)
            (directory / "mixed-cargo-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
            return row

        def air(image, state, fuel):
            return relocation.aircraft_hud(image, state, vision, fuel)["locations"]["elements"]

        def launch_position(index, tile, spent):
            world["units"][index].update(x=tile[0], y=tile[1], movement_spent=spent)

        def open_action(phase, actor, paint, action):
            driver.click(60, 539)
            driver.click(27, 427)
            return point(phase, lambda im, st: paint(im, st) + action_menu(im, menu, action), [1, actor])

        def home_ready(image, state):
            items = air(image, state, "20/20")
            crop = (348, 742, 405, 757)
            ocr = vision.vision
            ink = (235, 235, 235)
            stats = text(image, crop, ink, ocr, compact=True)
            if stats != "1-1-1":
                raise VisionError("Original mixed Carrier Scout stack stats differ")
            items.append(element("scout-stack-stats", "text", stats, bounds(image, crop, {ink}),
                                 "glyph-pixels"))
            return items

        point("at-home", home_ready, [1, JET])
        input_control(driver, mission["map_scout_card"])
        point("select-scout", lambda im, st: scout_hud(im, st, vision), [1, SCOUT])
        ground = open_action("scout-board-menu", SCOUT, lambda im, st: scout_hud(im, st, vision), "board")
        input_control(driver, painted_control(ground, "command-board"))
        world["units"][SCOUT]["order_code"] = 1
        links[str(SCOUT)] = SHIP
        point("scout-boarded", lambda im, st: ship_hud(im, st, vision, 1), [1, SHIP])
        input_control(driver, mission["launch"])
        launch_position(SHIP, WATER, 3)
        launch_position(SCOUT, WATER, 0)
        point("scout-travels-with-ship", lambda im, st: ship_hud(im, st, vision, 1), [1, SHIP])
        input_control(driver, "h")
        world["units"][SHIP]["order_code"] = 2
        point("ship-holds-select-aircraft", lambda im, st: air(im, st, "20/20"), [1, JET])
        input_control(driver, mission["launch"])
        launch_position(JET, WATER, 3)
        point("aircraft-over-ship", lambda im, st: air(im, st, "19/20"), [1, JET])
        air_action = open_action("aircraft-board-menu", JET, lambda im, st: air(im, st, "19/20"), "board")
        input_control(driver, painted_control(air_action, "command-board"))
        world["units"][JET]["order_code"] = 1
        point("aircraft-sentry", lambda im, st: air(im, st, "19/20"), [0, -1])
        input_control(driver, mission["assemble"])
        stack = point("three-unit-activation", lambda im, st: activation(im, st, vision, names, 0, "19/20"), [0, -1])
        input_control(driver, painted_control(stack, "activate-2-icon"))
        world["units"][SHIP]["order_code"] = 0
        stack = point("focus-carrier-in-three-unit-stack",
                      lambda im, st: activation(im, st, vision, names, 2, "19/20"), [0, -1])
        input_control(driver, painted_control(stack, "ok"))
        links[str(JET)] = SHIP
        point("mixed-cargo-attached", lambda im, st: ship_hud(im, st, vision, 2), [1, SHIP])
        input_control(driver, mission["carrier_move"])
        for index, spent in ((SCOUT, 0), (SHIP, 6), (JET, 3)):
            launch_position(index, DESTINATION, spent)
        point("mixed-cargo-travels-east", lambda im, st: ship_hud(im, st, vision, 2), [1, SHIP])
        open_action("mixed-unload-menu", SHIP, lambda im, st: ship_hud(im, st, vision, 2), "unload")
        input_control(driver, "Escape")
        input_control(driver, mission["unload"])
        world["units"][SCOUT]["order_code"] = 0
        world["units"][JET]["order_code"] = 0
        point("mixed-unload-activates-aircraft", lambda im, st: air(im, st, "19/20"), [1, JET])
        input_control(driver, mission["depart"])
        launch_position(JET, WATER, 6)
        point("aircraft-departs-mixed-cargo", lambda im, st: air(im, st, "18/20"), [1, JET])
        input_control(driver, mission["reopen"])
        stack = point("remaining-two-unit-activation",
                      lambda im, st: activation(im, st, vision, names[1:], 0, "18/20"), [1, JET])
        input_control(driver, painted_control(stack, "activate-1-icon"))
        stack = point("focus-carrier-in-two-unit-stack",
                      lambda im, st: activation(im, st, vision, names[1:], 1, "18/20"), [1, JET])
        input_control(driver, painted_control(stack, "ok"))
        world["units"][SCOUT]["order_code"] = 1
        point("scout-returns-to-cargo", lambda im, st: ship_hud(im, st, vision, 1), [1, SHIP])

        output = {"opening": opening, "coast": coast, "initial_designs": old_designs, "workshop": workshop,
                  "designs": designs, "editor_warnings": warnings, "placement": {"ship": ship, "aircraft": jet},
                  "trace": trace}
        metadata = dict(driver.metadata, **sources, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        receipt = {"case": case, "reference": metadata, "output": output}
        (directory / "completed-case.json").write_text(json.dumps(receipt, indent=2) + "\n")
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Undeclared original mixed Carrier request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    case, = request["cases"]
    directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if initial != fingerprint():
        raise ProtocolError("Original mixed Carrier inputs changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop mixed Carrier trace failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
