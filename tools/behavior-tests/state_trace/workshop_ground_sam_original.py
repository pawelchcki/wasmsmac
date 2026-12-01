#!/usr/bin/env python3
"""Measure the original stock refusal and Infantry SAM air encounter."""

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
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_air_superiority_original as air
from state_trace import workshop_carrier_deck_original as carrier
from state_trace import workshop_deep_radar_original as camera_reader
from state_trace import workshop_repair_bay_original as repair
from ui import scout_patrol_locations_original as projection
from ui import spatial
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-ground-sam.json"
DOCUMENT = DIRECTORY / "design-workshop-ground-sam.md"
SIZE = [1024, 768]
HOME, TARGET = (19, 67), (20, 68)
STOCK, SAM, ATTACKER, DEFENDER = 2, 127, air.ATTACKER, air.DEFENDER
DESIGN = {"slot": SAM, "name": "SAM Scout Infantry", "chassis_id": 0, "weapon_id": 0, "armor_id": 0,
          "reactor_id": 1, "ability_flags": 32, "stored_cost": 1, "obsolete_for_player": False, "prototyped": True}
shared, battle, skin = air.shared, air.shared.battle, air.shared.SPECIAL


def fingerprint():
    digest = sha256((air.fingerprint() + repair.fingerprint()).encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT, Path(carrier.__file__),
                   Path(camera_reader.__file__), Path(projection.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def send(driver, control):
    if isinstance(control, str):
        shared.keys.raw_key(driver, control)
    else:
        driver.click(*control)
    shared.pointer.move(driver, [20, 20])


def author(driver, vision, directory, plan, opening):
    initial, _ = shared.trance.design_state(driver, False)
    trace = []
    committed = [*initial, DESIGN]
    for step in plan:
        phase, screen = step["id"], step["screen"]
        send(driver, step["control"])
        frame = directory / f"{phase}.png"

        def probe(source):
            image = source.convert("RGB")
            rows, draft = shared.trance.design_state(driver, True)
            recipe = (5 if phase == "open-workshop" else 0, 0, 0, 1)
            expected = dict(zip(shared.trance.COMPONENTS, recipe, strict=True),
                            slot=step["slot"], ability_flags=step["abilities"], custom_name="")
            if (draft != expected or rows != (committed if phase == "apply-sam" else initial)
                    or shared.clean.full_world(driver) != opening):
                raise VisionError("Original Ground SAM native draft, roster or world differs")
            if screen == "picker":
                items = shared.eligibility.ability_picker(image, vision.vision)
                options = [item for item in items if item["role"] == "option"]
                if ([item["label"] for item in options] != ["NO SPECIAL ABILITY", "AIR SUPERIORITY: ATTACKS AIR UNITS"]
                        or [item["row"] for item in options if item["selected"]] != [step["focus"]]):
                    raise VisionError("Original Ground SAM ability options or focus differ")
                render = None
            else:
                items, render = carrier.workshop_layout(driver, frame, image, vision)
                if phase != "open-workshop" and render["cost_minerals"] != 8:
                    raise VisionError("Original Ground SAM quoted a different infantry cost")
            return {"phase": phase, "draft": draft, "designs": rows, "render": render,
                    "locations": shared.trance.layout(image, items)}

        trace.append(vision.wait(driver, probe, frame, 28))
        (directory / "workshop-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
    return trace, committed


def map_items(image, state, vision, watched, battler=None):
    ocr, green = vision.vision, shared.hud.GREEN_TEXT
    items = carrier.surface(image, state, vision)
    coords = (180, 673, 241, 698)
    location = text(image, coords, green, ocr, compact=True)
    if location != f"({watched[0]},{watched[1]})":
        raise VisionError(f"Original Ground SAM viewed a different tile: {location}")
    items.append(element("tile-coordinates", "text", location, bounds(image, coords, {green}),
                         "glyph-pixels", "map-tile-pane"))
    terrain = (143, 635, 239, 652)
    items.append(shared.research.glyph(image, ocr, "tile-terrain", terrain, green, "map-tile-pane"))
    if battler is not None:
        for identity, area, expected in (
            ("unit-name", (8, 634, 136, 653), battler.upper()),
            ("unit-stats", (8, 653, 133, 668), None),
            ("unit-rank", (8, 667, 129, 682), "GREEN"),
            ("home-base", (8, 681, 129, 696), "GAIA'S LANDING"),
            ("unit-moves", (8, 696, 129, 710), "MOVES: 1"),
            ("unit-orders", (8, 709, 129, 725), "NO ORDERS"),
        ):
            reading = shared.research.glyph(image, ocr, identity, area, green, "map-unit-pane")
            if expected is not None and reading["label"] != expected:
                raise VisionError(f"Original Ground SAM expected {expected}, read {reading['label']}")
            items.append(reading)
        card, edge = (209, 706, 274, 756), shared.amphib.cargo.STACK_EDGE
        items.append(element("attacker-stack-card", "option", battler, bounds(image, card, {edge}),
                             "painted-outline", selected=True))
    return items


def encounter_cards(image, state, vision, after_battle):
    ocr = vision.vision
    items = []
    for identity, name, panel, portrait, ink, labels in (
        ("left-faction", "Gaia's Stepdaughters", (4, 569, 123, 763), (12, 578, 115, 697), battle.GAIAN,
         (("GAIA'S", (10, 694, 112, 712)), ("STEPDAUGHTERS", (10, 713, 112, 735)))),
        ("right-faction", "Human Hive", (125, 569, 244, 763), (133, 578, 237, 697), battle.BLUE,
         (("HUMAN HIVE", (130, 694, 241, 715)),)),
    ):
        items.append(element(identity, "panel", name, shared.hud.frame(image, panel, shared.hud.DARK_OUTLINE),
                             "painted-frame"))
        items.append(element(identity + "-portrait", "image", name,
                             shared.spatial.measure_bounds(image, portrait, lambda px: px not in battle.PANEL_INK),
                             "painted-pixels", identity))
        for index, (label, area) in enumerate(labels):
            glyph = shared.research.glyph(image, ocr, f"{identity}-line-{index}", area, ink, identity)
            if glyph["label"] != label:
                raise VisionError(f"Original Ground SAM faction label differs: {glyph['label']}")
            items.append(glyph)

    values = {}
    for identity, name, panel, sprite, ink, labels, x, stats, equipment, strength, power in (
        ("sam", DESIGN["name"], (263, 578, 512, 748), (303, 586, 375, 653), battle.GAIAN,
         (("SAM SCOUT", (277, 653, 383, 675)), ("INFANTRY", (277, 675, 383, 697))),
         386, "<1>-1-1", "HAND WEAPONS: 1", "1.75", "8" if after_battle else "10"),
        ("needlejet", "Hive Gun Needlejet", (512, 578, 762, 748), (545, 586, 623, 653), battle.BLUE,
         (("HIVE GUN", (527, 653, 633, 675)), ("NEEDLEJET", (527, 675, 633, 697))),
         633, "1-1-10", "NO ARMOR: 1", "0.87", "0" if after_battle else "10"),
    ):
        items.extend((
            element(identity, "panel", name, shared.hud.frame(image, panel, shared.hud.DARK_OUTLINE),
                    "painted-frame"),
            element(identity + "-sprite", "image", name,
                    shared.spatial.measure_bounds(image, sprite, lambda px: px not in battle.PANEL_INK),
                    "painted-pixels", identity),
        ))
        for index, (label, area) in enumerate(labels):
            glyph = shared.research.glyph(image, ocr, f"{identity}-name-{index}", area, ink, identity)
            if glyph["label"] != label:
                raise VisionError(f"Original Ground SAM combat label differs: {glyph['label']}")
            items.append(glyph)
        for key, y, expected in (("stats", 586, stats), ("equipment", 600, equipment), ("morale", 614, "GREEN: -12%")):
            area = (x, y, x + 124, y + 14)
            actual = text(image, area, battle.TEAL, ocr)
            if actual != expected:
                raise VisionError(f"Original Ground SAM expected {expected}, read {actual}")
            items.append(element(f"{identity}-{key}", "text", actual, bounds(image, area, {battle.TEAL}),
                                 "glyph-pixels", identity))
        values[identity] = {}
        for key, y, expect in (("strength", 628, strength), ("power", 642, power)):
            area = (x, y, x + 124, y + 14)
            palette = {battle.GOLD, (184, 192, 96)}
            inks = {color for _, color in image.crop(area).getcolors() or ()} & palette
            if len(inks) != 1:
                raise VisionError("Original Ground SAM battle value color differs")
            gold, = inks
            actual = text(image, area, gold, ocr, compact=True)
            if actual != expect:
                raise VisionError(f"Original Ground SAM {key} expected {expect}, read {actual}")
            values[identity][key] = actual
            items.append(element(f"{identity}-{key}", "text", f"{key.upper()}: {actual}",
                                 bounds(image, area, inks | {battle.TEAL}), "glyph-pixels", identity))
    return items, values


def odds(image, state, vision, focus):
    layout = shared.odds_dialog(vision, image)
    if layout["selected"] != focus or layout["odds"] != [14, 7] or state["battle_view"]["hud_mode"] != 10:
        raise VisionError("Original Ground SAM odds or focus differ")
    cards, values = encounter_cards(image, state, vision, False)
    return dict(layout, combat_values=values,
                locations=shared.trance.layout(image, layout["locations"]["elements"] + cards))


def promotion(image, state, vision):
    ocr = vision.vision
    blue = (92, 124, 188)
    items = [
        element("promotion", "dialog", "Security Chief", bounds(image, (168, 250, 856, 548), {spatial.FRAME_GREEN}),
                "visible-painted-outline"),
        element("promotion-illustration", "image", None, bounds(image, (175, 285, 381, 410), {(30, 53, 30)}),
                "painted-illustration-frame", "promotion"),
        element("ok", "button", "OK", bounds(image, (175, 417, 853, 451), spatial.CONTROL_FILL),
                "painted-control", "promotion"),
        element("ok-label", "text", "OK", bounds(image, (490, 422, 532, 442), {skin.BLACK}),
                "glyph-pixels", "ok"),
    ]
    for key, area, expected in (
        ("promotion-title", (399, 260, 621, 281), "SECURITY CHIEF"),
        ("promotion-line-1", (383, 288, 843, 311), "OUR SAM SCOUT INFANTRY UNIT HAS PERFORMED ADMIRABLY, AND HAS"),
        ("promotion-line-2", (383, 311, 843, 332), "NOW ACHIEVED DISCIPLINED STATUS."),
    ):
        label = shared.research.glyph(image, ocr, key, area, blue, "promotion")
        if label["label"] != expected:
            raise VisionError(f"Original Ground SAM promotion caption differs: {label['label']}")
        items.append(label)
    cards, values = encounter_cards(image, state, vision, True)
    items.extend(cards)
    zone = (522, 595, 624, 620)
    red = (196, 20, 20)
    destruction = text(image, zone, red, ocr, compact=True)
    if "DESTROYED" not in destruction:
        raise VisionError(f"Original Ground SAM did not show target destruction: {destruction}")
    items.append(element("destroyed", "status", "DESTROYED", bounds(image, zone, {red}),
                         "glyph-pixels", "needlejet"))
    return {"combat_values": values, "locations": shared.trance.layout(image, items)}


def observe(driver, vision, directory, fixture, phase, painter):
    frame = directory / f"{phase}.png"
    previous, diagnostic = None, None
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state = air.actor_state(driver, fixture)
            with vision.Image.open(frame) as source:
                paint = painter(source.convert("RGB"), state)
            if phase == "milestone":
                # This original milestone covers the battle HUD completely. Its hidden teardown varies.
                hidden = state.pop("battle_view")
                (directory / "milestone-background-hud.json").write_text(json.dumps(hidden, indent=2) + "\n")
            row = {"phase": phase, **state, **paint}
            if row == previous:
                return row
            previous = row
        except (VisionError, ProtocolError) as error:
            previous, diagnostic = None, error
        time.sleep(.25)
    raise VisionError(f"Original Ground SAM checkpoint {phase} did not settle: {diagnostic}")


def capture(args, case, directory):
    config, fixture = case["input"], case["input"]["fixture"]
    slot = config["attacker_prototype"]
    if slot not in (STOCK, SAM) or [tuple(fixture[field]) for field in ("home", "defender_tile")] != [HOME, TARGET]:
        raise ProtocolError("Original Ground SAM requires the declared aircraft encounter")
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original Ground SAM needs at least 4 GiB of disposable scratch")
    name = DESIGN["name"] if slot == SAM else "Scout Patrol"
    with ExitStack() as close:
        observer = shared.original.base.FactionVision()
        close.callback(observer.vision.close)
        vision = shared.pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = shared.original.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = air.source_fixture(driver.work / "game", fixture)
        shared.original.setup(driver, observer, vision, directory, fixture["reference_rng_seed"])
        opening = shared.clean.native(driver)
        workshop, designs = author(driver, vision, directory, config["workshop_steps"], opening["world"])
        send(driver, config["done"])
        shared.original.stable(driver, vision, directory / "workshop-done.png", 20, 1)
        if shared.clean.full_world(driver) != opening["world"] or shared.trance.design_state(driver, False)[0] != designs:
            raise ProtocolError("Original Ground SAM Workshop changed the map or lost its designs")
        shared.original.timing.hold_units(driver)
        held = deepcopy(opening["world"])
        held["units"][0]["order_code"] = 2
        shared.original.stable(driver, vision, directory / "opening-scout-held.png", 20, 1)
        if shared.clean.full_world(driver) != held:
            raise ProtocolError("Original Ground SAM opening Scout did not hold")
        send(driver, "ctrl+k")
        warnings = [vision.wait(driver, lambda im: shared.editor_warning(im, vision, 0),
                                directory / "editor-warning.png", 20)]
        send(driver, (229, 373))
        warnings.append(vision.wait(driver, lambda im: shared.editor_warning(im, vision, 1),
                                    directory / "editor-warning-focused.png", 20))
        send(driver, (510, 402))
        shared.original.stable(driver, vision, directory / "editor-on.png", 20, 1)
        if shared.clean.native(driver)["editor"] != {"active": True, "used": True}:
            raise ProtocolError("Original Ground SAM editor did not activate")
        placement, placed_world = repair.place_unit(driver, vision, directory, "place-attacker", held,
                                                    slot, name.upper(), ATTACKER)
        driver.click(24, 538)
        send(driver, "ctrl+k")
        shared.original.stable(driver, vision, directory / "editor-off.png", 20, 1)
        prefs = directory / "confirm-odds.png"
        shared.empath.preferences(driver, vision, prefs)
        with vision.Image.open(prefs) as source:
            preferences = shared.preference_layout(source, vision)
        if not any(item["role"] == "checkbox" and item["label"] == "CONFIRM ODDS BEFORE ATTACKING."
                   and item["selected"] for item in preferences["elements"]):
            raise ProtocolError("Original Ground SAM confirm-odds preference is absent")

        world = air.defender_at_air_tile(driver, placed_world, fixture, designs[0])
        shared.original.seed_control(driver, fixture["seed_before_encounter"])
        trace = []

        def point(phase, painter, selection, modal=0, attacker_id=ATTACKER):
            def render(image, state):
                if list(image.size) != SIZE:
                    raise ProtocolError("Original Ground SAM physical viewport differs")
                if state["world"] != world or state["modal"] != modal or state["selection"] != selection:
                    raise VisionError("Original Ground SAM actor, modal or selection differs")
                view, native_selection, _ = camera_reader.camera_and_selection(driver, state["world"])
                if native_selection != selection:
                    raise VisionError("Original Ground SAM camera selection has not settled")
                memory = shared.original.NativeMemory(driver)
                try:
                    address = shared.units.UNIT_TABLE + attacker_id * shared.units.UNIT_STRIDE + 36
                    morale = memory.read(memory.address(address), 1)[0]
                finally:
                    memory.close()
                return {**painter(image, state), "actor_morale": morale, "viewport_size": SIZE,
                        "camera_fields": view, "pixel_origin_xy": view[5:7],
                        "attacker_viewport_point": projection.pixel_for(HOME, view),
                        "target_viewport_point": projection.pixel_for(TARGET, view)}

            row = observe(driver, vision, directory, fixture, phase, render)
            if (row["editor"] != {"active": False, "used": True} or row["energy"] != opening["energy"]
                    or row["native_minerals"] != opening["native_minerals"] or row["selection"] != selection
                    or shared.trance.design_state(driver, False)[0] != designs):
                raise ProtocolError(f"Original Ground SAM native guard differs at {phase}")
            trace.append(row)
            (directory / "encounter-progress.json").write_text(json.dumps(trace, indent=2) + "\n")

        def map_view(image, state, watched, selected=None):
            return {"locations": shared.trance.layout(image, map_items(image, state, vision, watched, selected))}

        point("placed-and-guarded", lambda im, st: map_view(im, st, HOME, name), [0, ATTACKER])
        send(driver, config["inspect_key"])
        point("inspect-target-tile", lambda im, st: map_view(im, st, TARGET), [0, ATTACKER])
        send(driver, config["activate_key"])
        point("activate-infantry", lambda im, st: map_view(im, st, HOME, name), [1, ATTACKER])
        send(driver, config["attack_key"])

        if slot == STOCK:
            def is_refusal(phrase):
                return "AIR SUPERIORITY" in phrase and "MAY NOT ATTACK AIR UNITS IN FLIGHT" in phrase

            def refuse(image, state):
                if state["battle_view"]["hud_mode"]:
                    raise VisionError("Original stock infantry unexpectedly opened combat")
                notice = air.footer(image, vision, "airborne-refusal", is_refusal)["locations"]["elements"]
                return {"locations": shared.trance.layout(image, map_items(image, state, vision, HOME, name) + notice)}

            point("stock-refusal", refuse, [1, ATTACKER])
            vision.wait(driver, lambda im: air.no_footer(im, vision, "airborne-refusal", is_refusal),
                        directory / "refusal-clearing.png", 20)
            point("stock-refusal-cleared", lambda im, st: map_view(im, st, HOME, name), [1, ATTACKER])
        else:
            world["units"][ATTACKER]["movement_spent"] = 3
            point("odds-open", lambda im, st: odds(im, st, vision, 0), [1, ATTACKER], 1)
            send(driver, "Return")
            world["units"][ATTACKER]["movement_spent"] = 0
            point("cancel-attack", lambda im, st: map_view(im, st, HOME, name), [1, ATTACKER])
            send(driver, config["attack_key"])
            world["units"][ATTACKER]["movement_spent"] = 3
            point("odds-reopen", lambda im, st: odds(im, st, vision, 0), [1, ATTACKER], 1)
            send(driver, "Down")
            point("proceed-focused", lambda im, st: odds(im, st, vision, 1), [1, ATTACKER], 1)
            send(driver, "Return")
            world["units"][ATTACKER]["damage"] = 2
            world["units"][DEFENDER]["damage"] = 10
            point("aircraft-defeated-promotion", lambda im, st: promotion(im, st, vision), [1, ATTACKER], 1)
            send(driver, (510, 432))
            world["units"].pop(DEFENDER)
            for unit in world["units"]:
                if unit["runtime_id"] > DEFENDER:
                    unit["runtime_id"] -= 1
            survivor = ATTACKER - 1
            for phase in ("milestone", "gallery"):
                point(phase, lambda im, st: {"locations": shared.trance.milestone_layout(im, vision, phase)},
                      [1, survivor], 1, survivor)
                send(driver, (925, 759))
            point("resolved", lambda im, st: map_view(im, st, TARGET), [0, -1], 0, survivor)

        output = {"opening": opening, "workshop": workshop, "designs": designs, "placement": placement,
                  "editor_warnings": warnings, "odds_preferences": preferences, "trace": trace}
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
        raise ProtocolError("Undeclared original Ground SAM request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    reference, results = None, []
    for case in request["cases"]:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError("Original Ground SAM runtime differs between cases")
        reference = metadata
        results.append({"id": case["id"], "status": "ok", "output": output})
    if fingerprint() != initial:
        raise ProtocolError("Original Ground SAM sources changed during capture")
    write_response(reference, results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop Ground SAM trace failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
