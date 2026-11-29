#!/usr/bin/env python3
"""Record Classic 800×600 Workshop stock selection and the actual city project."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_city_viewport_original as city
from ui import classic_workshop_stock_apply_original as stock_apply

CASES = Path(__file__).with_name("cases") / "classic-workshop-compact-stock-commit.json"
paint = city.controls
layout = city.settling
original_map = city.original_map

STATE = {
    False: ("SCOUT PATROL", "Scout Patrol", 2, 9),
    True: ("COLONY POD", "Colony Pod", 0, 27),
}
OPTIONS = {
    (0, 0): (("HAND WEAPONS",), "WEAPON", "1"),
    (0, 1): (("LASER",), "WEAPON", "2"),
    (0, 2): (("PARTICLE", "IMPACTOR"), "WEAPON", "4"),
    (2, 4): (("COLONY MODULE",), "EQUIPMENT", "10"),
}


def read_weapon(reader):
    paint.body(reader, True)
    found = []
    for row in range(4):
        for column in range(5):
            x, y = 242 + 108 * column, 172 + 94 * row
            key = f"weapon-{row}-{column}"
            option = OPTIONS.get((row, column))
            title_box = (x + 4, y + 2, x + 102, y + 24)
            labelled = paint.LIGHT in reader.image.crop(title_box).getdata()
            if labelled != (option is not None):
                raise paint.vision.VisionError(f"Classic Weapon picker label occupancy changed at {key}")
            selected = reader.image.getpixel((x + 9, y + 16)) in paint.HIGHLIGHT
            if selected:
                found.append(key)
            label = " ".join(option[0]) if option else None
            reader.add(key, "option", label, (x, y, x + 107, y + 92), paint.FRAME, "painted-frame", "body",
                       available=labelled, highlighted=selected)
            if option:
                lines, category, value = option
                for index, line in enumerate(lines):
                    top = y + 2 + index * 11
                    # The 7-pixel labels for Hand Weapons and Colony Module
                    # were read directly in the private pilot. Measure that
                    # ink without requiring consensus from the small-font OCR.
                    reader.glyph(f"{key}-name-{index}", line, (x + 4, top, x + 102, top + 11),
                                 paint.LIGHT, key, verify=(row, column) not in {(0, 0), (2, 4)})
                reader.glyph(f"{key}-type", category, (x + 2, y + 74, x + 75, y + 92), paint.TEXT, key)
                reader.glyph(f"{key}-value", value, (x + 75, y + 74, x + 104, y + 92), paint.TEXT, key, verify=True)
            paint.picker_art(reader, key, (x + 6, y + (24 if option and len(option[0]) == 2 else 15),
                                          x + 102, y + (74 if option else 89)), label, labelled)
    if found != ["weapon-0-0"]:
        raise paint.vision.VisionError(f"Classic Weapon picker highlight changed to {found}")


class PreviewPainter(paint.Painter):
    def __init__(self, image, ocr, colony):
        super().__init__(image, ocr)
        self.colony = colony

    def glyph(self, identity, label, box, color, parent, verify=False, **fields):
        if identity == "prototype-status":
            if color in self.image.crop(box).getdata():
                raise paint.vision.VisionError("Stock Scout Patrol unexpectedly shows a prototype banner")
            return
        if not self.colony and identity == "draft-name":
            label = STATE[False][0]
        if not self.colony and identity == "draft-quote":
            label = f"COST: {STATE[False][3]}"
        if self.colony and identity == "draft-quote":
            # At 800×600, the standard smoothing turns the last digit
            # of the bitmap abbreviation into a question mark in OCR.
            crop = self.image.crop(box)
            mask = self.ocr.Image.new("L", crop.size)
            mask.putdata([0 if pixel == color else 255 for pixel in crop.getdata()])
            ink = mask.point(lambda value: 255 - value).getbbox()
            if ink is None:
                raise paint.vision.VisionError("Original Classic Workshop quote is missing")
            mask = self.ocr.ImageOps.expand(mask.crop(ink), 8, 255)
            readings = [
                self.ocr.text(mask.resize((mask.width * scale, mask.height * scale),
                                          self.ocr.Image.Resampling.NEAREST))
                for scale in (2, 3)
            ]
            if readings != ["COST: 27", "COST: 27"]:
                raise paint.vision.VisionError(f"Original Classic Workshop quote was {readings}")
            verify = False
        super().glyph(identity, label, box, color, parent, verify, **fields)


def read_roster(reader, stock_colony):
    reader.panel("roster", "Design roster", (3, 530, 545, 596))
    for name, label, region in (
        ("roster-left", "Show earlier roster slots", (9, 541, 27, 587)),
        ("roster-right", "Show later roster slots", (517, 541, 542, 587)),
    ):
        reader.add(name, "button", label, region, {paint.DARK_TEXT, paint.BLUE_ART}, "painted-icon", "roster")
    empty_before = range(60 if stock_colony else 61, 65)
    empty_after = range(1, 9 - len(empty_before))
    labels = [*(f"EMPTY SLOT #{index}" for index in empty_before), "* COLON", "* SCOUT",
              *(f"EMPTY SLOT #{index}" for index in empty_after)]
    selected = []
    for column, label in enumerate(labels):
        x = 26 + layout.ROSTER_WIDTH * column
        identity = f"roster-{column}"
        highlighted = reader.image.getpixel((x + 32, 541)) in paint.HIGHLIGHT
        if highlighted:
            selected.append(label)
        reader.add(identity, "option", label, (x, 537, x + layout.ROSTER_WIDTH, 589), paint.FRAME,
                   "painted-frame", "roster", selected=highlighted)
        reader.glyph(f"{identity}-name", label, (x + 2, 539, x + 48, 561), paint.ROSTER_TEXT, identity)
        if label.startswith("*"):
            reader.art(f"{identity}-icon", label, (x + 3, 550, x + 47, 577), identity)
            reader.glyph(f"{identity}-value", "0-1-1" if label == "* COLON" else "1-1-1",
                         (x + 2, 575, x + 48, 585), paint.ROSTER_TEXT, identity)
    if selected != (["* COLON"] if stock_colony else ["* SCOUT"]):
        raise paint.vision.VisionError(f"Classic Workshop stock roster selection changed to {selected}")
    return selected[0]


def read_workshop(image, ocr, view):
    colony = view in ("colony-draft", "colony-stock")
    body = PreviewPainter(layout.BodyFrame(image), ocr, colony)
    if view == "weapon":
        read_weapon(body)
    elif colony:
        stock_apply.draft_view(body, dict(stock_apply.RECIPES["colony"], cost_minerals=STATE[True][3]))
    else:
        paint.draw_draft(body, False)
    for element in body.elements:
        element["bounds"] = list(layout.viewport_box(element["bounds"]))

    footer = paint.Painter(image, ocr)
    footer.panel("presets", "Vehicle presets", (552, 396, 800, 600))
    footer.glyph("presets-title", "VEHICLE PRESETS", (561, 409, 789, 428), paint.DARK_TEXT, "presets",
                 verify=True)
    for row, labels in enumerate(paint.PRESETS):
        for column, label in enumerate(labels):
            x, y = 561 + 115 * column, 429 + 23 * row
            footer.button(f"preset-{row}-{column}", label, (x, y, x + 114, y + 23), "presets")
    footer.panel("context", "Empty Workshop information pane", (2, 394, 246, 534))
    footer.panel("footer", "Workshop status", (256, 396, 545, 519))
    footer.glyph("title", "DESIGN WORKSHOP", (266, 413, 534, 448), paint.TEXT, "footer", verify=True)
    status = "NEW DESIGN BASED ON OLD" if view == "colony-draft" else "EXAMINING BASIC UNIT"
    footer.glyph("status", status, (267, 476, 535, 507), paint.TEXT, "footer", verify=True)
    selected = read_roster(footer, view == "colony-stock")
    draft = None
    if view != "weapon":
        name, _, _, cost = STATE[colony]
        draft = {"name": name, "cost_minerals": cost, "chassis": "INFANTRY", "shielding": "NONE",
                 "weapon": "COLONY MODULE" if colony else "HAND WEAPONS", "reactor": "FISSION PLANT",
                 "ability_slots": [None, None], "combat_display": "0-1-1" if colony else "1-1-1",
                 "prototype_banner_visible": False}
    return {"elements": [*body.elements, *footer.elements], "draft": draft, "selected_roster": selected,
            "status": status}


def read_project(image, ocr, committed, picker=False):
    reader = paint.Painter(image, ocr)
    name, _, _, turns = STATE[committed]
    reader.panel("city-title", "City title panel", (255, 400, 543, 454))
    reader.glyph("city-name", "BUNKER 118", (307, 416, 495, 453),
                 city.saved.first.OWNED_LABEL, "city-title", verify=True)
    reader.panel("production", "Current project pane", (3, 398, 138, 594))
    reader.glyph("project-name", name, (15, 467, 129, 491), paint.DARK_TEXT, "production", verify=True)
    reader.add("project-progress", "indicator", "Production progress", (17, 490, 130, 562), stock_apply.PROGRESS,
               "painted-indicator", "production")
    reader.glyph("project-turns", f"TURNS: {turns}", (21, 562, 126, 576), (68, 100, 160), "production", verify=True)
    reader.panel("queue", "Production queue", (138, 401, 242, 541))
    city.control(reader, "queue-control", "QUEUE", (138, 404, 241, 428), (147, 408, 232, 425))
    for index, y in enumerate(range(436, 521, 12), 1):
        reader.glyph(f"queue-row-{index}", f"{index}. EMPTY SLOT", (145, y, 236, y + 10), (36, 91, 110), "queue")
    change_highlighted = image.getpixel((142, 552)) in {(104, 140, 196), paint.TEXT}
    reader.add("change-production", "button", "CHANGE", (136, 545, 239, 567), city.PLATE,
               "painted-control", highlighted=change_highlighted)
    reader.glyph("change-production-label", "CHANGE", (153, 548, 221, 564), paint.rules.BLACK,
                 "change-production", verify=True)
    city.control(reader, "hurry", "HURRY", (136, 568, 239, 591), (153, 570, 221, 587))
    if not picker:
        city.control(reader, "close-city", "OK", (408, 352, 590, 375), (482, 355, 519, 375))
    return {"elements": reader.elements, "project": name, "turns": turns}


def read_view(image, ocr, step):
    view, committed = step["view"], step.get("committed", False)
    if view in ("city", "picker"):
        project = read_project(image, ocr, committed, view == "picker")
        if view == "city":
            return project
        chooser = city.read_picker(image, ocr, step["focus"])
        return {**chooser, **project, "elements": [*chooser["elements"], *project["elements"]]}
    if view != "map":
        return read_workshop(image, ocr, view)
    if not committed:
        return original_map.read_hud(image, ocr, False, False)
    reader = paint.Painter(image, ocr)
    reader.glyph("bunker-caption", "BUNKER 118", (397, 226, 470, 244), city.saved.first.OWNED_LABEL, None, verify=True)
    reader.glyph("bunker-project", "(GOV: COLONY POD)", (374, 242, 483, 258),
                 city.saved.first.OWNED_LABEL, None, verify=True)
    reader.glyph("credits-digits", "91", (604, 575, 625, 586), paint.hud.TEAL_TEXT, None, verify=True)
    return {"elements": [*layout.read_map(image, ocr, 2169)["elements"], *reader.elements]}


def clicked_element(locations, target):
    if target == "colony-pod":
        return next(card["bounds"] for card in locations["cards"] if card["label"] == "COLONY POD")
    return next(item["bounds"] for item in locations["elements"] if item["id"] == target)


def project_changed(world):
    after = deepcopy(world)
    bunker, = (base for base in after["bases"] if base["name"] == "Bunker 118")
    if (bunker["slot"], bunker["owner"], bunker["x"], bunker["y"], bunker["project"],
            bunker["project_name"], bunker["minerals"], bunker["waiting_count"]) != (3, 5, 30, 20, 2, "Scout Patrol", 0, 0):
        raise ProtocolError("Classic Conquer Bunker 118 source no longer matches the verified native setup")
    bunker.update(project=STATE[True][2], project_name=STATE[True][1])
    return after


def load_copy(driver, ocr, folder, source):
    copy = driver.executable.parent / "saves" / original_map.FILE
    if copy.exists():
        raise ProtocolError("Unexpected existing original Classic destination save")
    copy.parent.mkdir(exist_ok=True)
    shutil.copyfile(source, copy)
    city.viewport.start(driver)
    centers = city.viewport.classic.MAIN_CENTERS
    prefix = []
    for phase, focus in (("title", 0), ("load-focused", 3)):
        if focus:
            for _ in range(3):
                driver.key("ArrowDown")
                time.sleep(.15)
        location = city.viewport.settled(driver, ocr, folder / f"{phase}.png", centers, "START GAME", focus)
        prefix.append({"id": phase, "locations": location})
    driver.key("Enter")
    selector = layout.settle(driver, ocr, folder / "load-selected.png",
                             lambda image: original_map.read_selector(image, ocr))
    return copy, [*prefix, {"id": "load-selected", "locations": selector}]


def capture(args, folder, spec):
    source_folder, target_folder = folder / "source", folder / "target"
    source_folder.mkdir()
    target_folder.mkdir()
    with ExitStack() as stack:
        ocr = paint.vision.MenuVision()
        stack.callback(ocr.close)
        source, origin, launch_count, source_meta = city.source_save.source_capture(args, ocr, source_folder, spec)
        source_hash = sha256(source.read_bytes()).digest()
        world_before = origin[-1]["world"]
        world_after = project_changed(world_before)
        driver = city.viewport.classic_800(args.assets, args.wine, target_folder)
        stack.callback(driver.close)
        copy, prefix = load_copy(driver, ocr, target_folder, source)
        trace = []
        for step in spec["steps"]:
            identity, action = step["id"], step["action"]
            if "target" in step:
                left, top, right, bottom = clicked_element(trace[-1]["locations"], step["target"])
                x, y = action
                if not (left <= x < right and top <= y < bottom):
                    raise ProtocolError(f"Original input target not inside measured pixels at {identity}")
            city.saved.press(driver, [action], original_map.FILE)
            if "park_pointer" in step:
                paint.action(driver, ["move", *step["park_pointer"]])
            location = layout.settle(driver, ocr, target_folder / f"{identity}.png",
                                     lambda image: read_view(image, ocr, step))
            world = city.saved.scenario.state(driver)
            if world != (world_after if step.get("committed") else world_before):
                raise ProtocolError(f"Original Classic complete native guard diverged at {identity}")
            trace.append({"id": identity, "locations": location, "world": world})
        if any(sha256(path.read_bytes()).digest() != source_hash for path in (source, copy)):
            raise ProtocolError("Original Classic Workshop changed its private source save or load copy")
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        source_info = {"case": spec["source_case"], "executable_sha256": source_meta["executable_sha256"],
                       "launch_checkpoints": launch_count, "save_checkpoints": len(origin), "bytes_preserved": True}
        return metadata, {"space": paint.spatial.VIEWPORT_SPACE, "size": list(city.viewport.SIZE),
                          "source": source_info, "prefix": prefix, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared Classic compact Workshop stock commit case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-workshop-stock-commit-800-", dir=args.artifacts))
    print(f"Private original Classic Workshop stock commit frames: {folder}", file=sys.stderr, flush=True)
    inputs = (Path(__file__), CASES, city.source_save.SOURCE_SAVE, *(Path(module.__file__) for module in
              (city, paint, layout, original_map, stock_apply, city.saved, city.saved.scenario,
               city.source_save, city.viewport, city.viewport.classic, paint.spatial, paint.vision)))
    adapter = sha256(b"".join(path.read_bytes() for path in inputs)).hexdigest()
    metadata, result = capture(args, folder, case["input"])
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=adapter),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
