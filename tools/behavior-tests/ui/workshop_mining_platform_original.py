#!/usr/bin/env python3
"""Observe original Mining Platform construction on the worked Tidal shelf."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import spatial
from ui import workshop_tidal_harness_original as tide
from ui.vision import VisionError


CASES = Path(__file__).with_name("cases") / "design-workshop-mining-platform.json"
TIDAL_PREFIX = CASES.parent.parent / "observations/smacx-gog-2.0-design-workshop-tidal-harness.json"
TIDAL_SHA = "38d0b095f024ce4d70f031d96a6d212d4398e3245c19a23657f9ebcd11695209"
SEA = tide.sea
START = tide.START
NAVAL = tide.NAVAL
COMMON = tide.COMMON


READY = {"open-platform-menu", "open-platform-terraform", "select-mining-platform", "cancel-mining-replacement",
         "reopen-platform-terraform", "reopen-mining-replacement", "focus-mining-continue", "collect-platform-income"}
WORK = {
    "confirm-mining-work": (2, 8), "mine-year-2107": (4, 7), "mine-year-2108": (6, 6),
    "mine-year-2109": (6, 6), "accept-biogenetics": (6, 6), "confirm-post-biogenetics-priority": (6, 6),
    "back-from-biogenetics": (6, 6), "close-mine-monument": (8, 5), "mine-year-2110-after-research": (10, 4),
    "mine-year-2111": (12, 3), "mine-year-2112": (14, 2), "mine-year-2113": (14, 2),
}
COMPLETED = {"accept-social-psych", "open-city-after-platform", "close-platform-city", "collect-platform-income"}
ENERGY_BY_YEAR = {
    6: (47, 11, 15, 97, 11, 15, 15), 7: (49, 11, 16, 97, 11, 16, 16),
    8: (51, 11, 17, 72, 11, 17, 17), 9: (53, 11, 18, 75, 11, 18, 18),
    10: (55, 11, 19, 77, 11, 19, 19), 11: (57, 11, 20, 79, 11, 20, 20),
    12: (59, 11, 21, 81, 11, 21, 18), 13: (61, 11, 22, 83, 11, 22, 18),
    14: (62, 11, 23, 85, 11, 23, 18),
}
RESUME_2109 = {"confirm-post-biogenetics-priority", "back-from-biogenetics", "close-mine-monument"}
RESEARCH_ART = {
    "mine-year-2109": ("BIOGENETICS", (173, 196, 192), ("RECYCLING TANKS", "THE HUMAN GENOME PROJECT"),
                       ("SECRETS OF THE HUMAN BRAIN", "GENE SPLICING")),
    "mine-year-2113": ("SOCIAL PSYCH", (232, 212, 140), ("RECREATION COMMONS",),
                       ("DOCTRINE: LOYALTY", "ETHICAL CALCULUS", "SECRETS OF THE HUMAN BRAIN")),
}
SPECIAL = SEA.SPECIAL


def drive(driver, step):
    SEA.COAST.COMPONENT.send_control(driver, step["input"])
    if step["id"] in ("mine-year-2109", "mine-year-2113"):
        time.sleep(4)
    elif step["id"].startswith("mine-year-") or step["id"] in ("close-mine-monument", "collect-platform-income"):
        time.sleep(2)


def verify_state(state, step, previous):
    name, year, screen = step["id"], step["turn"], step["screen"]
    world, city = state["world"], state["human_base"]
    if (world["turn"], state["modal_state"], state["base_name"]) != (year, step["modal"], "Gaia's Landing"):
        raise VisionError("Original Mining Platform year or modal has not settled")
    minerals = 14 if year == 14 else year - 1
    if (city["worked_mask"], city["workers"], city["project_id"], city["raw_minerals"], state["design"],
        state["queue_size"], state["garrison"]) != (5, 1, 68, minerals, SEA.DESIGN, 0, [0]):
        raise VisionError("Original Mining Platform changed the source workshop design or active worked tile")
    energy = {str(i): value for i, value in enumerate(ENERGY_BY_YEAR[year], 1)}
    if screen in ("breakthrough", "priorities", "monument", "gallery"):
        energy["1"] -= 2
    if state["energy"] != energy:
        raise VisionError("Original Mining Platform all-faction energy differs")

    working = WORK.get(name)
    spent = 0 if name in READY or (working and step["modal"]) else 12
    unit, = (u for u in world["units"] if u["runtime_id"] == 7)
    if (unit["x"], unit["y"], unit["prototype_id"], unit["home_base_id"], unit["owner"], unit["work"],
        unit["order_code"], unit["movement_spent"], unit["damage"]) != (
        21, 67, 68, 0, 1, working[0] if working else 0, 6 if working else 0, spent, 0,
    ):
        raise VisionError("Original Mining Platform actor work, movement or location differs")
    selected = name in READY
    if state["map_selection"] != {"mode": int(selected), "unit_runtime_id": 7 if selected else -1}:
        raise VisionError("Original Mining Platform active actor differs")

    for tile in state["adjacent_shelf"]:
        site = tile["xy"] == [21, 67]
        items = (0x101012 if name in COMPLETED else 0x101042) if site else 0x1000
        if (tile["contour"], tile["climate"], tile["region"], tile["occupant_slot"],
            tile["territory_owner_slot"], tile["items"]) != (50, 72, 65, int(site), 1, items):
            raise VisionError("Original Mining Platform site still has different terrain or improvement bits")
    if world["turn"] == previous["world"]["turn"]:
        expected = deepcopy(previous["world"])
        next(u for u in expected["units"] if u["runtime_id"] == 7).update(unit)
        player = next(p for p in expected["players"] if p["id"] == 1)
        if name in RESUME_2109:
            player["research_target"] = 4
        if name == "close-mine-monument":
            player["research_accumulated"] = 0
        if name == "accept-social-psych":
            player.update(research_target=48, research_accumulated=0)
        if world != expected:
            raise VisionError("Original Mining Platform same-year input changed another world field")


def replace_paint(image, ocr, continue_focused):
    blue = SPECIAL.BLUE
    records = [
        COMMON.element("replacement", "dialog", "Planetary Ecologist",
                       COMMON.bounds(image, (262, 251, 761, 546), {spatial.FRAME_GREEN}), "painted-outline"),
        COMMON.element("replacement-heading", "panel", "Heading",
                       COMMON.bounds(image, (263, 256, 759, 286), {SPECIAL.OUTLINE}), "painted-frame", "replacement"),
        COMMON.measured_text(image, ocr, "warning-title", (411, 263, 614, 281), blue,
                             "replacement-heading", "PLANETARY ECOLOGIST"),
        COMMON.element("warning-body", "panel", "Replacement text",
                       COMMON.bounds(image, (265, 284, 757, 336), {SPECIAL.OUTLINE}), "painted-frame", "replacement"),
        COMMON.measured_text(image, ocr, "warning-first-line", (269, 290, 750, 310), blue, "warning-body",
                             "A PREVIOUS TERRAIN ENHANCEMENT (TIDAL HARNESS) WILL BE REPLACED BY"),
        COMMON.measured_text(image, ocr, "warning-second-line", (269, 310, 750, 330), blue, "warning-body",
                             "THIS OPERATION. DO YOU WISH TO CONTINUE?"),
    ]
    for i, (key, label) in enumerate((("cancel-replace", "CANCEL ACTION."), ("continue-replace", "CONTINUE."))):
        top = 340 + i * 22
        selected = image.getpixel((700, top + 8)) in COMMON.refuel.ACTIVATED
        if selected != (i == int(continue_focused)):
            raise VisionError("Original replacement dialog focus differs")
        ink = COMMON.measured_text(image, ocr, key + "-label", (273, top + 2, 419, top + 19),
                                    SPECIAL.BLACK, key, label)
        records.extend((COMMON.element(key, "option", label, COMMON.bounds(image, (270, top, 750, top + 21),
                        spatial.CONTROL_FILL), "painted-control", "replacement", selected=selected), ink))
    records.extend(SEA.painted_button(image, ocr, "replacement-ok", (270, 389, 750, 415), "replacement"))
    return records


def breakthrough_paint(image, ocr, name):
    technology, color, facilities, technologies = RESEARCH_ART[name]
    blue = SEA.C.workshop.BLUE
    elements = [
        COMMON.element("breakthrough", "dialog", "Breakthrough",
                       COMMON.bounds(image, (240, 87, 785, 682), {(73, 108, 61)}), "painted-frame"),
        COMMON.measured_text(image, ocr, "breakthrough-caption", (314, 100, 711, 123), blue, "breakthrough",
                             "OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!"),
        COMMON.measured_text(image, ocr, "breakthrough-technology", (367, 129, 664, 174), color,
                             "breakthrough", technology),
        COMMON.element("technology-emblem", "image", technology,
                       COMMON.bounds(image, (406, 176, 616, 339), {color}),
                       "painted-illustration-pixels", "breakthrough"),
    ]
    panels = (
        ("base-facilities", "BASE FACILITIES", (251, 344, 511, 445), (275, 346, 493, 366)),
        ("technologies", "TECHNOLOGIES", (512, 344, 773, 445), (541, 346, 740, 366)),
        ("unit-advances", "UNIT ADVANCES", (251, 446, 511, 548), (278, 447, 494, 468)),
        ("miscellaneous", "MISCELLANEOUS", (512, 446, 773, 548), (539, 447, 746, 468)),
    )
    for key, caption, area, title in panels:
        elements.extend((COMMON.element(key, "panel", caption, COMMON.bounds(image, area, SEA.C.NESTED.FRAME),
                        "painted-frame", "breakthrough"),
                         COMMON.measured_text(image, ocr, key + "-label", title, blue, key, caption)))
    for key, names, left in (("base-facilities", facilities, 251), ("technologies", technologies, 512)):
        for i, title in enumerate(names):
            y = 371 + 17 * i
            elements.append(COMMON.measured_text(image, ocr, f"{key}-link-{i}", (left, y, left + 249, y + 15),
                                                  blue, key, title))
    for key, area in (("quote-audio", (707, 600, 740, 638)), ("datalinks", (741, 600, 770, 638))):
        elements.append(COMMON.element(key, "button", key.replace("-", " ").title(),
                        COMMON.bounds(image, area, {(53, 61, 115), (164, 176, 232)}),
                        "painted-control", "breakthrough"))
    elements.extend(SEA.painted_button(image, ocr, "breakthrough-ok", (250, 647, 775, 674), "breakthrough"))
    return {"technology": technology}, elements


def city_paint(image, ocr):
    elements = SEA.C.workshop.city_layout(image, ocr)
    elements.extend(SEA.painted_button(image, ocr, "city-ok", (526, 511, 771, 537)))
    for key, area in (("resource-tab", (314, 296, 447, 321)), ("support-tab", (446, 296, 578, 321)),
                      ("psych-tab", (577, 296, 708, 321))):
        elements.extend(SEA.painted_button(image, ocr, key, area))
    parent = "city-resources"
    readings, resources = {}, []
    for i, (name, intake, used, left, right) in enumerate((
        ("nutrients", 3, 2, (116, 156, 56), (184, 192, 96)),
        ("minerals", 2, 0, (144, 184, 228), (176, 212, 235)),
        ("energy", 2, 0, (224, 156, 28), (232, 212, 140)),
    )):
        y = 330 + 21 * i
        net = intake - used
        readings[name] = dict(intake=intake, consumption=used, net=net)
        resources.extend(COMMON.measured_text(image, ocr, f"{name}-{key}", area, ink, parent, label)
                         for key, area, ink, label in (
                             ("label", (340, y, 437, y + 16), left, name.upper()),
                             ("intake", (453, y, 510, y + 16), left, f"{intake:03}-{used:03}"),
                             ("net", (710, y, 762, y + 16), right, f"=+{net:03}"),
                         ))
    elements.extend(NAVAL.geometry.grouped(resources, "Measured Gaia City resource totals", parent))
    elements.append(COMMON.element("worked-platform-token", "image", "Worked shelf mineral token",
                    COMMON.bounds(image, (616, 184, 645, 216),
                                  {(144, 184, 228), (68, 133, 145), (176, 212, 235)}),
                    "painted-resource-token", None, selected=True, map_xy=[21, 67]))
    turns = COMMON.measured_text(image, ocr, "project-turns", (28, 724, 113, 744), (68, 100, 160), None, "TURNS: 14")
    elements.append(turns)
    return {"resources": readings, "project_turns": 14}, elements


def map_paint(image, vision, reader, step, state):
    name, screen, ocr = step["id"], step["screen"], vision.vision
    hud = "map-hud"
    elements = [dict(row, parent=hud) if row["id"] == "turn-button" else row
                for row in COMMON.refuel.painted_turn(image, ocr)]
    elements.append(dict(SEA.recovery.owner_balance(image, ocr, state["energy"]["1"]), parent=hud))
    right = screen != "map-city-cursor"
    work = WORK.get(name)
    green = COMMON.GREEN
    fields = [
        ("mission-year", (784, 725, 902, 742), COMMON.TEAL, f"MISSION YEAR {2100 + step['turn']}"),
        ("tile-coordinates", (185, 678, 236, 696), green, "(21,67)" if right else "(19,67)"),
        ("pane-unit", (12, 638, 132, 653), green, "SEA FORMERS" if right else "SCOUT PATROL"),
    ]
    if right:
        fields.extend((
            ("terrain", (144, 621, 238, 636), green, "OCEAN SHELF"),
            ("depth", (144, 635, 238, 651), green, "DEPTH: 488M"),
            ("current-improvement", (144, 650, 239, 666), green,
             "MINING PLATFORM" if name in COMPLETED else "TIDAL HARNESS"),
        ))
    if work:
        fields.extend((
            ("mining-order-first", (12, 696, 133, 710), green, "CONSTRUCT MINING"),
            ("mining-order-second", (12, 710, 133, 723), green, "PLATFORM"),
            ("work-turns-label", (12, 723, 100, 738), COMMON.YELLOW, "TURNS TO GO:"),
            ("work-turns", (102, 723, 133, 738), COMMON.YELLOW, str(work[1])),
        ))
    elif name in READY:
        fields.append(("moves", (12, 682, 132, 696), green, "MOVES: 4"))
    if screen == "terraform-menu":
        fields = [row for row in fields if row[0] not in ("tile-coordinates", "terrain", "depth", "current-improvement")]
    elements.extend(COMMON.measured_text(image, ocr, key, area, ink, hud, label) for key, area, ink, label in fields)
    elements = NAVAL.geometry.grouped(elements, "Measured Mining Platform map HUD", hud)
    if screen not in ("map-city-cursor", "map-ready"):
        elements.extend(SEA.menu_paint(image, reader, "research" if screen == "priorities" else screen))
    readout = {"work_turns_remaining": work[1] if work else None}
    if screen == "replace-dialog":
        continue_focused = name == "focus-mining-continue"
        elements.extend(replace_paint(image, ocr, continue_focused))
        readout["replacement_focus"] = "continue" if continue_focused else "cancel"
    elif screen == "priorities":
        elements.extend(SEA.recovery.upgrade.research_locations(image, ocr))
    return readout, elements


def render(image, vision, reader, step, state):
    if image.size != SEA.C.VIEWPORT:
        raise ProtocolError("Original Mining Platform requires the physical 1024×768 viewport")
    screen, ocr = step["screen"], vision.vision
    if screen == "city":
        return city_paint(image, ocr)
    if screen == "breakthrough":
        return breakthrough_paint(image, ocr, step["id"])
    if screen in ("monument", "gallery"):
        label = "BACK" if screen == "monument" else "CLOSE"
        return {"action": label}, SEA.C.workshop.monument_layout(image, ocr, label)
    return map_paint(image, vision, reader, step, state)


class MiningDriver(START.transport.base.ContextDriver):
    def snapshot(self, path):
        try:
            super().snapshot(path)
        except subprocess.TimeoutExpired:
            super().snapshot(path)


def fingerprint():
    digest = sha256(tide.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, TIDAL_PREFIX):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def inherited_route(driver, vision, reader, directory, fixture):
    for path, expected in ((TIDAL_PREFIX, TIDAL_SHA), (tide.PREFIX, tide.PREFIX_SHA)):
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ProtocolError(f"Frozen original Mining Platform prefix differs: {path.name}")
    tidal_input = read_json(tide.CASES)["cases"][0]["input"]
    sea_input = read_json(SEA.CASES)["cases"][0]["input"]
    if fixture != tidal_input["fixture"] or fixture != sea_input["fixture"]:
        raise ProtocolError("Original Mining Platform requires the accepted Tidal fixture")
    earlier = read_json(tide.PREFIX)["observations"][0]["output"]["trace"]
    earlier = {point["id"]: point for point in earlier}
    sea_steps, designs = tide.replay_prefix(driver, vision, reader, directory, sea_input["steps"], earlier)
    tidal_expected = read_json(TIDAL_PREFIX)["observations"][0]["output"]["trace"]
    trace = []
    previous = sea_steps[-1]
    for step, expected in zip(tidal_input["steps"], tidal_expected, strict=True):
        name = step["id"]
        if "target" in step:
            SEA.C.check_input(previous, step)
        tide.drive(driver, step)
        current = tide.observe(driver, directory / f"prior-{name}.png", vision, reader, step, previous, designs)
        if current != expected:
            raise ProtocolError(f"Original frozen Tidal Harness prefix differs at {name}")
        trace.append(current)
        previous = current
    return sea_steps, trace, designs


def observe(driver, path, vision, reader, step, previous, designs):
    deadline = time.monotonic() + 38
    stable, diagnostic, state = None, None, None
    while time.monotonic() < deadline:
        driver.snapshot(path)
        try:
            state, existing, tiles = SEA.actual_state(driver, step["screen"])
            state["other_designs"] = existing
            if step["turn"] == 6 and existing != designs:
                raise ProtocolError("Original Mining Platform changed the inherited Workshop roster during its entry year")
            tide.sample_adjacency(state, tiles)
            verify_state(state, step, previous)
            with vision.Image.open(path) as source:
                image = source.convert("RGB")
            readouts, elements = render(image, vision, reader, step, state)
            point = {"id": step["id"], "input": step["input"], "screen": step["screen"], "readouts": readouts,
                     "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size), "elements": elements},
                     **state}
            if point == stable:
                return point
            stable = point
        except (VisionError, ValueError) as error:
            stable, diagnostic = None, error
        time.sleep(.25)
    if state is not None:
        path.with_suffix(".private-native.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f'Original Mining Platform checkpoint {step["id"]} did not settle: {diagnostic}')


def capture(args, directory, spec):
    with ExitStack() as stack:
        setup_ocr = START.base.FactionVision()
        stack.callback(setup_ocr.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = SEA.menu.glyphs.IngameMenuVision()
        stack.callback(reader.close)
        driver = MiningDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        fixture = spec["fixture"]
        metadata = SEA.prepare(driver, fixture)
        START.setup(driver, setup_ocr, vision, directory, fixture["seed"])
        earlier, tidal, designs = inherited_route(driver, vision, reader, directory, fixture)
        trace = []
        previous = tidal[-1]
        for step in spec["steps"]:
            identifier = step["id"]
            if "target" in step:
                SEA.C.check_input(previous, step)
            drive(driver, step)
            current = observe(driver, directory / f"{identifier}.png", vision, reader, step, previous, designs)
            trace.append(current)
            previous = current
            (directory / "private-platform-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
        metadata = dict(driver.metadata, **metadata, tidal_observation_sha256=TIDAL_SHA,
                        sea_former_observation_sha256=tide.PREFIX_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"verified_sea_former": [point["id"] for point in earlier],
                      "verified_tidal": [point["id"] for point in tidal], "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Mining Platform case")
    initial = fingerprint()
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="mining-platform-", dir=args.artifacts))
    print(f"Private original Mining Platform artifacts: {directory}", file=sys.stderr, flush=True)
    metadata, output = capture(args, directory, case["input"])
    if initial != fingerprint():
        raise ProtocolError("Original Mining Platform source changed during capture")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=initial),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
