#!/usr/bin/env python3
"""Measure genuine same-year aircraft movement exhaustion and automatic home orders."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_fuel_nanocells_original as base
from ui import scout_patrol_locations_original as projection
from ui import spatial
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-nanocell-sortie-limit.json"
DOCUMENT = DIRECTORY / "design-workshop-nanocell-sortie-limit.md"
HOME, AWAY, FAR = base.HOME, base.AWAY, (23, 67)
SIZE = [1024, 768]
JET = base.AIRCRAFT
ORIGINAL, shared, skin = base.ORIGINAL, base.shared, base.ORIGINAL.SPECIAL


def fingerprint():
    digest = sha256(base.fingerprint().encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT, Path(projection.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def measure_fuel(image, vision, offset, expected, exhausted):
    box = (42, 709 + offset, 113, 726 + offset)
    color = (255, 0, 0) if exhausted else (0, 255, 0)
    rect = bounds(image, box, {color})
    _, top, _, _ = rect
    if any(image.getpixel((x, top + y)) != color for x, y in ((60, 0), (59, 3), (58, 8))):
        raise VisionError("Original sortie fuel lacks the measured slash glyph")
    try:
        display = text(image, box, color, vision.vision, compact=True)
    except VisionError:
        display = None
    if display != expected:
        left = "".join(text(image, (start, box[1], end, box[3]), color, vision.vision, compact=True)
                       for start, end in ((42, 51), (51, 58)))
        right = text(image, (61, box[1], 113, box[3]), color, vision.vision, compact=True)
        display = f"{left}/{right}"
    if display != expected:
        raise VisionError(f"Original sortie fuel expected {expected}, read {display}")
    return element("visible-fuel", "text", display, rect, "glyph-pixels", "map-unit-pane", rgb=list(color))


def hud(image, state, vision, mode, amount, budget, watched):
    original_rows = base.MEASURED.surface(image, state, vision)
    actor = state["world"]["units"][JET]
    authored = actor["prototype_id"] == base.AUTHORED
    offset = 14 if authored else 0
    green = ORIGINAL.hud.GREEN_TEXT
    ocr = vision.vision
    items = list(original_rows)
    items.append(shared.label(image, vision, "tile-coordinates", (180, 673, 241, 698), green,
                              "map-tile-pane", f"({watched[0]},{watched[1]})", compact=True))
    items.append(shared.label(image, vision, "tile-terrain", (138, 634, 243, 653), green,
                              "map-tile-pane", "FLAT & ARID"))
    if mode == "unselected":
        if watched == HOME:
            text_rows = (
                ("viewed-unit", (8, 634, 132, 653), "SCOUT PATROL"),
                ("viewed-unit-stats", (8, 654, 133, 668), "(1-1-1)"),
                ("viewed-unit-morale", (8, 668, 132, 682), "VERY GREEN (+)"),
                ("viewed-unit-home", (8, 683, 131, 697), "INDEPENDENT"),
                ("viewed-unit-moves", (8, 696, 123, 710), "MOVES: 1"),
                ("viewed-unit-order", (8, 709, 129, 725), "HOLD"),
            )
            items.extend(shared.label(image, vision, identity, scope, green, "map-unit-pane", label)
                         for identity, scope, label in text_rows)
        else:
            palette = {color for _, color in image.crop((11, 580, 131, 750)).getcolors() or ()}
            if green in palette or (255, 0, 0) in palette or (0, 255, 0) in palette:
                raise VisionError("Original sortie pane at the empty corridor tile differs")
        return items
    fields = [
        ("unit-name", (8, 634, 136, 653), "NANOCELL GUN" if authored else "GUN NEEDLEJET"),
        ("unit-stats", (8, 654 + offset, 134, 669 + offset), "(1-1-12, NANOCELL)" if authored else "(1-1-10)"),
        ("unit-morale", (8, 668 + offset, 121, 682 + offset), "GREEN"),
        ("home-base", (8, 683 + offset, 121, 697 + offset), "GAIA'S LANDING"),
    ]
    if authored:
        fields.append(("unit-name-continuation", (8, 654, 136, 669), "NEEDLEJET"))
    if mode == "fly":
        fields.append(("unit-moves", (8, 696 + offset, 121, 710 + offset),
                       f"MOVES: {budget - actor['movement_spent'] // 3}"))
        fields.append(("fuel-caption", (8, 709 + offset, 41, 726 + offset), "FUEL:"))
    else:
        red = (255, 0, 0)
        items.extend((
            shared.label(image, vision, "already-moved", (8, 696 + offset, 128, 710 + offset), red,
                         "map-unit-pane", "ALREADY MOVED"),
            shared.label(image, vision, "fuel-caption", (8, 709 + offset, 41, 726 + offset), red,
                         "map-unit-pane", "FUEL:"),
        ))
    if mode == "auto-order":
        fields.append(("order-first", (8, 725 + offset, 133, 738 + offset), "MOVE TO GAIA'S"))
        if not authored:
            fields.append(("order-continuation", (8, 739, 133, 753), "LANDING (19, 67)"))
    else:
        fields.append(("order", (8, 725 + offset, 125, 738 + offset), "NO ORDERS"))
    items.extend(shared.label(image, vision, key, box, green, "map-unit-pane", label)
                 for key, box, label in fields)
    items.append(measure_fuel(image, vision, offset, amount, mode != "fly"))
    edge = ORIGINAL.amphib.cargo.STACK_EDGE
    card = 209 if watched == HOME else 143
    hits = [image.getpixel((x, 707)) == edge for x in range(card, card + 65)]
    if all(hits):
        items.append(element("selected-aircraft-card", "option", actor["prototype_name"],
                             bounds(image, (card, 706, card + 65, 756), {edge}),
                             "painted-outline", selected=True))
    return items


def orders_dialog(image, state, vision, focus):
    actor = state["world"]["units"][JET]
    ocr = vision.vision
    title_id = "orders-dialog"
    title = "OPERATIONS DIRECTOR"
    items = [
        element(title_id, "dialog", title, bounds(image, (149, 250, 873, 552), {spatial.FRAME_GREEN}),
                "painted-frame", clipped=True),
        element("orders-heading", "panel", title, bounds(image, (176, 258, 848, 285), {skin.OUTLINE}),
                "painted-frame", title_id),
        shared.label(image, vision, "orders-title", (420, 261, 601, 280), skin.BLUE, "orders-heading", title),
        element("orders-body", "panel", "Unit orders", bounds(image, (175, 285, 846, 338), {skin.OUTLINE}),
                "painted-frame", title_id),
        shared.label(image, vision, "ordered-unit", (182, 290, 692, 309), skin.BLUE, "orders-body",
                     "UNIT TYPE: " + actor["prototype_name"].upper()),
        shared.label(image, vision, "given-order", (182, 310, 690, 329), skin.BLUE, "orders-body"),
    ]
    order = items[-1]
    normalised = order["label"].replace("’", "'")
    if normalised.endswith("}"):
        normalised = normalised[:-1] + ")"
    if normalised != "ORDERS: MOVE TO GAIA'S LANDING (19, 67)":
        raise VisionError(f"Original sortie automatic order differs: {order['label']}")
    order["label"] = normalised
    for i, (identity, caption, ink_right) in enumerate((
        ("never-mind", "NEVER MIND.", 276),
        ("cancel-orders", "CANCEL ORDERS.", 288),
        ("always-cancel", "ALWAYS CANCEL ORDERS WHEN I CLICK ON A UNIT.", 496),
    )):
        top = 340 + i * 22
        active = image.getpixel((700, top + 8)) in {(120, 164, 212), (104, 140, 196)}
        if active != (i == focus):
            raise VisionError("Original sortie order dialog paints another focus")
        items.append(element(identity, "option", caption,
                             bounds(image, (181, top, 840, top + 21), spatial.CONTROL_FILL),
                             "painted-control", title_id, selected=active))
        reading = shared.label(image, vision, identity + "-label", (183, top + 2, ink_right, top + 19),
                               skin.BLACK, identity)
        label = reading["label"].replace("WHEN | CLICK", "WHEN I CLICK")
        if label != caption:
            raise VisionError(f"Original sortie dialog expects {caption}, read {label}")
        items.append(dict(reading, label=label))
    items.extend(dict(row, parent=title_id) if row["role"] == "button" else row for row in skin.buttons(image, ocr, (
        ("ok", (181, 413, 841, 437), (489, 416, 531, 433)),
    )))
    return items


def capture(args, case, directory):
    config, fixture = case["input"], case["input"]["fixture"]
    prototype = config["aircraft_prototype"]
    if (prototype not in (base.STOCK, base.AUTHORED)
            or tuple(tuple(xy) for xy in fixture["route"]) != (HOME, AWAY)
            or tuple(tuple(xy) for xy in config["corridor"]) != (AWAY, FAR)):
        raise ProtocolError("Original sortie requires its declared aircraft and dry-land corridor")
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original sortie needs at least 4 GiB of disposable scratch")
    budget = 12 if prototype == base.AUTHORED else 10
    tank = 2 * budget
    with ExitStack() as close:
        observer = ORIGINAL.original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = ORIGINAL.pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = shared.combat.CaptureDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = base.source_fixture(driver.work / "game", fixture["gaian_added_technologies"])
        ORIGINAL.original.setup(driver, observer, vision, directory, fixture["reference_rng_seed"])
        opening = base.native(driver)
        workshop, designs = base.author(driver, vision, directory, config["workshop_controls"])
        shared.send(driver, (295, 524))
        ORIGINAL.original.stable(driver, vision, directory / "workshop-done.png", 20, 1)
        if (ORIGINAL.clean.full_world(driver) != opening["world"]
                or ORIGINAL.trance.design_state(driver, False)[0] != designs):
            raise ProtocolError("Original sortie Workshop Done altered the map or lost its design")
        ORIGINAL.original.timing.hold_units(driver)
        held = deepcopy(opening["world"])
        held["units"][0]["order_code"] = 2
        ORIGINAL.original.stable(driver, vision, directory / "opening-scout-held.png", 20, 1)
        if ORIGINAL.clean.full_world(driver) != held:
            raise ProtocolError("Original sortie could not put the opening Scout on Hold")
        shared.send(driver, "ctrl+k")
        warnings = [vision.wait(driver, lambda im: ORIGINAL.editor_warning(im, vision, 0),
                                directory / "editor-warning.png", 20)]
        shared.send(driver, (229, 373))
        warnings.append(vision.wait(driver, lambda im: ORIGINAL.editor_warning(im, vision, 1),
                                    directory / "editor-warning-focused.png", 20))
        shared.send(driver, (510, 402))
        ORIGINAL.original.stable(driver, vision, directory / "editor-on.png", 20, 1)
        if ORIGINAL.clean.native(driver)["editor"] != {"active": True, "used": True}:
            raise ProtocolError("Original sortie Scenario Editor is not enabled")
        name = base.NAME if prototype == base.AUTHORED else "Gun Needlejet"
        placement, placed_world = base.repair.place_unit(driver, vision, directory, "aircraft", held, prototype,
                                                         name.upper(), JET)
        world = deepcopy(placed_world)
        shared.send(driver, (24, 538))
        shared.send(driver, "ctrl+k")
        ORIGINAL.original.stable(driver, vision, directory / "editor-off.png", 20, 1)
        shared.send(driver, (241, 724))
        trace = []

        def point(phase, mode, amount, watched, selected, focus=None):
            def guard(state):
                return (state["editor"] == {"active": False, "used": True} and state["selection"] == selected
                        and state["modal"] == int(focus is not None) and state["world"] == world
                        and all(state[key] == opening[key] for key in ("energy", "native_minerals")))

            def painter(image, state):
                if list(image.size) != SIZE:
                    raise ProtocolError("Original sortie physical viewport differs")
                actor = state["world"]["units"][JET]
                view = state["camera"]
                terrain = ORIGINAL.tiles.tiles_at_checkpoint(driver, state["world"]["map"])
                tiles = [dict(zip(terrain["tile_columns"], row, strict=True))
                         for row in terrain["tiles"] if tuple(row[1:3]) in (HOME, AWAY, FAR)]
                if len(tiles) != 3 or any(tile["contour"] < 60 for tile in tiles):
                    raise ProtocolError("Original sortie corridor is no longer dry land")
                items = hud(image, state, vision, mode, amount, budget, watched)
                if focus is not None:
                    items.extend(orders_dialog(image, state, vision, focus))
                if phase == "denied-after-cancel":
                    items.append(dict(shared.label(image, vision, "movement-refusal", (391, 523, 642, 542),
                                                   (232, 212, 140), None,
                                                   "THAT UNIT HAS ALREADY MOVED THIS TURN."), role="status"))
                return {"viewport_size": SIZE, "pixel_origin_xy": view[5:7], "tiles": tiles,
                        "aircraft_viewport_point": projection.pixel_for([actor["x"], actor["y"]], view),
                        "viewed_tile_viewport_point": projection.pixel_for(watched, view),
                        "locations": ORIGINAL.trance.layout(image, items)}

            row = base.observe(driver, vision, directory, phase, guard, painter)
            if ORIGINAL.trance.design_state(driver, False)[0] != designs:
                raise ProtocolError("Original sortie changed an unrelated committed design")
            trace.append(row)
            (directory / "sortie-progress.json").write_text(json.dumps(trace, indent=2) + "\n")

        point("at-home", "fly", f"{tank}/{tank}", HOME, [1, JET])
        for number, control in enumerate(config["movement"], 1):
            shared.send(driver, control)
            if number <= budget:
                at = AWAY if number % 2 else FAR
                world["units"][JET].update(x=at[0], y=at[1], movement_spent=number * 3)
                if number == budget:
                    world["units"][JET].update(order_code=24, work=1)
            if number < budget:
                at = AWAY if number % 2 else FAR
                point(f"flight-{number:02d}", "fly", f"{tank-number}/{tank}", at, [1, JET])
            else:
                watched = AWAY if (number - budget) % 2 == 0 else HOME
                point(f"flight-{number:02d}", "unselected", None, watched, [0, -1])

        phases = ("inspect-home-order", "keep-home-order", "reopen-home-order", "focus-cancel-order",
                  "cancel-home-order", "denied-after-cancel")
        focus = (0, None, 0, 1, None, None)
        for phase, control, choice in zip(phases, config["inspect_sequence"], focus, strict=True):
            if control is None:
                shared.send(driver, tuple(trace[-1]["aircraft_viewport_point"]))
            else:
                shared.send(driver, control)
            cancelled = phase in ("cancel-home-order", "denied-after-cancel")
            if cancelled:
                world["units"][JET]["order_code"] = 0
            point(phase, "spent" if cancelled else "auto-order", f"{budget}/{tank}", FAR,
                  [1, JET] if phase == "cancel-home-order" else [0, -1], choice)
        output = {"opening": opening, "designs": designs, "workshop": workshop,
                  "editor_warnings": warnings, "placement": placement, "trace": trace}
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
        raise ProtocolError("Undeclared original sortie limit request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    reference, results = None, []
    for case in request["cases"]:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError("Original sortie runtime differs between cases")
        reference = metadata
        results.append({"id": case["id"], "status": "ok", "output": output})
    if fingerprint() != initial:
        raise ProtocolError("Original sortie recorder inputs changed during capture")
    write_response(reference, results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop sortie limit failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
