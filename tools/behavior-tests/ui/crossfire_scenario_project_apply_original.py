#!/usr/bin/env python3
"""Observe compact original Secret Project assignment and city ownership readback."""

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
CASES = UI / "cases/crossfire-scenario-project-apply.json"
PREVIOUS = UI / "observations/smacx-gog-2.0-crossfire-scenario-editor-viewport.json"
CONTRACT = "ui.crossfire_scenario_project_apply.v1"
original, city, setup = editor.original, editor.city, editor.setup
PROJECT_INDEX = 2
PROJECT = "THE WEATHER PARADIGM"
DESTINATION = "GAIA'S LANDING"
ASSIGNMENT = {"project_index": PROJECT_INDEX, "base_native_slot": 0}
CITY_VIEWS = editor.CITY_VIEWS | {"location", "assigned-picker"}


def fingerprint():
    digest = sha256(editor.fingerprint().encode())
    for path in (Path(__file__), CASES, PREVIOUS):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def destination_choices(world, tables):
    bases = {base["runtime_id"]: base for base in world["bases"]}
    owners = {player["id"]: player for player in world["players"]}
    result = [{"label": "RESET TO UNBUILT", "kind": "unbuilt"},
              {"label": "SET TO DESTROYED", "kind": "destroyed"}]
    for city_record in tables["cities"]:
        base = bases[city_record["base_id"]]
        owner = owners[base["owner"]]
        result.append({"label": city_record["name"].upper(), "kind": "base", "faction": owner["identity"]["noun"].upper(),
                       "base_id": base["runtime_id"], "owner": owner["id"], "tile_xy": [base["x"], base["y"]]})
    if len(result) != 9 or result[2]["label"] != DESTINATION or result[2]["base_id"] != 0:
        raise ProtocolError("Original project location picker requires the seven named cities and Gaian slot zero")
    return result


def row_highlight(image, box, selected):
    left, top, right, bottom = box
    observed = image.getpixel((left + (right - left) // 2, top + (bottom - top) // 2)) in editor.SELECTED
    if observed != selected:
        raise VisionError("Original compact project choice highlight differs")
    return observed


def location_picker(image, vision, focus, destinations):
    items = [
        editor.frame(image, "location-title-frame", "Location/status chooser title frame", (141, 180, 661, 209)),
        editor.frame(image, "location-list-frame", "Location/status chooser choices", (143, 208, 659, 394)),
        editor.caption(image, vision, "location-title", f"SELECT LOC/STATUS OF PROJECT ({PROJECT})",
                       (169, 186, 621, 203), editor.BLUE, "location-title-frame"),
    ]
    for index, destination in enumerate(destinations):
        identity = f"location-row-{index}"
        top = 216 + 19 * index
        box = (148, top, 650, top + 17)
        values = {key: value for key, value in destination.items() if key != "label"}
        items.extend((
            element(identity, "choice", destination["label"], editor.bounds(image, box, spatial.CONTROL_FILL),
                    "painted-control", "location-list-frame", selected=row_highlight(image, box, index == focus),
                    index=index, **values),
            editor.caption(image, vision, f"{identity}-label", destination["label"], (154, top + 1, 430, top + 16),
                           editor.BLACK, identity),
        ))
        if destination["kind"] == "base":
            items.append(editor.caption(image, vision, f"{identity}-owner", destination["faction"],
                                        (550, top + 1, 647, top + 16), editor.BLACK, identity))
    items.extend(editor.control(image, vision, "ok", "OK", (148, 394, 398, 418)))
    items.extend(editor.control(image, vision, "cancel", "CANCEL", (400, 394, 650, 418)))
    return items


def assigned_picker(image, vision, focus):
    items = [
        editor.frame(image, "projects-title-frame", "Project picker title frame", (175, 147, 624, 182)),
        editor.frame(image, "projects-list-frame", "Visible project rows frame", (185, 181, 613, 421)),
        editor.caption(image, vision, "projects-title", "SELECT A PROJECT", (294, 155, 504, 176), editor.BLUE,
                       "projects-title-frame"),
    ]
    for index, label in enumerate(editor.PROJECTS):
        identity = f"project-row-{index}"
        top = 188 + 19 * index
        box = (189, top, 590, top + 16)
        status = DESTINATION if index == PROJECT_INDEX else "NOT AVAILABLE"
        items.extend((
            element(identity, "choice", label, editor.bounds(image, box, spatial.CONTROL_FILL), "painted-control",
                    "projects-list-frame", selected=row_highlight(image, box, index == focus), index=index,
                    status=status),
            editor.caption(image, vision, f"{identity}-label", label, (194, top + 2, 480, top + 16),
                           editor.BLACK, identity, alternate="THE GOMMAND NEXUS" if index == 1 else None),
            editor.caption(image, vision, f"{identity}-status", status, (480, top + 2, 586, top + 16),
                           editor.BLACK, identity),
        ))
    palette = {(53, 61, 115), (17, 50, 79), (11, 18, 24), (13, 28, 48)}
    for suffix, label, box in (
        ("up", "Scroll Up", (590, 189, 608, 207)), ("thumb", "Scroll Thumb", (590, 209, 608, 228)),
        ("down", "Scroll Down", (590, 394, 608, 412)),
    ):
        items.append(element(f"projects-scroll-{suffix}", "scrollbar", label, editor.bounds(image, box, palette),
                             "painted-control", "projects-list-frame"))
    items.extend(editor.control(image, vision, "ok", "OK", (189, 424, 397, 444)))
    items.extend(editor.control(image, vision, "cancel", "CANCEL", (401, 424, 610, 444)))
    return items


def city_facilities(image, vision, assigned):
    frame = element("facilities", "panel", "Base Facilities",
                    editor.bounds(image, city.FRAMES["facilities-pane"], city.OUTLINE), "painted-frame")
    heading, ink, label = city.LABELS["facilities-heading"]
    palette = {(59, 111, 128)}
    items = [
        frame,
        editor.caption(image, vision, "facilities-heading", label, heading, ink, "facilities"),
        editor.caption(image, vision, "headquarters", "HEADQUARTERS", (600, 56, 732, 71), palette, "facilities"),
    ]
    project_box = (602, 71, 730, 86)
    if assigned:
        items.append(editor.caption(image, vision, "assigned-project", PROJECT, project_box, palette, "facilities"))
    elif editor.compact.optional_bounds(image, project_box, palette):
        raise VisionError("Original compact city shows a project before assignment")
    return items


def paint(image, vision, step, context):
    view = step["view"]
    if view == "location":
        return {"elements": location_picker(image, vision, step["selected"], context["destinations"])}
    if view == "assigned-picker":
        return {"elements": assigned_picker(image, vision, step["selected"])}
    if view in editor.CITY_VIEWS:
        result = editor.city_paint(image, vision, step, context["energy"])
        if view in {"editor-city", "city-disabled"}:
            result["facilities"] = city_facilities(image, vision, True)
        return result
    return editor.map_paint(image, vision, step, context["transcript"], context["anchors"])


def observe(driver, image, vision, step, context, identities):
    state = editor.compact.registry.hud.map_state(driver)
    world = state.pop("world")
    if (world, editor.compact.energy.read_savings(driver)) != (context["world"], context["energy"]):
        raise ProtocolError(f"Original project assignment changed guarded world or reserves at {step['id']}")
    native = editor.read_native(driver, world)
    tables = native.pop("tables")
    expected = context["assigned_tables"] if step["assigned"] else context["tables"]
    if tables != expected:
        raise VisionError(f"Original native assignment has not settled at {step['id']}")
    visible = step["view"] in CITY_VIEWS
    if (native["flags"], native["city_visible"], native["city_id"], state["modal_state"]) != (
        step["flags"], visible, 0 if visible else None, step["modal"]
    ):
        raise VisionError("Original compact project assignment flags, city or modal has not settled")
    if (state["active_mode"], state["active_unit_runtime_id"], state["owner_energy"]) != (1, 0, 11):
        raise VisionError("Original compact project assignment changed the active Scout or treasury")
    _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
    if camera != context["camera"]:
        raise ProtocolError("Original compact project assignment changed the camera")
    return {"native": {**native, "selection": state}, "camera": camera, "paint": paint(image, vision, step, context),
            "tables": tables}


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original compact project assignment needs a physical 800×600 X display")
    prior, = read_json(PREVIOUS)["observations"]
    baseline = prior["output"]
    menu_record, = read_json(editor.MENU_RECORD)["observations"]
    transcript = editor.scenario_transcript(menu_record["output"])
    original_steps = read_json(editor.CASES)["cases"][0]["input"]["steps"]
    cutoff = next(i for i, step in enumerate(original_steps) if step["id"] == "project-focused") + 1
    if spec["steps"][:cutoff] != original_steps[:cutoff]:
        raise ProtocolError("Original compact project assignment differs from the frozen cancellation prefix")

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
        world = original.native(driver)
        reserves = editor.compact.energy.read_savings(driver)
        tables = editor.read_native(driver, world)["tables"]
        if (world, reserves, tables) != (baseline["world"], baseline["energy_reserves"], baseline["native_tables"]):
            raise ProtocolError("Original compact project assignment starts outside the frozen opening")
        if tables["project_slots"] != {"slot_count": 64, "installed": []}:
            raise ProtocolError("Original compact project assignment needs all 64 slots unbuilt")
        assigned_tables = deepcopy(tables)
        assigned_tables["project_slots"]["installed"] = [ASSIGNMENT]
        identities = original.Identity(world)
        _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
        anchors = [{**base, "name": info["name"]} for base, info in zip(world["bases"], tables["cities"], strict=True)
                   if info["name"] in {"Gaia's Landing", "U.N. Headquarters"}]
        destinations = destination_choices(world, tables)
        context = {"world": world, "energy": reserves, "tables": tables, "assigned_tables": assigned_tables,
                   "camera": camera, "anchors": anchors, "destinations": destinations, "transcript": transcript}
        observed_tables, trace = None, []
        for index, step in enumerate(spec["steps"]):
            action = editor.perform(driver, step, trace[-1]) if trace else None
            identity = step["id"]
            frame = folder / f"{identity}.png"
            if index < cutoff:
                point = setup.settle(driver, vision, frame, lambda image: editor.observe(
                    driver, image, vision, step, context, identities, transcript))
                assignment = None
            else:
                point = setup.settle(driver, vision, frame, lambda image: observe(
                    driver, image, vision, step, context, identities))
                native_tables = point.pop("tables")
                if identity == "project-assigned":
                    observed_tables = native_tables
                values = native_tables["project_slots"]["installed"]
                assignment = values[0] if values else None
            checkpoint = {"id": identity, "view": step["view"], "action": action, **point}
            if index < cutoff and checkpoint != baseline["trace"][index]:
                raise ProtocolError(f"Original compact project assignment differs from the frozen prefix at {identity}")
            if identity == "editor-city":
                with vision.Image.open(frame) as shot:
                    checkpoint["paint"]["facilities"] = city_facilities(shot.convert("RGB"), vision, False)
            checkpoint["assignment"] = assignment
            trace.append(checkpoint)
            print(f"Original compact project assignment checkpoint {identity}", file=sys.stderr, flush=True)
        if observed_tables is None or editor.small.device(driver) != display:
            raise ProtocolError("Original compact project assignment evidence is incomplete")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), ocr_version=vision.version,
                        ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "matched_prefix_checkpoints": cutoff,
                      "world": world, "energy_reserves": reserves, "native_tables_before": tables,
                      "native_tables_after": observed_tables, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact project assignment case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-scenario-project-800-", dir=args.artifacts))
    print(f"Private original compact project assignment captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact project assignment recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px project assignment capture failed: {error}")
