#!/usr/bin/env python3
"""Measure the original Classic Hive Military Command Nexus at 800×600."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_hotseat_password_viewport_original as opening
from ui import classic_military_nexus_original as wide
from ui import classic_reports_viewport_original as classic
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-military-nexus-viewport.json"
BASE = opening.PREFIX
WIDE = UI / "observations/smac-gog-classic-military-nexus.json"
compact, Paint = opening.compact, opening.Paint
hq, paint, stock = wide.hq, wide.pixels, compact.stock


def fingerprint():
    digest = sha256(opening.observation_fingerprint().encode("ascii") + wide.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, BASE, WIDE, Path(classic.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def original_opening(driver, ocr, folder, expected, guard):
    reference = {point["id"]: point for point in expected["trace"]}
    covered, prefix_ids = opening.frozen_prefix(driver, ocr, folder, expected)
    guard("covered-hive")
    opening.click(driver, covered, "ok")
    for stage, next_button, arguments in (
        ("hive-vendetta-and-guide", "vendetta-ok", (True, True)),
        ("hive-probe-guide", "close", (True,)),
    ):
        locations = opening.settle(driver, ocr, folder, f"prefix-{stage}", compact.guides, *arguments)
        if locations != reference[stage]["locations"]:
            raise ProtocolError(f"Original Hive opening overlay differs at {stage}")
        guard(stage)
        opening.click(driver, locations, next_button)
        prefix_ids.append(stage)
    return prefix_ids


# The active and production columns are independently rendered by the original
# report. Active counts are compared with the native unit census again below.
ROWS = (
    ("FORMERS", "Planting/Terraforming", 4, 0),
    ("SCOUT PATROL", "Explore/Defense", 0, 245),
    ("PROBE TEAM", "Covert Ops", 3, 0),
    ("ECM PLASMA GARRISON", "Defense", 10, 1),
    ("MISSILE INFANTRY", "Combat", 0, 2),
    ("MISSILE ARTILLERY", "Assault", 1, 0),
    ("TRAINED MISSILE SPEEDER", "Assault", 1, 2),
    ("TRAINED MISSILE NEEDLEJET", "Assault", 1, 1),
    ("MISSILE INTERCEPTOR", "Air Power", 1, 0),
    ("AAA MISSILE CRUISER", "Naval", 1, 2),
    ("AAA PLASMA GARRISON", "Defense", 2, 1),
)
FILTERS = (
    ("land", "LAND UNITS", "14-251-0", 430),
    ("naval", "NAVAL UNITS", "1-2-0", 444),
    ("air", "AIR UNITS", "2-1-0", 459),
    ("non-combat", "NON-COMBAT UNITS", "7-0-0", 474),
    ("all", "ALL UNITS", "24-254-0", 491),
)
FLAG = {(0, 0, 255), (0, 97, 235)}
ROW_OCR_FIXES = {"PROHE TEAM": "PROBE TEAM", "SNEEDER": "SPEEDER",
                "NEEDLEIET": "NEEDLEJET", "INTERCENTOR": "INTERCEPTOR"}
PANEL = hq.FRAME
RED = (255, 0, 0)
SCROLL = {(53, 61, 115), (17, 50, 79)}


def report_rows(image, ocr, indices, selected):
    result = []
    for visible in range(6):
        top = 43 + visible * 43
        bottom = top + 40
        palette = image.getpixel((350, top))
        measured = palette in wide.RANK_COLORS and all(
            image.getpixel((x, y)) == palette for x in (390, 560, 701) for y in (top, bottom))
        if measured != (visible < len(indices)):
            raise VisionError("Original compact Hive Security Nexus painted row count differs")
        if not measured:
            continue
        index = indices[visible]
        name, role, active, production = ROWS[index]
        focus = palette == wide.controls.SELECTED_GREEN
        if focus != (selected == "all" or selected == "probe" and name == "PROBE TEAM"):
            raise VisionError(f"Original compact Nexus row selection differs for {name}")
        y1, y2 = top + 9, top + 27
        name_area = (150, y1, 405, y2)
        read = paint.text(image, name_area, hq.GREEN, ocr)
        for mistaken, corrected in ROW_OCR_FIXES.items():
            read = read.replace(mistaken, corrected)
        if read.lstrip("- ") != name:
            raise VisionError(f"Original compact Nexus row reads {read!r}, expected {name!r}")
        numbers = {}
        for identity, pattern, value, left, right, color in (
            ("active", "ACTIVE", active, 544, 615, hq.BRIGHT),
            ("production", "PROD", production, 598, 660, hq.GREEN),
            ("lost", "LOST", 0, 659, 705, RED),
        ):
            region = (left, y1, right, y2)
            text = paint.text(image, region, color, ocr).rstrip(".,")
            if text != f"{value} {pattern}":
                raise VisionError(f"Original compact Nexus {identity} reads {text!r} on {name}")
            numbers[identity] = {"label": text, "bounds": paint.bounds(image, region, {color}), "count": value}
        result.append({
            "label": read,
            "design": name,
            "selected": focus,
            "visible_row": visible,
            "bounds": paint.bounds(image, (79, top, 721, bottom + 1), {palette}),
            "glyph_bounds": paint.bounds(image, name_area, {hq.GREEN}),
            "role": {"label": role, "bounds": paint.bounds(image, (411, y1, 548, y2), {hq.GREEN})},
            "flag_bounds": paint.bounds(image, (79, top + 2, 103, top + 23), FLAG),
            "portrait_bounds": hq.spatial.measure_bounds(
                image, (85, top + 5, 136, bottom + 1), lambda rgb: max(rgb) > 100 and rgb not in FLAG),
            "counts": numbers,
        })
    return result


def read_filters(image, ocr, active):
    p = Paint(image, ocr)
    p.frame("filters", "Unit Types filter pane", (3, 399, 243, 596), colors=PANEL)
    p.text("filters-title", "UNIT TYPES", (72, 401, 181, 424), hq.BLUE, "filters")
    for key, label, counts, top in FILTERS:
        name = (11, top, 125, top + 14)
        tally = (178, top, 237, top + 14)
        selected = hq.BRIGHT in set(image.crop(name).getdata())
        if selected != (key == active):
            raise VisionError(f"Original compact Hive filter focus differs on {label}")
        color = hq.BRIGHT if selected else hq.GREEN
        name_ink = p.text(key + "-label", label, name, color, "filters")
        counts_ink = p.text(key + "-counts", counts, tally, color, "filters")
        p.put(key, "option", label, paint.union([name_ink["bounds"], counts_ink["bounds"]]),
              "painted-label-and-tally", "filters", selected=selected, tally=[int(n) for n in counts.split("-")])
    return p.elements


def report(image, ocr, filter_name, indices, selected):
    p = Paint(image, ocr)
    p.frame("heading", "Nexus title pane", (76, 17, 723, 44), colors=PANEL)
    p.text("title", "HIVE SECURITY NEXUS", (302, 19, 496, 40), hq.BLUE, "heading")
    p.frame("units", "Visible unit roster pane", (76, 41, 723, 337), colors=PANEL)
    p.frame("footer", "Nexus footer", (148, 339, 651, 366), colors=PANEL)
    p.button("datalinks", "DATALINKS", (151, 341, 399, 363), "footer")
    p.button("close", "CLOSE", (401, 341, 648, 363), "footer")
    p.elements.extend(read_filters(image, ocr, filter_name))
    p.frame("automation", "Automation controls pane", (554, 398, 797, 596), colors=PANEL)
    p.text("automation-title", "AUTOMATE UNITS", (602, 402, 755, 426), hq.BLUE, "automation")
    for key, label, y in (("select-all", "SELECT ALL", 431), ("automate-units", "AUTOMATE UNITS", 453),
                          ("cancel-orders", "CANCEL ORDERS", 475)):
        p.button(key, label, (562, y, 788, y + 22), "automation")
    p.frame("summary", "Hive Security Nexus summary pane", (260, 406, 542, 520), colors=PANEL)
    p.text("summary-title", "HIVE SECURITY NEXUS", (306, 413, 525, 435), hq.BLUE, "summary")
    for index, area in enumerate(((265, 469, 312, 506), (419, 469, 455, 506), (454, 467, 495, 506)), 1):
        p.add(f"summary-icon-{index}", "image", f"Nexus summary icon {index}", area,
              {(104, 140, 196), (120, 164, 212), (92, 124, 188), (53, 61, 115)},
              "painted-icon", "summary")
    p.frame("icons", "Report icons pane", (250, 533, 545, 593), colors=PANEL)
    images = classic.icons(image, 5)
    images[5]["label"] = "Military Command Nexus"
    # Filtered pages fit in the available rows. The all-units page retains its
    # painted arrows and thumb even when the last row is at the very top.
    if filter_name == "all":
        for key, label, bounds in (
            ("scroll-up", "Roster scroll up", (737, 41, 763, 63)),
            ("scroll-thumb", "Roster scroll thumb", (737, 63, 762, 290)),
            ("scroll-down", "Roster scroll down", (737, 291, 763, 316)),
        ):
            p.put(key, "scrollbar", label, paint.bounds(image, bounds, SCROLL), "painted-scrollbar", "units")
    return {**p.location(), "filter": filter_name, "rows": report_rows(image, ocr, indices, selected),
            "report_icons": images}


def read_hq(image, ocr, index):
    layout = classic.read_menu(image, True)
    row = layout["child"]["rows"][index]
    _, top, _, bottom = row["bounds"]
    ink = (176, 212, 235)
    caption = (149, top + 2, 310, bottom)
    label = paint.text(image, caption, ink, ocr)
    if label.rstrip(".") != "MILITARY COMMAND NEXUS":
        raise VisionError(f"Original compact HQ Nexus command reads {label!r}")
    row["label"] = "Military Command Nexus"
    row["glyph_bounds"] = paint.bounds(image, caption, {ink})
    row["right_glyph_bounds"] = paint.bounds(image, (337, top + 2, 365, bottom), {ink})
    return layout


def observe_route(driver, ocr, folder, expected, hq_index):
    trace = []
    baseline = next(point for point in expected["trace"] if point["id"] == "hive-map-ready")

    def guard(stage):
        _, live = compact.world_readback(driver)
        if live != baseline["world"]:
            raise ProtocolError(f"Original compact Hive Nexus changed actors or tiles at {stage}")
        return live

    def observe(stage, reader, *args):
        view = opening.settle(driver, ocr, folder, stage, reader, *args)
        live = guard(stage)
        point = {"id": stage, "locations": view}
        if stage == "hive-map-ready":
            point["world"] = live
        else:
            point["world_reference"] = "hive-map-ready"
        trace.append(point)
        return view

    def nexus(stage, domain, rows, selected):
        return observe(stage, report, domain, rows, selected)

    def click(bounds):
        stock.click(driver, bounds, stock.center(bounds))

    def scroll(view, element, count):
        bounds = next(item["bounds"] for item in view["elements"] if item["id"] == element)
        for _ in range(count):
            click(bounds)
            time.sleep(.15)

    prefix_ids = original_opening(driver, ocr, folder, expected, guard)
    map_view = observe("hive-map-ready", compact.active, False)
    if map_view != baseline["locations"]:
        raise ProtocolError("Original compact Hive Nexus opened from a different Hive map")
    prefix_ids.append("hive-map-ready")
    opening.click(driver, map_view, "menu")
    menu = observe("main-menu", lambda image, _: classic.read_menu(image, False))
    headquarters = next(row for row in menu["headers"] if row["label"] == "HQ")
    click(headquarters["bounds"])
    ready = observe("headquarters", read_hq, hq_index)
    click(ready["child"]["rows"][hq_index]["bounds"])

    first = nexus("nexus-open", "all", range(6), "none")
    probe = next(row for row in first["rows"] if row["design"] == "PROBE TEAM")
    click(probe["bounds"])
    focused = nexus("probe-selected", "all", range(6), "probe")
    scroll(focused, "scroll-down", 1)
    scrolled = nexus("scroll-one", "all", range(1, 7), "probe")
    scroll(scrolled, "scroll-down", 4)
    late_page = nexus("scroll-late", "all", range(5, 11), "probe")
    previous = late_page
    for stage, domain, visible in (
        ("land", "land", (1, 3, 4, 5, 6, 10)),
        ("naval", "naval", (9,)),
        ("air", "air", (7, 8)),
        ("non-combat", "non-combat", (0, 2)),
        ("all-restored", "all", range(6)),
    ):
        opening.click(driver, previous, domain + "-label")
        previous = nexus(stage, domain, visible, "probe")
    if previous != focused:
        raise ProtocolError("Original compact Nexus did not restore its initial row selection")
    opening.click(driver, previous, "select-all")
    all_selected = nexus("select-all", "all", range(6), "all")
    scroll(all_selected, "scroll-down", 5)
    all_late = nexus("select-all-late", "all", range(5, 11), "all")
    scroll(all_late, "scroll-down", 5)
    last = nexus("select-all-last", "all", (10,), "all")
    scroll(last, "scroll-down", 1)
    clamped = nexus("select-all-clamped", "all", (10,), "all")
    if last != clamped:
        raise ProtocolError("Original compact Nexus did not clamp at its last visible design")
    scroll(clamped, "scroll-up", 1)
    tail = nexus("selected-tail-up", "all", (9, 10), "all")
    opening.click(driver, tail, "close")
    returned = observe("map-return", compact.active, False)
    if returned != map_view:
        raise ProtocolError("Original compact Hive Nexus returned to a different active HUD")

    rows = {entry["design"]: entry["counts"]["active"]["count"]
            for panel in (first, late_page) for entry in panel["rows"]}
    own = Counter(item["name"].upper() for item in baseline["world"]["units"] if item["owner"] == 2)
    if Counter({name: count for name, count in rows.items() if count}) != own:
        raise ProtocolError("Original Nexus active counts differ from the full native Hive unit roster")
    return trace, prefix_ids


def capture(driver, ocr, folder, spec):
    expected = opening.reference(BASE, compact.CASES)
    source = read_json(compact.CASES)["cases"][0]["input"]
    scenario = driver.executable.parent / "scenarios" / source["scenario"]
    if sha256(scenario.read_bytes()).hexdigest() != source["scenario_sha256"]:
        raise ProtocolError("Unsupported original Classic Dogpile scenario fingerprint")
    previous, = validate_observations(read_json(WIDE), read_json(wide.CASES)).values()
    hq_row, = (row for row in previous["trace"][0]["paint"]["child"]["rows"]
               if row.get("label") == "MILITARY COMMAND NEXUS...")
    display = subprocess.check_output(["xrandr", "--current"], env=driver.env, text=True, timeout=10).splitlines()[0]
    if "current 800 x 600, maximum 800 x 600" not in display:
        raise ProtocolError(f"Classic Nexus requires a physical 800×600 display: {display}")
    compact.small.start(driver)
    trace, prefix = observe_route(driver, ocr, folder, expected, hq_row["index"])
    return {
        "space": compact.spatial.VIEWPORT_SPACE,
        "size": spec["viewport"],
        "scenario_sha256": source["scenario_sha256"],
        "prefix": {"observation_sha256": sha256(BASE.read_bytes()).hexdigest(), "checkpoints": prefix},
        "wide_nexus": {"observation_sha256": sha256(WIDE.read_bytes()).hexdigest(),
                       "headquarters_row": hq_row["index"]},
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
        raise ProtocolError("Expected the declared original compact Classic Hive Nexus case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-nexus-800-", dir=args.artifacts))
    with ExitStack() as close:
        ocr = compact.MenuVision()
        close.callback(ocr.close)
        driver = compact.small.classic_800(args.assets, args.wine, folder)
        close.callback(driver.close)
        output = capture(driver, ocr, folder, case["input"])
        (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
        metadata = dict(driver.metadata, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
