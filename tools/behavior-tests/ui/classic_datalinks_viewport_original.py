#!/usr/bin/env python3
"""Measure the pinned Classic Planetary Datalinks at physical 800×600."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_reports_viewport_original as classic
from ui import crossfire_datalinks_viewport_original as compact
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-datalinks-viewport.json"
PREFIX = UI / "observations/smac-gog-classic-reports-viewport.json"
SIZE = (800, 600)
paint, stock = compact.paint, classic.saved.stock


def fingerprint():
    digest = sha256(classic.source_save.fingerprint().encode() + classic.saved.fingerprint().encode())
    for path in (Path(__file__), CASES, PREFIX, classic.CASES, Path(classic.__file__),
                 Path(classic.viewport.__file__), Path(classic.original_map.__file__),
                 Path(classic.settling.__file__), Path(compact.__file__), Path(paint.__file__),
                 Path(paint.lab.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def settled(driver, ocr, folder, phase, read, *args):
    return classic.settling.settle(driver, ocr, folder / f"{phase}.png", lambda image: read(image, *args))


def click(driver, bounds):
    stock.click(driver, bounds, stock.center(bounds))


def load_conquer(driver, ocr, folder):
    classic.viewport.start(driver)
    display = subprocess.check_output(["xrandr", "--current"], env=driver.env, text=True, timeout=10).splitlines()[0]
    if "current 800 x 600, maximum 800 x 600" not in display:
        raise ProtocolError(f"Original Classic Datalinks lacks a physical 800×600 display: {display}")
    centers = classic.viewport.classic.MAIN_CENTERS
    classic.viewport.settled(driver, ocr, folder / "title.png", centers, "START GAME", 0)
    for _ in range(3):
        driver.key("ArrowDown")
        time.sleep(.15)
    classic.viewport.settled(driver, ocr, folder / "load-focused.png", centers, "START GAME", 3)
    driver.key("Enter")
    settled(driver, ocr, folder, "load-selected", classic.original_map.read_selector, ocr)
    driver.key("Enter")


ALL = "ALL CATEGORIES"
TECH = "TECH ADVANCES"
BASIC = "BASIC CONCEPTS"
UNITS = "BASIC UNIT TYPES"
ZONE = "ZONE OF CONTROL"
ENGINEERING = "ADV. ECOLOGICAL ENGINEERING"
FUSION = "FUSION POWER"
PROBE = "PROBE TEAM"
INLINE_INK = {(184, 192, 96)}
TEXT_FIXES = {
    "‘COPTER": "'COPTER",
    "ANTIGRAY STRUTS": "ANTIGRAV STRUTS",
    "DOCTRINE: MABILITY": "DOCTRINE: MOBILITY",
    "TERRITONVBORDERS": "TERRITORY/BORDERS",
    "CLOAKING ABILI": "CLOAKING ABILITY",
}


def ocr_text(image, ocr, box, colors):
    reading = compact.text(image, ocr, box, colors)
    reading["label"] = TEXT_FIXES.get(reading["label"], reading["label"])
    return reading


def scrollbar(image, region, visible):
    bars = paint.color_bands(image, region, paint.SCROLL_PAINT)
    if len(bars) != (3 if visible else 0):
        raise VisionError(f"Original Classic Datalinks scrollbar expected visibility {visible}")
    return [{"label": label, "bounds": bounds} for label, bounds in zip(("Up", "Thumb", "Down"), bars)]


def library(image, ocr, category, selected_index, first):
    scrolling = category != UNITS
    area = (31, 32, 207 if scrolling else 229, 322)
    normal = paint.color_bands(image, area, paint.BLUE_TITLE, gap=1)
    highlighted = paint.color_bands(image, area, paint.BUTTON, minimum_width=100)
    spans = sorted([(box, False) for box in normal] + [(box, True) for box in highlighted],
                   key=lambda entry: entry[0][1])
    rows = []
    for index, (bounds, selected) in enumerate(spans):
        ink_region = tuple(bounds)
        if selected:
            left, top, right, bottom = bounds
            ink_region = (left + 1, top + 1, right - 1, bottom - 1)
        glyphs = ocr_text(image, ocr, ink_region, compact.DARK if selected else paint.BLUE_TITLE)
        rows.append({"visible_index": index, "label": glyphs["label"], "selected": selected,
                     "bounds": bounds, "glyph_bounds": glyphs["bounds"]})
    expected_selection = [] if selected_index is None else [selected_index]
    if (len(rows) != (20 if scrolling else 13) or
            [row["visible_index"] for row in rows if row["selected"]] != expected_selection or
            rows[0]["label"] != first):
        raise VisionError(f"Original Classic Datalinks library differs for {category} at {first}")
    return {
        "bounds": paint.paint(image, (19, 0, 234, 329), paint.OUTLINE),
        "title": compact.text(image, ocr, (28, 7, 228, 29), paint.BLUE_TITLE, category),
        "rows": rows,
        "scrollbar": scrollbar(image, (207, 33, 228, 320), scrolling),
    }


def bands(image, area, ink, name):
    return [{"label": f"{name} line {index}", "bounds": bounds}
            for index, bounds in enumerate(paint.color_bands(image, area, ink, gap=1), 1)]


def inline(image, ocr, area, label):
    glyphs = ocr_text(image, ocr, area, INLINE_INK)
    if glyphs["label"] != label:
        raise VisionError(f"Original Classic Datalinks inline link expected {label}")
    return {"label": label, "bounds": glyphs["bounds"], "role": "link"}


def graph(image, ocr, article):
    outline = paint.OUTLINE | compact.diagrams.DIAGRAM_HIGHLIGHT
    edges = paint.color_bands(image, (414, 105, 594, 270), outline, minimum_width=155)
    if len(edges) != 4:
        raise VisionError("Original Classic technology card outline is incomplete")
    card = stock.paint.union(edges)
    bright = paint.paint(image, tuple(card), compact.diagrams.DIAGRAM_HIGHLIGHT) if article == FUSION else None
    links = []
    groups = (
        (("FUSION POWER", "ENVIRONMENTAL ECONOMICS"), ("CENTAURI PSI",)) if article == ENGINEERING else
        (("PRE-SENTIENT ALGORITHMS", "SUPERCONDUCTOR"), ("ADV. ECOLOGICAL ENGINEERING", "ORGANIC SUPERLUBRICANT"))
    )
    for side, area, labels in zip(("left", "right"), ((240, 65, 408, 316), (604, 65, 769, 316)), groups, strict=True):
        faces = paint.color_bands(image, area, paint.BUTTON, minimum_width=44)
        if len(faces) != len(labels):
            raise VisionError(f"Original Classic {article} has unexpected {side} graph links")
        for label, face in zip(labels, faces, strict=True):
            left, top, right, bottom = face
            content = bands(image, (left + 2, top + 2, right - 2, bottom - 2), compact.DARK, label)
            if len(content) not in (1, 2):
                raise VisionError(f"Original Classic graph label paint differs for {label}")
            if label == FUSION:
                compact.text(image, ocr, (left + 2, top + 2, right - 2, bottom - 2), compact.DARK, label)
            link = {"label": label, "side": side, "bounds": face, "glyph_lines": content}
            area = (left - 3, top - 3, right + 3, bottom + 3)
            highlight = compact.diagrams.DIAGRAM_HIGHLIGHT
            if not highlight.isdisjoint(image.crop(area).getdata()):
                link["highlighted"] = True
                link["highlight_bounds"] = paint.paint(image, area, highlight)
            links.append(link)
    connectors = []
    for side, region in (("left", (399, 138, 416, 239)), ("right", (593, 138, 610, 239))):
        connectors.append({"label": f"{side.title()} diagram connector",
                           "bounds": paint.paint(image, region, outline)})
    return {
        "card_bounds": card,
        "card_edges": [{"label": "Technology card edge", "bounds": edge} for edge in edges],
        "card_highlight_bounds": bright,
        "card_lines": bands(image, tuple(card), compact.GRAPH_TEXT, "Technology card"),
        "links": links,
        "connectors": connectors,
    }


def read_panel(image, ocr, category, article, selected, first):
    categories = compact.categories(image, ocr)
    active, = (tab["label"] for tab in categories if tab["selected"])
    if active != category:
        raise VisionError(f"Expected original Classic {category} selected, got {active}")
    panel = {
        "bounds": paint.paint(image, (233, 0, 781, 329), paint.OUTLINE),
        "title": compact.text(image, ocr, (240, 7, 768, 31), paint.BLUE_TITLE, article),
        "inline_links": [],
    }
    if category == TECH:
        panel["diagram"] = graph(image, ocr, article)
    elif article == ZONE:
        panel["text_lines"] = bands(image, (241, 33, 770, 323), compact.CONTENT_TEXT, "Zone of Control")
        panel["inline_links"] = [
            inline(image, ocr, (249, 166, 346, 182), "PROBE TEAMS"),
            inline(image, ocr, (466, 166, 576, 182), "CLOAKING ABILITY"),
        ]
    else:
        panel["stat_lines"] = bands(image, (374, 39, 725, 125), compact.CONTENT_TEXT, "Probe Team properties")
        panel["text_lines"] = bands(image, (241, 184, 745, 320), compact.CONTENT_TEXT, "Probe Team article")
        panel["inline_links"] = [inline(image, ocr, (487, 104, 643, 122), "PLANETARY NETWORKS")]
        portrait_box = (274, 65, 349, 128)
        portrait_ink = {color for color in image.crop(portrait_box).getdata()} - {(0, 0, 0), (13, 23, 36)}
        panel["illustration_bounds"] = paint.paint(image, portrait_box, portrait_ink)
    panel["scrollbar"] = scrollbar(image, (744, 188, 770, 319), article == PROBE)
    footer = {key: compact.button(image, ocr, bounds) for key, bounds in (
        ("back", (150, 331, 400, 359)), ("exit", (401, 331, 652, 359)),
    )}
    if (footer["back"]["label"], footer["exit"]["label"]) != ("BACK", "EXIT"):
        raise VisionError("Original Classic Datalinks footer labels differ")
    return {
        "category_controls": categories,
        "library": library(image, ocr, category, selected, first),
        "article": panel,
        "quotation": {
            "label": "Datalinks quotation pane",
            "bounds": paint.paint(image, (258, 403, 544, 581), {stock.paint.FRAME}),
            "glyph_lines": bands(image, (262, 411, 539, 578), compact.CONTENT_TEXT, "Technology quotation"),
        },
        "footer": footer,
    }


def observe_route(driver, ocr, folder, initial_world, expected):
    trace = []

    def observe(stage, read, *args):
        layout = settled(driver, ocr, folder, stage, read, *args)
        world = classic.saved.scenario.state(driver)
        if world != initial_world:
            raise ProtocolError(f"Original Classic Datalinks changed Conquer state at {stage}")
        trace.append({"id": stage, "locations": layout, "world": world})
        return layout

    def panel(stage, category, article, selected, first):
        return observe(stage, read_panel, ocr, category, article, selected, first)

    def map_pose(stage):
        return observe(stage, classic.original_map.read_hud, ocr, False, False)

    start = map_pose("map-loaded")
    menu_button = next(entry for entry in start["elements"] if entry["id"] == "menu")
    click(driver, menu_button["bounds"])
    left = observe("menu", classic.read_menu, False)
    headquarters = next(entry for entry in left["headers"] if entry["label"] == "HQ")
    click(driver, headquarters["bounds"])
    hq = observe("hq-menu", classic.read_menu, True)
    if canonical(trace) != canonical(expected["trace"][:3]):
        raise ProtocolError("Original Classic compact Datalinks opening differs from the frozen Headquarters route")
    datalinks = next(entry for entry in hq["child"]["rows"] if entry.get("label") == "Datalinks")
    click(driver, datalinks["bounds"])

    opened = panel("all-categories", ALL, ZONE, None, "'COPTER")
    technologies = next(entry for entry in opened["category_controls"] if entry["label"] == TECH)
    click(driver, technologies["bounds"])
    technology = panel("tech-advances", TECH, ENGINEERING, 0, ENGINEERING)
    link = next(item for item in technology["article"]["diagram"]["links"] if item["label"] == FUSION)
    click(driver, link["bounds"])
    fusion = panel("fusion-power", TECH, FUSION, 19, "BIOMACHINERY")
    click(driver, fusion["footer"]["back"]["bounds"])
    tech_back = panel("tech-back", TECH, ENGINEERING, 0, ENGINEERING)
    if tech_back != technology:
        raise ProtocolError("Original Classic technology Back differs from the earlier list and diagram")
    click(driver, tech_back["library"]["scrollbar"][-1]["bounds"])
    scrolled = panel("tech-scrolled", TECH, ENGINEERING, None, "ADVANCED MILITARY ALGORITHMS")
    click(driver, scrolled["library"]["scrollbar"][0]["bounds"])
    restored = panel("tech-scroll-restored", TECH, ENGINEERING, 0, ENGINEERING)
    if restored != technology or scrolled["article"] != technology["article"]:
        raise ProtocolError("Original Classic technology list scroll changed the article or failed to restore")
    click(driver, restored["footer"]["back"]["bounds"])
    zone = panel("zone-back", BASIC, ZONE, 19, "MONOLITHS")
    if zone["article"] != opened["article"]:
        raise ProtocolError("Original Classic Back did not restore the Zone of Control article")
    probe = next(entry for entry in zone["article"]["inline_links"] if entry["label"] == "PROBE TEAMS")
    click(driver, probe["bounds"])
    probe_article = panel("probe-team", UNITS, PROBE, 6, "ALIEN ARTIFACT")
    click(driver, probe_article["footer"]["back"]["bounds"])
    probe_back = panel("probe-back", BASIC, ZONE, 19, "MONOLITHS")
    if probe_back != zone:
        raise ProtocolError("Original Classic inline Back differs from the prior Basic Concepts page")
    click(driver, probe_back["footer"]["exit"]["bounds"])
    returned = map_pose("exit-map")
    # Returning from Datalinks repaints one edge of the water pixels on the overview.
    def map_controls(layout):
        return [item for item in layout["elements"] if item["id"] != "minimap-water"]

    if map_controls(returned) != map_controls(start):
        raise ProtocolError("Original Classic Datalinks Exit changed the measured map controls")
    return trace


def capture(args, folder, spec):
    previous, = validate_observations(read_json(PREFIX), read_json(classic.CASES)).values()
    origin, target = folder / "source", folder / "compact"
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = classic.controls.vision.MenuVision()
        close.callback(ocr.close)
        source, source_trace, source_count, source_meta = classic.source_save.source_capture(args, ocr, origin, spec)
        driver = classic.viewport.classic_800(args.assets, args.wine, target)
        close.callback(driver.close)
        saved_file = driver.executable.parent / "saves" / classic.original_map.FILE
        if saved_file.exists():
            raise ProtocolError("Original Classic compact copy already contains the private Conquer save")
        saved_file.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, saved_file)
        load_conquer(driver, ocr, target)
        trace = observe_route(driver, ocr, target, source_trace[-1]["world"], previous)
        if saved_file.read_bytes() != source.read_bytes():
            raise ProtocolError("Original Classic Datalinks altered the private Conquer save bytes")
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        "space": classic.controls.spatial.VIEWPORT_SPACE,
        "size": list(SIZE),
        "source": {
            "case": spec["source_case"],
            "executable_sha256": source_meta["executable_sha256"],
            "launch_checkpoints": source_count,
            "save_checkpoints": len(source_trace),
            "bytes_preserved": True,
        },
        "headquarters_prefix": {
            "observation_sha256": sha256(PREFIX.read_bytes()).hexdigest(),
            "checkpoints": [point["id"] for point in trace[:3]],
        },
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
        raise ProtocolError("Expected the declared original Classic compact Planetary Datalinks case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-datalinks-800-", dir=args.artifacts))
    metadata, output = capture(args, folder, case["input"])
    (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint()),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
