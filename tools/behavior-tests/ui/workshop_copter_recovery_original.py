#!/usr/bin/env python3
"""Observe original home-base recovery of the damaged Workshop-authored Copter."""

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
from ui import spatial
from ui import workshop_copter_sortie_original as sortie
from ui import workshop_queued_upgrade_original as upgrade
from ui.vision import VisionError


CASES = Path(__file__).with_name("cases") / "design-workshop-copter-recovery.json"
PRIOR = CASES.parent.parent / "observations/smacx-gog-2.0-design-workshop-copter-sortie.json"
PRIOR_SHA = "32f8eebc571c7ab16e3869203d00b71ba61709e9794166cadf7e152bcd3a43eb"
C = sortie.copter
START = sortie.START


HOME_ENERGY = {"1": 32, "2": 11, "3": 13, "4": 101, "5": 11, "6": 13, "7": 13}
REPAIRED_ENERGY = {"1": 32, "2": 11, "3": 14, "4": 98, "5": 11, "6": 14, "7": 14}
EXPECTED = {
    "return-home": (3, 0, 19, 30, 3, sortie.AWAY_ENERGY),
    "settle-first-home-year": (4, 0, 19, 0, 3, HOME_ENERGY),
    "request-still-home-year": (4, 1, 19, 0, 3, HOME_ENERGY),
    "focus-still-home-yes": (4, 1, 19, 0, 3, HOME_ENERGY),
    "settle-still-home-year": (5, 1, 19, 0, 0, REPAIRED_ENERGY),
    "dismiss-research-priorities": (5, 0, 19, 0, 0, {**REPAIRED_ENERGY, "1": 33}),
    "redeploy-repaired-copter": (5, 0, 21, 3, 0, {**REPAIRED_ENERGY, "1": 33}),
}


def owner_balance(image, ocr, energy):
    box = (784, 742, 901, 758)
    label = sortie.text(image, box, sortie.TEAL, ocr, compact=True)
    if label not in (f"ENERGY:{energy}", f"ENEROY:{energy}"):
        raise VisionError(f"Original recovery energy paint differs: {label}")
    return sortie.element("energy-display", "text", f"ENERGY: {energy}", sortie.bounds(image, box, {sortie.TEAL}),
                          "glyph-pixels", "recovery-hud")


def render(image, vision, step, state):
    if image.size != C.VIEWPORT:
        raise ProtocolError("Original Copter recovery requires the physical 1024×768 viewport")
    identity, screen, ocr = step["id"], step["screen"], vision.vision
    active = screen != "landed"
    visible_damage = 30 if active and identity not in ("dismiss-research-priorities", "redeploy-repaired-copter") else None
    moves = (9 if identity == "redeploy-repaired-copter" else 10) if active else None
    fuel = f"{moves}/10" if active else None
    painted_tile = (19, 67) if active and moves == 10 else (21, 67)
    unit_frame = (7, 570, 137, 760)
    turn = state["world"]["turn"]
    items = [
        sortie.element("selected-unit-pane", "panel", "Selected unit pane", sortie.bounds(image, unit_frame,
                        {(49, 78, 44)}), "painted-frame", "recovery-hud", selected=active),
        owner_balance(image, ocr, state["energy"]["1"]),
        *[dict(row, parent="recovery-hud") if row["id"] == "turn-button" else row
          for row in sortie.refuel.painted_turn(image, ocr)],
    ]
    lines = [
        ("world-city-name", (464, 232, 601, 247), (16, 228, 0), "GAIA'S LANDING"),
        ("mission-year", (784, 723, 901, 742), sortie.TEAL, f"MISSION YEAR {2100 + turn}"),
        ("tile-coordinates", (185, 678, 236, 696), sortie.GREEN, f"({painted_tile[0]},{painted_tile[1]})"),
    ]
    if screen in ("landed", "selected"):
        lines.append(("world-city-project", (450, 247, 616, 261), (16, 228, 0), "(TRAINED GUN COPTER)"))
    if active:
        lines.extend((
            ("unit-name", (12, 638, 133, 655), sortie.GREEN, "TRAINED GUN COPTER"),
            ("stats", (12, 654, 131, 669), sortie.GREEN, "(1-1-10, TRAINED)"),
            ("home-base", (12, 683, 132, 697), sortie.GREEN, "GAIA'S LANDING"),
            ("moves", (12, 697, 132, 710), sortie.GREEN, f"MOVES: {moves}"),
            ("fuel-caption", (12, 711, 42, 723), sortie.GREEN, "FUEL:"),
            ("visible-fuel", (42, 711, 96, 723), sortie.LIME, fuel),
            ("orders", (12, 738, 103, 752) if visible_damage else (12, 724, 103, 737), sortie.GREEN, "NO ORDERS"),
        ))
    elif any(color in (sortie.GREEN, sortie.LIME, sortie.YELLOW) for _, color in image.crop(unit_frame).getcolors()):
        raise VisionError("Original landing did not clear the painted selected-unit pane")
    if visible_damage:
        lines.extend((
            ("damage-caption", (12, 724, 75, 737), sortie.GREEN, "DAMAGED:"),
            ("displayed-damage", (75, 724, 110, 737), sortie.YELLOW, "30%"),
        ))
    elif any(color == sortie.YELLOW for _, color in image.crop((12, 724, 110, 737)).getcolors()):
        raise VisionError("Original recovered Copter still paints a yellow damage value")
    items.extend(sortie.measured_text(image, ocr, key, area, color, "recovery-hud", wanted)
                 for key, area, color, wanted in lines)
    items = sortie.flight.geometry.grouped(items, "Measured Copter recovery HUD", "recovery-hud")
    readouts = {"active_unit_pane": active, "moves": moves, "fuel": fuel,
                "painted_damage_percent": visible_damage, "painted_tile": list(painted_tile)}
    if screen == "turn-confirmation":
        dialog = sortie.refuel.confirmation(image, ocr)
        focus = [row["id"] for row in dialog if row.get("selected")]
        if focus != [step["focus"]]:
            raise VisionError("Original parked-year turn confirmation focus differs")
        readouts["turn_focus"] = focus[0]
        items.extend(dialog)
    elif screen == "research":
        items.extend(upgrade.research_locations(image, ocr))
    return readouts, items


def copter_actor(world):
    actor, = (row for row in world["units"] if row["runtime_id"] == 7)
    return actor


def verify_state(state, identity, baseline, trace):
    turn, modal, x, spent, damage, energy = EXPECTED[identity]
    world, city = state["world"], state["human_base"]
    landed = identity == "return-home"
    selected = {"mode": 0, "unit_runtime_id": -1} if landed else {"mode": 1, "unit_runtime_id": 7}
    expected_actor = {**copter_actor(baseline["world"]), "x": x, "movement_spent": spent, "damage": damage}
    if (world["turn"], state["modal_state"], state["energy"], state["map_selection"], copter_actor(world)) != (
        turn, modal, energy, selected, expected_actor,
    ):
        raise VisionError(f"Original Copter recovery native actor or treasury has not settled at {identity}")
    if (city["project_id"], city["raw_minerals"], state["queue_size"], state["design"], state["garrison"]) != (
        sortie.SLOT, turn - 1, 0, C.DESIGN, [0, 7] if x == 19 else [0],
    ):
        raise VisionError(f"Original Copter recovery design, base or garrison differs at {identity}")
    tile, outside = state["tile_anchors"]
    if (tile["xy"], tile["base_present"], tile["vehicle_present"],
        outside["xy"], outside["base_present"], outside["vehicle_present"]) != (
        [19, 67], True, True, [21, 67], False, x == 21,
    ):
        raise VisionError(f"Original Copter recovery tile guards differ at {identity}")

    prior = trace[-1] if trace else baseline
    if world["turn"] == prior["world"]["turn"]:
        expected_world = deepcopy(prior["world"])
        copter_actor(expected_world).update(expected_actor)
        if identity == "dismiss-research-priorities":
            next(row for row in expected_world["players"] if row["id"] == 1)["research_target"] = 4
        if world != expected_world:
            raise VisionError(f"Original all-player state differs after same-year input {identity}")


def observe(driver, vision, frame, step, baseline, trace, prototypes):
    previous, failure = None, None
    deadline = time.monotonic() + 38
    identity = step["id"]
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state, existing = sortie.native(driver)
            if existing != prototypes:
                raise ProtocolError("Original Copter recovery changed unrelated design slots")
            verify_state(state, identity, baseline, trace)
            with vision.Image.open(frame) as raw:
                image = raw.convert("RGB")
            readouts, elements = render(image, vision, step, state)
            point = {"id": identity, "input": step["input"], "screen": step["screen"], "readouts": readouts,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements},
                     **state}
            if previous == point:
                return point
            previous = point
        except (VisionError, ValueError) as error:
            previous, failure = None, error
        time.sleep(.25)
    raise ProtocolError(f"Original Copter recovery checkpoint {identity} did not settle: {failure}")


def fingerprint():
    digest = sha256(sortie.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, PRIOR, Path(upgrade.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def replay_authoring(driver, vision, directory, spec):
    accepted = read_json(sortie.PREFIX)["observations"][0]["output"]
    frozen = {point["id"]: point for point in accepted["trace"]}
    route = {step["id"]: step for step in read_json(C.CASES)["cases"][0]["input"]["steps"]}
    previous = None
    for identity in spec["prefix"]:
        step = route[identity]
        expected = frozen[identity]
        if previous is not None:
            C.check_input(previous, step)
        C.COMPONENT.send_control(driver, step["input"])
        if step["view"] == "workshop":
            C.COMPONENT.send_control(driver, ("move", 26, 32))
        previous, designs = C.observe(driver, directory / f"authored-{identity}.png", vision, step,
                                      expected["design"] is not None, expected["queue"]["current"] == sortie.SLOT,
                                      expected["world"], accepted["initial_prototypes"])
        if previous != expected:
            raise ProtocolError(f"Original Copter authoring prefix differs at {identity}")
    return previous["world"], designs


def replay_sortie(driver, vision, directory, input_spec, world, designs, prior):
    trace = []
    for index, (step, expected) in enumerate(zip(input_spec["steps"], prior, strict=True)):
        identity, control = step["id"], step["input"]
        if "target" in step:
            C.check_input(trace[-1], step)
        if control == "hold-units":
            START.timing.hold_units(driver)
            sortie.flight.PRODUCTION.opening.wait_turn_complete(driver, vision, directory / f"sortie-{identity}-ready.png")
        elif control == "turn-to-my2102":
            sortie.flight.PRODUCTION.opening.next_turn(driver, vision, directory, f"sortie-{identity}", 2)
        else:
            C.COMPONENT.send_control(driver, control)
        if identity == "pay-copter-hurry":
            C.COMPONENT.send_control(driver, ("move", 26, 32))
        point = sortie.observe(driver, vision, directory / f"sortie-{identity}.png", step, index, trace, world, designs)
        if point != expected:
            raise ProtocolError(f"Original prior Copter sortie differs at {identity}")
        trace.append(point)
    return trace[-1]


def capture(args, directory, spec):
    if sha256(PRIOR.read_bytes()).hexdigest() != PRIOR_SHA:
        raise ProtocolError("Frozen original Copter sortie fingerprint differs")
    if sha256(sortie.PREFIX.read_bytes()).hexdigest() != sortie.PREFIX_SHA:
        raise ProtocolError("Frozen original Copter authoring fingerprint differs")
    prior = read_json(PRIOR)["observations"][0]["output"]
    input_spec = read_json(sortie.CASES)["cases"][0]["input"]
    fixture = spec["fixture"]
    if fixture != input_spec["fixture"] or prior["verified_prefix"] != input_spec["prefix"]:
        raise ProtocolError("Original Copter recovery requires the unchanged declared sortie fixture")
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        sources = sortie.hurry.social.prepare_game(driver, "ecology")
        prepared = C.prepare_source(driver, fixture["added_starting_technologies"])
        START.setup(driver, observer, vision, directory, fixture["seed"])
        world, designs = replay_authoring(driver, vision, directory, input_spec)
        baseline = replay_sortie(driver, vision, directory, input_spec, world, designs, prior["trace"])
        trace = []
        for step in spec["steps"]:
            identity, control = step["id"], step["input"]
            if "target" in step:
                C.check_input(trace[-1] if trace else baseline, step)
            C.COMPONENT.send_control(driver, control)
            point = observe(driver, vision, directory / f"{identity}.png", step, baseline, trace, designs)
            trace.append(point)
            (directory / "private-recovery-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **sources, gaian_composed_fixture=prepared,
                        authoring_observation_sha256=sortie.PREFIX_SHA, sortie_observation_sha256=PRIOR_SHA,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"verified_authoring": prior["verified_prefix"],
                      "verified_sortie": [point["id"] for point in prior["trace"]], "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Copter recovery case")
    original = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="copter-recovery-", dir=args.artifacts))
    print(f"Private original Copter recovery artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case["input"])
    if fingerprint() != original:
        raise ProtocolError("Original Copter recovery adapter changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=original),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
