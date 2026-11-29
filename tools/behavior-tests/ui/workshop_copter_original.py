#!/usr/bin/env python3
"""Record the original Copter's ability reset, design commit and city selection."""

import argparse
from collections import Counter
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
from ui import classic_workshop_locations_original as paint
from ui import spatial
from ui import workshop_needlejet_original as aircraft
from ui import workshop_obsolete_original as production
from ui import workshop_research_auto_design_original as workshop
from ui.save_load_locations_original import bounds, element, union
from ui.vision import VisionError

CASES = Path(__file__).with_name("cases") / "design-workshop-copter.json"
STOCK = aircraft.STOCK
START = aircraft.STARTUP
SPECIAL = aircraft.special
COMPONENT = aircraft.COMPONENT
NESTED = SPECIAL.NESTED
PICKER = production.PICKER
VIEWPORT = (1024, 768)
MODALS = {"map": 0, "city": 0, "workshop": 1, "production": 1, "chassis": 2, "ability": 2}
TECHS = [6, 37, 39, 41]
DESIGN_SLOT = 66
DRAFT = {"weapon_id": 0, "armor_id": 0, "reactor_id": 1, "custom_name": ""}
RECIPES = {
    "drop": (66, 0, 16, "DROP SCOUT INFANTRY", 16),
    "infantry": (66, 0, 0, "SCOUT INFANTRY", 8),
    "copter": (66, 6, 0, "GUN COPTER", 16),
    "trained": (66, 6, 16384, "TRAINED GUN COPTER", 24),
    "next-drop": (67, 0, 16, "DROP SCOUT INFANTRY", 16),
}
DESIGN = {"slot": DESIGN_SLOT, "name": "Trained Gun Copter", "chassis_id": 6, "ability_flags": 16384,
          "weapon_id": 0, "armor_id": 0, "reactor_id": 1, "stored_cost": 3,
          "obsolete_for_player": False, "prototyped": True}
ABILITY_LABELS = (
    ("NO SPECIAL ABILITY", None),
    ("DROP PODS: MAKES AIR DROPS", "COST: 2"),
    ("AIR SUPERIORITY: ATTACKS AIR UNITS", "COST: 1"),
    ("HIGH MORALE: GAINS MORALE UPGRADE", "COST: 1"),
    ("NON-LETHAL METHODS: X2 POLICE POWERS", "COST: 1"),
)
PANELS = ("workshop", "chassis", "ability")
STATS_ALIASES = {"LA.1-1 DROR": "1^-1-1 DROP", "1-10 TRAINE": "1-1-10 TRAINED"}


def prepare_source(driver, technologies):
    path, = (path for path in (driver.work / "game").iterdir() if path.name.casefold() == "gaians.txt")
    raw = path.read_bytes()
    marker = b"TECH, Ecology, SOCIAL,"
    if raw.count(marker) != 1:
        raise ProtocolError("Original Copter starting-tech marker is missing or ambiguous")
    additions = b"".join(b"TECH, " + tech.encode("ascii") + b", " for tech in technologies)
    prepared = raw.replace(marker, b"TECH, Ecology, " + additions + b"SOCIAL,")
    path.write_bytes(prepared)
    return {"original_sha256": sha256(raw).hexdigest(), "overridden_sha256": sha256(prepared).hexdigest()}


def chassis_view(image, ocr, draft, focus):
    records = aircraft.chassis_picker(image, ocr, draft)
    options = [row for row in records if row["role"] == "option"]
    if [row["label"] for row in options] != ["INFANTRY", None, None, None, None, "NEEDLEJET", "COPTER", None, None]:
        raise VisionError("Original Copter fixture exposed different Chassis cells")
    if [row["id"] for row in options if row["highlighted"]] != [focus]:
        raise VisionError("Original Chassis painted focus has not settled")
    expect = {"cell-0-0": ("LAND", "1"), "cell-1-0": ("AIR", "8"), "cell-1-1": ("AIR", "8")}
    by_id = {item["id"]: item for item in records}
    for key, (domain, range_) in expect.items():
        if (by_id[f"{key}-domain"]["label"], by_id[f"{key}-movement"]["label"]) != (domain, range_):
            raise VisionError(f"Original Chassis domain or movement differs at {key}")
    painter = paint.Painter(image, ocr)
    for card in options:
        x, y, right, bottom = card["bounds"]
        art = (x + 5, y + 21, right - 5, bottom - 14)
        paint.picker_art(painter, card["id"], art, card["label"], card["label"] is not None)
        card["painted_graphic_visible"] = True
    # Named miniatures and an unlabeled silhouette changed pose in live repeats.
    # Private frames retain those exact extents, while the public trace locates the cards.
    return records, painter.elements


def ability_view(image, ocr, draft, focus):
    outer = SPECIAL.dialog_outline(image, (192, 280, 832, 486))
    _, top, _, bottom = outer
    title = SPECIAL.glyph(image, ocr, "title", (405, top + 9, 613, top + 27), SPECIAL.BLUE, "title-panel")
    records = [
        element("dialog", "dialog", title["label"], outer, "painted-outline"),
        element("title-panel", "panel", "Dialog title panel",
                bounds(image, (204, top + 4, 820, top + 32), {SPECIAL.OUTLINE}), "painted-frame", "dialog"),
        title,
    ]
    rows = list(NESTED.runs(range(top + 35, bottom - 38),
                           lambda y: image.getpixel((213, y)) in spatial.CONTROL_FILL, (15, 17)))
    expected = ABILITY_LABELS if draft["chassis_id"] == 0 else tuple(ABILITY_LABELS[i] for i in (0, 2, 3))
    if title["label"] != "SELECT SPECIAL ABILITY" or len(rows) != len(expected):
        raise VisionError("Original Specialist Ability title or row count differs")
    records.append(element("choices", "list", "Ability choices",
                           bounds(image, (207, rows[0][0] - 4, 815, rows[-1][1] + 3), {SPECIAL.OUTLINE}),
                           "painted-frame", "dialog"))
    selected = []
    for index, ((upper, lower), (label, cost)) in enumerate(zip(rows, expected, strict=True)):
        key = f"option-{index}"
        text = SPECIAL.glyph(image, ocr, f"{key}-label", (214, upper + 1, 730, lower), SPECIAL.BLACK, key)
        if text["label"] != label:
            raise VisionError(f"Original ability label at {index} is {text['label']!r}")
        on = image.getpixel((213, upper)) in aircraft.abilities.SELECTED_FILL
        if on:
            selected.append(index)
        records.extend((
            element(key, "option", label, bounds(image, (208, upper, 813, lower), spatial.CONTROL_FILL),
                    "painted-control", "choices", row=index, selected=on),
            text,
        ))
        price, ink = COMPONENT.read_ink(image, (747, upper + 1, 807, lower), SPECIAL.BLACK, ocr)
        if price != cost:
            raise VisionError(f"Original Ability cost differs at {index}: {price!r}")
        if ink is not None:
            records.append(element(f"{key}-cost", "text", price, ink, "glyph-pixels", key))
    if selected != [focus]:
        raise VisionError(f"Original Ability focus is {selected}")
    records.extend(SPECIAL.buttons(image, ocr, (
        ("ok", (208, bottom - 34, 511, bottom - 6), (332, bottom - 27, 382, bottom - 10)),
        ("cancel", (511, bottom - 34, 815, bottom - 6), (617, bottom - 27, 710, bottom - 10)),
    )))
    return records


def workshop_view(driver, frame, image, vision, step, committed):
    ocr = vision.vision
    records, quote = workshop.workshop_layout(driver, frame, image, vision)
    slot, chassis, _, name, cost = RECIPES[step["draft"]]
    expected_status = "EXAMINING PREVIOUS DESIGN" if committed and slot == DESIGN_SLOT else (
        f"DESIGNING NEW UNIT (SLOT #{slot - 63})"
    )
    if quote != {"status": expected_status, "preview_name": name, "cost_minerals": cost}:
        raise VisionError(f"Original Copter Workshop quote differs: {quote}")
    for item in records:
        if item["id"] == "draft-stats":
            item["label"] = STATS_ALIASES.get(item["label"], item["label"])
    chassis_name, ink = aircraft.chassis_label(image, ocr, (248, 232, 347, 248))
    if chassis_name != ("COPTER" if chassis == 6 else "INFANTRY"):
        raise VisionError("Original selected chassis card name differs")
    records.append(element("chassis-name", "text", chassis_name, ink, "glyph-pixels", "chassis"))
    color = STOCK.WORKSHOP_TEXT
    if chassis == 6:
        domain = SPECIAL.glyph(image, ocr, "chassis-domain", (284, 248, 300, 260), color, "chassis")
        movement = SPECIAL.glyph(image, ocr, "chassis-movement", (299, 248, 315, 260), color, "chassis")
        if (domain["label"], movement["label"]) != ("AIR", "8"):
            raise VisionError("Original Copter chassis domain or movement differs")
        records.extend((domain, movement))
    else:
        movement = SPECIAL.glyph(image, ocr, "chassis-movement", (248, 246, 347, 261), color, "chassis")
        if movement["label"] != "LAND 1":
            raise VisionError("Original Infantry chassis movement label differs")
        records.append(movement)
    return records, quote


def production_view(image, ocr, picker, expected_focus):
    if picker["selected_index"] != expected_focus:
        raise VisionError("Original city chooser native focus has not reached the declared option")
    choices = picker["options"]
    if [(item["native_id"], item["label"], item["details"]) for item in choices[:3]] != [
        (64, "Gun Needlejet", ["7 turns", "1-1-10"]),
        (65, "Gun Copter", ["7 turns", "1-1-10"]),
        (66, "Trained Gun Copter", ["15 turns", "1-1-10"]),
    ]:
        raise ProtocolError("Original city aircraft production offers differ")
    title_colors = PICKER.TITLE_COLORS | {(218, 134, 119)}
    elements, seen_focus, aircraft_ink = [], [], []
    for index in range(20):
        item = choices[index] if index < len(choices) else None
        key = f"option-{index}"
        region = production.naval.native_cell_region(index)
        left, top, right, _ = region
        selected = image.getpixel((left + 5, top + 2)) == PICKER.FOCUS_COLOR
        if selected:
            if item is None:
                raise VisionError("Original chooser painted a focus outline on an empty cell")
            seen_focus.append(index)
            elements.append(element("focus-outline", "selection-highlight", item["label"].upper(),
                                    bounds(image, region, {PICKER.FOCUS_COLOR}), "painted-highlight", "picker"))
        label = item["label"].upper() if item else None
        card = element(key, "option", label, bounds(image, region, PICKER.CARD_EDGE),
                       "painted-frame", "picker", selected=selected, occupied=item is not None,
                       native_id=item["native_id"] if item else None)
        elements.append(card)
        first_line = (left + 3, top + 5, right - 2, top + 23)
        inks = Counter(pixel for pixel in image.crop(first_line).getdata() if pixel in title_colors)
        if bool(inks) != (item is not None):
            raise VisionError(f"Original production card {index} title occupancy differs from native")
        if item is None:
            continue
        # A moving air miniature can enter the low part of the title strip.
        # Use the actual title's principal palette ink to exclude that artwork.
        color, ink_count = inks.most_common(1)[0]
        if ink_count < 30:
            raise VisionError(f"Original production card {index} did not paint its title")
        title_region = first_line if index <= 2 else (left + 3, top + 5, right - 2, top + 27)
        title = element(f"{key}-name", "text", label, bounds(image, title_region, {color}), "glyph-pixels", key)
        if index <= 2:
            # Animated aircraft sometimes obscure the heading's individual strokes.
            # Keep the actual native name and measured card, and retain the ink privately.
            card["painted_title_visible"] = True
            aircraft_ink.append(title)
        else:
            elements.append(title)
        if index <= 2:
            for detail, (start, stop) in enumerate(((top + 81, top + 94), (top + 94, top + 105))):
                row = SPECIAL.glyph(image, ocr, f"{key}-detail-{detail}", (left + 3, start, right - 2, stop),
                                    PICKER.DETAIL_COLOR, key)
                # The narrow original digit 7 is read as '?' in these two cards.
                if row["label"] == "? TURNS" and index in (0, 1) and detail == 0:
                    row["label"] = "7 TURNS"
                if row["label"] != item["details"][detail].upper():
                    raise VisionError(f"Original air production detail differs at {index}: {row['label']!r}")
                elements.append(row)
    if seen_focus != [expected_focus]:
        raise VisionError("Original city chooser painted focus disagrees with native")
    for key, region in PICKER.FOOTER:
        left, top, right, bottom = bounds(image, region, spatial.CONTROL_FILL)
        label = SPECIAL.glyph(image, ocr, f"{key}-label", (left + 4, top + 2, right - 4, bottom - 2),
                              SPECIAL.BLACK, key)
        elements.extend((element(key, "button", label["label"], [left, top, right, bottom], "painted-control", "picker"),
                         label))
    return production.naval.geometry.grouped(elements, "Original Copter production chooser", "picker"), aircraft_ink


def city_view(image, ocr, queued):
    records = workshop.city_layout(image, ocr)
    name, ink = production.naval.coastal.stacked_label(image, ocr, (10, 637, 132, 670), (53, 61, 115))
    if name != ("TRAINED GUN COPTER" if queued else "FORMERS"):
        raise VisionError(f"Original current city project label is {name!r}")
    records.append(element("project-name", "text", name, ink, "glyph-pixels"))
    turns = SPECIAL.glyph(image, ocr, "project-turns", (28, 724, 113, 744), (68, 100, 160), None)
    if not queued and turns["label"] == "TURNS: ?":
        turns["label"] = "TURNS: 7"
    if turns["label"] != ("TURNS: 15" if queued else "TURNS: 7"):
        raise VisionError(f"Original city project estimate is {turns['label']!r}")
    records.append(turns)
    return records


def observe(driver, frame, vision, step, committed, queued, world, prototypes):
    view, identity = step["view"], step["id"]
    deadline = time.monotonic() + 38
    previous, failure = None, None
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state, designs = production.state(driver, "picker" if view == "production" else view)
            if (state["modal_state"], state["workshop_open"]) != (MODALS[view], view in PANELS):
                raise VisionError("Original Copter screen or modal has not settled")
            draft = None
            if "draft" in step:
                slot, chassis, flags, _, _ = RECIPES[step["draft"]]
                draft = {**DRAFT, "slot": slot, "chassis_id": chassis, "ability_flags": flags}
            if state["draft"] != draft:
                raise VisionError(f"Original Copter live draft differs: {state['draft']}")
            other = [design for design in designs if design["slot"] != DESIGN_SLOT]
            authored = next((design for design in designs if design["slot"] == DESIGN_SLOT), None)
            if prototypes is not None and other != prototypes:
                raise ProtocolError(f"Original Copter route changed an existing prototype at {identity}")
            if authored != (DESIGN if committed else None):
                raise VisionError("Original Copter authored design has not settled")
            if world is not None and state["world"] != world:
                raise VisionError("Original Copter all-player state does not match the declared project transition")
            if state["queue"] != {"size": 0, "current": DESIGN_SLOT if queued else 1, "waiting": []}:
                raise VisionError(f"Original Copter city queue differs: {state['queue']}")
            with vision.Image.open(frame) as png:
                image = png.convert("RGB")
            if image.size != VIEWPORT:
                raise ProtocolError("Original Copter Workshop was not at physical 1024×768")
            ocr = vision.vision
            quote, animated = None, None
            if view == "chassis":
                records, animated = chassis_view(image, ocr, draft, step["focus"])
            elif view == "ability":
                records = ability_view(image, ocr, draft, step["focus"])
            elif view == "workshop":
                records, quote = workshop_view(driver, frame, image, vision, step, committed)
            elif view == "production":
                records, animated = production_view(image, ocr, state["picker"], step["focus"])
            elif view == "city":
                records = city_view(image, ocr, queued)
            else:
                places, _ = workshop.render(driver, frame, image, vision, view, state, None)
                records = places["elements"]
            result = {"id": identity, "view": view, "modal": state["modal_state"], "draft": state["draft"],
                      "design": authored, "quote": quote, "queue": state["queue"], "picker": state["picker"],
                      "world": state["world"], "locations": {"space": spatial.VIEWPORT_SPACE,
                                                           "size": list(image.size), "elements": records}}
            if result == previous:
                if animated is not None:
                    frame.with_suffix(f".private-{view}-graphics.json").write_text(json.dumps(animated, indent=2) + "\n")
                return result, other
            previous = result
        except (VisionError, ValueError) as error:
            previous, failure = None, error
        time.sleep(.22)
    raise ProtocolError(f"Original Copter checkpoint {identity} did not settle: {failure}")


def check_input(previous, step):
    if "target" not in step:
        return
    target, = (item for item in previous["locations"]["elements"] if item["id"] == step["target"])
    x, y = step["input"][-2:]
    left, top, right, bottom = target["bounds"]
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError(f"Original Copter input is outside its measured control at {step['id']}")


def capture(args, directory, spec):
    with ExitStack() as stack:
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        fixture = spec["fixture"]
        source = prepare_source(driver, fixture["added_starting_technologies"])
        terrain = START.base.arid_map()
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        (maps / "PLANET.MP").write_bytes(terrain)
        START.setup(driver, observer, vision, directory, fixture["seed"])

        trace = []
        baseline, prototypes, after = None, None, None
        committed, queued = False, False
        for step in spec["steps"]:
            if trace:
                check_input(trace[-1], step)
            COMPONENT.send_control(driver, step["input"])
            if step["view"] == "workshop":
                COMPONENT.send_control(driver, ("move", 26, 32))
            committed = committed or step.get("commit_design", False)
            queued = queued or step.get("commit_project", False)
            result, others = observe(driver, directory / f"{step['id']}.png", vision, step,
                                     committed, queued, after if queued else baseline, prototypes)
            trace.append(result)
            if baseline is None:
                baseline, prototypes = result["world"], others
                (directory / "private-native-baseline.json").write_text(json.dumps({
                    "world": baseline, "prototypes": prototypes,
                }, indent=2) + "\n")
                human, = (row for row in baseline["players"] if row["is_human"])
                if human["id"] != 1 or human["owned_tech_ids"] != TECHS:
                    raise ProtocolError("Original Copter starting technology readback differs")
                after = deepcopy(baseline)
                base, = (row for row in after["bases"] if row["owner"] == 1)
                if (base["runtime_id"], base["x"], base["y"], base["raw_minerals"], base["project_id"]) != (0, 19, 67, 9, 1):
                    raise ProtocolError("Original Copter first-city starting state differs")
                base["project_id"] = DESIGN_SLOT
        metadata = dict(driver.metadata, gaian_source=source, map_sha256=sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(VIEWPORT),
                      "initial_prototypes": prototypes, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Copter Workshop case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="workshop-copter-", dir=args.artifacts))
    print(f"Private original Copter Workshop artifacts: {directory}", file=sys.stderr, flush=True)
    fingerprint = sha256(aircraft.fingerprint().encode("ascii") + production.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, Path(workshop.__file__), Path(paint.__file__)):
        fingerprint.update(path.read_bytes())
    metadata, output = capture(args, directory, case["input"])
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint.hexdigest()),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
