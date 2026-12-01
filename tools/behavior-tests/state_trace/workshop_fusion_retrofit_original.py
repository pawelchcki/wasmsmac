#!/usr/bin/env python3
"""Observe an original damaged Fission Scout's in-place Fusion retrofit."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_air_superiority_original as air
from state_trace import workshop_fuel_nanocells_original as world
from state_trace import workshop_marine_detachment_original as input_and_paint
from ui import classic_scenario_edit_damage_original as damage_dialog
from ui import classic_scenario_edit_unit_original as unit_editor
from ui import ingame_menu_locations_original as menus
from ui import scout_patrol_locations_original as projection
from ui import workshop_fusion_original as fusion
from ui import workshop_individual_upgrade_original as upgrade
from ui.save_load_locations_original import bounds, element, text
from ui.vision import VisionError

DIRECTORY = Path(__file__).resolve().parent
CASES = DIRECTORY / "cases/design-workshop-fusion-retrofit.json"
DOCUMENT = DIRECTORY / "design-workshop-fusion-retrofit.md"
SHARED = air.shared
SIZE = [1024, 768]
HOME = (19, 67)
SCOUT, STOCK, FUSION = 0, 2, 64


def fingerprint():
    digest = hashlib.sha256()
    for reader in (air, world, damage_dialog, fusion, upgrade):
        digest.update(reader.fingerprint().encode("ascii"))
    for source in (Path(__file__), CASES, DOCUMENT, Path(menus.__file__), Path(projection.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def prepare_source(driver, fixture):
    if fixture["starting_technology"] != "Fusion" or fixture["starting_energy_bonus"] != 100:
        raise ProtocolError("Original Fusion retrofit requires its declared private starting source")
    sources = fusion.prepare_source(driver)
    game = driver.work / "game"
    gaia, = (path for path in game.iterdir() if path.name.casefold() == "gaians.txt")
    prior = gaia.read_bytes()
    marker = b"TECH, Fusion, SOCIAL,"
    if prior.count(marker) != 1:
        raise ProtocolError("Original Fusion source lacks the verified Gaian starting marker")
    amended = prior.replace(marker, b"TECH, Fusion, ENERGY, 100, SOCIAL,")
    gaia.write_bytes(amended)
    terrain = fusion.STARTUP.base.arid_map()
    maps = game / "maps"
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == ".mp":
            path.unlink()
    (maps / "PLANET.MP").write_bytes(terrain)
    return {"map_sha256": hashlib.sha256(terrain).hexdigest(),
            "gaian_original_sha256": sources["original_sha256"],
            "gaian_fixture_sha256": hashlib.sha256(amended).hexdigest()}


def native_designs(driver):
    state = fusion.STOCK.live_state(driver)
    return state["prototypes"], state["draft"], state["workshop_open"]


def refusal(image, vision):
    ink = (232, 212, 140)
    expected = (
        "NO UPGRADE IS POSSIBLE, SINCE WE HAVE NO PROTOTYPE OF A SUPERIOR MODEL. WE MUST DESIGN A SUPERIOR UNIT TYPE AND, IF A",
        "PROTOTYPE IS REQUIRED, BUILD AT LEAST ONE UNIT OF THAT TYPE BEFORE WE CAN UPGRADE.",
    )
    items = []
    for index, (region, label) in enumerate(zip(((170, 510, 860, 527), (275, 526, 752, 542)), expected, strict=True)):
        actual = text(image, region, ink, vision.vision).replace("IFA", "IF A")
        if actual != label:
            raise VisionError(f"Original Fusion retrofit refusal line changed: {actual}")
        items.append(element(f"refusal-line-{index}", "status", label, bounds(image, region, {ink}), "glyph-pixels"))
    return items


def quote(image, vision, selection):
    rows = upgrade.upgrade_dialog(image, vision.vision, True)
    rendered = {row["id"]: row for row in rows}
    texts = tuple(rendered[f"line-{i}"]["label"].replace("}", ")") for i in range(3))
    expected = ("THIS SCOUT PATROL (1-1-1) UNIT CAN BE UPGRADED TO THE SCOUT",
                "INFANTRY (1-1-1*2) MODEL AT A COST OF 30 ENERGY CREDITS. (111", "CREDITS AVAILABLE).")
    selected = [i for i in range(2) if rendered[f"choice-{i}"]["selected"]]
    if texts != expected or selected != [selection]:
        raise VisionError(f"Original Fusion quote or focus differs: {texts}, {selected}")
    for i, label in enumerate(texts):
        rendered[f"line-{i}"]["label"] = label
    return rows


def map_paint(image, vision, state, show_unit):
    items = world.MEASURED.surface(image, state, vision)
    green, red = SHARED.hud.GREEN_TEXT, (255, 0, 0)

    def read(identity, scope, ink, label, parent=None, compact=False):
        items.append(input_and_paint.label(image, vision, identity, scope, ink, parent, label, compact))

    read("tile-coordinates", (180, 673, 241, 698), green, "(19,67)", "map-tile-pane", True)
    read("tile-terrain", (138, 634, 243, 653), green, "FLAT & ARID", "map-tile-pane")
    _, reserve = damage_dialog.hq.map_reserves(image, vision.vision)
    if reserve["amount"] != state["energy"]["1"]:
        raise VisionError("Original Fusion retrofit treasury paint differs from its native value")
    items.append(element("treasury", "text", f"ENERGY: {reserve['amount']}", reserve["bounds"], "glyph-pixels"))
    if not state["modal"]:
        x, y = projection.pixel_for(HOME, state["camera"])
        read("map-base-name", (x - 70, y + 15, x + 70, y + 31), (16, 228, 0), "GAIA'S LANDING")
    if not show_unit:
        return items
    actor = state["world"]["units"][SCOUT]
    fused, damaged = actor["prototype_id"] == FUSION, actor["damage"] > 0
    parent = "map-unit-pane"
    read("unit-name", (25, 637, 128, 655), green, actor["prototype_name"].upper(), parent)
    read("unit-stats", (28, 653, 122, 669), green, "(1-1-1*2)" if fused else "(1-1-1)", parent)
    read("morale", (12, 668, 128, 684), green, "VERY GREEN (+)", parent)
    read("home-base", (12, 683, 119, 697), green, "INDEPENDENT", parent)
    read("unit-moves", (9, 694, 130, 710), red if fused else green, "ALREADY MOVED" if fused else "MOVES: 1", parent)
    read("unit-order", (9, 724 if damaged else 709, 120, 739 if damaged else 725), green, "NO ORDERS", parent)
    if damaged:
        read("damage-caption", (9, 708, 74, 724), green, "DAMAGED:", parent)
        read("damage-value", (70, 709, 120, 724), (0, 255, 0) if fused else (255, 255, 0),
             "25%" if fused else "50%", parent)
    card = bounds(image, (211, 709, 236, 741), {(0, 235, 0), (0, 255, 0)})
    items.append(element("unit-stack-flag", "marker", actor["prototype_name"], card, "painted-pixels"))
    return items


def editor_menu(image, reader, scenario):
    panel = menus.observe(image, reader)
    child = panel["child"]
    if len(panel["headers"]) != 9 or (None if child is None else child["parent_index"]) != (6 if scenario else None):
        raise VisionError("Original Fusion editor menu has not settled")
    items = [element("root-menu", "menu", "Game menu", panel["menu_bounds"], "painted-frame")]
    for row in panel["headers"]:
        identity = f"header-{row['index']}"
        items.extend((
            element(identity, "button", row["label"], row["bounds"], "painted-control", "root-menu", selected=row["active"]),
            element(identity + "-label", "text", row["label"], row["glyph_bounds"], "glyph-pixels", identity),
        ))
    if child is None:
        return items
    items.append(element("scenario-menu", "menu", "Scenario", child["bounds"], "painted-frame", "header-6"))
    for row in child["rows"]:
        identity = f"scenario-{row['index']}"
        if row.get("separator"):
            items.append(element(identity, "separator", "", row["bounds"], "painted-control", "scenario-menu"))
            continue
        label = row["label"]
        items.extend((
            element(identity, "option", label, row["bounds"], "painted-control", "scenario-menu", tone=row["tone"]),
            element(identity + "-label", "text", label, row["glyph_bounds"], "glyph-pixels", identity),
        ))
        if row.get("right_glyph_bounds"):
            items.append(element(identity + "-shortcut", "text", "Keyboard shortcut", row["right_glyph_bounds"],
                                 "glyph-pixels", identity))
    if not any(row.get("label") == "EDIT UNIT..." and row.get("tone") == "light" for row in child["rows"]):
        raise VisionError("Original Scenario menu has no active Edit Unit control")
    return items


def dialog_elements(painted, body_field):
    title = painted["title"]["label"]
    items = [element("editor-title", "panel", title, painted["title_frame"], "painted-frame"),
             element("editor-title-label", "text", title, painted["title"]["bounds"], "glyph-pixels", "editor-title"),
             element("editor-body", "panel", title, painted[body_field], "painted-frame")]
    for button, row in painted["buttons"].items():
        label = row["glyph"]["label"]
        items.extend((element(button, "button", label, row["bounds"], "painted-control"),
                      element(button + "-label", "text", label, row["glyph"]["bounds"], "glyph-pixels", button)))
    return items


def edit_unit(image, vision):
    painted = unit_editor.edit_panel(image, vision.vision, {"title": "EDITING UNIT (SCOUT PATROL (1-1-1))"})
    items = dialog_elements(painted, "list_frame")
    for index, row in enumerate(painted["options"]):
        identity, label = f"vehicle-option-{index}", row["label"]
        items.extend((
            element(identity, "option", label, row["bounds"], "painted-control", "editor-body", checked=row["checked"]),
            element(identity + "-box", "checkbox", label, row["checkbox"], "painted-control", identity, checked=row["checked"]),
            element(identity + "-label", "text", label, row["glyph"]["bounds"], "glyph-pixels", identity),
        ))
    return items


def data_fields(image, vision, value, drafting):
    painted = damage_dialog.damage_data(image, vision.vision, value, drafting)
    items = dialog_elements(painted, "field_frame")
    for index, row in enumerate(painted["fields"]):
        identity = f"data-field-{index}"
        items.extend((
            element(identity + "-label", "text", row["label"]["label"], row["label"]["bounds"], "glyph-pixels", "editor-body"),
            element(identity, "input", row["rendered_value"], row["value_bounds"], "glyph-pixels", "editor-body",
                    value=row["value"]),
        ))
        if row["selection"]:
            items.append(element(identity + "-selection", "selection-highlight", row["rendered_value"], row["selection"],
                                 "painted-highlight", identity, selected=True))
    return items


def workshop(image, frame, vision, driver, native):
    render, layout = fusion.locate(image, vision, native)
    if native["modal_state"] == 1:
        window, controls = fusion.geometry.measure_open(driver, frame, vision)
        items = layout["elements"]
        items.append(element("workshop-window", "window", "Design Workshop", window["client_bounds"], "native-rect"))
        for identity in fusion.geometry.CONTROL_OFFSETS:
            label = identity.replace("-", " ").upper()
            control = controls[identity]
            role = "button" if identity in fusion.geometry.geometry.BUTTONS else "card"
            items.append(element(f"control-{identity}", role, label, control["painted_bounds"],
                                 "native-rect-and-paint", "workshop-window"))
    return layout["elements"]


def capture(args, case, directory):
    fixture = case["input"]
    if (fixture["source_prototype"], fixture["target_prototype"], tuple(fixture["home_tile"]), fixture["scenario_damage_input"]) != (
            STOCK, FUSION, HOME, 5):
        raise ProtocolError("Original Fusion retrofit requires its declared unit, tile and damage input")
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 1024**3:
        raise ProtocolError("Original Fusion retrofit needs at least 4 GiB disposable scratch")
    with ExitStack() as close:
        observer = fusion.STARTUP.base.FactionVision()
        close.callback(observer.vision.close)
        vision = SHARED.pods.ColonyVision()
        close.callback(vision.vision.close)
        menu_reader = menus.glyphs.IngameMenuVision()
        close.callback(menu_reader.vision.close)
        driver = fusion.STARTUP.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        sources = prepare_source(driver, fixture)
        fusion.STARTUP.setup(driver, observer, vision, directory, fixture["reference_rng_seed"])
        baseline = world.native(driver)
        designs_before, _, _ = native_designs(driver)
        stock, = (row for row in designs_before if row["slot"] == STOCK)
        target = fusion.contract.DESIGN
        designs_after = sorted([*designs_before, target], key=lambda row: row["slot"])
        if (baseline["energy"]["1"] != 111 or baseline["world"]["players"][0]["owned_tech_ids"] != [6, 10]
                or stock["reactor_id"] != 1 or stock["ability_flags"] != target["ability_flags"]
                or any(stock[k] != target[k] for k in ("chassis_id", "weapon_id", "armor_id"))):
            raise ProtocolError("Original Fusion retrofit source, reserve or paired recipe failed its native check")
        expected = deepcopy(baseline["world"])
        energy = baseline["energy"].copy()
        roster = designs_before
        editor = {"active": False, "used": False}
        trace = []

        def point(phase, painted, modal=0, selected=(1, SCOUT), workshop_open=False):
            def guard(state):
                return (state["world"] == expected and state["energy"] == energy and state["modal"] == modal
                        and state["editor"] == editor and state["selection"] == list(selected)
                        and state["native_minerals"] == baseline["native_minerals"])

            def painter(image, state):
                if list(image.size) != SIZE:
                    raise ProtocolError("Original Fusion retrofit viewport differs")
                prototypes, draft, active = native_designs(driver)
                if prototypes != roster or active != workshop_open:
                    raise VisionError("Original Fusion retrofit Workshop roster/view has not settled")
                if workshop_open and draft != {**fusion.contract.DRAFT, "slot": FUSION, "reactor_id": 2}:
                    raise VisionError("Original Fusion retrofit draft recipe differs")
                frame = directory / f"{phase}.png"
                items = painted(image, state, frame, draft)
                camera = state["camera"]
                return {"draft": draft, "viewport_size": SIZE, "pixel_origin_xy": camera[5:7],
                        "actor_viewport_point": projection.pixel_for(HOME, camera),
                        "locations": SHARED.trance.layout(image, items)}

            checkpoint = world.observe(driver, vision, directory, phase, guard, painter)
            trace.append(checkpoint)
            (directory / "retrofit-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
            return checkpoint

        def press(control):
            if isinstance(control, str):
                SHARED.keys.raw_key(driver, control)
            else:
                driver.click(*control)
            SHARED.pointer.move(driver, [20, 20])

        def map_view(image, state, _path, _draft):
            return map_paint(image, vision, state, show_unit=True)

        def workshop_view(image, state, path, draft):
            return workshop(image, path, vision, driver, {"modal_state": state["modal"], "draft": draft})

        point("opening-scout", map_view)
        press("ctrl+u")
        point("missing-superior-prototype", lambda im, state, p, d: map_view(im, state, p, d) + refusal(im, vision))
        press("u")
        point("open-fusion-draft", workshop_view, modal=1, workshop_open=True)
        press((725, 215))
        point("reactor-picker", workshop_view, modal=2, workshop_open=True)
        press("Escape")
        point("return-to-fusion-draft", workshop_view, modal=1, workshop_open=True)
        press((295, 500))
        roster = designs_after
        point("apply-fusion-design", workshop_view, modal=1, workshop_open=True)
        press((295, 524))
        point("done-fusion-design", map_view)

        press("ctrl+k")
        point("editor-warning", lambda im, _state, _path, _draft: SHARED.editor_warning(im, vision, 0)["elements"], modal=1)
        press((229, 373))
        point("editor-warning-yes", lambda im, _state, _path, _draft: SHARED.editor_warning(im, vision, 1)["elements"], modal=1)
        press((510, 402))
        editor = {"active": True, "used": True}
        driver.click(60, 539)
        point("editor-root", lambda im, _state, _path, _draft: editor_menu(im, menu_reader, False))
        driver.click(26, 466)
        point("editor-scenario", lambda im, _state, _path, _draft: editor_menu(im, menu_reader, True), modal=1)
        press((285, 91))
        point("edit-unit", lambda im, _state, _path, _draft: edit_unit(im, vision), modal=1)
        press((329, 471))
        point("damage-input-open", lambda im, _state, _path, _draft: data_fields(im, vision, "0", False), modal=1)
        driver.click(434, 304)
        press("5")
        point("damage-input-draft", lambda im, _state, _path, _draft: data_fields(im, vision, "05", True), modal=1)
        press((359, 390))
        expected["units"][SCOUT]["damage"] = 5
        driver.click(60, 539)
        press("ctrl+k")
        editor = {"active": False, "used": True}
        point("damaged-fission-scout", map_view)

        for phase, selection in (("retrofit-quote", 0), ("cancel-retrofit", None),
                                 ("reopen-retrofit-quote", 0), ("focus-confirm-retrofit", 1)):
            control = {"retrofit-quote": "ctrl+u", "cancel-retrofit": "Return",
                       "reopen-retrofit-quote": "ctrl+u", "focus-confirm-retrofit": "Down"}[phase]
            press(control)
            paint = map_view if selection is None else lambda im, state, p, d: map_view(im, state, p, d) + quote(im, vision, selection)
            point(phase, paint, modal=int(selection is not None))
        press("Return")
        expected["units"][SCOUT].update(prototype_id=FUSION, prototype_name="Scout Infantry", movement_spent=3)
        energy["1"] = 81
        point("confirmed-retrofit", lambda im, state, _path, _draft: map_paint(im, vision, state, show_unit=False), selected=(0, -1))
        press((241, 724))
        point("inspect-fusion-scout", map_view, selected=(0, -1))
        output = {"opening": baseline, "designs_before": designs_before, "designs_after": designs_after, "trace": trace}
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
        raise ProtocolError("Undeclared original Fusion retrofit request")
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    case, = request["cases"]
    directory = Path(tempfile.mkdtemp(prefix=f"{case['id']}-", dir=args.artifacts))
    metadata, output = capture(args, case, directory)
    if fingerprint() != initial:
        raise ProtocolError("Original Fusion retrofit recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ProtocolError, ValueError, VisionError, subprocess.SubprocessError) as error:
        print(f"Original Workshop Fusion retrofit failed: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1) from error
