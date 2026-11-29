#!/usr/bin/env python3
"""Observe consecutive original away years for an authored Workshop Copter."""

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
from ui import workshop_copter_recovery_original as recovery
from ui import workshop_copter_sortie_original as sortie
from ui.vision import VisionError


CASES = Path(__file__).with_name("cases") / "design-workshop-copter-endurance.json"
C = sortie.copter
START = sortie.START


AWAY_INCOME = {**recovery.REPAIRED_ENERGY, "1": 33}
FINAL_ENERGY = {"1": 34, "2": 11, "3": 15, "4": 97, "5": 11, "6": 15, "7": 15}
PHASES = {
    "request-second-away-year": (3, 1, 3, 30, sortie.AWAY_ENERGY),
    "focus-second-away-yes": (3, 1, 3, 30, sortie.AWAY_ENERGY),
    "settle-second-away-year": (4, 0, 6, 60, recovery.HOME_ENERGY),
    "request-third-away-year": (4, 1, 6, 60, recovery.HOME_ENERGY),
    "focus-third-away-yes": (4, 1, 6, 60, recovery.HOME_ENERGY),
    "settle-third-away-year": (5, 1, 9, 60, recovery.REPAIRED_ENERGY),
    "dismiss-away-research": (5, 0, 9, 90, AWAY_INCOME),
    "request-fourth-away-year": (5, 1, 9, 90, AWAY_INCOME),
    "focus-fourth-away-yes": (5, 1, 9, 90, AWAY_INCOME),
    "settle-fourth-away-year": (6, 0, None, None, FINAL_ENERGY),
}
HUD = "endurance-hud"
DAMAGE_INK = {30: sortie.YELLOW, 60: (255, 0, 0), 90: (255, 0, 0)}


def render(image, vision, step, state):
    if image.size != C.VIEWPORT:
        raise ProtocolError("Original Copter endurance requires the physical 1024×768 viewport")
    identity, screen, ocr = step["id"], step["screen"], vision.vision
    visible_damage = PHASES[identity][3]
    turn, energy = state["world"]["turn"], state["energy"]
    active = visible_damage is not None
    unit_pane = (7, 570, 137, 760)
    pane = sortie.element("selected-unit-pane", "panel", "Selected unit pane",
                          sortie.bounds(image, unit_pane, {(49, 78, 44)}),
                          "painted-frame", HUD, selected=active)
    items = [pane, dict(recovery.owner_balance(image, ocr, energy["1"]), parent=HUD)]
    items.extend(dict(row, parent=HUD) if row["id"] == "turn-button" else row
                 for row in sortie.refuel.painted_turn(image, ocr))
    fields = [
        ("world-city-name", (464, 232, 601, 247), (16, 228, 0), "GAIA'S LANDING"),
        ("mission-year", (784, 723, 901, 742), sortie.TEAL, f"MISSION YEAR {2100 + turn}"),
        ("tile-coordinates", (185, 678, 236, 696), sortie.GREEN, "(21,67)"),
    ]
    if screen in ("flight", "map-empty"):
        fields.append(("world-city-project", (450, 247, 616, 261), (16, 228, 0), "(TRAINED GUN COPTER)"))
    if active:
        fields.extend((
            ("unit-name", (12, 638, 133, 655), sortie.GREEN, "TRAINED GUN COPTER"),
            ("stats", (12, 654, 131, 669), sortie.GREEN, "(1-1-10, TRAINED)"),
            ("home-base", (12, 683, 132, 697), sortie.GREEN, "GAIA'S LANDING"),
            ("moves", (12, 697, 132, 710), sortie.GREEN, "MOVES: 10"),
            ("fuel-caption", (12, 711, 42, 723), sortie.GREEN, "FUEL:"),
            ("visible-fuel", (42, 711, 96, 723), sortie.LIME, "10/10"),
            ("orders", (12, 738, 103, 752), sortie.GREEN, "NO ORDERS"),
            ("damage-caption", (12, 724, 75, 737), sortie.GREEN, "DAMAGED:"),
        ))
        damage_color = DAMAGE_INK[visible_damage]
        damage = sortie.measured_text(image, ocr, "displayed-damage", (75, 724, 110, 737),
                                        damage_color, HUD, f"{visible_damage}%")
        items.append(dict(damage, rgb=list(damage_color)))
    else:
        active_ink = {sortie.GREEN, sortie.LIME, *DAMAGE_INK.values()}
        if any(color in active_ink for _, color in image.crop(unit_pane).getcolors()):
            raise VisionError("Original Copter loss has not cleared the active unit pane")

    items.extend(sortie.measured_text(image, ocr, key, box, ink, HUD, expected)
                 for key, box, ink, expected in fields)
    items = sortie.flight.geometry.grouped(items, "Measured Copter endurance HUD", HUD)
    readouts = {"active_unit_pane": active, "moves": 10 if active else None,
                "fuel": "10/10" if active else None, "painted_damage_percent": visible_damage,
                "painted_tile": [21, 67]}
    if screen == "turn-confirmation":
        dialog = sortie.refuel.confirmation(image, ocr)
        focus = [row["id"] for row in dialog if row.get("selected")]
        if focus != [step["focus"]]:
            raise VisionError("Original consecutive away-year turn focus differs")
        readouts["turn_focus"] = focus[0]
        items.extend(dialog)
    elif screen == "research":
        items.extend(recovery.upgrade.research_locations(image, ocr))
    return readouts, items


def verify_state(state, identity, baseline, trace):
    turn, modal, damage, _, energy = PHASES[identity]
    world, city = state["world"], state["human_base"]
    active = damage is not None
    selected = {"mode": 1, "unit_runtime_id": 7} if active else {"mode": 0, "unit_runtime_id": -1}
    candidates = [unit for unit in world["units"] if unit["runtime_id"] == 7 or unit["prototype_id"] == sortie.SLOT]
    expected_aircraft = [{**recovery.copter_actor(baseline["world"]), "damage": damage}] if active else []
    if (world["turn"], state["modal_state"], state["energy"], state["map_selection"], candidates) != (
        turn, modal, energy, selected, expected_aircraft,
    ):
        raise VisionError(f"Original Copter endurance native actor or treasury has not settled at {identity}")
    if (city["project_id"], city["raw_minerals"], state["queue_size"], state["design"], state["garrison"]) != (
        sortie.SLOT, turn - 1, 0, C.DESIGN, [0],
    ):
        raise VisionError(f"Original Copter endurance design, base or garrison differs at {identity}")
    home, away = state["tile_anchors"]
    if (home["xy"], home["base_present"], home["vehicle_present"],
        away["xy"], away["base_present"], away["vehicle_present"]) != (
        [19, 67], True, True, [21, 67], False, active,
    ):
        raise VisionError(f"Original Copter endurance tile guards differ at {identity}")
    prior = trace[-1] if trace else baseline
    if world["turn"] == prior["world"]["turn"]:
        expected_world = deepcopy(prior["world"])
        if identity == "dismiss-away-research":
            next(row for row in expected_world["players"] if row["id"] == 1)["research_target"] = 4
        if world != expected_world:
            raise VisionError(f"Original all-player state differs after same-year input {identity}")


def fingerprint():
    digest = sha256(recovery.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def observe(driver, vision, frame, step, baseline, trace, prototypes):
    previous, failure = None, None
    deadline = time.monotonic() + 38
    identity = step["id"]
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state, existing = sortie.native(driver)
            if existing != prototypes:
                raise ProtocolError("Original Copter endurance route changed unrelated design slots")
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
    raise ProtocolError(f"Original Copter endurance checkpoint {identity} did not settle: {failure}")


def capture(args, directory, spec):
    for path, expected in ((recovery.PRIOR, recovery.PRIOR_SHA), (sortie.PREFIX, sortie.PREFIX_SHA)):
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ProtocolError(f"Frozen original Copter prefix differs: {path.name}")
    prior = read_json(recovery.PRIOR)["observations"][0]["output"]
    input_spec = read_json(sortie.CASES)["cases"][0]["input"]
    fixture = spec["fixture"]
    if fixture != input_spec["fixture"] or prior["verified_prefix"] != input_spec["prefix"]:
        raise ProtocolError("Original Copter endurance requires the unchanged sortie fixture")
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
        world, designs = recovery.replay_authoring(driver, vision, directory, input_spec)
        baseline = recovery.replay_sortie(driver, vision, directory, input_spec, world, designs, prior["trace"])
        trace = []
        for step in spec["steps"]:
            identity, control = step["id"], step["input"]
            if "target" in step:
                C.check_input(trace[-1] if trace else baseline, step)
            C.COMPONENT.send_control(driver, control)
            point = observe(driver, vision, directory / f"{identity}.png", step, baseline, trace, designs)
            trace.append(point)
            (directory / "private-endurance-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **sources, gaian_composed_fixture=prepared,
                        authoring_observation_sha256=sortie.PREFIX_SHA, sortie_observation_sha256=recovery.PRIOR_SHA,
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
        raise ProtocolError("Expected the declared original Copter endurance case")
    original = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="copter-endurance-", dir=args.artifacts))
    print(f"Private original Copter endurance artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case["input"])
    if fingerprint() != original:
        raise ProtocolError("Original Copter endurance adapter changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=original),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
