#!/usr/bin/env python3
"""Measure the original Classic Dogpile local handoff at 800×600."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_dogpile_home_slots_original as homes
from ui import classic_hotseat_dogpile_round_original as wide
from ui import classic_hotseat_dogpile_world_original as native
from ui import classic_menu_viewport_original as small
from ui import classic_pbem_transfer_original as pbem
from ui import classic_workshop_viewport_original as settling
from ui.vision import MenuVision, VisionError


HERE = Path(__file__).resolve().parent
CASES = HERE / "cases/classic-hotseat-dogpile-viewport.json"
WORLD = HERE / "observations/smac-gog-classic-hotseat-dogpile-world.json"
TRANSFER = HERE / "observations/smac-gog-classic-pbem-transfer.json"
editor, hotseat, hud, paint, spatial, stock = wide.editor, wide.hotseat, wide.hud, wide.paint, wide.spatial, wide.stock
BLUE, BLACK, PROMPT = editor.BLUE, editor.BLACK, (120, 164, 212)
FRAME = {(49, 78, 44), (35, 59, 34)}
TEXT_FOCUS = (100, 81, 63)
PASSWORD_BOX = (376, 247, 620, 269)


def fingerprint():
    digest = sha256(pbem.fingerprint().encode("ascii") + homes.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, WORLD, TRANSFER, Path(small.__file__), Path(settling.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def normalized(text):
    return re.sub(r"[^A-Z0-9]", "", text.upper())


class Paint:
    """Measure named elements from the original 800×600 framebuffer."""

    def __init__(self, image, ocr):
        self.image, self.ocr = image, ocr
        self.elements = []

    def put(self, key, role, label, bounds, method, parent=None, **fields):
        element = paint.element(key, role, label, bounds, method, parent, **fields)
        self.elements.append(element)
        return element

    def add(self, key, role, label, box, colors, method, parent=None, **fields):
        try:
            bounds = paint.bounds(self.image, box, colors)
        except VisionError as error:
            raise VisionError(f"{key}: {error}") from error
        return self.put(key, role, label, bounds, method, parent, **fields)

    def text(self, key, label, box, color=BLUE, parent=None, alternates=(), verify=True, **fields):
        if verify:
            seen = paint.text(self.image, box, color, self.ocr, compact=True)
            if normalized(seen) not in {normalized(label), *(normalized(alt) for alt in alternates)}:
                raise VisionError(f"{key} reads {seen!r}, expected {label!r}")
        return self.add(key, "text", label, box, {color}, "glyph-pixels", parent, **fields)

    def frame(self, key, label, box, parent=None, colors=FRAME):
        return self.add(key, "panel", label, box, colors, "painted-frame", parent)

    def button(self, key, label, box, parent=None, alternates=()):
        button = self.add(key, "button", label, box, editor.NORMAL, "painted-control", parent)
        left, top, right, bottom = button["bounds"]
        self.text(key + "-label", label, (left + 6, top + 3, right - 6, bottom - 2), BLACK, key, alternates)
        return button

    def option(self, key, label, box, selected, parent, label_right=None):
        left, top, right, bottom = box
        selected_pixel = self.image.getpixel((right - 9, top + 7)) in editor.SELECTED
        if selected_pixel != selected:
            raise VisionError(f"Original option {label} has unexpected focus")
        entry = self.add(key, "option", label, box, editor.SELECTED if selected else editor.NORMAL,
                         "painted-selection", parent, selected=selected)
        self.text(key + "-label", label, (left + 4, top + 1, label_right or right - 5, bottom - 1),
                  BLACK, key, alternates=("YOS",) if label == "YES" else ())
        return entry

    def lines(self, key, box, count, parent, fragments):
        lines = stock.rows_of_text(self.image, box)
        if len(lines) != count:
            raise VisionError(f"{key} contains {len(lines)} lines, expected {count}")
        for index, part in fragments.items():
            seen = normalized(paint.text(self.image, lines[index], BLUE, self.ocr))
            if normalized(part) not in seen:
                raise VisionError(f"{key} line {index + 1} reads {seen!r}")
        for index, line in enumerate(lines):
            self.add(f"{key}-line-{index + 1}", "text", f"{key} line {index + 1}",
                     line, {BLUE}, "glyph-pixels", parent)

    def location(self):
        return {"elements": self.elements}


def title(image, ocr, view):
    counts = small.classic.MAIN_CENTERS
    first = {"main": "START GAME", "session": "NEW MULTIPLAYER GAME", "difficulty": "CITIZEN"}[view]
    centers = {"main": counts, "session": counts[-3:], "difficulty": counts[1:]}[view]
    if view == "session":
        menu = session_menu(image, ocr, centers)
    else:
        menu = small.read_menu(image, ocr, centers)
    if menu["buttons"][0]["label"] != first or [i for i, item in enumerate(menu["buttons"]) if item["selected"]] != [0]:
        raise VisionError(f"Unexpected original {view} title menu")
    if view != "main":
        reader = Paint(image, ocr)
        label, y = ("HOTSEAT/EMAIL GAME", 325) if view == "session" else ("PICK A DIFFICULTY LEVEL", 100)
        reader.frame("menu-heading-plate", label, (454, y - 18, 754, y + 20), colors={(35, 59, 34)})
        reader.text("menu-heading", label, (469, y - 10, 740, y + 11), parent="menu-heading-plate")
        menu.update(reader.location())
    return menu


def session_menu(image, ocr, centers):
    # Behind this compact menu, the rendered planet breaks the lower plate's continuous fill.
    buttons = []
    for index, (label, wide_y) in enumerate(zip(
        ("NEW MULTIPLAYER GAME", "MULTIPLAYER SCENARIO", "LOAD MULTIPLAYER GAME"), centers, strict=True
    )):
        y = wide_y - 168
        selected = index == 0
        color = small.classic.ACTIVE if selected else small.classic.INACTIVE
        area = (466, y - 10, 741, y + 11)
        ink = paint.bounds(image, area, {color})
        if small.classic.masked_text(ocr, image, ink, color) != label:
            raise VisionError(f"Waiting for original compact {label} menu label")
        buttons.append({
            "label": label,
            "selected": selected,
            "glyph_bounds": ink,
            "plate_bounds": paint.bounds(image, (458, y - 19, 749, y + 19), small.classic.PLATE),
        })
    return {"buttons": buttons}


def transport(image, ocr, hotseat_choice):
    p = Paint(image, ocr)
    p.frame("dialog", "Multiplayer Setup", (228, 202, 572, 397))
    p.text("title", "MULTIPLAYER SETUP", (305, 209, 493, 230), parent="dialog")
    p.text("prompt", "SELECT A SERVICE...", (237, 236, 560, 257), parent="dialog")
    for index, label in enumerate(("INTERNET TCP/IP CONNECTION FOR DIRECTPLAY", "IPX CONNECTION FOR DIRECTPLAY",
                                   "MODEM CONNECTION FOR DIRECTPLAY", "SERIAL CONNECTION FOR DIRECTPLAY",
                                   "HOTSEAT/PLAY-BY-EMAIL")):
        y = (262, 281, 300, 319, 338)[index]
        p.option(f"transport-{index}", label, (239, y, 559, y + 17), index == (4 if hotseat_choice else 0), "dialog")
    p.button("ok", "OK", (238, 361, 399, 382), "dialog")
    p.button("cancel", "CANCEL", (400, 361, 560, 382), "dialog")
    return p.location()


def selector(image, ocr, view):
    groups = {
        "root": (("..", stock.STOCK_FOLDER), 0, None),
        "folders": (("..", *stock.DIRECTORIES), 1, "1EXPLORE"),
        "scenario": (("..", wide.setup.FILENAME), 1, wide.setup.FILENAME),
    }
    labels, focused, filename = groups[view]
    p = Paint(image, ocr)
    p.frame("selector", "Load", (244, 192, 576, 583))
    p.text("title", "LOAD", (378, 204, 438, 228), stock.files.TEAL, "selector")
    p.frame("list", "File list", (251, 226, 566, 526), "selector", {stock.files.LIST_DARK})
    for index, label in enumerate(labels):
        y = 234 + index * 22
        selected = index == focused
        if (image.getpixel((548, y + 4)) in editor.SELECTED) != selected:
            raise VisionError(f"Original selector focus differs at {label}")
        row = f"row-{index}"
        icon = p.add(row + "-icon", "image", label, (258, y, 279, y + 17),
                     stock.files.ICONS, "painted-icon", "list")
        glyph = p.text(row + "-name", label, (280, y + 1, 538, y + 16), stock.NAVY if selected else BLUE,
                       "list", alternates=(label.replace("7", "?"),) if label == "SP--7 PLAYERA" else (),
                       verify=index != 0)
        if selected:
            p.add(row, "option", label, (256, y, 563, y + 18), editor.SELECTED,
                  "painted-selection", "list", selected=True)
        else:
            p.put(row, "option", label, paint.union([icon["bounds"], glyph["bounds"]]),
                  "painted-icon-and-glyph", "list", selected=False)
    p.add("filename", "field", "Load filename", (257, 522, 561, 546), {BLUE},
          "painted-outline", "selector", selected=filename is not None)
    p.button("ok", "OK", (260, 549, 407, 571), "selector")
    p.button("cancel", "CANCEL", (409, 549, 559, 571), "selector")
    return p.location()


def measure_filename_phases(driver, ocr, folder, stage, filename, location):
    """Record each visible phase of the original selection/caret paint."""
    deadline = time.monotonic() + 15
    phases = {}
    verified = False
    while time.monotonic() < deadline:
        path = folder / f"{stage}-filename-phase-{len(phases)}.png"
        driver.snapshot(path)
        try:
            with ocr.Image.open(path) as source:
                image = source.convert("RGB")
            rectangle = paint.bounds(image, (262, 527, 341, 542), {BLUE})
            glyphs = paint.bounds(image, rectangle, {stock.NAVY})
            phases[tuple(rectangle)] = {"selection_bounds": rectangle, "glyph_bounds": glyphs}
            if not verified:
                try:
                    word = paint.text(image, rectangle, stock.NAVY, ocr, compact=True)
                    verified = word == filename
                except VisionError:
                    # The other caret phase can obscure a small filename glyph.
                    pass
            if len(phases) == 2 and verified:
                location["filename_paint"] = {
                    "label": filename, "selected": True, "phases": [phases[key] for key in sorted(phases)],
                }
                return
        except VisionError:
            pass
        time.sleep(.12)
    raise ProtocolError(f"Original selector did not verify both filename paint phases at {stage}")


def roster(image, ocr, hive):
    p = Paint(image, ocr)
    p.frame("profile", "Faction profile", (49, 49, 566, 244))
    p.frame("portrait", "Faction portrait", (54, 61, 187, 220), "profile", {(35, 59, 34)})
    p.frame("profile-text", "Faction profile quotation", (189, 61, 562, 199), "profile")
    p.frame("dialog", "Choose a Faction", (422, 456, 795, 596))
    p.text("title", "CHOOSE A FACTION", (524, 463, 692, 486), parent="dialog")
    for index, label in enumerate(wide.setup.FACTIONS):
        y = 495 + index * 19
        p.option(f"faction-{index}", label, (432, y, 784, y + 17),
                 index == (0 if hive else 1), "dialog", label_right=633)
        p.text(f"epithet-{index}", ("THE DESPOT", "THE SURVIVALIST", "THE FUNDAMENTALIST")[index],
               (633, y + 1, 781, y + 16), BLACK, f"faction-{index}")
    for key, label, left, right in (("other", "OTHER", 432, 549), ("ok", "OK", 551, 667),
                                     ("cancel", "CANCEL", 669, 784)):
        p.button(key, label, (left, 559, right, 581), "dialog")
    return p.location()


def name(image, ocr, hive):
    p = Paint(image, ocr)
    p.frame("dialog", "Enter Your Name", (332, 488, 795, 596))
    p.text("title", "ENTER YOUR NAME", (479, 494, 650, 517), parent="dialog")
    p.frame("field", "Leader name field", (342, 521, 786, 553), "dialog")
    p.text("prompt", "NAME (MALE):" if hive else "NAME (FEMALE):", (345, 526, 443, 545), PROMPT, "field")
    leader = "YANG" if hive else "SANTIAGO"
    entry = p.add("entry", "field", leader, (430, 525, 504, 546), {TEXT_FOCUS},
                  "painted-selection", "field", selected=True, focused=True)
    left, top, right, bottom = entry["bounds"]
    p.text("entry-label", leader, (left, top + 1, right, bottom - 1), BLACK, "entry")
    for key, label, left, right in (("gender", "CHANGE GENDER", 343, 488), ("ok", "OK", 490, 635),
                                     ("cancel", "CANCEL", 638, 784)):
        p.button(key, label, (left, 559, right, 581), "dialog")
    return p.location()


def participants(image, ocr, count, yes):
    p = Paint(image, ocr)
    p.frame("dialog", "Hotseat/Email Game", (179, 185 if count == 2 else 192, 620, 417))
    offset = 8 if count == 2 else 0
    p.text("title", "HOTSEAT/EMAIL GAME", (300, 199 - offset, 498, 220 - offset), parent="dialog")
    p.text("heading", "HUMAN-CONTROLLED FACTIONS CURRENTLY IN GAME:", (188, 226 - offset, 613, 248 - offset),
           parent="dialog")
    leaders = wide.setup.LEADERS[::-1] if count == 2 else wide.setup.LEADERS[:1]
    for index, leader in enumerate(leaders):
        y = 263 - offset + index * 17
        p.text(f"leader-{index}", leader, (189, y, 609, y + 17), parent="dialog")
    p.text("prompt", "DO YOU WISH TO ADD ANOTHER HUMAN PLAYER TO THIS GAME?",
           (189, 295 + offset, 611, 317 + offset), parent="dialog")
    for index, label in enumerate(("NO", "YES")):
        y = (321, 344)[index] + offset
        p.option(f"add-{label.lower()}", label, (190, y, 606, y + 20), index == int(yes), "dialog",
                 label_right=231)
    p.button("ok", "OK", (190, 370 + offset, 396, 392 + offset), "dialog")
    p.button("cancel", "CANCEL", (400, 370 + offset, 607, 392 + offset), "dialog")
    return p.location()


def briefing(image, ocr):
    p = Paint(image, ocr)
    p.frame("briefing", "Dogpile on the Hive", (228, 165, 571, 433))
    p.text("title", "DOGPILE ON THE HIVE", (299, 171, 501, 191), parent="briefing")
    p.frame("story", "Scenario briefing text", (234, 197, 566, 396), "briefing")
    p.lines("briefing", (238, 216, 561, 355), 8, "story", {0: "MISSION YEAR 2251", 5: "M.Y. 2300"})
    p.button("ok", "OK", (238, 398, 560, 419), "briefing")
    return p.location()


def hud_geometry(p, covered):
    img = p.image
    for key, label, box, color in (
        ("unit-pane", "Unit pane", (4, 400, 138, 596), hud.GREEN_OUTLINE),
        ("tile-pane", "Tile pane", (138, 400, 242, 533), hud.GREEN_OUTLINE),
        ("occupants", "Tile occupants", (138, 533, 546, 596), hud.GREEN_OUTLINE),
        ("status", "Central status", (260, 406, 542, 520), hud.GREEN_OUTLINE),
        ("information", "Central information", (267, 413, 502, 513), hud.DARK_OUTLINE),
        ("minimap", "Overview pane", (554, 431, 798, 554), (73, 108, 61)),
        ("campaign", "Campaign status", (557, 555, 678, 596), hud.DARK_OUTLINE),
    ):
        p.frame(key, label, box, colors={color})
    for key, label, box, point, glyph in (
        ("menu", "MENU", (0, 348, 132, 390), (20, 370), (22, 359, 108, 379)),
        ("commlink", "COMMLINK", (667, 348, 800, 391), (695, 373), (684, 360, 791, 381)),
    ):
        p.put(key, "button", label, hud.button_face(img, box, point, hud.HUD_BUTTON), "painted-control")
        p.text(key + "-label", label, glyph, hud.ORANGE_TEXT, key)
    p.add("turn", "button", "TURN COMPLETE", (555, 398, 798, 431), {hud.ORANGE_TEXT}, "painted-outline")
    p.text("turn-label", "TURN COMPLETE", (602, 403, 786, 425), hud.ORANGE_TEXT, "turn")
    for key, label, box, colors in (
        ("messages", "M", (508, 413, 534, 443), spatial.CONTROL_FILL),
        ("info", "I", (508, 479, 534, 510), spatial.CONTROL_FILL),
        ("globe", "Globe icon", (680, 557, 735, 594), {(53, 61, 115)} if covered else {PROMPT, BLUE}),
        ("overview", "Map display icon", (734, 554, 798, 597), {(53, 61, 115)}),
    ):
        p.add(key, "button", label, box, colors, "painted-icon")
    if not covered:
        p.add("minimap-land", "image", "Minimap land", (556, 464, 794, 553), {(80, 65, 51)},
              "painted-map-pixels", "minimap")


def campaign(p, energy):
    p.text("mission-year", "MISSION YEAR 2251", (560, 558, 676, 573), hud.TEAL_TEXT)
    p.text("energy", f"ENERGY: {energy}", (560, 573, 676, 589), hud.TEAL_TEXT, alternates=(f"ENEROY: {energy}",))


def covered(image, ocr, spartan):
    p = Paint(image, ocr)
    p.frame("handoff", "Next Player Turn", (168, 86, 631, 274))
    p.text("title", "HOTSEAT/EMAIL MULTIPLAYER", (278, 91, 524, 113), parent="handoff")
    p.text("heading", "NEXT PLAYER TURN", (313, 137, 482, 160), parent="handoff")
    leader = wide.setup.LEADERS[0 if spartan else 1]
    p.text("leader", leader, (285, 171, 511, 196), parent="handoff")
    p.text("masked-year", "MISSION YEAR 0", (340, 205, 460, 228), parent="handoff")
    p.text("password-prompt", "SET PASSWORD OR PRESS ENTER:", (179, 248, 373, 269), PROMPT, "handoff")
    caret_bounds(image)
    p.add("password", "field", "Empty password", PASSWORD_BOX, {(0, 0, 0)}, "painted-empty-field", "handoff",
          entered=False)
    p.button("save-exit", "SAVE AND EXIT", (178, 277, 397, 299), "handoff")
    p.button("ok", "OK", (400, 277, 620, 299), "handoff")
    black_fields = ([0, 0, 800, 86], [0, 86, 146, 342], [654, 86, 800, 342])
    if any(image.crop(box).getbbox() is not None for box in black_fields):
        raise VisionError("Original Classic handoff no longer masks the sampled map areas")
    for index, box in enumerate(black_fields):
        p.put(f"mask-sample-{index}", "region", "Black map cover sample", box, "black-pixel-region")
    if hud.TEAL_TEXT in set(image.crop((562, 559, 676, 590)).getdata()):
        raise VisionError("Original handoff exposes live campaign values")
    hud_geometry(p, covered=True)
    return {**p.location(), "black_mask_sample_regions": list(black_fields),
            "campaign_values_hidden": True}


def caret_bounds(image):
    left, top, right, bottom = PASSWORD_BOX
    pixels = [(x, y) for y in range(top, bottom) for x in range(left, right)
              if image.getpixel((x, y)) in (BLUE, PROMPT)]
    if not pixels:
        return None
    columns, rows = zip(*pixels, strict=True)
    if set(columns) != {377} or len(pixels) not in range(14, 19):
        raise VisionError("Original handoff password field contains text")
    return [min(columns), min(rows), max(columns) + 1, max(rows) + 1]


def measure_password_focus(driver, ocr, path, location):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        driver.snapshot(path)
        with ocr.Image.open(path) as image:
            bounds = caret_bounds(image.convert("RGB"))
        if bounds:
            password, = (entry for entry in location["elements"] if entry["id"] == "password")
            password["focused"] = True
            location["elements"].append(
                paint.element("password-caret", "caret", "Password caret", bounds, "glyph-pixels", "password"))
            return
        time.sleep(.1)
    raise ProtocolError("Original handoff password focus was never visible")


def guides(image, ocr, hive, vendetta=False):
    p = Paint(image, ocr)
    if vendetta:
        p.frame("vendetta", "Vendetta alert", (168, 86, 630, 218))
        p.lines("Vendetta", (178, 102, 621, 189), 5, "vendetta", {0: "PROnounced VENDETTA"})
        p.button("vendetta-ok", "OK", (178, 196, 620, 219), "vendetta")
    if hive:
        p.frame("guide", "Probe Team welcome guide", (7, 353, 344, 595))
        p.lines("Probe Team guide", (22, 376, 324, 545), 9, "guide", {2: "DISCIPLINE TUBES", 3: "PROBE TEAM"})
        p.button("tour", "TOUR", (23, 556, 173, 578), "guide")
        p.button("close", "CLOSE", (175, 556, 326, 578), "guide")
        area = (168, 215, 435, 358) if vendetta else (171, 200, 438, 358)
    else:
        p.frame("guide", "Trained Chaos Speeder guide", (6, 437, 445, 595))
        p.lines("Speeder guide", (21, 463, 429, 546), 5, "guide", {0: "TRAINED CHAOS SPEEDER"})
        p.button("close", "CLOSE", (23, 556, 426, 578), "guide")
        area = (220, 188, 439, 440)
    p.add("guide-pointer", "line", "Tutorial pointer", area, {(116, 192, 160)}, "painted-connector", "guide")
    campaign(p, 449 if hive else 486)
    return p.location()


def selected_unit(p, spartan):
    unit, home, movement, tile = (
        ("TRAINED CHAOS SPEEDER", "ASSASSIN'S REDOUBT", 3, (8, 48)) if spartan
        else ("PROBE TEAM", "DISCIPLINE TUBES", 2, (20, 42))
    )
    p.text("selected-unit", unit, (10, 469, 132, 483), hud.GREEN_TEXT)
    p.text("unit-home", home, (10, 504, 132, 516), hud.GREEN_TEXT,
           alternates=("CISCIPLINE TUBES",) if not spartan else ())
    p.text("unit-moves", f"MOVES: {movement}", (10, 516, 132, 528), hud.GREEN_TEXT)
    p.text("unit-orders", "NO ORDERS", (10, 526, 132, 538), hud.GREEN_TEXT)
    p.text("selected-tile", f"({tile[0]},{tile[1]})", (186, 511, 240, 529), hud.GREEN_TEXT)
    return {"name": unit, "home": home, "moves": movement, "tile_xy": list(tile)}


def active(image, ocr, spartan):
    p = Paint(image, ocr)
    hud_geometry(p, covered=False)
    campaign(p, 486 if spartan else 449)
    actor = selected_unit(p, spartan)
    labels = (
        (("SHENG-JI YANG BASE", (134, 14, 249, 30), (0, 97, 235)),
         ("YANG MINE", (444, 12, 519, 29), (0, 97, 235)),
         ("FACTORY MAZE", (678, 80, 763, 98), (0, 97, 235)),
         ("ASSASSIN'S REDOUBT", (368, 216, 501, 235), stock.GRAY_TEXT)) if spartan else
        (("DEEP PASSAGES", (145, 61, 242, 79), (0, 97, 235)),
         ("WORKING MAN HOLD", (368, 85, 485, 103), (0, 97, 235)),
         ("THE HIVE", (594, 127, 654, 147), (0, 97, 235)),
         ("FACTORY MAZE", (100, 224, 183, 243), (0, 97, 235)),
         ("DISCIPLINE TUBES", (374, 229, 494, 247), (0, 97, 235)),
         ("WORKER'S NEST", (581, 326, 677, 344), (0, 97, 235)))
    )
    for index, (label, box, color) in enumerate(labels):
        p.text(f"base-label-{index}", label, box, color, alternates=("FACTOR MAZE", "FACTONY MAZE") if label == "FACTORY MAZE" else ())
    return {**p.location(), "selected_actor": actor}


def objectives(image, ocr, spartan):
    p = Paint(image, ocr)
    p.frame("objectives", "Dogpile scenario objectives", (168, 86, 630, 255))
    p.text("title", "DOGPILE ON THE HIVE", (310, 91, 485, 115), parent="objectives")
    p.text("goal", "OBJECTIVES: CONTROL AS MANY OBJECTIVE BASES AS POSSIBLE BY M.Y. 2300",
           (177, 137, 622, 157), parent="objectives")
    score = 0 if spartan else 11
    p.text("counter", f"OBJECTIVE BASES CURRENTLY UNDER YOUR CONTROL: {score}",
           (241, 188, 560, 211), parent="objectives")
    p.button("ok", "OK", (178, 233, 620, 256), "objectives")
    campaign(p, 486 if spartan else 449)
    return {**p.location(), "controlled_objective_bases": score, "deadline": 2300}


def warning(image, ocr, yes):
    p = Paint(image, ocr)
    p.frame("warning", "Operations Director end-turn warning", (230, 86, 569, 236))
    p.text("title", "OPERATIONS DIRECTOR", (307, 92, 489, 115), parent="warning")
    p.lines("End-turn warning", (238, 122, 562, 157), 2, "warning", {0: "HAVE NOT YET MOVED", 1: "REALLY WANT"})
    p.option("cancel", "CANCEL.", (240, 164, 557, 184), not yes, "warning")
    p.option("yes", "YES, END THE TURN.", (240, 186, 557, 206), yes, "warning")
    p.button("ok", "OK", (239, 213, 558, 236), "warning")
    campaign(p, 449)
    return p.location()


def references():
    world = validate_observations(read_json(WORLD), read_json(native.CASES))
    transfer = validate_observations(read_json(TRANSFER), read_json(pbem.CASES))
    world_case, = world.values()
    transfer_case, = transfer.values()
    return (
        {point["id"]: point["state"] for point in world_case["checkpoints"]},
        {point["id"]: point["world"] for point in transfer_case["trace"] if "world" in point},
        transfer_case["activation_changes"],
    )


def world_readback(driver):
    with ExitStack() as close:
        memory = native.ClassicMemory(driver)
        close.callback(memory.close)
        old_projection = native.read_locations(memory)
    fixed = homes.read_homes(driver, old_projection)
    units = [{**unit, "home_slot": home["home_slot"]}
             for unit, home in zip(old_projection["units"], fixed, strict=True)]
    return old_projection, {**old_projection, "units": units}


def compare_worlds(worlds):
    wide_world, transfer, expected_changes = references()
    for compact_stage, wide_stage in (("hive-map-ready", "hive-map-ready"),
                                      ("spartan-map-ready", "spartan-objectives-closed")):
        if worlds[compact_stage][0] != wide_world[wide_stage]:
            raise ProtocolError(f"Original compact Dogpile differs from wide native {wide_stage}")

    hive = worlds["hive-map-ready"][1]
    spartan = worlds["spartan-map-ready"][1]
    for stage, (legacy, observed) in worlds.items():
        expected = spartan if stage.startswith("spartan-") else hive
        if observed != expected:
            raise ProtocolError(f"Original Dogpile native world at {stage} differs from its active stage")
        if legacy["map"] != observed["map"] or observed["map"] != hive["map"]:
            raise ProtocolError(f"Original Dogpile native map changed at {stage}")

    for compact_stage, wide_stage in (("covered-spartan", "sender-spartan-covered"),
                                      ("spartan-map-ready", "recipient-spartan-map")):
        current = worlds[compact_stage][1]
        actor_projection = {
            "map_dimensions": [current["map"]["width"], current["map"]["height"]],
            **{key: current[key] for key in ("players", "bases", "units", "neutral_unit_ids", "checks")},
        }
        if actor_projection != transfer[wide_stage]:
            raise ProtocolError(f"Original compact Dogpile does not match the earlier {wide_stage} actor state")

    changes = []
    fields = ("raw_order", "raw_moves_spent")
    for previous, current in zip(hive["units"], spartan["units"], strict=True):
        if previous == current:
            continue
        if previous["owner"] != 5 or any(current[key] != old for key, old in previous.items() if key not in fields):
            raise ProtocolError("Original Classic Spartan activation changed an unrelated native field")
        changes.append({
            "native_slot": current["native_slot"],
            **{field + "_before": previous[field] for field in fields},
            **{field + "_after": current[field] for field in fields},
        })

    if changes != expected_changes:
        raise ProtocolError("Original Classic Spartan activation differs from independent PBEM activation")
    return changes


def observe_route(driver, ocr, folder):
    trace, worlds = [], {}

    def observe(stage, reader, *args, map_loaded=False):
        location = settling.settle(driver, ocr, folder / f"{stage}.png", lambda image: reader(image, ocr, *args))
        point = {"id": stage, "locations": location}
        if map_loaded:
            worlds[stage] = world_readback(driver)
            point["world_reference"] = "spartan-map-ready" if stage.startswith("spartan-") else "hive-map-ready"
        trace.append(point)
        return location

    def click(location, key, double=False):
        element, = (entry for entry in location["elements"] if entry["id"] == key)
        stock.click(driver, element["bounds"], stock.center(element["bounds"]), double=double)

    def select_menu(location, label):
        button, = (entry for entry in location["buttons"] if entry["label"] == label)
        stock.click(driver, button["plate_bounds"], stock.center(button["plate_bounds"]))

    def review():
        subprocess.run(["xdotool", "key", "--clearmodifiers", "equal"], env=driver.env, check=True, timeout=10)

    main = observe("title-menu", title, "main")
    select_menu(main, "MULTIPLAYER")
    prompt = observe("transport-default", transport, False)
    click(prompt, "transport-4")
    prompt = observe("transport-hotseat", transport, True)
    click(prompt, "ok")
    start = observe("hotseat-menu", title, "session")
    select_menu(start, "MULTIPLAYER SCENARIO")
    root = observe("scenario-root", selector, "root")
    click(root, "row-1", double=True)
    directories = observe("scenario-folders", selector, "folders")
    measure_filename_phases(driver, ocr, folder, "scenario-folders", "1EXPLORE", directories)
    target, = (entry["id"] for entry in directories["elements"]
               if entry["role"] == "option" and entry["label"] == "MP--2 PLAYERA")
    click(directories, target, double=True)
    scenario = observe("dogpile-selected", selector, "scenario")
    measure_filename_phases(driver, ocr, folder, "dogpile-selected", wide.setup.FILENAME, scenario)
    click(scenario, "ok")
    difficulty = observe("difficulty", title, "difficulty")
    select_menu(difficulty, "CITIZEN")
    faction = observe("spartan-roster", roster, False)
    click(faction, "ok")
    identity = observe("spartan-name", name, False)
    click(identity, "ok")
    seats = observe("one-human", participants, 1, False)
    click(seats, "add-yes")
    seats = observe("add-human", participants, 1, True)
    click(seats, "ok")
    faction = observe("second-roster", roster, False)
    click(faction, "faction-0")
    faction = observe("hive-roster", roster, True)
    click(faction, "ok")
    identity = observe("hive-name", name, True)
    click(identity, "ok")
    seats = observe("two-humans", participants, 2, False)
    click(seats, "ok")
    story = observe("briefing", briefing)
    click(story, "ok")

    handoff = observe("covered-hive", covered, False, map_loaded=True)
    measure_password_focus(driver, ocr, folder / "covered-hive-caret.png", handoff)
    click(handoff, "ok")
    overlays = observe("hive-vendetta-and-guide", guides, True, True, map_loaded=True)
    click(overlays, "vendetta-ok")
    guide = observe("hive-probe-guide", guides, True, map_loaded=True)
    click(guide, "close")
    hive = observe("hive-map-ready", active, False, map_loaded=True)
    review()
    score = observe("hive-objectives", objectives, False, map_loaded=True)
    click(score, "ok")
    restored = observe("hive-objectives-closed", active, False, map_loaded=True)
    if restored != hive:
        raise ProtocolError("Original Classic Hive objective review changed the measured map locations")
    click(hive, "turn")
    warn = observe("warning-default", warning, False, map_loaded=True)
    click(warn, "ok")
    recovered = observe("warning-canceled", active, False, map_loaded=True)
    if recovered != hive:
        raise ProtocolError("Original Classic end-turn Cancel did not restore the active Hive map")
    click(hive, "turn")
    reopened = observe("warning-reopened", warning, False, map_loaded=True)
    if reopened != warn:
        raise ProtocolError("Original Classic reopened warning differs from its first paint")
    click(reopened, "yes")
    proceed = observe("warning-yes", warning, True, map_loaded=True)
    click(proceed, "ok")
    handoff = observe("covered-spartan", covered, True, map_loaded=True)
    measure_password_focus(driver, ocr, folder / "covered-spartan-caret.png", handoff)
    click(handoff, "ok")
    observe("spartan-speeder-guide", guides, False, map_loaded=True)
    review()
    score = observe("spartan-objectives", objectives, True, map_loaded=True)
    click(score, "ok")
    observe("spartan-map-ready", active, True, map_loaded=True)

    changes = compare_worlds(worlds)
    for point in trace:
        if point["id"] in ("hive-map-ready", "spartan-map-ready"):
            point["world"] = worlds[point["id"]][1]
            del point["world_reference"]
    return trace, changes


def capture(driver, ocr, folder, inputs):
    scenario = driver.executable.parent / "scenarios" / inputs["scenario"]
    if sha256(scenario.read_bytes()).hexdigest() != inputs["scenario_sha256"]:
        raise ProtocolError("Unsupported original shipped Dogpile scenario fingerprint")
    display = subprocess.check_output(["xrandr", "--current"], env=driver.env, text=True, timeout=10).splitlines()[0]
    if "current 800 x 600, maximum 800 x 600" not in display:
        raise ProtocolError(f"Original fixture lacks a physical 800×600 display: {display}")
    small.start(driver)
    trace, changes = observe_route(driver, ocr, folder)
    return {
        "space": spatial.VIEWPORT_SPACE,
        "size": inputs["viewport"],
        "scenario_sha256": inputs["scenario_sha256"],
        "reference_checks": {
            "wide_active_worlds": ["hive-map-ready", "spartan-objectives-closed"],
            "wide_pbem_actors": ["sender-spartan-covered", "recipient-spartan-map"],
            "native_home_byte_offset": homes.HOME_OFFSET,
        },
        "activation_changes": changes,
        "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Classic compact Dogpile case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-dogpile-800-", dir=args.artifacts))
    with ExitStack() as close:
        ocr = MenuVision()
        close.callback(ocr.close)
        driver = small.classic_800(args.assets, args.wine, folder)
        close.callback(driver.close)
        output = capture(driver, ocr, folder, case["input"])
        (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
        metadata = dict(driver.metadata, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
