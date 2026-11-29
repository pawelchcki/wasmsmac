#!/usr/bin/env python3
"""Observe original compact Secret Project reset, destruction and reassignment."""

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
from ui import crossfire_scenario_project_apply_original as applied
from ui import spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-scenario-project-status.json"
PREVIOUS = UI / "observations/smacx-gog-2.0-crossfire-scenario-project-apply.json"
CONTRACT = "ui.crossfire_scenario_project_status.v1"
editor, setup, original, city = applied.editor, applied.setup, applied.original, applied.city
SLOT_UNBUILT = -1
SLOT_DESTROYED = -2
GAIA_SLOT = 0
SLOT_COUNT = 64


def fingerprint():
    digest = sha256(applied.fingerprint().encode())
    for path in (Path(__file__), CASES, PREVIOUS):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def read_slot(driver):
    memory = original.NativeMemory(driver)
    try:
        return memory.image_word(editor.projects.PROJECT_LOCATIONS + 4 * applied.PROJECT_INDEX, signed=True)
    finally:
        memory.close()


def destroyed_picker(image, vision, focus):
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
        status = "DESTROYED" if index == applied.PROJECT_INDEX else "NOT AVAILABLE"
        items.extend((
            element(identity, "choice", label, editor.bounds(image, box, spatial.CONTROL_FILL), "painted-control",
                    "projects-list-frame", selected=applied.row_highlight(image, box, index == focus), index=index,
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


def paint(image, vision, step, context):
    view, value = step["view"], step["project_slot"]
    if view == "location":
        return {"elements": applied.location_picker(image, vision, step["selected"], context["destinations"])}
    if view == "projects":
        reader = {GAIA_SLOT: applied.assigned_picker, SLOT_UNBUILT: editor.project_picker,
                  SLOT_DESTROYED: destroyed_picker}[value]
        return {"elements": reader(image, vision, step["selected"])}
    result = editor.city_paint(image, vision, step, context["energy"])
    if view == "editor-city":
        result["facilities"] = applied.city_facilities(image, vision, value == GAIA_SLOT)
    return result


def observe(driver, image, vision, step, context, identities):
    state = editor.compact.registry.hud.map_state(driver)
    world = state.pop("world")
    if (world, editor.compact.energy.read_savings(driver)) != (context["world"], context["energy"]):
        raise ProtocolError(f"Original status operation changed guarded world or treasuries at {step['id']}")
    native = editor.read_native(driver, world)
    tables = native.pop("tables")
    slots = tables.pop("project_slots")
    if tables != context["city_tables"]:
        raise ProtocolError(f"Original status operation changed guarded base tables at {step['id']}")
    value = read_slot(driver)
    entries = [] if value == SLOT_UNBUILT else [{"project_index": applied.PROJECT_INDEX, "base_native_slot": value}]
    if slots != {"slot_count": SLOT_COUNT, "installed": entries}:
        raise ProtocolError(f"Original status operation changed another project slot at {step['id']}")
    if value != step["project_slot"]:
        raise VisionError(f"Original project slot still shows {value} at {step['id']}")
    modal = int(step["view"] != "editor-city")
    if (native["flags"], native["city_visible"], native["city_id"], state["modal_state"]) != (0xE0, True, 0, modal):
        raise VisionError("Original compact status modal or city has not settled")
    if (state["active_mode"], state["active_unit_runtime_id"], state["owner_energy"]) != (1, 0, 11):
        raise VisionError("Original compact status operation changed the active Scout or treasury")
    _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
    if camera != context["camera"]:
        raise ProtocolError("Original compact status operation changed the camera")
    return {"native": {**native, "selection": state}, "camera": camera, "project_slot": value,
            "paint": paint(image, vision, step, context)}


def replay_prefix(driver, vision, folder, steps, prior, context, identities):
    trace = []
    for step in steps:
        action = editor.perform(driver, step, trace[-1]) if trace else None
        identity = step["id"]
        frame = folder / f"{identity}.png"
        if "assigned" in step:
            point = setup.settle(driver, vision, frame, lambda image: applied.observe(
                driver, image, vision, step, context, identities))
            entries = point.pop("tables")["project_slots"]["installed"]
            assignment = entries[0] if entries else None
        else:
            point = setup.settle(driver, vision, frame, lambda image: editor.observe(
                driver, image, vision, step, context, identities, context["transcript"]))
            assignment = None
        if identity == "editor-city":
            with vision.Image.open(frame) as shot:
                point["paint"]["facilities"] = applied.city_facilities(shot.convert("RGB"), vision, False)
        checkpoint = {"id": identity, "view": step["view"], "action": action, **point}
        if {**checkpoint, "assignment": assignment} != prior[identity]:
            raise ProtocolError(f"Original compact status route differs from the frozen assignment prefix at {identity}")
        value = read_slot(driver)
        if value != (GAIA_SLOT if assignment else SLOT_UNBUILT):
            raise ProtocolError(f"Original signed assignment failed the frozen prefix readback at {identity}")
        trace.append({**checkpoint, "project_slot": value})
        print(f"Original compact project status checkpoint {identity}", file=sys.stderr, flush=True)
    return trace


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original compact project status needs a physical 800×600 X display")
    previous, = read_json(PREVIOUS)["observations"]
    baseline = previous["output"]
    by_id = {point["id"]: point for point in baseline["trace"]}
    menu, = read_json(editor.MENU_RECORD)["observations"]
    transcript = editor.scenario_transcript(menu["output"])
    assigned_steps = read_json(applied.CASES)["cases"][0]["input"]["steps"]
    by_step = {step["id"]: step for step in assigned_steps}
    prefix = [by_step[identity] for identity in spec["prefix"]]
    if not prefix or prefix[-1]["id"] != "project-assigned":
        raise ProtocolError("Original compact project status needs a completed original assignment prefix")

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
        energy = editor.compact.energy.read_savings(driver)
        tables = editor.read_native(driver, world)["tables"]
        if (world, energy, tables) != (baseline["world"], baseline["energy_reserves"], baseline["native_tables_before"]):
            raise ProtocolError("Original compact project status starts outside the frozen opening")
        if tables["project_slots"] != {"slot_count": SLOT_COUNT, "installed": []}:
            raise ProtocolError("Original compact project status requires all 64 slots unbuilt at opening")
        assigned_tables = deepcopy(tables)
        assigned_tables["project_slots"]["installed"] = [applied.ASSIGNMENT]
        if assigned_tables != baseline["native_tables_after"]:
            raise ProtocolError("Original compact project status differs from the frozen positive assignment")
        identities = original.Identity(world)
        _, _, _, camera = city.actors.native_scene(driver, world, identities.state(world, "core"))
        anchors = [{**base, "name": info["name"]} for base, info in zip(world["bases"], tables["cities"], strict=True)
                   if info["name"] in {"Gaia's Landing", "U.N. Headquarters"}]
        city_tables = {key: value for key, value in tables.items() if key != "project_slots"}
        context = {"world": world, "energy": energy, "tables": tables, "assigned_tables": assigned_tables,
                   "city_tables": city_tables, "camera": camera, "anchors": anchors, "transcript": transcript,
                   "destinations": applied.destination_choices(world, tables)}
        trace = replay_prefix(driver, vision, folder, prefix, by_id, context, identities)
        for step in spec["steps"]:
            action = editor.perform(driver, step, trace[-1])
            identity = step["id"]
            frame = folder / f"{identity}.png"
            point = setup.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, step, context, identities))
            trace.append({"id": identity, "view": step["view"], "action": action, **point})
            print(f"Original compact project status checkpoint {identity}", file=sys.stderr, flush=True)
        if editor.small.device(driver) != display:
            raise ProtocolError("The original viewport changed during the project status capture")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), ocr_version=vision.version,
                        ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "matched_prefix_checkpoints": len(prefix),
                      "world": world, "energy_reserves": energy, "native_city_tables": city_tables,
                      "project_table": {"slot_count": SLOT_COUNT, "observed_index": applied.PROJECT_INDEX,
                                        "unmodified_slot_count": SLOT_COUNT - 1,
                                        "unmodified_slot_value": SLOT_UNBUILT},
                      "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact project status case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-scenario-project-status-800-", dir=args.artifacts))
    print(f"Private original compact project status captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact project status recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px project status capture failed: {error}")
