#!/usr/bin/env python3
"""Measure a genuine original compact Hive discovery, incoming notice and Commlink."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import first_contact_original as first
from state_trace import rendered_world_original as camera_fields
from ui import crossfire_commlink_viewport_original as compact
from ui import native_widget_tree as registry, spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-first-contact-viewport.json"
REFERENCE = first.DIRECTORY / "observations/smacx-gog-2.0-first-contact.json"
CONTRACT = "ui.crossfire_first_contact_viewport.v1"
original, live, setup, editor = first.original, first.live, compact.setup, compact.compact
NOTICE_PHASES = {"incoming-contact", "select-close-channel"}
LATE_PHASES = {"close-channel", "open-commlink", "close-commlink"}
EXCLUDED_WIDE_FIELDS = ("contact_ui", "contact_locations.commlink_window.bounds", "first_contact_trace")
AFTER_TURN_DIFFERENCES = ["bases", "contact_locations", "diplomacy", "research", "turn", "units"]
HUD_GREEN = {(116, 156, 56)}
HUD_TEAL = {(60, 148, 124)}
CHOICE_IDS = ("switch-viewscreen", "close-channel", "leader-profile")


def fingerprint():
    digest = sha256((first.fingerprint() + compact.fingerprint()).encode())
    for source in (Path(__file__), CASES, REFERENCE, Path(camera_fields.__file__)):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def wide_projection(state):
    projected = deepcopy(state)
    projected.pop("contact_ui", None)
    projected.pop("first_contact_trace", None)
    projected["contact_locations"]["commlink_window"].pop("bounds")
    return projected


def camera(driver):
    memory = original.NativeMemory(driver)
    try:
        address = memory.address(camera_fields.MAP_CONSOLE + camera_fields.CAMERA_FIELDS)
        fields = struct.unpack("<11i", memory.read(address, 44))
    finally:
        memory.close()
    return {"zoom_factor": fields[0], "target_tile_xy": list(fields[1:3]), "top_left_tile_xy": list(fields[3:5]),
            "pixel_origin_xy": list(fields[5:7]), "pixels_per_tile_xy": [fields[7], fields[9]],
            "pixels_per_half_tile_xy": [fields[8], fields[10]]}


def notice_registry(driver, selected):
    dip = compact.wide
    memory = original.NativeMemory(driver)
    try:
        owner = memory.address(dip.map_gui.MAP_ROOT)
        count = memory.word(owner + registry.WIN_CHILD_COUNT)
        if not 0 <= count <= registry.WIN_CHILD_CAPACITY:
            raise ProtocolError("Original map child count exceeds its verified capacity")
        children = [memory.word(owner + registry.WIN_CHILDREN + index * 4) for index in range(count)]
        notices = [child for child in children if memory.word(child) == memory.address(dip.DIALOG_CLASS)
                   and memory.word(child + registry.WIN_VISIBLE) & 1]
        if len(notices) != 1:
            raise VisionError("Original compact incoming notice has not registered under the map")
        root, = notices
        if memory.word(root + registry.WIN_PARENT) != owner:
            raise ProtocolError("Original incoming notice has an unexpected native owner")
        list_state = {}

        def identify(address, _parent, _index):
            if address == root:
                return "communications-officer", "modal-dialog"
            kind = memory.word(address)
            if kind == memory.address(dip.lower.FLAT_BUTTON_CLASS):
                return "ok", "flat-button"
            if kind == memory.address(dip.LIST_CLASS):
                list_state.update(count=memory.word(address + dip.LIST_COUNT, signed=True),
                                  selected=memory.word(address + dip.LIST_SELECTION, signed=True))
                return "incoming-choice-list", "choice-list"
            return None

        nodes = registry.collect(memory, root, identify)
        if [node["id"] for node in nodes] != ["communications-officer", "ok", "incoming-choice-list"]:
            raise ProtocolError("Original compact incoming notice registry differs")
        if list_state != {"count": 3, "selected": selected}:
            raise VisionError("Original compact incoming native selection has not settled")
        return {"widgets": nodes, "native_list": list_state}
    finally:
        memory.close()


def notice_paint(image, vision, registry_state, selection):
    nodes = {entry["id"]: entry for entry in registry_state["widgets"]}
    first_line = setup.text(image, vision, (282, 102, 651, 123), compact.BODY_INK)
    channel = re.search(r"CHANNEL\s+(\d+)", first_line["label"])
    if channel is None or int(channel[1]) != 4 or "CHAIRMAN YANG OF THE HIVE" not in first_line["label"]:
        raise VisionError("Original compact notice has not painted Chairman Yang on Channel 4")
    next_line = setup.text(image, vision, (283, 122, 651, 140), compact.BODY_INK, "HIM THROUGH?")
    items = [
        compact.panel(image, "notice-caption-frame", "Incoming notice caption frame", (142, 70, 658, 98), editor.FRAME),
        compact.panel(image, "portrait", "Chairman Yang portrait inset", (146, 100, 280, 259),
                      {(30, 53, 30), (26, 47, 27)}),
        compact.panel(image, "notice-message", "Incoming notice message frame", (281, 99, 654, 145), editor.FRAME),
        editor.caption(image, vision, "notice-caption", "COMMUNICATIONS OFFICER", (290, 76, 512, 95),
                       editor.BLUE, "notice-caption-frame"),
        element("message-peer", "text", "CHAIRMAN YANG OF THE HIVE ON CHANNEL 4", first_line["bounds"],
                "glyph-pixels", "notice-message"),
        element("message-line-2", "text", "Incoming message line 2", next_line["bounds"], "glyph-pixels", "notice-message"),
        editor.caption(image, vision, "peer-faction", "HUMAN HIVE", (270, 419, 397, 432), HUD_GREEN),
        editor.caption(image, vision, "peer-name", "CHAIRMAN YANG", (270, 432, 389, 444), HUD_GREEN),
        editor.caption(image, vision, "peer-attitude", "NONCOMMITTAL", (270, 444, 389, 458), HUD_GREEN),
    ]
    left, top, right, _ = nodes["incoming-choice-list"]["viewport_bounds"]
    for index, (identity, label) in enumerate(zip(CHOICE_IDS, first.CHOICES, strict=True)):
        y = top + 1 + 22 * index
        rect = compact.bounds(image, (left, y, right, y + 20), spatial.CONTROL_FILL)
        focus = image.getpixel((right - 8, y + 6)) in compact.wide.SELECTION_FACE
        if focus != (index == selection):
            raise VisionError("Original incoming paint disagrees with the native selected row")
        glyph, ink = compact.ink_readings(image, vision, (left + 2, y + 1, right - 4, y + 19), editor.BLACK)
        compact.require_phrases(ink, (label,))
        items.append(element(identity, "choice", label, rect, "painted-control",
                             selected=focus, index=index, glyph_bounds=glyph))
    ok_bounds = nodes["ok"]["viewport_bounds"]
    items.append(element("ok", "button", "OK", compact.bounds(image, tuple(ok_bounds), spatial.CONTROL_FILL),
                         "painted-control"))
    items.append(editor.caption(image, vision, "ok-label", "OK", (381, 341, 418, 358), editor.BLACK, "ok"))
    return {"channel": int(channel[1]), "elements": items}


def map_paint(image, vision, phase, state, tree):
    year = 2100 + state["turn"]
    reserves = state["diplomacy"]["relationships"]["player:1"]["energy"]
    tile = (19, 69) if phase in LATE_PHASES else (19, 67)
    glyph = setup.text(image, vision, (186, 509, 238, 529), HUD_GREEN)
    if tuple(map(int, re.findall(r"\d+", glyph["label"]))) != tile:
        raise VisionError("Original compact HUD selected tile is outside the declared stage")
    box = tree["native_commlink_button"]
    left, top, right, bottom = box
    face = compact.bounds(image, (left - 3, top - 4, right + 3, bottom + 4), compact.wide.ORANGE_FACES)
    if face != box:
        raise VisionError("Original compact Commlink paint disagrees with its native button")
    items = [
        element("commlink", "button", "COMMLINK", face, "painted-control"),
        editor.caption(image, vision, "commlink-label", "COMMLINK", (689, 360, 785, 382), setup.HUD_TEXT, "commlink"),
        editor.caption(image, vision, "mission-year", f"MISSION YEAR {year}", (560, 558, 675, 573), HUD_TEAL),
        editor.caption(image, vision, "energy", f"ENERGY: {reserves}", (560, 573, 675, 590), HUD_TEAL,
                       alternate=f"ENEROY: {reserves}"),
        element("hud-tile", "text", f"({tile[0]}, {tile[1]})", glyph["bounds"], "glyph-pixels", tile_xy=list(tile)),
        editor.caption(image, vision, "unit-label", "SCOUT PATROL", (38, 468, 126, 486), HUD_GREEN),
    ]
    if phase not in NOTICE_PHASES:
        base, = [city for city in state["bases"] if city["owner"] == "player:1"]
        name_y = 139 if phase in LATE_PHASES else 235
        name = editor.caption(image, vision, "base-label", "GAIA'S LANDING", (384, name_y - 2, 488, name_y + 12),
                              compact.OWN_NAME_INK)
        name.update(base_id=base["native_slot"], owner=1, tile_xy=[base["x"], base["y"]])
        items.append(name)
        items.append(editor.caption(image, vision, "production-label", "(GOV: FORMERS)",
                                    (384, name_y + 12, 491, name_y + 26), compact.OWN_NAME_INK,
                                    alternate="(GOV. FORMERS)"))
    opened = phase == "open-commlink"
    if bool(tree["commlink_widgets"]) != opened:
        raise VisionError("Original compact first-contact Commlink lifecycle has not settled")
    if opened:
        contact, council = tree["commlink_widgets"]
        items.extend((
            compact.panel(image, "contact-list", "Commlink contact panel", tuple(contact["viewport_bounds"]),
                          {(14, 34, 67)}),
            editor.caption(image, vision, "contact-yang", "1. YANG", (668, 209, 736, 232),
                           compact.CONTACT_INK, "contact-list"),
            editor.caption(image, vision, "relation-status", "TRUCE", (746, 209, 796, 230),
                           compact.CONTACT_INK, "contact-list"),
            element("council", "button", "COUNCIL", compact.bounds(image, (666, 313, 798, 341),
                    compact.wide.ORANGE_FACES), "painted-control", "contact-list"),
            editor.caption(image, vision, "council-label", "COUNCIL", (708, 319, 757, 337),
                           setup.HUD_TEXT, "council"),
            editor.caption(image, vision, "votes", "VOTES: 1", (697, 339, 767, 358),
                           {(255, 255, 255)}, "contact-list"),
        ))
        painted, = [item for item in items if item["id"] == "council"]
        if painted["bounds"] != council["viewport_bounds"]:
            raise VisionError("Original compact Commlink Council paint disagrees with the native box")
    return items


def observe(driver, image, vision, step, fixture, expected):
    phase = step["id"]
    raw = original.native(driver)
    state = first.stock.colony_state(driver, raw)
    state["contact_locations"] = first.native_locations(driver, state, fixture)
    state["diplomacy"] = live.native_diplomacy(driver)
    native = state["diplomacy"]
    actual_view = state["contact_locations"]["commlink_window"]["visible"]
    if actual_view != (phase == "open-commlink"):
        raise VisionError("Original native Commlink visibility has not settled")
    after = phase in LATE_PHASES
    incoming = phase in NOTICE_PHASES
    if (state["turn"], native["modal"], native["session"], first.pair_status(native)) != (
        2 if after else 1, int(incoming), int(incoming), [first.CONTACTED] * 2 if after else [0, 0]
    ):
        raise VisionError("Original compact first-contact year, call or directed status has not settled")
    projection = wide_projection(state)
    if set(projection) != set(expected):
        raise ProtocolError("Original first-contact projection field inventory differs")
    differences = sorted(key for key in projection if projection[key] != expected[key])
    if differences != (AFTER_TURN_DIFFERENCES if after else []):
        raise VisionError(f"Original compact first-contact native boundary differs at {phase}: {differences}")
    tree = compact.wide.read_trees(driver)
    window = state["contact_locations"]["commlink_window"]
    box = window.pop("bounds")
    if actual_view and (not tree["commlink_widgets"] or tree["commlink_widgets"][0]["viewport_bounds"] != box):
        raise VisionError("Original compact Commlink native rectangle differs from its viewport registration")
    window["viewport_bounds"] = box
    incoming_registry = notice_registry(driver, step["selection"]) if incoming else None
    notice = notice_paint(image, vision, incoming_registry, step["selection"]) if incoming else None
    return {"state": state, "native": tree, "camera": camera(driver), "wide_native_differences": differences,
            "incoming_registry": incoming_registry, "notice": notice, "paint": {"elements": map_paint(
                image, vision, phase, state, tree)}}


def perform(driver, step, previous, fixture, opening):
    if step.get("fixture") == "hidden-hive-scout":
        first.stage_hidden_scout(driver, opening, fixture)
        return {"fixture": step["fixture"]}
    return compact.perform(driver, step, previous, [])


def references(case_input):
    suite = read_json(first.CASES)
    wide, = suite["cases"]
    if (case_input["wide_case"], case_input["fixture"]) != (wide["id"], wide["input"]["fixture"]):
        raise ProtocolError("Original compact first contact differs from the verified encounter fixture")
    checked = validate_observations(read_json(REFERENCE), suite)[wide["id"]]
    expected = {point["id"]: wide_projection(point["state"]) for point in checked["checkpoints"]}
    if [step["id"] for step in case_input["steps"]] != list(expected):
        raise ProtocolError("Original compact first-contact route differs from the wide checkpoint sequence")
    return expected


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original first-contact recording needs a physical 800×600 X display")
    fixture = spec["fixture"]
    expected = references(spec)
    with ExitStack() as close:
        sink = close.enter_context(editor.sink.private_sink(folder))
        driver = editor.small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = sink["PULSE_SERVER"]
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
        setup.start_world(driver, vision, folder, fixture["reference_rng_seed"])
        editor.compact.move_pointer(driver, editor.compact.NEUTRAL)
        opening = original.native(driver)
        trace = []
        for step in spec["steps"]:
            phase = step["id"]
            action = perform(driver, step, trace[-1], fixture, opening) if trace else None
            frame = folder / f"{phase}.png"
            observed = setup.settle(driver, vision, frame, lambda image: observe(
               driver, image, vision, step, fixture, expected[phase]))
            trace.append({"id": phase, "action": action, **observed})
            print(f"Original compact first contact checkpoint {phase}", file=sys.stderr, flush=True)
        if editor.small.device(driver) != display:
            raise ProtocolError("Original compact display changed during first contact")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), wide_reference_sha256=sha256(REFERENCE.read_bytes()).hexdigest(),
                        ocr_version=vision.version, ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "wide_excluded_fields": list(EXCLUDED_WIDE_FIELDS),
                      "matched_wide_native_checkpoints": sum(not point["wide_native_differences"] for point in trace),
                      "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact first-contact case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-first-contact-800-", dir=args.artifacts))
    print(f"Private original compact first-contact captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact first-contact recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px first-contact capture failed: {error}")
