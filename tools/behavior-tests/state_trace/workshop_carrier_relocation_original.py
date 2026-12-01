#!/usr/bin/env python3
"""Trace original transport relocation after an aircraft uses Sentry/Board."""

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
from state_trace import workshop_carrier_deck_original as base
from state_trace import workshop_deep_radar_original as camera_reader
from state_trace import workshop_heavy_transport_original as full_menu
from ui import scout_patrol_locations_original as projection
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-carrier-relocation.json"
DOCUMENT = DIRECTORY / "design-workshop-carrier-relocation.md"
SIZE = [1024, 768]
HOME, WATER, DESTINATION = base.HOME, base.WATER, (22, 66)
SHIP, JET, CARRIER = base.SHIP, base.JET, base.CARRIER
shared = base.shared


def fingerprint():
    digest = hashlib.sha256(base.fingerprint().encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT, Path(camera_reader.__file__), Path(projection.__file__), Path(full_menu.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def click_item(driver, point, identity):
    item, = (item for item in point["locations"]["elements"] if item["id"] == identity)
    left, top, right, bottom = item["bounds"]
    driver.click((left + right) // 2, (top + bottom) // 2)
    shared.pointer.move(driver, [20, 20])


def neutral_hud(image, state, vision):
    items = base.surface(image, state, vision)
    year, = (item["label"] for item in items if item["id"] == "mission-year")
    if year != "MISSION YEAR 2101":
        raise VisionError("Original Carrier relocation has left the controlled year")
    return {"locations": shared.trance.layout(image, items)}


def aircraft_hud(image, state, vision, fuel):
    items = base.air_hud(image, state, vision, fuel)
    order = state["world"]["units"][JET]["order_code"]
    readout = shared.research.glyph(image, vision.vision, "orders",
                                  (8, 723, 129, 737), shared.hud.GREEN_TEXT, "map-unit-pane")
    if order == 1 and readout["label"] == "SENTN/BOARD":
        readout["label"] = "SENTRY/BOARD"
    if readout["label"] != ("SENTRY/BOARD" if order == 1 else "NO ORDERS"):
        raise VisionError(f"Original Carrier relocation aircraft orders differ: {readout['label']}")
    items.append(readout)
    if order == 1:
        items.append(shared.research.glyph(image, vision.vision, "orders-continuation",
                                          (8, 737, 129, 752), shared.hud.GREEN_TEXT, "map-unit-pane"))
    return {"locations": shared.trance.layout(image, items)}


def ship_hud(image, state, vision, cargo):
    items = base.surface(image, state, vision)
    actor = state["world"]["units"][SHIP]
    expected = [
        ("ship-name", (8, 634, 136, 653), actor["prototype_name"].upper()),
        ("ship-stats", (8, 653, 136, 668), None),
        ("ship-rank", (8, 667, 112, 682), "GREEN"),
        ("ship-home", (8, 681, 113, 696), "GAIA'S LANDING"),
        ("ship-moves", (8, 695, 118, 709), f"MOVES: {3 - actor['movement_spent'] // 3}"),
        ("orders", (8, 723, 129, 737), "NO ORDERS"),
    ]
    green = shared.hud.GREEN_TEXT
    ocr = vision.vision
    for identity, area, label in expected:
        reading = shared.research.glyph(image, ocr, identity, area, green, "map-unit-pane")
        if label is not None and reading["label"] != label:
            raise VisionError(f"Original Carrier relocation HUD expected {label}, read {reading['label']}")
        items.append(reading)
    cargo_box = (8, 709, 113, 724)
    cargo_label = text(image, cargo_box, green, ocr)
    if cargo_label != f"CARGO: {cargo}/2":
        raise VisionError(f"Original Carrier relocation cargo differs: {cargo_label}")
    items.append(element("cargo", "text", cargo_label, bounds(image, cargo_box, {green}), "glyph-pixels",
                         "map-unit-pane"))
    for identity, area, label, compact in (
        ("tile-terrain", (143, 621, 239, 637), "OCEAN SHELF", False),
        ("tile-depth", (143, 637, 239, 652), None, False),
        ("tile-coordinates", (180, 673, 241, 698), f"({actor['x']},{actor['y']})", True),
    ):
        reading = text(image, area, green, ocr, compact=compact)
        if label is not None and reading != label:
            raise VisionError(f"Original Carrier relocation tile expected {label}, read {reading}")
        items.append(element(identity, "text", reading, bounds(image, area, {green}), "glyph-pixels",
                             "map-tile-pane"))
    return {"locations": shared.trance.layout(image, items)}


def activation(image, state, vision, prototype, focus):
    paint = aircraft_hud(image, state, vision, "19/20")["locations"]["elements"]
    ocr, skin = vision.vision, shared.SPECIAL
    dialog = skin.dialog_outline(image, (190, 286, 834, 477))
    title = shared.research.glyph(image, ocr, "activate-title", (398, 304, 632, 333), skin.BLUE, "activate-dialog")
    if title["label"] != "SELECT UNIT TO ACTIVATE":
        raise VisionError("Original Carrier relocation stack activation is absent")
    paint.extend((
        element("activate-dialog", "dialog", title["label"], dialog, "painted-outline"), title,
        element("activate-list", "list", "Units at sea", bounds(image, (205, 334, 817, 431), {skin.OUTLINE}),
                "painted-frame", "activate-dialog"),
    ))
    ship_name = "GREEN CARRIER TRANSPORT" if prototype == CARRIER else "GREEN TRANSPORT FOIL"
    for index, expected in enumerate(("GREEN GUN NEEDLEJET", ship_name)):
        y = 343 + index * 40
        identity = f"activate-{index}"
        label = shared.research.glyph(image, ocr, identity + "-name", (264, y + 7, 599, y + 32),
                                     (120, 164, 212), identity)
        active = sum(image.getpixel((x, y + 1)) == (116, 192, 160) for x in range(208, 264)) >= 45
        icon = shared.spatial.measure_bounds(image, (211, y + 1, 260, y + 38),
                                             lambda px: px not in {(0, 0, 0), (13, 18, 15), (116, 192, 160)})
        if label["label"] != expected or active != (index == focus):
            raise VisionError(f"Original Carrier relocation activation focus differs: {label['label']}")
        left, top, right, bottom = label["bounds"]
        paint.extend((element(identity, "option", label["label"],
                              [min(icon[0], left), min(icon[1], top), max(icon[2], right), max(icon[3], bottom)],
                              "visible-element-union", "activate-list", selected=active),
                      element(identity + "-icon", "image", label["label"], icon, "painted-pixels", identity),
                      label))
        if active:
            paint.append(element("activate-focus", "selection-highlight", label["label"],
                                 bounds(image, (208, y, 264, y + 40), {(116, 192, 160)}),
                                 "painted-highlight", identity))
    for item in skin.buttons(image, ocr, (
        ("ok", (208, 437, 511, 465), (332, 440, 382, 458)),
        ("cancel", (511, 437, 815, 465), (617, 440, 710, 458)),
    )):
        paint.append(dict(item, parent="activate-dialog") if item["role"] == "button" else item)
    return {"locations": shared.trance.layout(image, paint)}


def map_menu(image, state, vision, menu, cargo, submenu):
    items = ship_hud(image, state, vision, cargo)["locations"]["elements"]
    controls = full_menu.action_elements(image, menu, submenu)
    if submenu:
        commands = [item for item in shared.amphib.cargo.observe_menu(image, menu) if "unload" in item["id"]]
        element_ids = {item["id"] for item in commands}
        if element_ids != {"command-unload", "command-unload-glyphs", "command-unload-shortcut"}:
            raise VisionError("Original Carrier relocation menu does not expose the expected Unload row")
        unload, = (item for item in controls if item["role"] == "option" and item["label"] == "UNLOAD TRANSPORT")
        replaced = unload["id"]
        controls = [item for item in controls if item["id"] != replaced and item.get("parent") != replaced]
        controls.extend(commands)
    items.extend(controls)
    return {"locations": shared.trance.layout(image, items)}


def unload_refusal(image, state, vision):
    paint = ship_hud(image, state, vision, 0)
    notice = shared.research.glyph(image, vision.vision, "unload-notice",
                                   (450, 523, 575, 542), (232, 212, 140), None)
    if notice["label"] != "NO UNITS TO UNLOAD.":
        raise VisionError(f"Original stock ship Unload notice differs: {notice['label']}")
    paint["locations"]["elements"].append(dict(notice, role="status"))
    return paint


def capture(args, case, directory):
    config = case["input"]
    fixture, prototype = config["fixture"], config["ship_prototype"]
    carrier = prototype == CARRIER
    if tuple(config["destination_tile"]) != DESTINATION:
        raise ProtocolError("Original Carrier relocation must use the declared Ocean Shelf tile")
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original Carrier relocation needs at least 4 GiB of disposable scratch")
    with ExitStack() as close:
        observer = shared.original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = shared.pods.ColonyVision()
        close.callback(vision.vision.close)
        menu = shared.amphib.cargo.menus.glyphs.IngameMenuVision()
        close.callback(menu.vision.close)
        driver = shared.original.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = base.source_fixture(driver.work / "game", fixture)
        shared.original.setup(driver, observer, vision, directory, fixture["reference_rng_seed"])
        opening = base.native(driver)
        coast = shared.amphib.coast.coast_state(driver, opening["world"])
        workshop, designs = base.author(driver, vision, directory, config["workshop_controls"])
        driver.click(295, 524)
        shared.pointer.move(driver, [20, 20])
        shared.original.stable(driver, vision, directory / "done.png", 20, 1)
        if shared.clean.full_world(driver) != opening["world"] or shared.trance.design_state(driver, False)[0] != designs:
            raise ProtocolError("Original Carrier relocation changed the map or lost its Workshop design")
        shared.original.timing.hold_units(driver)
        world = deepcopy(opening["world"])
        world["units"][0]["order_code"] = 2
        shared.original.stable(driver, vision, directory / "held.png", 20, 1)
        if shared.clean.full_world(driver) != world:
            raise ProtocolError("Original Carrier relocation opening Scout did not hold")
        shared.keys.raw_key(driver, "ctrl+k")
        warnings = [vision.wait(driver, lambda im: shared.editor_warning(im, vision, 0),
                                directory / "editor-warning.png", 20)]
        driver.click(229, 373)
        shared.pointer.move(driver, [20, 20])
        warnings.append(vision.wait(driver, lambda im: shared.editor_warning(im, vision, 1),
                                    directory / "editor-warning-yes.png", 20))
        driver.click(510, 402)
        ship, world = base.place_actor(driver, vision, directory, "place-ship", world, prototype, SHIP)
        jet, world = base.place_actor(driver, vision, directory, "place-jet", world, base.AIRCRAFT, JET)
        driver.click(24, 538)
        shared.keys.raw_key(driver, "ctrl+k")
        shared.pointer.move(driver, [20, 20])
        trace = []

        def point(phase, paint, selection, link=-1):
            def observe_geometry(image, state):
                camera, chosen, _ = camera_reader.camera_and_selection(driver, state["world"])
                if chosen != state["selection"] or list(image.size) != SIZE:
                    raise VisionError("Original Carrier relocation viewport or selection has not settled")
                tile_read = shared.tiles.tiles_at_checkpoint(driver, state["world"]["map"])
                tiles = [dict(zip(tile_read["tile_columns"], row, strict=True))
                         for row in tile_read["tiles"] if tuple(row[1:3]) in (HOME, WATER, DESTINATION)]
                if any(tile["contour"] != 50 for tile in tiles if (tile["x"], tile["y"]) != HOME):
                    raise ProtocolError("Original Carrier relocation left the measured Ocean Shelf fixture")
                return {**paint(image, state), "viewport_size": SIZE, "camera_fields": camera, "tiles": tiles,
                        "ship_viewport_point": projection.pixel_for(
                            [state["world"]["units"][SHIP][key] for key in ("x", "y")], camera),
                        "aircraft_viewport_point": projection.pixel_for(
                            [state["world"]["units"][JET][key] for key in ("x", "y")], camera)}

            row = base.observe(driver, vision, directory, phase, 1, observe_geometry, world)
            if (row["editor"] != {"active": False, "used": True}
                    or row["energy"] != opening["energy"] or row["selection"] != selection
                    or row["boarding_words"] != {str(SHIP): -1, str(JET): link}):
                raise ProtocolError(f"Original Carrier relocation guard differs at {phase}")
            trace.append(row)
            (directory / "relocation-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
            return row

        point("both-at-home", lambda im, st: neutral_hud(im, st, vision), [0, JET])
        driver.click(*config["ship_selection"])
        shared.pointer.move(driver, [20, 20])
        point("select-ship", lambda im, st: base.ship_hud(im, st, vision, prototype, False), [1, SHIP])
        shared.keys.raw_key(driver, config["sea_move"])
        world["units"][SHIP].update(x=WATER[0], y=WATER[1], movement_spent=3)
        point("ship-at-sea", lambda im, st: base.ship_hud(im, st, vision, prototype, True), [1, SHIP])
        shared.keys.raw_key(driver, "h")
        world["units"][SHIP]["order_code"] = 2
        point("select-aircraft", lambda im, st: {"locations": shared.trance.layout(
            im, base.air_hud(im, st, vision, "20/20"))}, [1, JET])
        shared.keys.raw_key(driver, config["sea_move"])
        world["units"][JET].update(x=WATER[0], y=WATER[1], movement_spent=3)
        point("aircraft-over-ship", lambda im, st: aircraft_hud(im, st, vision, "19/20"), [1, JET])
        driver.click(60, 539)
        driver.click(27, 427)
        action = point("aircraft-action-menu", lambda im, st: base.action_layout(im, st, vision, menu), [1, JET])
        click_item(driver, action, "command-board")
        world["units"][JET]["order_code"] = int(carrier)
        before_activation = [0, -1] if carrier else [1, JET]
        point("sentry-attempt", lambda im, st: aircraft_hud(im, st, vision, "19/20"), before_activation)

        driver.click(*config["water_preview"])
        shared.pointer.move(driver, [20, 20])
        stack = point("stack-open", lambda im, st: activation(im, st, vision, prototype, 0), before_activation)
        click_item(driver, stack, "activate-1-icon")
        world["units"][SHIP]["order_code"] = 0
        stack = point("ship-focused", lambda im, st: activation(im, st, vision, prototype, 1), before_activation)
        click_item(driver, stack, "ok")
        link, cargo = (SHIP, 1) if carrier else (-1, 0)
        point("ship-activated", lambda im, st: ship_hud(im, st, vision, cargo), [1, SHIP], link)
        shared.keys.raw_key(driver, config["ship_relocation"])
        world["units"][SHIP].update(x=DESTINATION[0], y=DESTINATION[1], movement_spent=6)
        if carrier:
            world["units"][JET].update(x=DESTINATION[0], y=DESTINATION[1])
        point("ship-moved-east", lambda im, st: ship_hud(im, st, vision, cargo), [1, SHIP], link)
        driver.click(60, 539)
        root_menu = point("ship-main-menu", lambda im, st: map_menu(im, st, vision, menu, cargo, False),
                          [1, SHIP], link)
        header, = (item for item in root_menu["locations"]["elements"] if item["id"] == "map-menu-header-4")
        left, top, right, bottom = header["bounds"]
        driver.click((left + right) // 2, (top + bottom) // 2)
        ship_menu = point("ship-action-menu", lambda im, st: map_menu(im, st, vision, menu, cargo, True),
                          [1, SHIP], link)
        unload, = (item for item in ship_menu["locations"]["elements"] if item["id"] == "command-unload")
        if unload["tone"] != "light":
            raise ProtocolError(f"Original Carrier relocation is showing unexpected Unload tone: {unload['tone']}")
        shared.keys.raw_key(driver, "Escape")
        shared.pointer.move(driver, [20, 20])
        shared.keys.raw_key(driver, config["unload_shortcut"])
        if carrier:
            world["units"][JET]["order_code"] = 0
            point("unload-activated-aircraft", lambda im, st: aircraft_hud(im, st, vision, "19/20"), [1, JET], link)
            shared.keys.raw_key(driver, config["aircraft_departure"])
            world["units"][JET].update(x=WATER[0], y=WATER[1], movement_spent=6)
            point("aircraft-departure", lambda im, st: aircraft_hud(im, st, vision, "18/20"), [1, JET], link)
        else:
            point("unload-unavailable", lambda im, st: unload_refusal(im, st, vision), [1, SHIP], link)

        result = {"opening": opening, "coast": coast, "workshop": workshop, "designs": designs,
                  "editor_warnings": warnings, "placement": {"ship": ship, "aircraft": jet}, "trace": trace}
        metadata = dict(driver.metadata, **sources, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        receipt = {"case": case, "reference": metadata, "output": result}
        (directory / "completed-case.json").write_text(json.dumps(receipt, indent=2) + "\n")
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Undeclared original Carrier relocation request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    reference, results = None, []
    for case in request["cases"]:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError("Original Carrier relocation runtime differs between cases")
        reference = metadata
        results.append({"id": case["id"], "status": "ok", "output": output})
    if initial != fingerprint():
        raise ProtocolError("Original Carrier relocation inputs changed during capture")
    write_response(reference, results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop Carrier relocation trace failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
