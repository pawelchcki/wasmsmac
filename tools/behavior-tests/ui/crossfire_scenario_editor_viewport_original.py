#!/usr/bin/env python3
"""Observe original compact Scenario Editor consent and reversible Edit Base navigation."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_facility_maintenance_original as facilities
from state_trace import ai_hive_probe_hunter_seeker_original as projects
from state_trace import original
from ui import classic_scenario_base_population_original as classic
from ui import crossfire_city_hurry_original as hurry
from ui import crossfire_city_viewport_original as city
from ui import crossfire_ingame_menu_viewport_original as menus
from ui import original_audio_monitor as sink
from ui import spatial
from ui import workshop_two_base_upgrade_original as editor
from ui.save_load_locations_original import element, text
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-scenario-editor-viewport.json"
MENU_RECORD = UI / "observations/smacx-gog-2.0-crossfire-ingame-menu-viewport.json"
CONTRACT = "ui.crossfire_scenario_editor_viewport.v1"
setup, small, compact = menus.setup, menus.small, menus.root_map
FRAME = {(49, 78, 44)}
BLUE = {(92, 124, 188)}
BLACK = {(0, 0, 0)}
FIELD_INK = {(120, 164, 212)}
FIELD_FOCUS = {(100, 81, 63)}
NOTICE = {(232, 212, 140)}
READY = {(176, 212, 235)}
SELECTED = menus.HIGHLIGHT
EDITOR_VIEWS = {"editor-menu", "editor-map"}
CITY_VIEWS = {"editor-city", "city-disabled", "city-tutorial", "edit-base-menu", "minerals", "projects"}
PROJECTS = (
    "THE HUMAN GENOME PROJECT", "THE COMMAND NEXUS", "THE WEATHER PARADIGM", "THE MERCHANT EXCHANGE",
    "THE EMPATH GUILD", "THE CITIZENS' DEFENSE FORCE", "THE VIRTUAL WORLD", "THE PLANETARY TRANSIT SYSTEM",
    "THE XENOEMPATHY DOME", "THE NEURAL AMPLIFIER", "THE MARITIME CONTROL CENTER", "THE PLANETARY DATALINKS",
)


def fingerprint():
    digest = sha256((menus.fingerprint() + hurry.fingerprint()).encode())
    for path in (Path(__file__), CASES, MENU_RECORD, Path(classic.__file__), Path(editor.__file__),
                 Path(projects.__file__), Path(facilities.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def scenario_transcript(record):
    scenario = next(point["menu"]["cascade"] for point in record["trace"]
                    if point["id"] == "scenario")
    return {"scenario": [
        None if row.get("separator") else {
            key: row[key] for key in ("label", "shortcut", "caption_sha256", "shortcut_sha256")
        }
        for row in scenario["rows"]
    ]}


def bounds(image, box, colors):
    return city.bounds(image, box, colors)


def frame(image, identity, label, box):
    return element(identity, "panel", label, bounds(image, box, FRAME), "painted-frame")


def caption(image, vision, identity, label, box, colors, parent=None, alternate=None):
    painted = setup.text(image, vision, box, colors)
    if painted["label"].replace("’", "'") not in (label, alternate):
        raise VisionError(f"Original {identity} expects {label!r}, read {painted['label']!r}")
    return element(identity, "text", label, painted["bounds"], "glyph-pixels", parent)


def control(image, vision, identity, label, box, parent=None):
    return hurry.control(image, vision, identity, label, box, parent)


def warning(image, vision, selection):
    panel = [
        frame(image, "warning-title-frame", "Warning title frame", (186, 90, 612, 116)),
        frame(image, "warning-body-frame", "Warning message and choices", (186, 117, 612, 211)),
        caption(image, vision, "warning-title", "SCENARIO EDITOR", (317, 94, 482, 111), BLUE),
        caption(image, vision, "warning-line-one",
                "USE OF THE SCENARIO EDITOR IS CONSIDERED CHEATING AND WILL BE",
                (195, 121, 602, 140), BLUE, "warning-body-frame"),
        caption(image, vision, "warning-line-two",
                "PERMANENTLY MARKED ON YOUR GAME SCORE. ACTIVATE EDITOR?",
                (195, 140, 602, 158), BLUE, "warning-body-frame"),
    ]
    for name, y in (("no", 164), ("yes", 186)):
        active = image.getpixel((590, y + 9)) in SELECTED
        if active != (selection == name):
            raise VisionError("Original Scenario Editor warning focus differs")
        # The complete selected radio/label ink is directly bounded. The
        # selected branch is independently confirmed by the original flag.
        label_box = bounds(image, (202, y + 2, 258, y + 18), BLACK)
        panel.extend((
            element(name, "choice", name.upper(), bounds(image, (198, y, 599, y + 19), spatial.CONTROL_FILL),
                    "painted-control", "warning-body-frame", selected=active),
            element(f"{name}-label", "text", name.upper(), label_box, "glyph-pixels", name),
        ))
    panel.extend(control(image, vision, "ok", "OK", (198, 214, 599, 234)))
    return panel


def editor_tools(image, vision, active):
    toolbar = (263, 411, 539, 514)
    tool_palette = {(17, 50, 79), (53, 61, 115)}
    if not active:
        if compact.optional_bounds(image, (268, 415, 312, 433), tool_palette):
            raise VisionError("Original compact editor toolbar paint unexpectedly remains")
        return []
    grid = [frame(image, "editor-toolbar", "Terrain tool grid frame", toolbar)]
    for row in range(5):
        for column in range(5):
            x, y = 268 + 44 * column, 415 + 19 * row
            roi = (x, y, x + 43, y + 18)
            selected = bool(compact.optional_bounds(image, roi, SELECTED))
            grid.append(element(f"terrain-tool-{row}-{column}", "tool", f"Terrain tool {row + 1},{column + 1}",
                                bounds(image, roi, tool_palette | SELECTED), "painted-control", "editor-toolbar",
                                selected=selected, row=row, column=column))
    for identity, letter, box in (
        ("map", "M", (508, 418, 535, 438)), ("terrain", "T", (508, 443, 535, 481)),
        ("information", "I", (508, 486, 535, 506)),
    ):
        box_bounds = bounds(image, box, spatial.CONTROL_FILL)
        x1, y1, x2, y2 = box_bounds
        selected = bool(compact.optional_bounds(image, box, SELECTED))
        if selected != (identity == "terrain"):
            raise VisionError("Original editor terrain tab is not selected")
        grid.append(element(f"editor-{identity}", "tab", letter, box_bounds, "painted-control",
                            "editor-toolbar", selected=selected))
        grid.append(element(f"editor-{identity}-glyph", "text", letter,
                            bounds(image, (x1 + 3, y1 + 2, x2 - 3, y2 - 2), BLACK), "glyph-pixels",
                            f"editor-{identity}"))
    return grid


def map_paint(image, vision, step, transcript, city_anchor):
    view, phase = step["view"], step["id"]
    root = view in {"menu", "scenario", "warning", "editor-menu"}
    menu_step = {"root": root}
    if view == "scenario":
        menu_step.update(heading="scenario", cascade="scenario")
    base = menus.paint(image, vision, menu_step, transcript)
    elements = editor_tools(image, vision, view in EDITOR_VIEWS)
    if phase in ("editor-enabled", "deactivated"):
        verb = "ACTIVATED" if phase == "editor-enabled" else "DEACTIVATED"
        top = 359 if phase == "editor-enabled" else 343
        elements.append(caption(image, vision, "editor-notice", f"SCENARIO EDITOR {verb}.",
                                (295, top, 505, top + 16), NOTICE))
    if view == "warning":
        elements.extend(warning(image, vision, step.get("selected", "no")))
    if view != "warning":
        home, foreign = city_anchor
        labels = [
            ("gaia", home, (385, 228, 484, 246), {(16, 228, 0)}, True),
            ("un", foreign, (136, 63, 248, 80), {(164, 176, 232)}, view in EDITOR_VIEWS),
        ]
        for identity, actor, box, colors, visible in labels:
            glyph = compact.optional_bounds(image, box, colors)
            if bool(glyph) != visible:
                raise VisionError(f"Original {identity} editor map name visibility differs")
            if glyph:
                captured = caption(image, vision, f"{identity}-map-label", actor["name"].upper(), box, colors)
                captured.update(base_id=actor["runtime_id"], owner=actor["owner"], tile_xy=[actor["x"], actor["y"]])
                elements.append(captured)
    return {**base, "elements": elements}


def edit_base_menu(image, vision):
    result = []
    for index, label in enumerate(classic.MENU_ROWS):
        top = 244 + index * 14
        region = (430, top, 669, top + 14)
        row_id = label.lower().replace(" ", "-") if label in {"EDIT MINERALS", "EDIT SECRET PROJECTS"} else f"edit-row-{index}"
        if label is None:
            result.append(element(row_id, "separator", None, bounds(image, region, {(9, 0, 0)}),
                                  "painted-separator", index=index))
            continue
        face = bounds(image, region, classic.MENU_FACE)
        text_right = 647 if index < 2 else 668
        glyph = setup.text(image, vision, (438, top, text_right, top + 14), READY, label)["bounds"]
        shortcut = bounds(image, (648, top, 666, top + 14), READY) if index < 2 else None
        result.append(element(row_id, "menuitem", label, face, "painted-control", glyph_bounds=glyph,
                              index=index, shortcut=("+" if index == 0 else "-") if shortcut else None,
                              shortcut_bounds=shortcut))
    return result


def mineral_form(image, vision, expected):
    focused = bool(compact.optional_bounds(image, (244, 290, 268, 312), FIELD_FOCUS))
    if focused != (expected == 9):
        raise VisionError("Original Minerals field focus differs")
    box = (244, 293, 251, 304) if focused else (244, 293, 266, 304)
    actual = text(image, box, (0, 0, 0) if focused else (120, 164, 212), vision, compact=True)
    if actual != str(expected):
        raise VisionError(f"Original Minerals read {actual!r}, expected {expected}")
    label_region = (183, 290, 242, 310)
    return [
        frame(image, "mineral-title-frame", "Mineral title frame", (166, 248, 632, 282)),
        frame(image, "mineral-field-frame", "Mineral field frame", (176, 281, 622, 319)),
        caption(image, vision, "mineral-title", "SET MINERALS ACCUMULATED", (278, 256, 521, 277), BLUE),
        caption(image, vision, "minerals-label", "MINERALS:", label_region, FIELD_INK, "mineral-field-frame"),
        element("mineral-value", "field", actual, bounds(image, box, BLACK if focused else FIELD_INK),
                "glyph-pixels", "mineral-field-frame", focused=focused,
                selection_bounds=compact.optional_bounds(image, (244, 290, 252, 307), FIELD_FOCUS)),
        *control(image, vision, "ok", "OK", (178, 323, 397, 343)),
        *control(image, vision, "cancel", "CANCEL", (401, 323, 619, 343)),
    ]


def project_picker(image, vision, selection):
    result = [
        frame(image, "projects-title-frame", "Project picker title frame", (175, 147, 624, 182)),
        frame(image, "projects-list-frame", "Visible project rows frame", (185, 181, 613, 421)),
        caption(image, vision, "projects-title", "SELECT A PROJECT", (294, 155, 504, 176), BLUE),
    ]
    for index, name in enumerate(PROJECTS):
        top = 188 + index * 19
        row_box = (189, top, 590, top + 16)
        active = image.getpixel((495, top + 5)) in SELECTED
        if active != (index == selection):
            raise VisionError("Original project picker selection has not settled")
        status = "AVAILABLE" if index == 2 else "NOT AVAILABLE"
        identity = f"project-row-{index}"
        text = (194, top + 2, 502, top + 16)
        result.extend((
            element(identity, "choice", name, bounds(image, row_box, spatial.CONTROL_FILL), "painted-control",
                    "projects-list-frame", selected=active, index=index, status=status),
            caption(image, vision, f"{identity}-label", name, text, BLACK, identity,
                    alternate="THE GOMMAND NEXUS" if index == 1 else None),
            caption(image, vision, f"{identity}-status", status, (505, top + 2, 586, top + 16), BLACK, identity),
        ))
    for suffix, label, box in (
        ("up", "Scroll Up", (590, 189, 608, 207)),
        ("thumb", "Scroll Thumb", (590, 209, 608, 228)),
        ("down", "Scroll Down", (590, 394, 608, 412)),
    ):
        result.append(element(f"projects-scroll-{suffix}", "scrollbar", label,
                              bounds(image, box, {(53, 61, 115), (17, 50, 79), (11, 18, 24), (13, 28, 48)}),
                              "painted-control", "projects-list-frame"))
    result.extend(control(image, vision, "ok", "OK", (189, 424, 397, 444)))
    result.extend(control(image, vision, "cancel", "CANCEL", (401, 424, 610, 444)))
    return result


def city_paint(image, vision, step, reserves):
    view = step["view"]
    element_list = []
    if view in {"editor-city", "city-disabled"}:
        model, element_list = hurry.paint_city(image, vision, {"energy": reserves}, False)
    else:
        model = None
    edit = (605, 230, 731, 252)
    if view == "city-disabled":
        if compact.optional_bounds(image, edit, spatial.CONTROL_FILL):
            raise VisionError("Original deactivated city still paints Edit Base")
    elif view in {"editor-city", "city-tutorial"}:
        element_list.extend(control(image, vision, "edit-base", "EDIT BASE", edit))
    if view == "city-tutorial":
        tutorial = city.read_tutorial(image, vision)
        element_list.append(element("tutorial", "panel", "Base Control tutorial", tutorial["frame_bounds"], "painted-frame"))
        element_list.append(element("tutorial-message", "text", "Base Control tutorial message", tutorial["message_glyphs"],
                                    "glyph-pixels", "tutorial"))
        for identity, item in tutorial["controls"].items():
            element_list.append(element(identity, "button", item["label"], item["bounds"], "painted-control", "tutorial",
                                        glyph_bounds=item["glyph_bounds"]))
    if view == "edit-base-menu":
        element_list.extend(edit_base_menu(image, vision))
    if view == "minerals":
        element_list.extend(mineral_form(image, vision, step.get("value", 9)))
    if view == "projects":
        element_list.extend(project_picker(image, vision, step["selected"]))
    return {"city": model, "elements": element_list}


def native_tables(memory, world):
    bases = []
    for base in world["bases"]:
        address = memory.address(city.actors.BASES_ADDRESS + base["runtime_id"] * city.actors.BASE_RECORD_BYTES)
        mask = memory.read(address + facilities.FACILITY_OFFSET, facilities.FACILITY_LENGTH)
        bases.append({"base_id": base["runtime_id"], "owner": base["owner"],
                      "facility_bits": [index for index in range(len(mask) * 8)
                                        if mask[index // 8] & (1 << (index % 8))],
                      "name": memory.text(address + city.actors.BASE_NAME_OFFSET)})
    slots = struct.unpack(f"<{projects.CAPACITY}i",
                          memory.read(memory.address(projects.PROJECT_LOCATIONS), projects.CAPACITY * 4))
    installed = [{"project_index": index, "base_native_slot": value}
                 for index, value in enumerate(slots) if value != -1]
    return {"cities": bases, "queues": city.base_queues(memory, world),
            "project_slots": {"slot_count": len(slots), "installed": installed}}


def read_native(driver, world):
    memory = original.NativeMemory(driver)
    try:
        flags = memory.image_word(editor.EDITOR_FLAGS)
        address = memory.address(city.picker.BASE_WINDOW)
        visible = bool(memory.word(address + city.widgets.WIN_VISIBLE) & 1)
        return {"flags": flags, "active": bool(flags & 0x40), "used": bool(flags & 0x20),
                "city_visible": visible, "city_id": memory.word(address + city.CITY_ID, signed=True) if visible else None,
                "tables": native_tables(memory, world)}
    finally:
        memory.close()


def observe(driver, image, vision, step, expected, identities, transcript):
    state = compact.registry.hud.map_state(driver)
    world = state.pop("world")
    if world != expected["world"] or compact.energy.read_savings(driver) != expected["energy"]:
        raise ProtocolError(f"Original Scenario Editor navigation changed the guarded world at {step['id']}")
    native = read_native(driver, world)
    if native.pop("tables") != expected["tables"]:
        raise ProtocolError(f"Original Scenario Editor navigation changed guarded base tables at {step['id']}")
    city_view = step["view"] in CITY_VIEWS
    if (native["flags"], native["city_visible"], state["modal_state"]) != (step["flags"], city_view, step["modal"]):
        raise VisionError("Original Scenario Editor flags, city or modal has not settled")
    if (state["active_mode"], state["active_unit_runtime_id"], native["city_id"]) != (1, 0, 0 if city_view else None):
        raise VisionError("Original Scenario Editor changing controls altered active actor or base selection")
    _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
    if camera != expected["camera"]:
        raise ProtocolError(f"Original Scenario Editor changed the camera at {step['id']}")
    paint = city_paint(image, vision, step, expected["energy"]) if city_view else (
        map_paint(image, vision, step, transcript, expected["anchors"]))
    return {"native": {**native, "selection": state}, "camera": camera, "paint": paint}


def perform(driver, step, prior):
    action = step["input"]
    if "key" in action:
        original.base.raw_key(driver, action["key"])
        return action
    if "digits" in action:
        for digit in action["digits"]:
            original.base.raw_key(driver, digit)
        return action
    identity = action["control"]
    observed = prior["paint"]
    if identity == "menu":
        box = observed["hud"]["menu"]["bounds"]
    elif identity == "scenario":
        box = next(row["glyph_bounds"] for row in observed["menu"]["headers"] if row["id"] == identity)
    elif identity == "activate":
        box = next(row["glyph_bounds"] for row in observed["menu"]["cascade"]["rows"]
                   if row.get("label") == "ACTIVATE SCENARIO EDITOR")
    else:
        box = next(record["bounds"] for record in observed["elements"] if record["id"] == identity)
    x1, y1, x2, y2 = box
    point = [(x1 + x2) // 2, (y1 + y2) // 2]
    driver.click(*point)
    compact.move_pointer(driver, compact.NEUTRAL)
    return {**action, "click_xy": point}


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original compact Scenario Editor requires a physical 800×600 X display")
    previous, = read_json(MENU_RECORD)["observations"]
    baseline = previous["output"]
    transcript = scenario_transcript(baseline)
    with ExitStack() as close:
        audio = close.enter_context(sink.private_sink(folder))
        driver = small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = audio["PULSE_SERVER"]
        driver.env["PULSE_SINK"] = sink.SINK
        vision = setup.MenuVision()
        close.callback(vision.close)
        display = small.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        small.launch_original(driver, spec["video_mode"])
        setup.start_world(driver, vision, folder, spec["seed"])
        compact.move_pointer(driver, compact.NEUTRAL)
        world = original.native(driver)
        reserves = compact.energy.read_savings(driver)
        if (world, reserves) != (baseline["world"], baseline["energy_reserves"]):
            raise ProtocolError("Original compact Scenario Editor starts outside the frozen menu fixture")
        native = read_native(driver, world)
        tables = native["tables"]
        if tables["project_slots"]["installed"] or len(tables["cities"]) != 7:
            raise ProtocolError("Original compact Scenario Editor baseline needs seven stock bases and no projects")
        identities = original.Identity(world)
        _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
        anchors = [{**base, "name": name["name"]} for base, name in zip(world["bases"], tables["cities"], strict=True)
                   if name["name"] in {"Gaia's Landing", "U.N. Headquarters"}]
        if [base["name"] for base in anchors] != ["Gaia's Landing", "U.N. Headquarters"]:
            raise ProtocolError("Original compact editor lacks the two native base anchors")
        guarded = {"world": world, "energy": reserves, "tables": tables, "camera": camera, "anchors": anchors}
        trace = []
        for step in spec["steps"]:
            action = perform(driver, step, trace[-1]) if trace else None
            identity = step["id"]
            point = setup.settle(driver, vision, folder / f"{identity}.png",
                                 lambda image: observe(driver, image, vision, step, guarded, identities, transcript))
            trace.append({"id": identity, "view": step["view"], "action": action, **point})
            print(f"Original compact editor checkpoint {identity}", file=sys.stderr, flush=True)
        if small.device(driver) != display:
            raise ProtocolError("Original display changed during compact editor navigation")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), ocr_version=vision.version,
                        ocr_model_sha256=vision.model_sha256)
    output = {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
              "audio_route": "private-null-sink", "world": world, "energy_reserves": reserves,
              "native_tables": tables, "trace": trace}
    return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Scenario Editor case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-scenario-editor-800-", dir=args.artifacts))
    print(f"Private compact original editor captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact Scenario Editor recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px Scenario Editor capture failed: {error}")
