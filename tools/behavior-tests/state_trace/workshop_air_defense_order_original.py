#!/usr/bin/env python3
"""Trace the original aircraft Air Defense order and its cancellation."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_air_superiority_original as air
from state_trace import workshop_fuel_nanocells_original as world
from state_trace import workshop_marine_detachment_original as input_and_paint
from ui import first_city_locations_original as city
from ui import ingame_menu_locations_original as menus
from ui import scout_patrol_locations_original as projection
from ui.save_load_locations_original import bounds, element
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-air-defense-order.json"
DOCUMENT = DIRECTORY / "design-workshop-air-defense-order.md"
HOME, AWAY = (19, 67), (21, 67)
AIRCRAFT, SCOUT = 7, 0
SIZE = [1024, 768]
SHARED = air.shared
ACTION_ROW = "AUTOMATE AIR DEFENSE"
YEAR_ONE, YEAR_TWO = 1, 2


def fingerprint():
    digest = hashlib.sha256(air.fingerprint().encode("ascii"))
    digest.update(world.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, DOCUMENT, Path(city.__file__), Path(menus.__file__), Path(projection.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def menu_layout(image, menu_vision, category):
    observation = menus.observe(image, menu_vision)
    headers, child = observation["headers"], observation["child"]
    if len(headers) != 9 or (None if child is None else child["parent_index"]) != category:
        raise VisionError("Original aircraft order Action menu has not settled")
    items = [element("game-menu", "menu", "Game menu", observation["menu_bounds"], "painted-frame")]
    for row in headers:
        identity = f"game-menu-{row['index']}"
        items.extend((
            element(identity, "button", row["label"], row["bounds"], "painted-control", "game-menu",
                    selected=row["active"]),
            element(identity + "-label", "text", row["label"], row["glyph_bounds"], "glyph-pixels", identity),
        ))
    if child is None:
        return items
    items.append(element("action-menu", "menu", "Action", child["bounds"], "painted-frame", "game-menu-4"))
    order_offered = False
    for row in child["rows"]:
        identity = f"action-row-{row['index']}"
        if row.get("separator"):
            items.append(element(identity, "separator", "", row["bounds"], "painted-control", "action-menu"))
            continue
        label = row["label"]
        label_bounds = row["glyph_bounds"]
        shortcut_bounds = row["right_glyph_bounds"]
        if shortcut_bounds is not None:
            left, top, _, bottom = label_bounds
            ink, = (color for color, tone in menu_vision.FONTS.items() if tone == row["tone"])
            label_bounds = bounds(image, (left, top, shortcut_bounds[0], bottom), {ink})
        items.extend((
            element(identity, "option", label, row["bounds"], "painted-control", "action-menu", tone=row["tone"]),
            element(identity + "-label", "text", label, label_bounds, "glyph-pixels", identity),
        ))
        if row["right_glyph_bounds"] is not None:
            items.append(element(identity + "-shortcut", "text", "Keyboard shortcut", row["right_glyph_bounds"],
                                 "glyph-pixels", identity))
        if label == ACTION_ROW:
            order_offered = row["tone"] == "light"
    if not order_offered:
        raise VisionError("Original aircraft does not offer Automate Air Defense")
    return items


def stable_map(image, vision, state, watched):
    items = world.MEASURED.surface(image, state, vision)
    green = SHARED.hud.GREEN_TEXT
    x, y = projection.pixel_for(HOME, state["camera"])
    menu_colors = {(57, 50, 18), (51, 19, 7), (161, 86, 15), (136, 69, 28)}
    highlighted = image.getpixel((40, 533)) in {(161, 86, 15), (136, 69, 28)}
    menu_ink = (0, 0, 0) if highlighted else SHARED.hud.ORANGE_TEXT
    items.extend((
        input_and_paint.label(image, vision, "tile-coordinates", (180, 673, 241, 698), green, "map-tile-pane",
                              f"({watched[0]},{watched[1]})", compact=True),
        input_and_paint.label(image, vision, "tile-terrain", (138, 634, 243, 653), green, "map-tile-pane",
                              "FLAT & ARID"),
        input_and_paint.label(image, vision, "map-home-label", (x - 70, y + 15, x + 70, y + 31), city.TITLE,
                              expected="GAIA'S LANDING"),
        element("map-menu-control", "button", "MENU", bounds(image, (7, 527, 120, 550), menu_colors),
                "painted-control", highlighted=highlighted),
        input_and_paint.label(image, vision, "menu-control-label", (24, 530, 102, 544), menu_ink,
                              "map-menu-control", expected="MENU"),
    ))
    return items


def capture(args, case, directory):
    config = case["input"]
    fixture = config["fixture"]
    prototype = config["aircraft_prototype"]
    if (prototype not in (air.PLAIN, air.TACTICAL) or tuple(fixture["home"]) != HOME
            or tuple(fixture["scout_destination"]) != AWAY):
        raise ProtocolError("Original Air Defense requires the declared aircraft and Scout route")
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original Air Defense needs 4 GiB of disposable scratch")
    name = air.NAMES[prototype - air.PLAIN]
    capacity = 30 if prototype == air.PLAIN else 24
    with ExitStack() as close:
        observer = SHARED.original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = SHARED.pods.ColonyVision()
        close.callback(vision.vision.close)
        menu_vision = menus.glyphs.IngameMenuVision()
        close.callback(menu_vision.vision.close)
        driver = SHARED.original.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = air.source_fixture(driver.work / "game", fixture)
        SHARED.original.setup(driver, observer, vision, directory, fixture["reference_rng_seed"])
        opening = world.native(driver)
        workshop, designs = air.author_tactical(driver, vision, directory, config["workshop_controls"])
        input_and_paint.send(driver, (295, 524))
        SHARED.original.stable(driver, vision, directory / "workshop-done.png", 20, YEAR_ONE)
        if SHARED.clean.full_world(driver) != opening["world"]:
            raise ProtocolError("Original Air Defense Workshop changed the opening world")
        placement, placed_world = air.place_attacker(driver, vision, directory, opening["world"], prototype)
        expected = deepcopy(placed_world)
        trace = []

        def point(phase, watched, selected, category=None, show_menu=False, year_advance=False, city_phase=None):
            def guard(state):
                current = state["world"]
                if (state["editor"] != {"active": False, "used": True} or state["selection"] != selected
                        or state["modal"] != int(category is not None or city_phase in {"orders", "cancel-focus", "reopened"})):
                    return False
                if year_advance:
                    return (current["turn"] == YEAR_TWO and current["units"][AIRCRAFT] == expected["units"][AIRCRAFT]
                            and current["units"][SCOUT] == expected["units"][SCOUT]
                            and [p["id"] for p in current["players"]] == list(range(1, 8)))
                if current != expected:
                    return False
                money = opening if current["turn"] == YEAR_ONE else advanced
                return all(state[k] == money[k] for k in ("energy", "native_minerals"))

            def painter(image, state):
                actor = state["world"]["units"][AIRCRAFT]
                if list(image.size) != SIZE:
                    raise ProtocolError("Original Air Defense physical viewport differs from the declared size")
                if city_phase is not None:
                    items = city_paint(image, vision, name, actor, city_phase)
                else:
                    items = stable_map(image, vision, state, watched)
                    if selected == [1, AIRCRAFT]:
                        items.extend(aircraft_paint(image, vision, name, actor, in_city=False))
                    if show_menu:
                        items.extend(menu_layout(image, menu_vision, category))
                camera = state["camera"]
                return {"viewport_size": SIZE, "pixel_origin_xy": camera[5:7],
                        "screen": "map" if city_phase is None else "city",
                        "aircraft_viewport_point": projection.pixel_for(HOME, camera),
                        "scout_viewport_point": projection.pixel_for(
                            [state["world"]["units"][SCOUT][k] for k in ("x", "y")], camera),
                        "locations": SHARED.trance.layout(image, items)}

            checkpoint = world.observe(driver, vision, directory, phase, guard, painter)
            if SHARED.trance.design_state(driver, False)[0] != designs:
                raise ProtocolError("Original Air Defense changed a committed design")
            trace.append(checkpoint)
            (directory / "air-defense-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
            return checkpoint

        point("ready-at-home", HOME, [1, AIRCRAFT])
        driver.click(60, 539)
        point("main-menu", HOME, [1, AIRCRAFT], show_menu=True)
        driver.click(27, 427)
        menu = point("action-menu", HOME, [1, AIRCRAFT], category=4, show_menu=True)
        order, = (item for item in menu["locations"]["elements"]
                  if item["role"] == "option" and item["label"] == ACTION_ROW)
        left, top, right, bottom = order["bounds"]
        driver.click((left + right) // 2, (top + bottom) // 2)
        expected["units"][AIRCRAFT].update(order_code=2, movement_spent=capacity)
        point("air-defense-assigned", HOME, [1, SCOUT])

        input_and_paint.send(driver, "KP_Right")
        expected["units"][SCOUT].update(x=AWAY[0], y=AWAY[1], movement_spent=3)
        point("scout-moved", HOME, [0, -1])
        input_and_paint.send(driver, "Return")
        expected["units"][SCOUT]["movement_spent"] = 0
        advanced = point("next-year-air-defense", AWAY, [1, SCOUT], year_advance=True)
        expected = deepcopy(advanced["world"])

        input_and_paint.send(driver, "v")
        view = point("view-mode", AWAY, [0, SCOUT])
        input_and_paint.send(driver, tuple(view["aircraft_viewport_point"]))
        point("home-city", HOME, [0, SCOUT], city_phase="overview")
        driver.click(267, 723)
        point("garrison-orders", HOME, [0, SCOUT], city_phase="orders")
        SHARED.pointer.move(driver, [342, 613])
        point("focus-cancel-orders", HOME, [0, SCOUT], city_phase="cancel-focus")
        driver.click(342, 613)
        expected["units"][AIRCRAFT]["order_code"] = 0
        point("orders-cancelled", HOME, [0, SCOUT], city_phase="overview")
        driver.click(649, 524)
        reopened_map = point("map-after-cancel", HOME, [0, SCOUT])
        input_and_paint.send(driver, tuple(reopened_map["aircraft_viewport_point"]))
        point("reopen-home-city", HOME, [0, SCOUT], city_phase="overview")
        driver.click(267, 723)
        point("reopen-garrison-orders", HOME, [0, SCOUT], city_phase="reopened")
        driver.click(342, 613)
        point("repeated-cancel", HOME, [0, SCOUT], city_phase="overview")
        driver.click(649, 524)
        point("return-to-map", HOME, [0, SCOUT])

        output = {"opening": opening, "workshop": workshop, "designs": designs,
                  "placement": placement, "trace": trace}
        metadata = dict(driver.metadata, **sources, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        (directory / "completed-case.json").write_text(json.dumps({"case": case, "reference": metadata,
                                                                  "output": output}, indent=2) + "\n")
        return metadata, output


def aircraft_paint(image, vision, name, actor, in_city):
    green = SHARED.hud.GREEN_TEXT
    red = (255, 0, 0)
    name_ink = (53, 61, 115) if in_city else green
    move_ink = red if in_city else green
    prefix = "city-unit-pane" if in_city else "map-unit-pane"
    tactical = actor["prototype_id"] == air.TACTICAL
    moves = 8 if tactical else 10
    result = []

    def read(identity, scope, ink, expected, compact=False):
        result.append(input_and_paint.label(image, vision, identity, scope, ink, prefix, expected, compact))

    read("unit-name", (8, 634, 136, 653), name_ink, name.upper())
    read("unit-stats", (13, 654, 136, 669), green, "(<1>-1-8, SAM)" if tactical else "(1-1-10)")
    read("unit-morale", (8, 668, 121, 682), green, "GREEN")
    read("unit-home", (12, 683, 112, 698), green, "GAIA'S LANDING")
    read("unit-moves", (8, 697, 126, 710), move_ink, "ALREADY MOVED" if in_city else f"MOVES: {moves}")
    read("fuel-caption", (8, 709, 42, 725), move_ink, "FUEL:")
    read("visible-fuel", (42, 709, 114, 725), (0, 255, 0), f"{moves * 2}/{moves * 2}", compact=True)
    if in_city:
        read("automatic-marker", (20, 725, 74, 738), green, "AUTOMATIC")
        read("unit-order", (82, 725, 110, 738), green, "HOLD" if actor["order_code"] == 2 else "NO")
        if actor["order_code"] == 0:
            read("unit-order-continuation", (21, 739, 59, 753), green, "ORDERS")
    else:
        read("unit-order", (8, 725, 125, 738), green, "NO ORDERS")
    return result


def city_paint(image, vision, name, actor, phase):
    present = phase != "overview"
    card = element("garrison-flag", "marker", name,
                   bounds(image, (250, 708, 268, 738), {(0, 235, 0), (0, 255, 0)}), "painted-pixels")
    if not present:
        original = city.city_elements(image, vision.vision, "Gaia's Landing")
        items = [element(identity, role, label, original["elements"][identity]["bounds"],
                         original["elements"][identity]["measurement"])
                 for identity, role, label in (("city-name", "text", "GAIA'S LANDING"),
                                               ("city-title-frame", "panel", "City title"),
                                               ("unit-stack-frame", "panel", "City garrison"),
                                               ("production-pane", "panel", "Production"),
                                               ("queue-pane", "panel", "Queue"),
                                               ("forces-supported-pane", "panel", "Forces supported"),
                                               ("ok", "button", "OK"))]
        items.extend(element(f"queue-row-{i}", "text", f"Queue row {i}",
                             original["elements"][f"queue-row-{i}"]["bounds"], "glyph-pixels", "queue-pane")
                     for i in range(1, 9))
        return [*items, {**card, "parent": "unit-stack-frame"}]

    fill = {(103, 91, 181), (28, 80, 99), (120, 164, 212), (104, 140, 196), (9, 0, 0)}
    bright, focused_ink = (176, 212, 235), (53, 61, 115)
    focus = image.getpixel((440, 612)) in {(120, 164, 212), (104, 140, 196)}
    if focus != (phase == "cancel-focus"):
        raise VisionError("Original City Cancel Orders focus has not settled")
    panel = "garrison-orders"
    items = [card, element(panel, "menu", "Garrison orders", bounds(image, (266, 600, 453, 726), fill),
                           "painted-frame"),
             element("city-unit-pane", "panel", "Unit pane", bounds(image, (2, 568, 137, 760), {city.OUTLINE}),
                     "painted-frame")]
    for i, caption in enumerate(("CANCEL ORDERS", "ACTIVATE UNIT", None, "SLEEP / BOARD TRANSPORT", "HOLD", "DISBAND")):
        top = 602 + 20 * i
        scope = (266, top, 453, top + 20)
        identity = f"garrison-order-{i}"
        rect = bounds(image, scope, fill)
        if caption is None:
            items.append(element(identity, "separator", "", rect, "painted-control", panel))
            continue
        selected = focus and i == 0
        items.append(element(identity, "option", caption, rect, "painted-control", panel, selected=selected))
        ink = focused_ink if selected else bright
        items.append(input_and_paint.label(image, vision, identity + "-label", (278, top + 3, 448, top + 20),
                                           ink, identity, caption))
    return items + aircraft_paint(image, vision, name, actor, in_city=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Undeclared original Air Defense request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    reference, results = None, []
    for case in request["cases"]:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError("Original Air Defense runtime differs between cases")
        reference = metadata
        results.append({"id": case["id"], "status": "ok", "output": output})
    if fingerprint() != initial:
        raise ProtocolError("Original Air Defense recorder inputs changed during capture")
    write_response(reference, results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop Air Defense failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
