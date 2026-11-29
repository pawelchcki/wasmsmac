#!/usr/bin/env python3
"""Measure original compact Hive Commlink, portrait, and treaty refusal geometry."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from state_trace import diplomacy_live_original as live
from ui import crossfire_minimap_viewport_original as map_view
from ui import crossfire_scenario_editor_viewport_original as compact
from ui import hive_diplomacy_locations_original as wide
from ui import spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-commlink-viewport.json"
CONTRACT = "ui.crossfire_commlink_viewport.v1"
ORIGINAL = live.original
setup = compact.setup
BODY_INK = {(92, 124, 188), (132, 192, 200)}
PANE_INK = {(71, 144, 161)}
PANE_FRAME = {(35, 59, 34), (49, 78, 44)}
CONTACT_INK = {(0, 97, 235)}
OWN_NAME_INK = {(16, 228, 0)}
CHOICE_TEXT = {
    "decline-exchange": "OUT OF THE QUESTION",
    "accept-exchange": "SATISFACTORY",
    "consult-datalinks": "DATALINKS",
    "decline-request": "INFORMATION IS CONFIDENTIAL",
    "gift-technology": "BEGIN TRANSMISSION",
    "request-payment": "MY EXPENSES",
    "request-exchange": "IN EXCHANGE",
    "accept-treaty": "VALUABLE FRIEND",
    "refuse-treaty": "SOCIAL EXPERIMENTS",
    "end-call": "FINISHED HERE",
    "make-proposal": "PROPOSAL",
    "protest-territory": "VIOLATED MY TERRITORY",
}
TOPICS = {
    "hive-greeting": ("CHAIRMAN YANG",),
    "tech-barter": ("DOCTRINE LOYALTY", "CENTAURI ECOLOGY"),
    "tech-appeal": ("CENTAURI ECOLOGY", "PERSONAL FAVOR"),
    "treaty-offer": ("TREATY OF FRIENDSHIP",),
    "treaty-refusal-highlight": ("TREATY OF FRIENDSHIP",),
    "truce-further-business": ("FURTHER BUSINESS",),
}
LABELS = {"datalinks": "DATALINKS", "profile": "PROFILE", "hqinfo": "HQINFO",
          "world-map-control": "World Map", "detail-map-control": "Detail Map"}


def fingerprint():
    digest = sha256((compact.fingerprint() + map_view.fingerprint() + wide.fingerprint()).encode())
    for source in (Path(__file__), CASES, wide.BASELINE):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def bounds(image, box, palette):
    return spatial.measure_bounds(image, box, palette.__contains__)


def panel(image, identity, label, box, palette=PANE_FRAME):
    return element(identity, "panel", label, bounds(image, box, palette), "painted-frame")


def normalized(value):
    # Compact OCR sometimes reads a narrow C as a G in this technology name.
    return re.sub(r"[^A-Z0-9]", "", value).replace("GENTAURI", "CENTAURI")


def ink_readings(image, vision, box, palette):
    crop = image.crop(box)
    mask = vision.Image.new("L", crop.size)
    mask.putdata([0 if rgb in palette else 255 for rgb in crop.getdata()])
    ink = mask.point(lambda value: 255 - value).getbbox()
    if ink is None:
        raise VisionError("Original compact dialogue has no visible ink")
    padded = vision.ImageOps.expand(mask.crop(ink), 8, 255)

    readings = [normalized(vision.text(padded.resize((padded.width * scale, padded.height * scale),
                                                     vision.Image.Resampling.NEAREST)))
                for scale in (2, 3, 4)]
    return [box[0] + ink[0], box[1] + ink[1], box[0] + ink[2], box[1] + ink[3]], readings


def require_phrases(readings, phrases):
    if any(sum(normalized(phrase) in value for value in readings) < 2 for phrase in phrases):
        raise VisionError(f"Original compact dialogue ink does not identify {phrases!r}")


def choice_rows(image, vision, phase, tree):
    roles = wide.contract.CHOICES[phase]
    expected = 1 if phase == "treaty-refusal-highlight" else 0
    actual = tree["native_list"]
    if (actual is None) != (not roles) or actual is not None and actual != {"count": len(roles), "selected": expected}:
        raise VisionError("Original compact dialogue native list has not settled")
    if not roles:
        return []
    active, = [node for node in tree["popup_widgets"] if node["kind"] == "choice-list" and node["subtree_visible"]]
    left, top, right, bottom = active["viewport_bounds"]
    footer, = [node for node in tree["popup_widgets"] if node["id"] == "dialog-0/ok"]
    # The list registry overlaps the OK footer. Sample choice rows above the button.
    end = min(bottom, footer["viewport_bounds"][1])
    sample_x = right - 10
    observed_rows = [y for y in range(top + 1, end - 19, 22)
                     if image.getpixel((sample_x, y + 6)) in spatial.CONTROL_FILL]
    if len(observed_rows) != len(roles):
        raise VisionError("Original compact dialogue painted choice stack differs")
    result = []
    for index, (role, y) in enumerate(zip(roles, observed_rows, strict=True)):
        face = bounds(image, (left, y, right - 1, y + 20), spatial.CONTROL_FILL)
        x1, y1, x2, y2 = face
        highlighted = image.getpixel((sample_x, y + 6)) in wide.SELECTION_FACE
        if highlighted != (index == expected):
            raise VisionError("Original compact dialogue paint and original selection disagree")
        glyph, readings = ink_readings(image, vision, (x1 + 2, y1 + 1, x2 - 2, y2 - 1), compact.BLACK)
        require_phrases(readings, (CHOICE_TEXT[role],))
        result.append(element(role, "choice", role.replace("-", " ").capitalize(), face, "painted-control",
                              "dialog-choices", index=index, selected=highlighted, glyph_bounds=glyph))
    stack = [min(row["bounds"][0] for row in result), result[0]["bounds"][1],
             max(row["bounds"][2] for row in result), result[-1]["bounds"][3]]
    return [element("dialog-choices", "group", "Visible choice stack", stack, "visible-element-union"), *result]


def painted_hud_controls(image, vision, tree):
    records = []
    for identity, box in tree["hud_controls"].items():
        label = LABELS[identity]
        if identity.endswith("-control"):
            records.append(element(identity, "button", label, bounds(image, tuple(box), wide.lower.MAP_PALETTE),
                                   "measured-color-pixels"))
        elif identity == "hqinfo":
            records.append(element(identity, "button", label, bounds(image, tuple(box), spatial.CONTROL_FILL),
                                   "painted-control"))
            records.append(compact.caption(image, vision, "hqinfo-label", label, (592, 563, 649, 586),
                                           compact.BLACK, identity))
        else:
            records.extend(compact.control(image, vision, identity, label, tuple(box)))
    return records


def diplomacy_hud(image, vision, phase, tree):
    records = [
        panel(image, "bioscan-pane", "Bioscan pane", (7, 402, 132, 592)),
        panel(image, "video-pane", "Secondary graphic inset", (134, 402, 241, 592)),
        panel(image, "hive-status-pane", "Hive status pane", (266, 414, 400, 548)),
        panel(image, "gaian-status-pane", "Gaian status pane", (401, 414, 535, 548)),
        panel(image, "hq-pane", "Hive HQ view", (554, 401, 796, 555), {(30, 53, 30), (35, 59, 34)}),
        compact.caption(image, vision, "bioscan-heading", "BIOSCAN", (20, 405, 117, 423), PANE_INK, "bioscan-pane"),
        compact.caption(image, vision, "peer-faction", "HUMAN HIVE", (278, 418, 391, 436),
                        CONTACT_INK, "hive-status-pane"),
        compact.caption(image, vision, "active-faction-line-1", "GAIA'S", (405, 417, 531, 435),
                        OWN_NAME_INK, "gaian-status-pane"),
        compact.caption(image, vision, "active-faction-line-2", "STEPDAUGHTERS", (405, 434, 531, 447),
                        OWN_NAME_INK, "gaian-status-pane"),
        compact.caption(image, vision, "hq-heading", "THE HIVE", (566, 406, 781, 423), PANE_INK, "hq-pane"),
    ]
    status = "TRUCE" if phase == "truce-further-business" else "NONE"
    records.append(compact.caption(image, vision, "diplomacy-status", status, (273, 448, 372, 459),
                                   PANE_INK, "hive-status-pane"))
    for identity, box in (("hive-status", (273, 437, 396, 494)), ("gaian-status", (406, 449, 532, 496))):
        for index, rect in enumerate(setup.paint.color_bands(image, box, PANE_INK, gap=0)):
            records.append(element(f"{identity}-line-{index + 1}", "text", f"{identity.replace('-', ' ')} line {index + 1}",
                                   rect, "glyph-pixels"))
    records.extend(painted_hud_controls(image, vision, tree))
    return records


def dialog(image, vision, phase, tree):
    popup = tree["popup_widgets"][0]
    if not popup["subtree_visible"] or tree["commlink_widgets"]:
        raise VisionError("Original compact diplomacy portrait is still closed or overlaid")
    left, top, right, _ = popup["viewport_bounds"]
    ok, = [node for node in tree["popup_widgets"] if node["id"] == "dialog-0/ok"]
    popup_edge = bounds(image, (left, top, right, top + 1), {spatial.FRAME_GREEN})
    records = [
        element("popup-edge", "graphic", "Portrait popup top stroke", popup_edge, "painted-frame",
                viewport_edges=["top"] if popup_edge[1] == 0 else []),
        panel(image, "dialog-header", "Diplomacy header frame", (89, 0, 710, 30), compact.FRAME),
        panel(image, "portrait", "Leader portrait inset", (91, 31, 228, 191), {(30, 53, 30), (26, 47, 27)}),
        panel(image, "message", "Dialogue message frame", (225, 31, 710, 194), compact.FRAME),
        compact.caption(image, vision, "dialog-caption", "HIVE - NONCOMMITTAL", (305, 6, 492, 27),
                        compact.BLUE, "dialog-header"),
        element("ok", "button", "OK", bounds(image, tuple(ok["viewport_bounds"]), spatial.CONTROL_FILL),
                "painted-control"),
        compact.caption(image, vision, "ok-label", "OK", (382, 338, 414, 355), compact.BLACK, "ok"),
    ]
    message = next(record for record in records if record["id"] == "message")
    x1, y1, x2, y2 = message["bounds"]
    interior = (x1 + 4, y1 + 5, x2 - 4, y2 - 4)
    lines = setup.paint.color_bands(image, interior, BODY_INK, gap=0)
    samples = [ink_readings(image, vision, tuple(area), BODY_INK)[1] for area in lines]
    require_phrases(["".join(sample) for sample in zip(*samples, strict=True)], TOPICS[phase])
    for index, rect in enumerate(lines, 1):
        records.append(element(f"message-line-{index}", "text", f"Dialogue message line {index}",
                               rect, "glyph-pixels", "message"))
    records.extend(choice_rows(image, vision, phase, tree))
    records.extend(diplomacy_hud(image, vision, phase, tree))
    return records


def map_paint(image, vision, phase, tree):
    opened = phase == "commlink-open"
    if tree["popup_widgets"][0]["subtree_visible"] or bool(tree["commlink_widgets"]) != opened:
        raise VisionError("Original compact Commlink map or contacts panel has not settled")
    box = tree["native_commlink_button"]
    x1, y1, x2, y2 = box
    face = bounds(image, (x1 - 3, y1 - 4, x2 + 3, y2 + 4), wide.ORANGE_FACES)
    if face != box:
        raise VisionError("Original compact Commlink button paint differs from the registered box")
    data = map_view.read_hud(image, vision, overlay_possible=opened)
    records = [element("commlink", "button", "COMMLINK", face, "painted-control")]
    if opened:
        contacts, council = tree["commlink_widgets"]
        records.extend((
            panel(image, "contact-list", "Commlink contact panel", tuple(contacts["viewport_bounds"]), {(14, 34, 67)}),
            compact.caption(image, vision, "yang", "1. YANG", (668, 209, 736, 232), CONTACT_INK, "contact-list"),
            element("council", "button", "COUNCIL", bounds(image, (666, 313, 798, 341), wide.ORANGE_FACES),
                    "painted-control", "contact-list"),
            compact.caption(image, vision, "council-label", "COUNCIL", (708, 319, 757, 337),
                            setup.HUD_TEXT, "council"),
            compact.caption(image, vision, "votes", "VOTES: 1", (697, 339, 767, 358),
                            {(255, 255, 255)}, "contact-list"),
        ))
        if records[-3]["bounds"] != council["viewport_bounds"]:
            raise VisionError("Original compact Council paint differs from its registered bounds")
    return {"hud": data, "elements": records}


def comparison_world(driver, raw, identities):
    state = live.opening.opening_state(driver, raw, identities)
    state["diplomacy"] = live.native_diplomacy(driver)
    return state


def observe(driver, image, vision, phase, expected, raw_opening, identities, camera):
    raw = ORIGINAL.native(driver)
    if raw != raw_opening:
        raise ProtocolError("Original compact Hive call changed the guarded actors or world")
    state = comparison_world(driver, raw, identities)
    if state != expected:
        raise VisionError(f"Original compact Hive native state has not reached {phase}")
    _, _, _, current_camera = compact.city.actors.native_scene(driver, raw, identities.state(raw, "core"))
    if current_camera != camera:
        raise ProtocolError("Original compact Hive call changed the camera")
    tree = wide.read_trees(driver)
    artwork = {"elements": dialog(image, vision, phase, tree)} if phase in TOPICS else map_paint(
        image, vision, phase, tree)
    return {"camera": current_camera, "native": state["diplomacy"], "state_sha256": sha256(canonical(state).encode()).hexdigest(),
            **tree, "paint": artwork}


def perform(driver, step, previous, contact):
    if step.get("fixture") == "known-contact":
        live.stage_contact(driver, contact)
        return {"fixture": "known-contact"}
    if "key" in step:
        ORIGINAL.base.raw_key(driver, step["key"])
        return {"key": step["key"]}
    control = step["control"]
    target, = [item for item in previous["paint"]["elements"] if item["id"] == control]
    x1, y1, x2, y2 = target["bounds"]
    point = [(x1 + x2) // 2, (y1 + y2) // 2]
    driver.click(*point)
    compact.compact.move_pointer(driver, compact.compact.NEUTRAL)
    return {"control": control, "click_xy": point}


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original compact Hive call needs a physical 800×600 X display")
    suite = read_json(live.CASES)
    wide_case, = suite["cases"]
    fixture = wide_case["input"]["fixture"]
    if (spec["seed"], spec["contact"], spec["map"]) != (
        fixture["reference_rng_seed"], fixture["contact"], {k: fixture[k] for k in ("width", "height", "terrain")}
    ):
        raise ProtocolError("Original compact Hive call differs from the wide fixture")
    reference = read_json(wide.BASELINE)
    checked = validate_observations(reference, suite)[wide_case["id"]]
    expected = {item["id"]: {key: value for key, value in item["state"].items() if key != "diplomacy_ui"}
                for item in checked["checkpoints"]}
    if [step["id"] for step in spec["steps"]] != ["before-contact-setup", *expected]:
        raise ProtocolError("Original compact Hive call differs from the nine wide checkpoints")
    before = deepcopy(expected["initial-known-contact"])
    for directed in spec["contact"]:
        before["diplomacy"]["relationships"][f"player:{directed['from']}"]["status"][directed["to"]] = directed["prior_status"]
    expected["before-contact-setup"] = before
    with ExitStack() as close:
        sink = close.enter_context(compact.sink.private_sink(folder))
        driver = compact.small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = sink["PULSE_SERVER"]
        driver.env["PULSE_SINK"] = compact.sink.SINK
        vision = setup.MenuVision()
        close.callback(vision.close)
        display = compact.small.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = ORIGINAL.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        compact.small.launch_original(driver, spec["video_mode"])
        setup.start_world(driver, vision, folder, spec["seed"])
        compact.compact.move_pointer(driver, compact.compact.NEUTRAL)
        opening = ORIGINAL.native(driver)
        ids = ORIGINAL.Identity(opening)
        _, _, _, camera = compact.city.actors.native_scene(driver, opening, ids.state(opening, "core"))
        trace = []
        for step in spec["steps"]:
            phase = step["id"]
            action = perform(driver, step, trace[-1], spec["contact"]) if trace else None
            frame = folder / f"{phase}.png"
            point = setup.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, phase, expected[phase], opening, ids, camera))
            trace.append({"id": phase, "action": action, **point})
            print(f"Original compact Hive checkpoint {phase}", file=sys.stderr, flush=True)
        if compact.small.device(driver) != display:
            raise ProtocolError("Original display changed during the compact Hive call")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), state_baseline_sha256=sha256(wide.BASELINE.read_bytes()).hexdigest(),
                        ocr_version=vision.version, ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "matched_wide_checkpoints": len(expected) - 1,
                      "world": opening, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Hive Commlink case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-commlink-800-", dir=args.artifacts))
    print(f"Private original compact Hive captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact Hive recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px Hive Commlink capture failed: {error}")
