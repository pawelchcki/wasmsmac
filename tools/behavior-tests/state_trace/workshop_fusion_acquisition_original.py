#!/usr/bin/env python3
"""Trace original Fusion research, prototype creation and the production choice."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_air_superiority_original as air
from state_trace import workshop_fuel_nanocells_original as world
from state_trace import workshop_repair_bay_original as repair
from ui import classic_hq_reports_original as hq
from ui import first_city_locations_original as city
from ui import scout_patrol_locations_original as projection
from ui import spatial
from ui import workshop_fusion_original as fusion
from ui import workshop_queued_upgrade_original as queue_ui
from ui import workshop_research_auto_design_original as research
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-fusion-acquisition.json"
DOCUMENT = DIRECTORY / "design-workshop-fusion-acquisition.md"
SHARED = air.shared
SIZE = [1024, 768]
HOME = (19, 67)
FISSION, FUSION, GATLING = 64, 65, 7
TECHNOLOGY = 10
STARTING_TECHS, ACQUIRED_TECHS = [6, 7, 30], [6, 7, 10, 30]
BLUE = (92, 124, 188)
BLACK = (0, 0, 0)


def fingerprint():
    digest = hashlib.sha256()
    for reader in (air, world, repair, fusion):
        digest.update(reader.fingerprint().encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT, *(Path(reader.__file__) for reader in
                   (research, queue_ui, city, projection))):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def prepare_source(driver, fixture):
    if fixture["starting_technologies"] != ["Algor", "Super"] or fixture["faction_research_bonus_per_base"] != 12:
        raise ProtocolError("Original Fusion research requires its declared source")
    sources = research.install_fixture(driver, fixture)
    gaia, = (p for p in (driver.work / "game").iterdir() if p.name.casefold() == "gaians.txt")
    prior = gaia.read_bytes()
    marker = b"TECH, Ecology, SOCIAL,"
    if prior.count(marker) != 1:
        raise ProtocolError("Original Fusion research source lacks a unique Gaian Ecology marker")
    final = prior.replace(marker, b"TECH, Ecology, TECH, Algor, TECH, Super, SOCIAL,")
    gaia.write_bytes(final)
    sources["gaian_source"]["controlled_sha256"] = hashlib.sha256(final).hexdigest()
    return sources


def native(driver, picker=False):
    state = world.native(driver)
    memory = fusion.STARTUP.NativeMemory(driver)
    stock = fusion.STOCK
    try:
        state["designs"] = stock.read_prototypes(memory, 1)
        state["workshop_open"] = bool(memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1)
        state["draft"] = stock.read_draft(memory, 1) if state["workshop_open"] else None
        state["queues"] = {}
        for base in state["world"]["bases"]:
            anchors = research.production.anchors
            address = memory.address(anchors.BASES_ADDRESS + base["runtime_id"] * anchors.BASE_RECORD_BYTES)
            n, project, *waiting = struct.unpack("<11i", memory.read(address + research.production.QUEUE_SIZE_OFFSET, 44))
            if not 0 <= n <= len(waiting) or project != base["project_id"]:
                raise VisionError("Original Fusion city queue has not settled")
            state["queues"][str(base["runtime_id"])] = {"current": project, "waiting": waiting[:n]}
            if picker and base["owner"] == 1:
                state["picker"] = research.obsolete.native_picker(memory, address)
    finally:
        memory.close()
    return state


def glyph(image, vision, identity, region, color, label, parent=None):
    row = research.glyph(image, vision.vision, identity, region, color, parent)
    if row["label"] != label:
        raise VisionError(f"Original Fusion {identity} read {row['label']}, expected {label}")
    return row


def research_goals(image, vision, initial):
    if initial:
        left, top, width, height, columns = 38, 24, 237, 345, 4
        names = (("DOCTRINE: MOBILITY",), ("PROGENITOR PSYCH",), ("BIOGENETICS",), ("INFORMATION NETWORKS",),
                 ("FUSION POWER",), ("INDUSTRIAL BASE",), ("SOCIAL PSYCH",), ("APPLIED PHYSICS",))
    else:
        left, top, width, height, columns = 49, 176, 185, 385, 5
        names = (("DOCTRINE: MOBILITY",), ("PROGENITOR PSYCH",), ("BIOGENETICS",),
                 ("INFORMATION", "NETWORKS"), ("APPLIED PHYSICS",))
    boxes = research.NESTED.FRAME
    items = [element("research-header", "panel", "Select Research Goal",
                     bounds(image, (left, top, 988, top + 28), boxes), "painted-frame"),
             glyph(image, vision, "research-title", (389, top + 3, 644, top + 27), research.CARD_BLUE,
                   "SELECT RESEARCH GOAL", "research-header")]
    for index, lines in enumerate(names):
        row, col = divmod(index, columns)
        x, y = left + 1 + width * col, top + 30 + height * row
        identity = f"goal-{index}"
        rect = bounds(image, (x, y, x + width - 3, y + height - 2), boxes)
        items.append(element(identity, "option", " ".join(lines), rect, "painted-frame", selected=
                             image.getpixel((x + 5, y + 6)) in {(14, 34, 67), (27, 33, 31)}))
        for i, label in enumerate(lines):
            scope = (x + 3, y + 4 + 24 * i, x + width - 4, y + 28 + 24 * i)
            items.append(glyph(image, vision, f"{identity}-label-{i}", scope, research.TEAL, label, identity))
    return items


def dialog(image, vision, kind, selection=None):
    title = "PRODUCTION CHIEF" if kind == "production" else "CHIEF ENGINEER"
    title_row = glyph(image, vision, "title", (350, 260, 674, 281), BLUE, title, "dialog")
    items = [element("dialog", "dialog", title,
                     bounds(image, (150, 251, 872, 548), {(73, 108, 61)}), "painted-frame"), title_row]
    if kind == "production":
        expected = (
            "SHALL I UPGRADE ALL FUTURE GATLING INFANTRY (5-1-1) PRODUCTION TO THE GATLING SQUAD (5-1-1*2) MODEL",
            "AT NO COST?",
        )
        lines = ((178, 289, 843, 310), (178, 310, 839, 329))
        buttons = (("yes", "YES.", 340), ("no", "NO.", 362), ("all", "YES TO ALL.", 384), ("ok", "OK", 414))
    else:
        expected = ("ALL OF OUR PROTOTYPES HAVE BEEN MODIFIED TO USE THE NEW FUSION REACTOR.",)
        lines = ((178, 289, 843, 314),)
        buttons = (("ok", "OK", 322),)
    for index, (region, label) in enumerate(zip(lines, expected, strict=True)):
        raw = (research.glyph(image, vision.vision, "production-message", region, BLUE)["label"]
               if kind == "production" else text(image, region, BLUE, vision.vision))
        observed = raw.replace("}", ")").replace("SHALL |", "SHALL I")
        if observed != label:
            raise VisionError(f"Original {title} text differs: {observed}")
        items.append(element(f"message-{index}", "text", observed, bounds(image, region, {BLUE}),
                             "glyph-pixels", "dialog"))
    for identity, label, y in buttons:
        focused = image.getpixel((700, y + 8)) in research.audio.SELECTED_FACE
        if identity != "ok" and focused != (identity == selection):
            raise VisionError("Original Production Chief choice focus has not settled")
        choice = identity != "ok"
        items.append(element(identity, "option" if choice else "button", label,
                             bounds(image, (180, y, 842, y + 22), spatial.CONTROL_FILL),
                             "painted-control", "dialog", **({"selected": focused} if choice else {})))
        scope = (183, y + 2, 296, y + 19) if choice else (489, y + 2, 533, y + 19)
        item = research.glyph(image, vision.vision, identity + "-label", scope, BLACK, identity)
        if item["label"] != label and (label, item["label"]) != ("YES.", "YOS."):
            raise VisionError(f"Original {title} choice differs: {item['label']}")
        items.append(dict(item, label=label))
    return items


def breakthrough(image, vision):
    cyan = (173, 196, 192)
    items = [element("breakthrough", "dialog", "Fusion Power breakthrough",
                     bounds(image, (240, 87, 785, 682), {(73, 108, 61)}), "painted-frame"),
             glyph(image, vision, "breakthrough-caption", (314, 100, 711, 123), research.BLUE,
                   "OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!", "breakthrough"),
             glyph(image, vision, "breakthrough-technology", (367, 129, 664, 174), cyan, "FUSION POWER", "breakthrough"),
             element("technology-emblem", "image", "Fusion Power emblem",
                     bounds(image, (406, 176, 616, 339), {cyan}), "painted-illustration-pixels", "breakthrough")]
    for identity, area, heading, title, labels in (
        ("facilities", (251, 344, 511, 445), (275, 346, 493, 366), "BASE FACILITIES",
         (((251, 370, 508, 389), "FUSION LAB"),)),
        ("technologies", (512, 344, 773, 445), (541, 346, 740, 366), "TECHNOLOGIES",
         (((513, 369, 770, 387), "ADV. ECOLOGICAL ENGINEERING"), ((513, 386, 770, 406), "ORGANIC SUPERLUBRICANT"))),
        ("unit-advances", (251, 446, 511, 548), (278, 447, 494, 468), "UNIT ADVANCES",
         (((251, 471, 503, 491), "FUSION REACTOR"),)),
        ("miscellaneous", (512, 446, 773, 548), (539, 447, 746, 468), "MISCELLANEOUS",
         (((513, 471, 768, 491), "ENGINEER"),)),
    ):
        items.extend((element(identity, "panel", title, bounds(image, area, research.NESTED.FRAME), "painted-frame", "breakthrough"),
                      glyph(image, vision, identity + "-title", heading, research.BLUE, title, identity)))
        for i, (scope, label) in enumerate(labels):
            items.append(glyph(image, vision, f"{identity}-item-{i}", scope, research.BLUE, label, identity))
    for i, y in enumerate((550, 578, 592)):
        items.append(research.glyph(image, vision.vision, f"quoted-line-{i}", (251, y, 706, y + 15),
                                    research.GREEN, "breakthrough"))
    for name, region in (("quote-audio", (707, 600, 740, 638)), ("datalinks", (741, 600, 770, 638))):
        items.append(element(name, "button", None, bounds(image, region, {(53, 61, 115), (164, 176, 232)}),
                             "painted-control", "breakthrough"))
    items.extend((element("breakthrough-ok", "button", "OK", bounds(image, (250, 647, 775, 674), spatial.CONTROL_FILL),
                          "painted-control", "breakthrough"),
                  glyph(image, vision, "breakthrough-ok-label", (470, 649, 553, 669), BLACK, "OK", "breakthrough-ok")))
    return items


def map_paint(image, vision, state, show_city=True):
    items = world.MEASURED.surface(image, state, vision)
    paint_year = next(row["label"] for row in items if row["id"] == "mission-year")
    if paint_year != f"MISSION YEAR {2100 + state['world']['turn']}":
        raise VisionError(f"Original Fusion mission year paint differs: {paint_year}")
    from_ui, reserve = hq.map_reserves(image, vision.vision)
    if reserve["amount"] != state["energy"]["1"]:
        raise VisionError("Original Fusion treasury has not settled")
    items.append(element("treasury-caption", "text", from_ui["label"], from_ui["bounds"], "glyph-pixels"))
    items.append(element("treasury", "text", f"ENERGY: {reserve['amount']}", reserve["bounds"], "glyph-pixels"))
    tile_scope = (180, 673, 241, 698)
    if text(image, tile_scope, SHARED.hud.GREEN_TEXT, vision.vision, compact=True) != "(19,67)":
        raise VisionError("Original Fusion HUD tile differs from the home projection")
    items.append(element("tile-coordinates", "text", "(19,67)",
                         bounds(image, tile_scope, {SHARED.hud.GREEN_TEXT}), "glyph-pixels", "map-tile-pane"))
    if show_city:
        x, y = projection.pixel_for(HOME, state["camera"])
        items.append(glyph(image, vision, "map-home-label", (x - 70, y + 15, x + 70, y + 31), (16, 228, 0), "GAIA'S LANDING"))
    return items


def city_paint(image, vision, state):
    items = research.city_layout(image, vision.vision)
    queue = state["queues"]["0"]
    items.append(element("city-queue", "panel", "City production queue",
                         bounds(image, (139, 570, 242, 713), {city.OUTLINE, city.INSET}), "painted-frame"))
    items.append(element("queue-button", "button", "QUEUE", bounds(image, (140, 571, 240, 596), spatial.CONTROL_FILL),
                         "painted-control", "city-queue"))
    active = {1: "FORMERS", FISSION: "GATLING INFANTRY", FUSION: "GATLING SQUAD"}[queue["current"]]
    if queue["current"] == FISSION:
        for index, (region, name) in enumerate((((6, 636, 135, 654), "GATLING"), ((6, 653, 135, 669), "INFANTRY"))):
            items.append(glyph(image, vision, f"active-project-{index}", region, (53, 61, 115), name))
    else:
        items.append(glyph(image, vision, "active-project", (7, 636, 135, 655), (53, 61, 115), active))
    for i, y in enumerate(range(598, 710, 14)):
        ident = f"city-queue-{i}"
        native_id = queue["waiting"][i] if i < len(queue["waiting"]) else None
        display = queue_ui.QUEUE.EMPTY_INK if native_id is None else queue_ui.QUEUE.FILLED_INK
        selected = image.getpixel((150, y)) in queue_ui.earlier_queue.CITY.SELECTED_TAB
        ink = BLACK if selected else display
        box = (148, y + 2, 235, y + 14)
        caption = {FISSION: "Gatling Infantry", FUSION: "Gatling Squad", None: "Empty Slot"}[native_id]
        items.append(element(ident, "text", f"{i + 1}. {caption}", bounds(image, box, {ink}),
                             "native-item-and-glyphs", "city-queue", native_id=native_id, selected=selected))
    return items


def picker_paint(image, vision, state, screen):
    items = city_paint(image, vision, state)
    palette = queue_ui.earlier_queue.PICKER
    nav = queue_ui.earlier_queue.NAVAL
    picker = state["picker"]
    options = picker["options"]
    for index in range(20):
        identity = f"option-{index}"
        left, top, right, bottom = region = nav.native_cell_region(index)
        option = options[index] if index < len(options) else None
        selected = image.getpixel((left + 5, top + 2)) == palette.FOCUS_COLOR
        if selected != (index == picker["selected_index"]):
            raise VisionError("Original Fusion production picker focus differs from its native index")
        items.append(element(identity, "option", option["label"] if option else None,
                             bounds(image, region, palette.CARD_EDGE), "painted-frame", selected=selected,
                             occupied=option is not None, native_id=option["native_id"] if option else None))
        if option is None:
            continue
        wrapped = "hunter-seeker" in option["label"].casefold()
        head = (left + 3, top + 5, right - 2, top + (36 if wrapped else 22))
        title_palette = palette.TITLE_COLORS | {(218, 134, 119), (173, 196, 192)}
        items.append(element(identity + "-title", "text", option["label"], bounds(image, head, title_palette),
                             "native-text-and-glyphs", identity))
        info = (left + 2, top + 76, right - 2, bottom - 1)
        items.append(element(identity + "-details", "text", " / ".join(option["details"]),
                             bounds(image, info, {palette.DETAIL_COLOR}), "native-text-and-glyphs", identity))
    footer = queue_ui.QUEUE.FOOTER if screen == "queue" else research.production.FOOTER
    for name, search in footer:
        rect = bounds(image, search, spatial.CONTROL_FILL)
        left, top, right, bottom = rect
        identity = f"picker-{name}"
        items.extend((element(identity, "button", name.upper(), rect, "painted-control"),
                      glyph(image, vision, identity + "-label", (left + 4, top + 2, right - 4, bottom - 2),
                            BLACK, name.upper(), identity)))
    return items


def workshop_footer(image, vision):
    nested = research.NESTED
    stock = fusion.STOCK
    items = [glyph(image, vision, "workshop-caption", (386, 582, 645, 608), stock.WORKSHOP_TEXT, "DESIGN WORKSHOP"),
             research.glyph(image, vision.vision, "draft-status", (297, 647, 729, 674), stock.WORKSHOP_TEXT)]
    for name, box in (("roster-scroll-left", (9, 709, 27, 755)), ("roster-scroll-right", (746, 709, 762, 755))):
        items.append(element(name, "button", None, bounds(image, box, {(53, 61, 115), (17, 50, 79)}),
                             "painted-control"))
    for cell in nested.roster_cells(image, image.load()):
        identity = f"roster-{cell['column']}"
        x, y, right, _ = box = cell["bounds"]
        title = (x + 3, y + 2, right - 3, y + 14)
        white = nested.measure_glyph(image, title, (255, 255, 255))
        ink = (255, 255, 255) if white else nested.ROSTER_GLYPH
        stats = nested.measure_glyph(image, (x + 3, y + 34, right - 3, y + 49), ink)
        if white:
            visible = text(image, title, ink, vision.vision).replace("{", "(")
            if visible != "OBSOLETE (1)":
                raise VisionError(f"Original Fusion obsolete summary label differs: {visible}")
            label = element(identity + "-label", "text", visible, white, "glyph-pixels", identity)
        elif stats:
            label = research.glyph(image, vision.vision, identity + "-label", title, ink, identity)
        else:
            label = element(identity + "-label", "text", None,
                            bounds(image, (x + 3, y + 2, right - 3, y + 24), {ink}), "glyph-pixels", identity)
        if stats:
            items.append(element(identity + "-stats", "text", None, stats, "glyph-pixels", identity))
        selected = image.getpixel((x + 25, y + 34)) in {(27, 33, 31), (14, 34, 67)}
        items.extend((element(identity, "option", label["label"], box, "painted-frame", selected=selected,
                              occupied=stats is not None), label))
    for button in nested.preset_buttons(image, image.load(), vision.vision):
        identity = f"preset-{button['row']}-{button['column']}"
        items.extend((element(identity, "button", button["label"], button["bounds"], "painted-control"),
                      element(identity + "-label", "text", button["label"], button["glyph_bounds"],
                              "glyph-pixels", identity)))
    return items


def workshop_stats(image, vision, ink):
    scope = (461, 421, 560, 443)
    row = research.glyph(image, vision.vision, "design-stats", scope, ink)
    left, top, right, bottom = row["bounds"]
    # The leading digit in the original bitmap preview is misread in line mode.
    # The first blank pixel column separates it from the painted hyphen.
    first_end = next((x for x in range(left + 1, right)
                      if not any(image.getpixel((x, y)) == ink for y in range(top, bottom))), None)
    if first_end is None or not row["label"] or not row["label"][0].isdigit():
        raise VisionError("Original Workshop preview lacks a separable leading statistic")
    ocr = vision.vision
    mask = fusion.STOCK.label_mask(image, (left, top, first_end, bottom), ink, ocr)
    ocr.tess.TessBaseAPISetPageSegMode(ocr.handle, 13)  # raw line, without line heuristics
    try:
        readings = [ocr.text(mask.resize((mask.width * scale, mask.height * scale), ocr.Image.Resampling.LANCZOS))
                    for scale in (4, 5, 6)]
    finally:
        ocr.tess.TessBaseAPISetPageSegMode(ocr.handle, 7)
    if len(set(readings)) != 1 or len(readings[0]) != 1 or not readings[0].isdigit():
        raise VisionError(f"Original Workshop preview leading digit is ambiguous: {readings}")
    return dict(row, label=readings[0] + row["label"][1:])


def workshop_view(driver, image, frame, vision):
    render = fusion.STOCK.read_render(image, 1, vision.vision)
    ink = fusion.STOCK.WORKSHOP_TEXT
    items = [research.glyph(image, vision.vision, "preview-name", (386, 202, 638, 225), ink),
             element("material-quote", "text", f"COST: {render['cost_minerals']}",
                     bounds(image, (470, 225, 551, 241), {ink}), "glyph-pixels"),
             workshop_stats(image, vision, ink),
             research.glyph(image, vision.vision, "reactor-name", (679, 230, 777, 247), fusion.STOCK.PICKER_LABEL,
                            "workshop-control-reactor"),
             research.glyph(image, vision.vision, "reactor-power", (682, 246, 775, 259), ink,
                            "workshop-control-reactor")]
    status = (433, 240, 597, 258)
    if research.NESTED.measure_glyph(image, status, ink):
        items.append(research.glyph(image, vision.vision, "prototype-status", status, ink))
    window, controls = fusion.geometry.measure_open(driver, frame, vision)
    items.append(element("workshop-window", "window", "Design Workshop", window["client_bounds"], "native-rect"))
    for identity, pair in controls.items():
        rect = pair["painted_bounds"]
        role = "button" if identity in fusion.geometry.geometry.BUTTONS else "card"
        label = identity.replace("-", " ").upper()
        control = "workshop-control-" + identity
        items.append(element(control, role, label, rect, "native-rect-and-paint", "workshop-window"))
        if role == "button":
            x, y, right, bottom = rect
            items.append(glyph(image, vision, control + "-label", (x + 3, y + 2, right - 3, bottom - 2),
                               BLACK, label, control))
    return items + workshop_footer(image, vision)


def current_design(state, slot):
    row, = (row for row in state["designs"] if row["slot"] == slot)
    return row


def validate_choice(before, after, accepted):
    expected_world = deepcopy(before["world"])
    expected_queues = deepcopy(before["queues"])
    expected_designs = deepcopy(before["designs"])
    if accepted:
        expected_world["bases"][0]["project_id"] = FUSION
        expected_queues["0"] = {"current": FUSION, "waiting": [FUSION]}
    else:
        legacy, = (row for row in expected_designs if row["slot"] == FISSION)
        legacy["obsolete_for_player"] = False
    if (after["world"] != expected_world or after["queues"] != expected_queues or after["designs"] != expected_designs
            or any(after[key] != before[key] for key in ("energy", "native_minerals", "selection", "editor"))):
        raise ProtocolError("Original Fusion production reply altered more than the observed queue or obsolete status")


def capture(args, case, directory):
    fixture = case["input"]
    if (tuple(fixture["home_tile"]), fixture["original_prototype"], fixture["production_decision"]) not in (
            (HOME, FISSION, "no"), (HOME, FISSION, "yes")):
        raise ProtocolError("Original Fusion research requires its declared city, prototype and production reply")
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original Fusion research needs 4 GiB of disposable scratch")
    accept = fixture["production_decision"] == "yes"
    with ExitStack() as close:
        observer = fusion.STARTUP.base.FactionVision()
        close.callback(observer.vision.close)
        vision = SHARED.pods.ColonyVision()
        close.callback(vision.vision.close)
        driver = fusion.STARTUP.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = prepare_source(driver, fixture)
        research.setup(driver, observer, vision, directory, fixture["seed"])
        opening = native(driver)
        legacy = current_design(opening, FISSION)
        if (opening["world"]["players"][0]["owned_tech_ids"] != STARTING_TECHS or
                legacy != {"slot": FISSION, "name": "Gatling Infantry", "chassis_id": 0, "weapon_id": 3,
                           "armor_id": 0, "reactor_id": 1, "ability_flags": 0, "stored_cost": 2,
                           "obsolete_for_player": False, "prototyped": True}):
            raise ProtocolError("Original Fusion prerequisite or engine-created Fission recipe differs")
        trace = []
        placed = False

        def point(phase, screen, year, painter, modal=0, slot=None):
            frame = directory / f"{phase}.png"
            end = time.monotonic() + 30
            previous, failure = None, None
            while time.monotonic() < end:
                try:
                    driver.snapshot(frame)
                    state = native(driver, screen in ("change", "queue"))
                    if (state["world"]["turn"] != year or state["modal"] != modal
                            or state["workshop_open"] != (screen == "workshop")
                            or (slot is not None and state["draft"]["slot"] != slot)):
                        raise VisionError("Original Fusion phase, modal or Workshop draft has not settled")
                    players = state["world"]["players"]
                    if ([player["id"] for player in players] != list(range(1, 8)) or
                            players[0]["owned_tech_ids"] != (ACQUIRED_TECHS if year == 5 else STARTING_TECHS)):
                        raise VisionError("Original Fusion technology ownership or seven-faction world differs")
                    if placed:
                        actor = state["world"]["units"][GATLING]
                        if (actor["runtime_id"], actor["owner"], actor["x"], actor["y"], actor["home_base_id"],
                                actor["prototype_id"], actor["damage"]) != (GATLING, 1, *HOME, 0, FISSION, 0):
                            raise ProtocolError("Original Fusion displaced or changed the existing fielded Fission actor")
                    with vision.Image.open(frame) as source:
                        image = source.convert("RGB")
                        if list(image.size) != SIZE:
                            raise ProtocolError("Original Fusion physical viewport differs")
                        elements = painter(image, state, frame)
                        camera = state["camera"]
                        row = {"phase": phase, "screen": screen, **state, "viewport_size": SIZE,
                               "pixel_origin_xy": camera[5:7], "home_viewport_point": projection.pixel_for(HOME, camera),
                               "locations": SHARED.trance.layout(image, elements)}
                    if row == previous:
                        trace.append(row)
                        (directory / "fusion-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
                        return row
                    previous = row
                except (ProtocolError, VisionError, ValueError) as error:
                    previous, failure = None, error
                time.sleep(.25)
            raise ProtocolError(f"Original Fusion {phase} did not settle: {failure}")

        def send(control, park=True):
            if isinstance(control, str):
                SHARED.keys.raw_key(driver, control)
            else:
                driver.click(*control)
            if park:
                SHARED.pointer.move(driver, [20, 20])

        def map_view(image, state, _path):
            return map_paint(image, vision, state)

        def draft_view(image, _state, path):
            return workshop_view(driver, image, path, vision)

        def city_view(image, state, _path):
            return city_paint(image, vision, state)

        for phase, control in (("preferences", "ctrl+p"), ("pause-at-end", (428, 292)),
                               ("tutorials-off", (428, 172))):
            send(control)
            prefs = point(phase, "preferences", 1, lambda im, _state, _path: research.preferences_layout(im, vision.vision), modal=1)
            setting = {row["label"]: row["selected"] for row in prefs["locations"]["elements"] if row["role"] == "checkbox"}
            if not (setting[research.AUTO_DESIGN] and setting[research.AUTO_PRUNE]):
                raise ProtocolError("Original Fusion requires observed automatic design and prune preferences")
        send((300, 496))
        point("preferences-accepted", "map", 1, map_view)
        send("shift+r")
        point("initial-research-goals", "research", 1,
              lambda im, _state, _path: research_goals(im, vision, True), modal=1)
        send((154, 510))
        goal = point("select-fusion-power", "map", 1, map_view)
        if goal["world"]["players"][0]["research_target"] != TECHNOLOGY:
            raise ProtocolError("Original Fusion card did not set its native research target")
        send("u")
        point("open-before-workshop", "workshop", 1, draft_view, modal=1, slot=65)
        send((349, 728))
        point("inspect-existing-fission", "workshop", 1, draft_view, modal=1, slot=FISSION)
        send((295, 524))
        send("ctrl+k")
        warning = point("editor-warning", "editor", 1,
                        lambda im, _state, _path: SHARED.editor_warning(im, vision, 0)["elements"], modal=1)
        send((229, 373))
        point("focus-editor-yes", "editor", 1,
              lambda im, _state, _path: SHARED.editor_warning(im, vision, 1)["elements"], modal=1)
        send((510, 402))
        SHARED.original.stable(driver, vision, directory / "editor-on.png", 20, 1)
        if native(driver)["editor"] != {"active": True, "used": True}:
            raise ProtocolError("Original Fusion preparation did not enable the Scenario Editor")
        placement, _ = repair.place_unit(driver, vision, directory, "gatling", warning["world"],
                                        FISSION, "GATLING INFANTRY", GATLING)
        send((24, 538))
        send("ctrl+k")
        placed = True
        ready = point("fielded-fission", "map", 1, map_view)
        if ready["editor"] != {"active": False, "used": True} or ready["world"]["units"][GATLING] != placement["unit"]:
            raise ProtocolError("Original Fusion fielded-unit and editor placement disagree")

        send((528, 301))
        point("open-city", "city", 1, city_view)
        send((187, 724))
        point("open-change", "change", 1, lambda im, st, _p: picker_paint(im, vision, st, "change"), modal=1)
        send((241, 120))
        point("focus-fission-project", "change", 1, lambda im, st, _p: picker_paint(im, vision, st, "change"), modal=1)
        send((561, 515))
        point("commit-fission-project", "city", 1, city_view)
        send((188, 584))
        point("open-queue", "queue", 1, lambda im, st, _p: picker_paint(im, vision, st, "queue"), modal=1)
        send((241, 120))
        point("focus-fission-queue", "queue", 1, lambda im, st, _p: picker_paint(im, vision, st, "queue"), modal=1)
        send((562, 516))
        point("insert-fission-queue", "queue", 1, lambda im, st, _p: picker_paint(im, vision, st, "queue"), modal=1)
        send((356, 516))
        queued = point("store-fission-queue", "city", 1, city_view)
        if queued["queues"]["0"] != {"current": FISSION, "waiting": [FISSION]}:
            raise ProtocolError("Original Fusion fixture failed to store both Fission references")
        send("Escape")
        send("h")
        point("hold-gatling", "map", 1, map_view)
        send("h")
        point("hold-scout", "map", 1, map_view)
        for year in (2, 3, 4):
            send((890, 584))
            wake = point(f"research-210{year}", "map", year, map_view)
            if wake["world"]["players"][0]["research_target"] != TECHNOLOGY or wake["queues"]["0"] != queued["queues"]["0"]:
                raise ProtocolError("Original Fusion research target or pre-discovery queue changed unexpectedly")

        send((890, 584))
        offer = point("production-chief", "offer", 5,
                      lambda im, _st, _p: dialog(im, vision, "production", "yes"), modal=1)
        future = current_design(offer, FUSION)
        if (offer["queues"]["0"] != queued["queues"]["0"] or current_design(offer, FISSION) != dict(legacy, obsolete_for_player=True)
                or future != dict(legacy, slot=FUSION, name="Gatling Squad", reactor_id=2, stored_cost=3)):
            raise ProtocolError("Original Fusion offer does not retain both observed recipes and the existing queue")
        if not accept:
            send("Down")
            point("focus-decline-production", "offer", 5,
                  lambda im, _st, _p: dialog(im, vision, "production", "no"), modal=1)
        send("Return")
        reply = point("chief-engineer", "notice", 5, lambda im, _st, _p: dialog(im, vision, "chief"), modal=1)
        validate_choice(offer, reply, accept)
        send("Return")
        report = point("fusion-breakthrough", "breakthrough", 5, lambda im, _st, _p: breakthrough(im, vision), modal=1)
        for key in ("world", "designs", "queues", "native_minerals", "energy"):
            if report[key] != reply[key]:
                raise ProtocolError("Original Fusion acknowledgement changed state before the breakthrough report")
        send((512, 659))
        point("next-research-goals", "research", 5,
              lambda im, _st, _p: research_goals(im, vision, False), modal=1)
        send((140, 315))
        point("research-milestone", "monument", 5,
              lambda im, _st, _p: research.monument_layout(im, vision.vision, "BACK"), modal=1)
        send((926, 755), park=False)
        point("milestone-gallery", "monument", 5,
              lambda im, _st, _p: research.monument_layout(im, vision.vision, "CLOSE"), modal=1)
        send((926, 755), park=False)
        point("return-to-map", "map", 5, map_view)
        send("u")
        point("open-after-workshop", "workshop", 5, draft_view, modal=1, slot=66)
        send((349, 728))
        point("inspect-fusion-design", "workshop", 5, draft_view, modal=1, slot=FUSION)
        send((274, 728))
        point("inspect-prior-roster-position", "workshop", 5, draft_view, modal=1, slot=2 if accept else FISSION)
        send((295, 524))
        send((528, 301))
        point("final-city", "city", 5, city_view)
        send((187, 724))
        final = point("final-city-picker", "change", 5, lambda im, st, _p: picker_paint(im, vision, st, "change"), modal=1)
        offers = [row["native_id"] for row in final["picker"]["options"]]
        if (FUSION not in offers or (FISSION in offers) == accept or final["queues"] != reply["queues"]
                or final["designs"] != reply["designs"]):
            raise ProtocolError("Original Fusion final city availability or committed designs disagree with the observed reply")
        output = {"opening": opening, "placement": placement, "trace": trace}
        metadata = dict(driver.metadata, **sources, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        (directory / "completed-case.json").write_text(json.dumps({"case": case, "reference": metadata,
                                                                  "output": output}, indent=2) + "\n")
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Undeclared original Fusion acquisition request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    reference, results = None, []
    for case in request["cases"]:
        directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
        metadata, output = capture(args, case, directory)
        if reference is not None and reference != metadata:
            raise ProtocolError("Original Fusion acquisition runtime differs between cases")
        reference = metadata
        results.append({"id": case["id"], "status": "ok", "output": output})
    if fingerprint() != initial:
        raise ProtocolError("Original Fusion acquisition recorder inputs changed during capture")
    write_response(reference, results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop Fusion acquisition failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
