#!/usr/bin/env python3
"""Observe original stock and enhanced Probe Teams targeting Hive production."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import spatial
from ui import workshop_algorithmic_enhancement_original as original
from ui.vision import VisionError


CASE = Path(__file__).with_name("cases") / "design-workshop-algorithmic-target.json"
PREFIX_RECORD = Path(__file__).with_name("observations") / "smacx-gog-2.0-design-workshop-algorithmic-enhancement.json"
PREFIX_SHA256 = "bb4f8d16c870190c36bb93ce43f0d965429045d84d7d2575fbfa5157b3918592"
SCOPE = "sabotage-scope"
SEED_CONTROL = Path(original.START.DIRECTORY) / "seed_control_win.py"


def fingerprint():
    digest = sha256(original.fingerprint().encode("ascii"))
    for path in (Path(__file__), CASE, PREFIX_RECORD, SEED_CONTROL):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prefix_inputs():
    if sha256(PREFIX_RECORD.read_bytes()).hexdigest() != PREFIX_SHA256:
        raise ProtocolError("The frozen original Algorithmic Enhancement capture changed")
    suite, record = read_json(original.CASE), read_json(PREFIX_RECORD)
    observations = validate_observations(record, suite)
    return {case["id"]: (case["input"], observations[case["id"]]["trace"])
            for case in suite["cases"]}


def measured_dialog(image, original_paint):
    element = original.element
    dialog_id = "target-dialog"
    caption = original_paint["caption"]
    items = [
        element(dialog_id, "dialog", caption["label"],
                original.bounds(image, (153, 252, 873, 554), {(73, 108, 61), (80, 104, 104)}),
                "painted-outline"),
        element("caption-frame", "frame", None, original_paint["caption_frame"],
                "painted-outline", dialog_id),
        dict(caption, parent="caption-frame"),
        element("message-frame", "frame", None, original_paint["message_frame"],
                "painted-outline", dialog_id),
    ]
    items.extend(dict(message, parent="message-frame") for message in original_paint["messages"])
    if "illustration_paint" in original_paint:
        items.append(element("illustration", "image", "Probe Team operation illustration",
                             original_paint["illustration_paint"], "painted-illustration", dialog_id))
    for index, row in enumerate(original_paint["choices"]):
        identity = f"target-option-{index}"
        items.append(element(identity, "option", row["label"], row["bounds"], "painted-control", dialog_id,
                             selected=row["selected"]))
        items.append(element(f"{identity}-glyph", "text", row["label"], row["glyph_bounds"],
                             "glyph-pixels", identity))
    for button in original_paint["controls"]:
        identity = button["label"].lower()
        items.append(element(identity, "button", button["label"], button["bounds"], "painted-control", dialog_id))
        items.append(element(f"{identity}-glyph", "text", button["label"], button["glyph_bounds"],
                             "glyph-pixels", identity))
    return items


def printed_security_quote(vision, image):
    sabotage = original.sabotage
    box = (506, 444, 602, 462)
    bounds = original.bounds(image, box, sabotage.BLACK)
    numbers = sabotage.odds(vision, image, (506, 444, 602, 460))
    # In this original bitmap typeface, the minus stroke joins the following
    # digit in one projected column. Check the stroke and its blank top/bottom
    # in the local paint because OCR can omit the sign.
    stroke = (543, 453, 548, 455)
    left, top, right, bottom = stroke
    black = lambda x, y: image.getpixel((x, y)) in sabotage.BLACK
    minus = (all(black(x, y) for y in range(top, bottom) for x in range(left, right))
             and not any(black(x, y) for y in (top - 1, bottom) for x in range(left, right)))
    if numbers[0] < 0 or (numbers[1] < 0 and not minus):
        raise VisionError("Original targeted Probe security percentages have an ambiguous sign")
    sign_bounds = original.bounds(image, stroke, sabotage.BLACK) if minus else None
    return [numbers[0], -abs(numbers[1]) if minus else numbers[1]], bounds, sign_bounds


def security_paint(vision, image, focus):
    sabotage = original.sabotage
    caption_region = (403, 257, 619, 279)
    if sabotage.contrast(vision, image, caption_region, dark=False) != "OPERATIONS DIRECTOR":
        raise VisionError("Original HQ security warning has not appeared")
    messages = sabotage.require_text(
        vision, image, ("HIVE HEADQUARTERS", "SECURITY INTERLOCKS"),
        ((384, 287, 847, 311), (384, 311, 847, 333)),
    )
    choices = [sabotage.menu_choice(vision, image, 429, "ABORT MISSION", focus == 0),
               sabotage.menu_choice(vision, image, 451, "PROCEED TO VIRAL ACTIVATION", focus == 1, 498)]
    choices[1]["glyph_bounds"] = original.bounds(image, (184, 443, 499, 462), sabotage.BLACK)
    painted = {
        "caption": sabotage.text_element(image, "caption", "OPERATIONS DIRECTOR", caption_region),
        "caption_frame": original.bounds(image, (174, 256, 849, 285), sabotage.PHOTO_FRAME),
        "messages": messages,
        "message_frame": original.bounds(image, (382, 285, 849, 338), sabotage.PHOTO_FRAME),
        "illustration_paint": spatial.measure_bounds(image, (176, 286, 379, 410),
                                                      lambda px: px[0] >= 65 and px[0] > px[2] + 8),
        "choices": choices,
        "controls": [original.probe.dark_control(vision, image, (180, 468, 841, 497), "OK")],
    }
    quote, glyphs, minus = printed_security_quote(vision, image)
    items = measured_dialog(image, painted)
    items.append(original.element("security-quote", "text", f"{quote[0]}%, {quote[1]}%", glyphs,
                                  "glyph-pixels", "target-option-1"))
    if minus:
        items.append(original.element("security-quote-minus", "text", "-", minus,
                                      "glyph-pixels", "security-quote"))
    return {"focus": focus, "percentages": quote}, items


def render_step(vision, image, step, scope, state, variant):
    view = step["view"]
    if view == "scope":
        return original.mission_dialog(image, vision, dict(
            step, message=["DO YOU REQUIRE A TARGETTED VIRUS", "SUFFICIENT"],
            percentages=scope["readouts"]["percentages"],
        ))
    if view in ("target", "compromised"):
        painted = original.sabotage.paint_dialog(vision, image, {"view": view, "row": step.get("focus")})
        return {"focus": step.get("focus")}, measured_dialog(image, painted)
    if view == "security":
        readouts, elements = security_paint(vision, image, step["focus"])
        if readouts["percentages"] != step["percentages"]:
            raise VisionError(f"Original HQ security percentages differ: {readouts['percentages']}")
        return readouts, elements
    if view == "vendetta":
        return original.mission_dialog(image, vision, dict(step, message=["VENDETTA UPON YOU", "MEDDLING"]))
    return {}, original.map_paint(image, vision, step, state, variant)


def check_state(state, step, scope):
    if any(state[key] != scope[key] for key in ("editor", "workshop_open", "draft", "picker", "prototypes",
                                               "production", "energy", "cities")):
        raise VisionError("Original targeted Probe changed a guarded Workshop, city or treasury field")
    expected_world = deepcopy(scope["world"])
    expected_probe = dict(scope["probe"], probe_action=step["probe_action"]) if "probe_action" in step else None
    if expected_probe is None:
        expected_world["units"].pop()
    if state["world"] != expected_world or state["probe"] != expected_probe:
        raise VisionError("Original targeted Probe world, disappearance or observed action differs")
    selected = step.get("selection", original.TEAM)
    if state["map_selection"] != {"mode": 1, "unit_runtime_id": selected}:
        raise VisionError("Original targeted Probe active unit has not settled")
    modal = int(step["view"] != "map")
    if state["modal_state"] != modal:
        raise VisionError("Original targeted Probe modal state has not settled")
    expected_diplomacy = deepcopy(scope["diplomacy"])
    expected_diplomacy["modal"] = modal
    if "peer_relationship" in step:
        rows = expected_diplomacy["relationships"]
        rows["player:1"]["status"][2] = step["peer_relationship"]
        rows["player:2"]["status"][1] = step["peer_relationship"]
    if state["diplomacy"] != expected_diplomacy:
        raise VisionError("Original targeted Probe changed a guarded relationship or session field")
    expected_tile = step.get("camera_tile", list(original.STAGING))
    if state["camera"]["target_tile_xy"] != expected_tile:
        raise VisionError("Original targeted Probe map camera has not settled")


def observe(driver, frame, vision, step, scope, variant):
    previous, failure, state = None, None, None
    deadline = time.monotonic() + 36
    while time.monotonic() < deadline:
        driver.snapshot(frame)
        try:
            state = original.native(driver)
            check_state(state, step, scope)
            with vision.Image.open(frame) as source:
                image = source.convert("RGB")
            if image.size != tuple(scope["locations"]["size"]):
                raise ProtocolError("Original targeted Probe viewport size changed")
            readouts, elements = render_step(vision, image, step, scope, state, variant)
            point = {"id": step["id"], "input": step["input"], "view": step["view"], "readouts": readouts,
                     **state, "locations": {"space": spatial.VIEWPORT_SPACE, "size": list(image.size),
                                            "elements": elements}}
            if point == previous:
                return point
            previous = point
        except VisionError as issue:
            previous, failure = None, issue
        time.sleep(.2)
    if state is not None:
        frame.with_suffix(".native-diagnostic.json").write_text(json.dumps(state, indent=2) + "\n")
    raise ProtocolError(f"Original targeted Probe phase {step['id']} did not settle: {failure}")


def control_activation_rng(driver, directory, seed, point):
    receipt = directory / "activation-rng-fixture-input.json"
    transport = original.START.transport
    command = [str(driver.wine), str(transport.runtime / "pythonw.exe"),
               transport.winpath(SEED_CONTROL), transport.winpath(receipt), str(seed)]
    subprocess.run(command, env=driver.env, stdout=driver.log, stderr=driver.log,
                   check=True, timeout=20)
    observed = read_json(receipt)
    if observed.get("ok") is not True or observed.get("readback") != {"crt": seed, "game": seed}:
        raise ProtocolError("Original targeted Probe activation RNG failed its readback")
    state = original.native(driver)
    if state != {key: point[key] for key in state}:
        raise ProtocolError("Original targeted Probe activation RNG changed the observed non-RNG state")
    return observed["readback"]


def capture(args, directory, spec, prefixes):
    configuration, frozen = prefixes[spec["prefix_case"]]
    fixture, variant = configuration["fixture"], configuration["variant"]
    if spec["prototype_slot"] != variant:
        raise ProtocolError("Original targeted Probe variant does not match the frozen prefix")
    with ExitStack() as stack:
        observer = original.START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = original.START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        reader = original.GUN.IngameMenuVision()
        stack.callback(reader.close)
        driver = original.START.transport.base.ContextDriver(args.assets, args.wine, directory)
        stack.callback(driver.close)
        source = original.prepare_source(driver, fixture)
        original.START.setup(driver, observer, vision, directory, fixture["seed"])
        seed = read_json(directory / "rng-fixture-input.json")["readback"]
        if seed != {"crt": fixture["seed"], "game": fixture["seed"]}:
            raise ProtocolError("Original targeted Probe setup did not read back the declared RNG seed")
        baseline = prior = None
        authored = False
        prefix_count = 0
        for step, expected in zip(configuration["steps"], frozen, strict=True):
            original.GUN.COPTER.check_input(prior, step)
            original.CONTROLS.send_control(driver, step["input"])
            if step["view"] == "workshop":
                original.CONTROLS.send_control(driver, ["move", 26, 32])
            authored = authored or step["id"] == "apply-algorithmic"
            frame = directory / f"{step['id']}.png"
            prior = original.observe(driver, frame, vision, reader, step, baseline, variant, authored)
            if prior != expected:
                frame.with_suffix(".actual.json").write_text(json.dumps(prior, indent=2) + "\n")
                raise ProtocolError(f"Fresh original targeted Probe prefix differs at {step['id']}")
            if baseline is None:
                baseline = prior
            prefix_count += 1
            if step["id"] == SCOPE:
                break
        if not authored or prior["id"] != SCOPE:
            raise ProtocolError("Original Workshop authoring and sabotage scope were not reached")
        trace = [prior]
        scope = prior
        rng_input = spec.get("activation_rng")
        activation_rng = None
        for step in spec["steps"]:
            original.GUN.COPTER.check_input(trace[-1], step)
            original.CONTROLS.send_control(driver, step["input"])
            frame = directory / f"{step['id']}.png"
            point = observe(driver, frame, vision, step, scope, variant)
            trace.append(point)
            (directory / "private-progress.json").write_text(json.dumps(trace, indent=2) + "\n")
            if rng_input and step["id"] == rng_input["after_checkpoint"]:
                if step["view"] != "security" or point["readouts"]["focus"] != 1:
                    raise ProtocolError("Original targeted Probe seed requires the focused HQ Proceed control")
                activation_rng = control_activation_rng(driver, directory, rng_input["seed"], point)
        if rng_input and activation_rng is None:
            raise ProtocolError("Original targeted Probe never armed the declared activation RNG input")
        metadata = dict(driver.metadata, **source, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256, frozen_prefix_sha256=PREFIX_SHA256)
    return metadata, {"viewport_size": scope["locations"]["size"], "rng_setup_readback": seed,
                      "rng_activation_readback": activation_rng, "matched_prefix_checkpoints": prefix_count, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASE)):
        raise ProtocolError("Expected the declared matched original targeted sabotage cases")
    before = fingerprint()
    prefixes = prefix_inputs()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    results, metadata = [], None
    for case in request["cases"]:
        path = Path(tempfile.mkdtemp(prefix=f"target-{case['input']['prototype_slot']}-", dir=args.artifacts))
        print(f"Private original targeted sabotage artifacts: {path}", file=sys.stderr, flush=True)
        reference, output = capture(args, path, case["input"], prefixes)
        if metadata is not None and reference != metadata:
            raise ProtocolError("The original target comparison used a different runtime or source")
        metadata = reference
        results.append({"id": case["id"], "status": "ok", "output": output})
    if fingerprint() != before:
        raise ProtocolError("Original targeted Probe sources changed during recording")
    write_response(dict(metadata, contract=request["cases"][0]["algorithm"], adapter_sha256=before), results)


if __name__ == "__main__":
    main()
