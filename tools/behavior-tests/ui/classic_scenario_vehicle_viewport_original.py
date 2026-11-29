#!/usr/bin/env python3
"""Measure the original Classic compact Vehicle Data edit and damage guide."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_datalinks_viewport_original as startup
from ui import classic_hotseat_dogpile_viewport_original as dogpile
from ui import classic_scenario_edit_damage_original as wide_damage
from ui import classic_scenario_edit_unit_original as wide
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-scenario-vehicle-viewport.json"
REFERENCE = UI / "observations/smac-gog-classic-scenario-edit-damage.json"
classic, Paint = startup.classic, dogpile.Paint
editor, stock, paint, hud = dogpile.editor, dogpile.stock, dogpile.paint, dogpile.hud
BRIGHT, YELLOW, RED = wide_damage.BRIGHT_GREEN, wide_damage.YELLOW, wide_damage.RED
STRIPES = {(17, 50, 79), (53, 61, 115), *editor.SELECTED}
DIM_INK = (0, 0, 0)
MENU_INK = (176, 212, 235)
STATUS_INK = (232, 212, 140)


def fingerprint():
    digest = sha256(startup.fingerprint().encode() + wide_damage.fingerprint().encode())
    for path in (Path(__file__), CASES, REFERENCE, Path(dogpile.__file__), Path(editor.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def reference_menu():
    output, = validate_observations(read_json(REFERENCE), read_json(wide_damage.CASES)).values()
    enabled = next(point for point in output["trace"] if point["id"] == "scenario-enabled")
    return [row.get("label") for row in enabled["paint"]["menu"]["child"]["rows"]]


def root_menu(image, scenario=False):
    geometry = classic.reports.menu
    headers = []
    for index, label in enumerate(classic.HEADERS):
        y = 181 + 18 * index
        selected = scenario and label == "SCENARIO"
        ink = geometry.HEADER_INK["active" if selected else "normal"]
        headers.append({"label": label, "selected": selected,
                        "bounds": paint.bounds(image, (4, y, 134, y + 18), geometry.HEADER_BACKGROUND),
                        "glyph_bounds": paint.bounds(image, (7, y + 3, 92, y + 16), {ink})})
    return {"menu_bounds": paint.bounds(image, (0, 174, 138, 352), geometry.HEADER_BACKGROUND), "headers": headers}


def scenario_menu(image, ocr, labels, enabled):
    p = Paint(image, ocr)
    menu = root_menu(image, True)
    for index, label in enumerate(labels):
        y = index * 14
        area = (139, y, 372, y + 14)
        if label is None:
            p.add(f"row-{index}", "separator", None, area, editor.NORMAL, "painted-menu-row")
            continue
        name_region = (149, y + 2, 279, y + 14)
        normal = MENU_INK in set(image.crop(name_region).getdata())
        ink = MENU_INK if normal else DIM_INK
        p.add(f"row-{index}", "menuitem", label, area, editor.NORMAL, "painted-menu-row", enabled=normal)
        # Keep long labels separate from the shortcut where the original leaves a visible gap.
        right = (279, y + 2, 369, y + 14)
        p.add(f"row-{index}-text", "text", label, name_region, {ink}, "glyph-pixels", f"row-{index}")
        if ink in set(image.crop(right).getdata()):
            p.add(f"row-{index}-shortcut", "text", "Shortcut", right, {ink}, "glyph-pixels", f"row-{index}")
    edit = next(entry for entry in p.elements if entry["role"] == "menuitem" and entry["label"] == "EDIT UNIT...")
    if edit["enabled"] != enabled:
        raise VisionError("Original Scenario Edit Unit availability differs")
    p.text("toggle-key", "CTRL+K", (318, 1, 367, 14), MENU_INK, "row-0")
    p.text("edit-unit-key", "CTRL+SHIFT+F1", (285, 57, 365, 70), MENU_INK if enabled else DIM_INK, "row-4",
           alternates=("CTRL+SHIFT+F 1",))
    return {**menu, **p.location(), "editor_active": enabled}


def warning(image, ocr, yes):
    p = Paint(image, ocr)
    p.frame("warning", "Scenario Editor activation warning", (189, 86, 610, 235))
    p.text("title", "SCENARIO EDITOR", (323, 92, 481, 114), parent="warning")
    p.lines("Scenario Editor warning", (198, 122, 600, 157), 2, "warning", {0: "IS CONSIDERED CHEATING",
                                                                       1: "ACTIVATE EDITOR"})
    p.option("no", "NO", (199, 164, 597, 184), not yes, "warning", label_right=233)
    p.option("yes", "YES", (199, 186, 597, 206), yes, "warning", label_right=234)
    p.button("ok", "OK", (199, 213, 598, 236), "warning")
    return {**p.location(), **root_menu(image)}


def edit_unit(image, ocr):
    p = Paint(image, ocr)
    p.frame("editor", "Editing Unit", (149, 86, 648, 313))
    title = paint.text(image, (294, 93, 507, 113), editor.BLUE, ocr)
    if not title.startswith("EDITING UNIT"):
        raise VisionError("Original compact Edit Unit title is absent")
    p.text("title", title, (294, 93, 507, 113), parent="editor", verify=False)
    p.frame("flags", "Unit flags", (155, 119, 640, 281), "editor")
    for index, name in enumerate(wide.FLAGS):
        y = 125 + 22 * index
        row = f"flag-{index}"
        if image.getpixel((611, y + 8)) in editor.SELECTED:
            raise VisionError("Original selected Conquer Rover unexpectedly has an edit flag")
        p.add(row, "option", name, (183, y, 638, y + 20), editor.NORMAL, "painted-option", "flags", checked=False)
        p.add(row + "-check", "checkbox", name, (160, y, 183, y + 20),
              wide.DARK_CHECK, "painted-checkbox", row, checked=False)
        p.text(row + "-text", name, (185, y + 2, 636, y + 18), DIM_INK, row, verify=False)
    for index, label in enumerate(("MORALE", "DATA", "PLAYER", "HOME", "OK", "CANCEL")):
        left = 160 + index * 80
        p.button(label.lower(), label, (left, 289, left + 79, 312), "editor")
    return {**p.location(), **root_menu(image)}


def data_panel(image, ocr, damage_value, drafting):
    p = Paint(image, ocr)
    p.frame("dialog", "Edit Vehicle Data", (189, 86, 611, 222))
    p.text("title", "EDIT VEHICLE DATA", (316, 91, 489, 113), parent="dialog")
    p.frame("fields", "Vehicle Data fields", (195, 121, 603, 192), "dialog")
    inputs = []
    for index, (label, value) in enumerate(zip(wide.DATA_LABELS, (damage_value, "3", "0"), strict=True)):
        y = 125 + 20 * index
        key = f"field-{index}"
        p.text(key + "-label", label, (201, y + 2, 391, y + 17), wide.LIGHT, "fields", verify=False)
        selected = image.getpixel((395, y + 3)) == wide.DATA_SELECTION
        if selected == (index == 0 and drafting):
            raise VisionError(f"Original compact Vehicle Data field {index} has unexpected selection")
        value_box = (394, y + 4, 394 + len(value) * 7, y + 15)
        glyph = p.text(key, value, value_box, DIM_INK if selected else wide.LIGHT, "fields",
                       alternates=("O",) if value == "0" else ())
        if selected:
            p.add(key + "-selection", "selection", label, (392, y, 421, y + 19), {wide.DATA_SELECTION},
                  "painted-selection", key, selected=True)
        inputs.append({"label": label, "rendered_value": value, "value": int(value), "selected": selected,
                       "glyph_bounds": glyph["bounds"]})
    p.button("ok", "OK", (198, 198, 397, 222), "dialog")
    p.button("cancel", "CANCEL", (400, 198, 600, 222), "dialog")
    return {**p.location(), **root_menu(image), "fields": inputs}


def campaign(p):
    p.text("year", "MISSION YEAR 2169", (560, 558, 675, 573), hud.TEAL_TEXT)
    p.text("energy", "ENERGY: 91", (560, 573, 675, 589), hud.TEAL_TEXT, alternates=("ENEROY: 91",))


def terrain_tools(p):
    p.frame("toolbox", "Scenario Editor terrain toolbox", (260, 405, 544, 518), colors={editor.OUTLINE})
    for row in range(5):
        for column in range(5):
            x, y = 267 + column * 44, 414 + row * 19
            key = f"tool-{row}-{column}"
            p.add(key, "button", f"Terrain tool slot {row * 5 + column + 1}",
                  (x, y, x + 44, y + 19), STRIPES, "painted-icon", "toolbox")
    for name, top, size in (("messages", 414, 25), ("terrain", 443, 40), ("information", 484, 25)):
        selected = name == "terrain"
        p.add(name, "button", name.title(), (509, top, 534, top + size),
              editor.SELECTED if selected else editor.NORMAL, "painted-control", "toolbox", selected=selected)


def rover_hud(p, percent):
    green = hud.GREEN_TEXT
    for name, label, box in (
        ("unit", "UNITY ROVER", (33, 469, 110, 484)),
        ("home", "BUNKER 118", (11, 505, 77, 516)),
        ("tile", "(28,22)", (183, 510, 239, 530)),
    ):
        p.text(name, label, box, green)
    if percent:
        p.text("movement", "ALREADY MOVED", (11, 515, 113, 529), RED, alternates=("ALREAGY MOVED",))
        p.text("damage-label", "DAMAGED:", (12, 527, 64, 540), green, alternates=("CAMAGED:",))
        p.text("damage", "50%", (64, 527, 95, 540), YELLOW, verify=False)
        p.text("orders", "NO ORDERS", (12, 539, 99, 552), green)
    else:
        p.text("movement", "MOVES: 1", (11, 516, 105, 529), green)
        p.text("orders", "NO ORDERS", (12, 527, 99, 540), green)
    for ident, region in (("unit-bar", (16, 408, 35, 441)), ("stack-bar", (145, 539, 173, 575))):
        p.add(ident, "indicator", "Rover status bar", region, {YELLOW if percent else BRIGHT}, "painted-status")
    p.frame("unit-pane", "Selected unit pane", (4, 400, 138, 596), colors={hud.GREEN_OUTLINE})
    p.frame("tile-pane", "Selected tile pane", (138, 400, 242, 533), colors={hud.GREEN_OUTLINE})
    p.frame("occupants", "Tile stack", (138, 533, 546, 596), colors={hud.GREEN_OUTLINE})


def editor_map(image, ocr, selection, has_root, notice=None):
    p = Paint(image, ocr)
    terrain_tools(p)
    campaign(p)
    if selection == "scout":
        p.text("unit", "SCOUT PATROL", (34, 469, 111, 484), hud.GREEN_TEXT)
        p.text("home", "IRONHOLM", (11, 505, 84, 516), hud.GREEN_TEXT, alternates=("LRONHELM",))
        p.text("tile", "(25,23)", (183, 510, 239, 530), hud.GREEN_TEXT)
        p.add("rover-map-bar", "indicator", "Damaged Rover map status bar", (396, 149, 421, 177),
              {YELLOW}, "painted-status")
    else:
        rover_hud(p, int(selection == "damaged") * 50)
    if notice:
        p.text("editor-notice", "SCENARIO EDITOR ACTIVATED.", (306, 355, 483, 376), STATUS_INK)
    return {**p.location(), **(root_menu(image) if has_root else {}), "selection": selection, "editor_active": True}


def disabled_map(image, ocr):
    p = Paint(image, ocr)
    rover_hud(p, 0)
    campaign(p)
    p.text("editor-notice", "SCENARIO EDITOR DEACTIVATED.", (298, 355, 494, 376), STATUS_INK)
    return {**p.location(), **root_menu(image), "editor_active": False}


def damage_guide(image, ocr):
    p = Paint(image, ocr)
    p.frame("guide", "Original damage tutorial", (7, 250, 445, 594))
    p.frame("guide-article", "Damage tutorial text pane", (17, 272, 432, 553), "guide")
    p.lines("Damage tutorial", (22, 275, 428, 549), 13, "guide-article", {0: "THIS UNIT HAS BECOME DAMAGED",
                                                                           4: "TO REPAIR A DAMAGED UNIT"})
    p.button("close", "CLOSE", (23, 557, 425, 578), "guide")
    p.add("tutorial-pointer", "line", "Tutorial pointer to selected Rover", (192, 190, 440, 254),
          {(116, 192, 160)}, "painted-connector", "guide")
    campaign(p)
    return p.location()


def key(driver, *keys):
    subprocess.run(["xdotool", "key", "--clearmodifiers", *keys], env=driver.env, check=True, timeout=10)


def observe_route(driver, ocr, folder, original_world, config):
    labels = reference_menu()
    trace = []
    damaged = deepcopy(original_world)
    rover, = (unit for unit in damaged["units"] if unit["slot"] == config["target_slot"])
    if (rover["prototype_name"], rover["x"], rover["y"], rover["damage"], rover["moves_spent"]) != (
        "Unity Rover", 28, 22, 0, 3
    ):
        raise ProtocolError("Original Conquer Rover does not match the bounded Vehicle Data fixture")
    rover["damage"] = 5

    def observe(stage, reader, *args, applied=False):
        geometry = startup.settled(driver, ocr, folder, stage, reader, *args)
        actual = classic.saved.scenario.state(driver)
        if actual != (damaged if applied else original_world):
            raise ProtocolError(f"Original Classic Vehicle Data world differs at {stage}")
        trace.append({"id": stage, "locations": geometry, "world": actual})
        return geometry

    def click(geometry, element):
        target, = (item for item in geometry["elements"] if item["id"] == element)
        startup.click(driver, target["bounds"])

    def header(geometry, name):
        target, = (item for item in geometry["headers"] if item["label"] == name)
        startup.click(driver, target["bounds"])

    def cut(stage, source, enabled, applied=False):
        header(source, "SCENARIO")
        return observe(stage, scenario_menu, ocr, labels, enabled, applied=applied)

    def fields(phase, source, applied=False):
        click(source, "row-4")
        dialog = observe(phase + "-unit", edit_unit, ocr, applied=applied)
        click(dialog, "data")
        return observe(phase + "-data", data_panel, ocr, "5" if applied else "0", False, applied=applied)

    baseline = observe("map-loaded", classic.original_map.read_hud, ocr, False, False)
    click(baseline, "menu")
    menu = observe("main-menu", root_menu)
    cascade = cut("scenario-disabled", menu, False)
    click(cascade, "row-0")
    prompt = observe("enable-warning", warning, ocr, False)
    click(prompt, "yes")
    yes = observe("enable-yes", warning, ocr, True)
    click(yes, "ok")
    active = observe("editor-activated", editor_map, ocr, "rover", True, True)

    scenario = cut("scenario-enabled", active, True)
    data = fields("baseline", scenario)
    click(data, "field-0")
    key(driver, "5")
    draft = observe("damage-cancel-draft", data_panel, ocr, "05", True)
    click(draft, "cancel")
    canceled = observe("damage-canceled", editor_map, ocr, "rover", True)
    reopened_cascade = cut("scenario-after-cancel", canceled, True)
    reopened = fields("undamaged-reread", reopened_cascade)
    click(reopened, "field-0")
    key(driver, "5")
    commit = observe("damage-apply-draft", data_panel, ocr, "05", True)
    click(commit, "ok")
    observe("damage-applied-scout-selected", editor_map, ocr, "scout", True, applied=True)
    driver.click(*config["rover_pick"])
    guide = observe("rover-damage-guide", damage_guide, ocr, applied=True)
    trace[-1]["input_viewport_point"] = config["rover_pick"]
    click(guide, "close")
    observe("rover-damaged", editor_map, ocr, "damaged", False, applied=True)

    click(baseline, "menu")
    menu = observe("menu-damaged", root_menu, applied=True)
    scenario = cut("scenario-damaged", menu, True, applied=True)
    reread = fields("damaged-reread", scenario, applied=True)
    click(reread, "field-0")
    key(driver, "BackSpace", "0")
    restore = observe("damage-restore-draft", data_panel, ocr, "0", True, applied=True)
    click(restore, "ok")
    cleared = observe("damage-restored", editor_map, ocr, "rover", True)
    active_cascade = cut("scenario-before-disable", cleared, True)
    click(active_cascade, "row-0")
    observe("editor-deactivated", disabled_map, ocr)
    return trace


def capture(args, folder, config):
    origin, target = folder / "source", folder / "compact"
    origin.mkdir()
    target.mkdir()
    with ExitStack() as close:
        ocr = classic.controls.vision.MenuVision()
        close.callback(ocr.close)
        source, source_trace, source_count, source_meta = classic.source_save.source_capture(args, ocr, origin, config)
        driver = classic.viewport.classic_800(args.assets, args.wine, target)
        close.callback(driver.close)
        target_file = driver.executable.parent / "saves" / classic.original_map.FILE
        if target_file.exists():
            raise ProtocolError("Original Classic compact fixture already contains the Conquer save")
        target_file.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, target_file)
        startup.load_conquer(driver, ocr, target)
        trace = observe_route(driver, ocr, target, source_trace[-1]["world"], config)
        if target_file.read_bytes() != source.read_bytes():
            raise ProtocolError("Original Classic Vehicle Data changed the private Conquer save")
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        "space": dogpile.spatial.VIEWPORT_SPACE,
        "size": list(startup.SIZE),
        "source": {"case": config["source_case"], "launch_checkpoints": source_count,
                   "save_checkpoints": len(source_trace), "bytes_preserved": True,
                   "executable_sha256": source_meta["executable_sha256"]},
        "wide_reference_sha256": sha256(REFERENCE.read_bytes()).hexdigest(),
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
        raise ProtocolError("Expected the original compact Classic Vehicle Data case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-vehicle-800-", dir=args.artifacts))
    metadata, output = capture(args, folder, case["input"])
    (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint()),
                   [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
