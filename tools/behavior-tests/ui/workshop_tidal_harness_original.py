#!/usr/bin/env python3
"""Observe an authored original Sea Former build and use a Tidal Harness."""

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
from ui import workshop_sea_former_original as sea
from ui.vision import VisionError


CASES = Path(__file__).with_name("cases") / "design-workshop-tidal-harness.json"
PREFIX = CASES.parent.parent / "observations/smacx-gog-2.0-design-workshop-sea-former.json"
PREFIX_SHA = "b24ad37ba87e299cba9815b7ffadc12a57ef4393e183016946dc0ddffb239f9b"
PREFIX_END = "open-sea-terraform"
START = sea.START
COMMON = sea.common
NAVAL = sea.naval


WORK = {"start-tidal-harness": (2, 4), "tidal-year-2103": (4, 3), "tidal-year-2104": (6, 2),
        "tidal-research-2105": (6, 2)}
SHELF = (21, 67)
ADJACENT = {(20, 66), SHELF, (20, 68)}
TIDAL_ITEM = 0x40
BEFORE_TIDAL = 0x101002
AFTER_TIDAL = BEFORE_TIDAL | TIDAL_ITEM
FINAL_ENERGY = {"1": 47, "2": 11, "3": 15, "4": 97, "5": 11, "6": 15, "7": 15}


def drive(driver, step):
    sea.COAST.COMPONENT.send_control(driver, step["input"])
    if step["id"] == "tidal-research-2105":
        time.sleep(4)
    elif step["id"] in ("tidal-year-2103", "tidal-year-2104", "harvest-tidal-income"):
        time.sleep(2)


def sample_adjacency(state, tiles):
    columns = tiles["tile_columns"]
    fields = ("climate", "contour", "region", "visibility_mask", "territory_owner_slot",
              "occupant_slot", "items", "landmarks")
    sampled = []
    for row in tiles["tiles"]:
        xy = tuple(row[1:3])
        if xy in ADJACENT:
            sampled.append({"xy": list(xy), **{field: row[columns.index(field)] for field in fields}})
    if {tuple(tile["xy"]) for tile in sampled} != ADJACENT:
        raise ProtocolError("Original Tidal Harness is missing an actual local tile record")
    state["adjacent_shelf"] = sampled


def verify_state(state, step, preceding):
    name, year = step["id"], step["turn"]
    world, city = state["world"], state["human_base"]
    if (world["turn"], state["modal_state"], state["base_name"]) != (year, step["modal"], "Gaia's Landing"):
        raise VisionError("Original Tidal Harness screen or year has not settled")
    mask = 1 if name == "release-plain-shelf-worker" else 5 if name in (
        "assign-tidal-shelf-worker", "close-producing-city", "harvest-tidal-income") else 3
    if (city["worked_mask"], city["workers"], city["specialists"], city["doctor_codes"]) != (
        mask, int(mask != 1), int(mask == 1), [1] if mask == 1 else [],
    ):
        raise VisionError("Original Tidal Harness city worker selection differs")
    if (city["project_id"], city["raw_minerals"], state["design"], state["queue_size"], state["garrison"]) != (
        68, year - 1, sea.DESIGN, 0, [0],
    ):
        raise VisionError("Original Tidal Harness source project or stock differs")
    if year == 2:
        energy = {**COMMON.BIRTH_ENERGY, "1": 42}
    elif year == 3:
        energy = {**COMMON.AWAY_ENERGY, "1": 43}
    elif year == 4:
        energy = {**sea.recovery.HOME_ENERGY, "1": 44}
    elif year == 5:
        energy = {**sea.recovery.REPAIRED_ENERGY, "1": 44 if step["screen"] == "research" else 45}
    else:
        energy = FINAL_ENERGY
    if state["energy"] != energy:
        raise VisionError("Original Tidal Harness faction cash differs")
    worker, = [unit for unit in world["units"] if unit["runtime_id"] == 7]
    job = WORK.get(name)
    spent = 0 if step["screen"] in ("research", "map-ready") else 12
    if (worker["x"], worker["y"], worker["owner"], worker["home_base_id"], worker["prototype_id"],
        worker["work"], worker["order_code"], worker["movement_spent"], worker["damage"]) != (
        *SHELF, 1, 0, 68, job[0] if job else 0, 7 if job else 0, spent, 0,
    ):
        raise VisionError("Original Tidal Harness native Former work or location differs")
    selected = {"mode": 1, "unit_runtime_id": 7} if year == 6 else {"mode": 0, "unit_runtime_id": -1}
    if state["map_selection"] != selected:
        raise VisionError("Original Tidal Harness activation differs")
    for tile in state["adjacent_shelf"]:
        on_site = tuple(tile["xy"]) == SHELF
        expected_items = (BEFORE_TIDAL if job else AFTER_TIDAL) if on_site else 0x1000
        if (tile["climate"], tile["contour"], tile["region"], tile["territory_owner_slot"],
            tile["occupant_slot"], tile["items"]) != (72, 50, 65, 1, int(on_site), expected_items):
            raise VisionError("Original Tidal Harness shelf or observed improvement flags differ")
    if world["players"][0]["research_accumulated"] != (0 if year < 5 else 1 if year == 5 else 3):
        raise VisionError("Original Tidal Harness Gaian research receipt differs")
    if world["turn"] == preceding["world"]["turn"]:
        expected_world = deepcopy(preceding["world"])
        target = next(row for row in expected_world["units"] if row["runtime_id"] == 7)
        if name in ("start-tidal-harness", "finish-tidal-harness"):
            target.update(worker)
        if name == "finish-tidal-harness":
            next(row for row in expected_world["players"] if row["id"] == 1)["research_target"] = 0
        if name in ("release-plain-shelf-worker", "assign-tidal-shelf-worker"):
            next(row for row in expected_world["bases"] if row["owner"] == 1).update(
                {field: city[field] for field in ("worked_mask", "workers", "specialists", "doctor_codes")}
            )
        if world != expected_world:
            raise VisionError("Original Tidal Harness same-year input changed an unrelated world field")


def base_resources(image, ocr, stage):
    no_worker = stage == "release-plain-shelf-worker"
    tidal = stage == "assign-tidal-shelf-worker"
    rows = {"nutrients": (2 if no_worker else 3, 2), "minerals": (1, 0), "energy": (4 if tidal else 2, 0)}
    intake_colors = ((116, 156, 56), (144, 184, 228), (224, 156, 28))
    surplus_colors = ((184, 192, 96), (176, 212, 235), (232, 212, 140))
    elements = []
    readings = {}
    parent = "resources"
    for index, (key, (intake, use)) in enumerate(rows.items()):
        y = 330 + 21 * index
        net = intake - use
        readings[key] = {"intake": intake, "consumption": use, "net": net}
        for part, box, color, value in (
            ("label", (340, y, 437, y + 16), intake_colors[index], key.upper()),
            ("intake", (453, y, 510, y + 16), intake_colors[index], f"{intake:03}-{use:03}"),
            ("net", (710, y, 762, y + 16), surplus_colors[index], f"=+{net:03}"),
        ):
            elements.append(COMMON.measured_text(image, ocr, f"{key}-{part}", box, color, parent, value))
    allocation = {"economy": 2 if tidal else 1, "labs": 2 if tidal else 1}
    for key, area, ink in (("economy", (512, 441, 528, 460), (232, 212, 140)),
                           ("labs", (512, 462, 528, 481), (216, 224, 235))):
        elements.append(COMMON.measured_text(image, ocr, key + "-income", area, ink, parent, str(allocation[key])))
    return {"resources": readings, "allocation": allocation}, NAVAL.geometry.grouped(
        elements, "Measured Gaia's Landing resources and energy split", parent)


def city_paint(image, ocr, name):
    render, elements = base_resources(image, ocr, name)
    elements.extend(sea.C.workshop.city_layout(image, ocr))
    elements.extend(sea.painted_button(image, ocr, "city-ok", (526, 511, 771, 537)))
    for identity, area in (("resource-tab", (314, 296, 447, 321)), ("support-tab", (446, 296, 578, 321)),
                           ("psych-tab", (577, 296, 708, 321))):
        elements.extend(sea.painted_button(image, ocr, identity, area))
    panel_colors = {(49, 78, 44), (35, 59, 34)}
    elements.append(COMMON.element("city-resource-map", "panel", "Gaia's Landing resource map",
                    COMMON.bounds(image, (313, 93, 712, 298), panel_colors), "painted-frame"))
    tidal = name == "assign-tidal-shelf-worker"
    elements.append(COMMON.element("tidal-harness-control", "image", "Tidal Harness shelf tile",
                    COMMON.bounds(image, (587, 178, 643, 216),
                                  {(64, 76, 76), (56, 64, 64), (72, 88, 88), (80, 104, 104)}),
                    "painted-static-improvement", "city-resource-map", selected=tidal, map_xy=list(SHELF)))
    if name == "open-city-after-tidal":
        elements.append(COMMON.element("plain-worker", "image", "Plain shelf worker resource icon",
                        COMMON.bounds(image, (558, 158, 587, 185), {(116, 156, 56), (88, 140, 44)}),
                        "painted-resource-token", "city-resource-map", selected=True, map_xy=[20, 66]))
    if tidal:
        elements.append(COMMON.element("tidal-energy-token", "image", "Worked shelf energy token",
                        COMMON.bounds(image, (612, 184, 643, 215),
                                      {(224, 156, 28), (191, 103, 21), (161, 86, 15)}),
                        "painted-resource-token", "city-resource-map", selected=True, map_xy=list(SHELF)))
    return render, elements


def map_paint(image, vision, reader, step, state):
    name, screen, ocr = step["id"], step["screen"], vision.vision
    green, teal = COMMON.GREEN, COMMON.TEAL
    hud = "map-hud"
    elements = [dict(row, parent=hud) if row["id"] == "turn-button" else row
                for row in COMMON.refuel.painted_turn(image, ocr)]
    elements.append(dict(sea.recovery.owner_balance(image, ocr, state["energy"]["1"]), parent=hud))
    at_city = screen == "map-city-cursor"
    working = WORK.get(name)
    fields = [
        ("mission-year", (784, 725, 902, 742), teal, f"MISSION YEAR {2100 + step['turn']}"),
        ("tile-coordinates", (185, 678, 236, 696), green, "(19,67)" if at_city else "(21,67)"),
        ("pane-unit", (12, 638, 132, 653), green, "SCOUT PATROL" if at_city else "SEA FORMERS"),
    ]
    if screen != "research":
        fields.append(("world-city-name", (429, 328, 596, 343), NAVAL.MAP_NAME, "GAIA'S LANDING"))
    if not at_city:
        fields.extend((
            ("terrain", (144, 621, 238, 636), green, "OCEAN SHELF"),
            ("depth", (144, 635, 238, 651), green, "DEPTH: 488M"),
            ("home-base", (12, 668, 133, 682), green, "GAIA'S LANDING"),
        ))
    if working:
        fields.extend((
            ("order-first-line", (12, 696, 133, 710), green, "CONSTRUCT TIDAL"),
            ("order-second-line", (12, 710, 133, 723), green, "HARNESS"),
            ("work-turns", (12, 723, 133, 738), COMMON.YELLOW, f"TURNS TO GO: {working[1]}"),
        ))
    if screen in ("tidal-complete", "map-ready"):
        fields.append(("tidal-label", (144, 650, 238, 666), green, "TIDAL HARNESS"))
    if screen == "map-ready":
        fields.append(("moves", (12, 682, 132, 696), green, "MOVES: 4"))
    elements.extend(COMMON.measured_text(image, ocr, identifier, area, ink, hud, label)
                    for identifier, area, ink, label in fields)
    elements = NAVAL.geometry.grouped(elements, "Measured Tidal Harness map HUD", hud)
    if screen in ("work-menu", "research", "tidal-complete"):
        elements.extend(sea.menu_paint(image, reader, screen))
    if screen == "research":
        elements.extend(sea.recovery.upgrade.research_locations(image, ocr))
    return {"work_turns_remaining": working[1] if working else None,
            "shows_tidal_harness": screen in ("tidal-complete", "map-ready"),
            "movement_display": 4 if screen == "map-ready" else None}, elements


def render(image, vision, reader, step, state):
    if image.size != sea.C.VIEWPORT:
        raise ProtocolError("Original Tidal Harness requires the physical 1024×768 viewport")
    if step["screen"] == "city":
        return city_paint(image, vision.vision, step["id"])
    return map_paint(image, vision, reader, step, state)


def fingerprint():
    digest = sha256(sea.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def replay_prefix(driver, vision, reader, directory, prior_steps, frozen):
    trace, others = [], None
    for step in prior_steps:
        identity, control = step["id"], step["input"]
        if "target" in step:
            sea.C.check_input(trace[-1], step)
        if control == "hold":
            START.timing.hold_units(driver)
            NAVAL.PRODUCTION.opening.wait_turn_complete(driver, vision, directory / "held-scout.png")
        elif control == "turn2":
            NAVAL.PRODUCTION.opening.next_turn(driver, vision, directory, identity, 2)
        else:
            sea.COAST.COMPONENT.send_control(driver, control)
        if identity == sea.FUNDING_END:
            sea.COAST.COMPONENT.send_control(driver, ("move", 26, 32))
        point, other_designs, _ = sea.observe(driver, directory / f"prefix-{identity}.png", vision, reader,
                                              step, trace, others)
        if point != frozen[identity]:
            raise ProtocolError(f"Original frozen Sea Former prefix differs at {identity}")
        trace.append(point)
        if others is None:
            others = other_designs
        if identity == PREFIX_END:
            return trace, others
    raise ProtocolError("Original Tidal Harness requires the original Sea Former Terraform menu")


def observe(driver, path, vision, reader, step, preceding, designs):
    deadline = time.monotonic() + 37
    previous, diagnostic, state = None, None, None
    while time.monotonic() < deadline:
        driver.snapshot(path)
        try:
            state, existing, tiles = sea.actual_state(driver, step["screen"])
            if existing != designs:
                raise ProtocolError("Original Tidal Harness modified another committed design")
            sample_adjacency(state, tiles)
            verify_state(state, step, preceding)
            with vision.Image.open(path) as raw:
                image = raw.convert("RGB")
            readouts, elements = render(image, vision, reader, step, state)
            point = {"id": step["id"], "input": step["input"], "screen": step["screen"], "readouts": readouts,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements},
                     **state}
            if point == previous:
                return point
            previous = point
        except (VisionError, ValueError) as error:
            previous, diagnostic = None, error
        time.sleep(.25)
    if state is not None:
        path.with_suffix(".private-native.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f'Original Tidal Harness checkpoint {step["id"]} did not settle: {diagnostic}')


def capture(args, directory, spec):
    if sha256(PREFIX.read_bytes()).hexdigest() != PREFIX_SHA:
        raise ProtocolError("Accepted original Sea Former observation bytes differ")
    accepted = read_json(PREFIX)["observations"][0]["output"]["trace"]
    frozen = {point["id"]: point for point in accepted}
    route = read_json(sea.CASES)["cases"][0]["input"]
    if spec["fixture"] != route["fixture"]:
        raise ProtocolError("Original Tidal Harness requires the unchanged coastal Sea Former fixture")
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = sea.menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        sources = sea.prepare(driver, spec["fixture"])
        START.setup(driver, observer, vision, directory, spec["fixture"]["seed"])
        prefix, designs = replay_prefix(driver, vision, reader, directory, route["steps"], frozen)
        trace = []
        for step in spec["steps"]:
            identity, control = step["id"], step["input"]
            previous = trace[-1] if trace else prefix[-1]
            if "target" in step:
                sea.C.check_input(previous, step)
            drive(driver, step)
            point = observe(driver, directory / f"{identity}.png", vision, reader, step, previous, designs)
            trace.append(point)
            (directory / "private-tidal-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **sources, prefix_observation_sha256=PREFIX_SHA,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"verified_prefix": [point["id"] for point in prefix], "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Tidal Harness case")
    fingerprint_before = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="tidal-harness-", dir=args.artifacts))
    print(f"Private original Tidal Harness artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, result = capture(args, directory, case["input"])
    if fingerprint() != fingerprint_before:
        raise ProtocolError("Original Tidal Harness source changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint_before),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
