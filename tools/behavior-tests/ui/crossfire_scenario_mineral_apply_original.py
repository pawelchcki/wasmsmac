#!/usr/bin/env python3
"""Observe a compact original Edit Minerals commit and the next natural year."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_scenario_editor_viewport_original as editor
from ui import spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-scenario-mineral-apply.json"
PREVIOUS = UI / "observations/smacx-gog-2.0-crossfire-scenario-editor-viewport.json"
CONTRACT = "ui.crossfire_scenario_mineral_apply.v1"
original, city, setup = editor.original, editor.city, editor.setup
FORECAST_INK = {(68, 100, 160)}
STOCKED = {(231, 235, 231), (176, 212, 235)}
EMPTY = {(92, 124, 188), (120, 164, 212)}
HUD_INK = {(60, 148, 124)}
PRODUCTION_VIEWS = {"editor-city", "city-disabled"}


def fingerprint():
    digest = sha256(editor.fingerprint().encode())
    for path in (Path(__file__), CASES, PREVIOUS):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def production_cells(image, stock):
    records = []
    for row in range(2):
        for column in range(8):
            left, top = 17 + 14 * column, 491 + 35 * row
            index = 8 * row + column + 1
            center = image.getpixel((left + 6, top + 13))
            edge = image.getpixel((left, top + 13))
            if center in STOCKED and edge in STOCKED:
                status = "stocked"
            elif center in EMPTY and edge in STOCKED:
                status = "outlined"
            elif center in EMPTY and edge in EMPTY:
                status = "remaining"
            else:
                raise VisionError("Original compact mineral cell has an unexpected face")
            bounds = editor.bounds(image, (left, top, left + 12, top + 33), STOCKED | EMPTY)
            records.append(element(f"mineral-cell-{index}", "graphic", f"Mineral cell {index}", bounds,
                                   "measured-color-pixels", "production-pane", index=index, status=status))
    if [cell["index"] for cell in records if cell["status"] == "stocked"] != list(range(1, stock + 1)):
        raise VisionError("Original filled production grid differs from native minerals")
    if [cell["index"] for cell in records if cell["status"] == "outlined"] != [stock + 1]:
        raise VisionError("Original production grid lacks the bounded unfilled-cell outline")
    return records


def production(image, vision, reserves, stock):
    estimate = setup.text(image, vision, (87, 563, 105, 576), FORECAST_INK)
    label = estimate["label"]
    if not label.isdecimal():
        raise VisionError("Original compact Formers forecast is not a number")
    reserves_label = editor.caption(image, vision, "energy-amount", str(reserves["1"]),
                                    (113, 314, 145, 331), editor.hurry.LIGHT)
    records = [
        editor.hurry.panel(image, "production-pane", "Production", city.FRAMES["production-pane"], None),
        editor.caption(image, vision, "base-name", "GAIA'S LANDING", (302, 417, 496, 450), {city.city.TITLE}),
        editor.caption(image, vision, "project", "FORMERS", city.LABELS["current-project"][0],
                       city.LABELS["current-project"][1], "production-pane"),
        editor.caption(image, vision, "estimate-label", "TURNS:", (44, 563, 86, 576), FORECAST_INK,
                       "production-pane"),
        element("turn-estimate", "text", label, estimate["bounds"], "glyph-pixels", "production-pane"),
        reserves_label,
        *production_cells(image, stock),
    ]
    return {"model": {"project": "FORMERS", "stock": stock, "credits": int(reserves_label["label"]),
                      "turns": int(label)}, "elements": records}


def applied_field(image, vision):
    selected = editor.bounds(image, (244, 290, 260, 307), editor.FIELD_FOCUS)
    digits = editor.caption(image, vision, "mineral-value", "12", (244, 293, 258, 304), editor.BLACK,
                            "mineral-field-frame")
    digits.update(role="field", focused=True, selection_bounds=selected)
    return [
        editor.frame(image, "mineral-title-frame", "Mineral title frame", (166, 248, 632, 282)),
        editor.frame(image, "mineral-field-frame", "Mineral field frame", (176, 281, 622, 319)),
        editor.caption(image, vision, "mineral-title", "SET MINERALS ACCUMULATED", (278, 256, 521, 277), editor.BLUE),
        editor.caption(image, vision, "minerals-label", "MINERALS:", (183, 290, 242, 310), editor.FIELD_INK,
                       "mineral-field-frame"),
        digits,
        *editor.control(image, vision, "ok", "OK", (178, 323, 397, 343)),
        *editor.control(image, vision, "cancel", "CANCEL", (401, 323, 619, 343)),
    ]


def turn_warning(image, vision, confirm):
    records = [
        editor.frame(image, "turn-warning-title-frame", "End-turn warning title frame", (232, 90, 565, 116)),
        editor.frame(image, "turn-warning-body", "End-turn warning message and choices", (232, 117, 565, 211)),
        editor.caption(image, vision, "turn-warning-title", "OPERATIONS DIRECTOR", (281, 94, 529, 112), editor.BLUE),
        editor.caption(image, vision, "turn-warning-line-one", "SOME OF OUR UNITS HAVE NOT YET MOVED THIS TURN. DO",
                       (235, 121, 558, 140), editor.BLUE, "turn-warning-body"),
        editor.caption(image, vision, "turn-warning-line-two", "YOU REALLY WANT TO END THE TURN NOW?",
                       (235, 141, 558, 159), editor.BLUE, "turn-warning-body",
                       alternate="YOU REALLY WANT FO END THE FURN NOW?"),
    ]
    for identity, label, top in (("end-turn-cancel", "CANCEL.", 164), ("end-turn-confirm", "YES, END THE TURN.", 187)):
        selected = image.getpixel((550, top + 8)) in editor.SELECTED
        if selected != ((identity == "end-turn-confirm") == confirm):
            raise VisionError("Original compact end-turn warning focus differs")
        records.extend((
            element(identity, "choice", label, editor.bounds(image, (239, top, 558, top + 19), spatial.CONTROL_FILL),
                    "painted-control", "turn-warning-body", selected=selected),
            editor.caption(image, vision, f"{identity}-label", label, (241, top, 427, top + 19),
                           editor.BLACK, identity,
                           alternate="GANCEL." if label == "CANCEL." else "YES, END THE FURN."),
        ))
    records.extend(editor.control(image, vision, "ok", "OK", (239, 214, 558, 234)))
    return records


def map_elements(image, vision, step, reserves):
    year = editor.caption(image, vision, "mission-year", f"MISSION YEAR {step['year']}", (562, 558, 674, 575), HUD_INK)
    amount = reserves["1"]
    credits = editor.caption(image, vision, "map-energy", f"ENERGY: {amount}", (562, 575, 672, 589), HUD_INK,
                             alternate=f"ENEROY: {amount}")
    turn = element("turn-complete", "button", "TURN COMPLETE",
                   editor.bounds(image, (556, 400, 798, 430), setup.HUD_TEXT), "painted-control")
    return [year, credits, turn]


def paint(image, vision, step, reserves, transcript, anchors):
    view = step["view"]
    if view in PRODUCTION_VIEWS:
        records = editor.control(image, vision, "city-ok", "OK", (410, 354, 588, 374))
        edit = (605, 230, 731, 252)
        if view == "editor-city":
            records.extend(editor.control(image, vision, "edit-base", "EDIT BASE", edit))
        elif editor.compact.optional_bounds(image, edit, spatial.CONTROL_FILL):
            raise VisionError("Original stock city still paints Edit Base after deactivation")
        return {"elements": records}
    if view == "edit-base-menu":
        return {"elements": editor.edit_base_menu(image, vision)}
    if view == "minerals":
        return {"elements": applied_field(image, vision)}
    if view == "turn-warning":
        return {"hud": setup.read_map(image, vision),
                "elements": turn_warning(image, vision, step["id"] == "turn-consent")}
    deactivated = step["id"] == "deactivated"
    map_step = {**step, "id": "closed-map"} if deactivated else step
    result = editor.map_paint(image, vision, map_step, transcript, anchors)
    if deactivated:
        result["elements"].append(editor.caption(image, vision, "editor-notice", "SCENARIO EDITOR DEACTIVATED.",
                                                 (295, 359, 505, 375), editor.NOTICE))
    result["elements"].extend(map_elements(image, vision, step, reserves))
    return result


def gaian_base(world):
    matches = [base for base in world["bases"] if base["owner"] == 1]
    if len(matches) != 1 or matches[0]["runtime_id"] != 0:
        raise ProtocolError("Original compact fixture does not have one Gaian base at slot zero")
    return matches[0]


def native_snapshot(driver):
    state = editor.compact.registry.hud.map_state(driver)
    world = state.pop("world")
    reserves = editor.compact.energy.read_savings(driver)
    native = editor.read_native(driver, world)
    tables = native.pop("tables")
    return {"world": world, "treasuries": reserves, "native_tables": tables}, {**native, "selection": state}


def observe(driver, image, vision, step, opening, applied, identities, transcript, anchors, camera):
    snapshot, native = native_snapshot(driver)
    world, reserves = snapshot["world"], snapshot["treasuries"]
    turn = step["year"] - 2100
    visibility = step["view"] in editor.CITY_VIEWS
    if (world["turn"], native["city_visible"], native["flags"], native["selection"]["modal_state"]) != (
        turn, visibility, step["flags"], step["modal"]
    ):
        raise VisionError("Original Edit Minerals date, city, flags or modal has not settled")
    if (native["city_id"], native["selection"]["active_mode"], native["selection"]["active_unit_runtime_id"]) != (
        0 if visibility else None, 1, 0
    ):
        raise VisionError("Original compact route changed selected city or Scout")
    own = gaian_base(world)
    if (own["raw_minerals"], own["project_id"]) != (step["stock"], 1):
        raise VisionError("Original compact Formers stock has not settled")
    if turn == 1:
        expected = opening if step["stock"] == 9 else applied
        if snapshot != expected:
            raise ProtocolError(f"Original compact Edit Minerals changed guarded state beyond stock at {step['id']}")
    else:
        if ([record["id"] for record in world["players"]] != list(range(1, 8))
                or any(sorted(actor["owner"] for actor in world[group]) != list(range(1, 8))
                       for group in ("bases", "units"))):
            raise ProtocolError("Normal-year fixture needs all seven players, cities and units")
    _, _, _, observed_camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
    if observed_camera != camera:
        raise ProtocolError(f"Original compact Mineral apply or normal-year camera changed at {step['id']}")
    point = {"native": native, "camera": observed_camera,
             "paint": paint(image, vision, step, reserves, transcript, anchors), "snapshot": snapshot}
    if step["view"] in PRODUCTION_VIEWS or step["id"] == "applied-reread":
        point["production"] = production(image, vision, reserves, step["stock"])
    return point


def perform(driver, step, prior):
    if step["input"].get("control") != "turn-complete":
        return editor.perform(driver, step, prior)
    box, = [item["bounds"] for item in prior["paint"]["elements"] if item["id"] == "turn-complete"]
    x1, y1, x2, y2 = box
    point = [(x1 + x2) // 2, (y1 + y2) // 2]
    driver.click(*point)
    editor.compact.move_pointer(driver, editor.compact.NEUTRAL)
    return {"control": "turn-complete", "click_xy": point}


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original compact Mineral apply needs a physical 800×600 X display")
    prior, = read_json(PREVIOUS)["observations"]
    baseline = prior["output"]
    menu_record, = read_json(editor.MENU_RECORD)["observations"]
    transcript = editor.scenario_transcript(menu_record["output"])
    original_steps = read_json(editor.CASES)["cases"][0]["input"]["steps"]
    cutoff = next(i for i, step in enumerate(original_steps) if step["id"] == "minerals-draft") + 1
    for step, original_step in zip(spec["steps"][:cutoff], original_steps[:cutoff], strict=True):
        if {key: value for key, value in step.items() if key not in ("stock", "year")} != original_step:
            raise ProtocolError("Original compact Mineral apply differs from the frozen cancellation prefix")
    with ExitStack() as close:
        audio = close.enter_context(editor.sink.private_sink(folder))
        driver = editor.small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = audio["PULSE_SERVER"]
        driver.env["PULSE_SINK"] = editor.sink.SINK
        vision = setup.MenuVision()
        close.callback(vision.close)
        display = editor.small.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        editor.small.launch_original(driver, spec["video_mode"])
        setup.start_world(driver, vision, folder, spec["seed"])
        editor.compact.move_pointer(driver, editor.compact.NEUTRAL)
        opening, _ = native_snapshot(driver)
        if opening != {"world": baseline["world"], "treasuries": baseline["energy_reserves"],
                       "native_tables": baseline["native_tables"]}:
            raise ProtocolError("Original compact Mineral apply starts outside the frozen opening")
        world = opening["world"]
        applied = deepcopy(opening)
        gaian_base(applied["world"])["raw_minerals"] = 12
        identities = original.Identity(world)
        _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
        anchors = [{**base, "name": name["name"]} for base, name in zip(
            world["bases"], opening["native_tables"]["cities"], strict=True
        ) if name["name"] in {"Gaia's Landing", "U.N. Headquarters"}]
        expected = {"world": world, "energy": opening["treasuries"], "tables": opening["native_tables"],
                    "camera": camera, "anchors": anchors}
        trace, observed_applied, year = [], None, None
        for index, step in enumerate(spec["steps"]):
            action = perform(driver, step, trace[-1]) if trace else None
            identity = step["id"]
            frame = folder / f"{identity}.png"
            if index < cutoff:
                point = setup.settle(driver, vision, frame,
                                     lambda image: editor.observe(driver, image, vision, step, expected, identities,
                                                                  transcript))
            else:
                point = setup.settle(driver, vision, frame,
                                     lambda image: observe(driver, image, vision, step, opening, applied, identities,
                                                           transcript, anchors, camera))
                snapshot = point.pop("snapshot")
                if identity == "minerals-applied":
                    observed_applied = snapshot
                elif identity == "normal-year":
                    year = snapshot
                elif identity == "city-next-year" and snapshot != year:
                    raise ProtocolError("The original next-year city inspection changed observed world state")
            checkpoint = {"id": identity, "view": step["view"], "action": action, **point}
            if index < cutoff and checkpoint != baseline["trace"][index]:
                raise ProtocolError(f"Original compact mineral route diverges from its frozen prefix at {identity}")
            if index < cutoff and step["view"] in PRODUCTION_VIEWS:
                with vision.Image.open(frame) as shot:
                    checkpoint["production"] = production(shot.convert("RGB"), vision, opening["treasuries"],
                                                          step["stock"])
            checkpoint["stock"] = step["stock"]
            checkpoint["year"] = step["year"]
            trace.append(checkpoint)
            print(f"Original compact Edit Minerals checkpoint {identity}", file=sys.stderr, flush=True)
        if observed_applied is None or year is None or editor.small.device(driver) != display:
            raise ProtocolError("Original mineral commit or normal year evidence is incomplete")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), ocr_version=vision.version,
                        ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "matched_prefix_checkpoints": cutoff,
                      "opening": opening, "after_apply": observed_applied, "after_normal_year": year, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Mineral apply case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-scenario-mineral-800-", dir=args.artifacts))
    print(f"Private original compact Mineral apply captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact Mineral apply recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original compact Mineral apply capture failed: {error}")
