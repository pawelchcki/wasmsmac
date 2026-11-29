#!/usr/bin/env python3
"""Sample the original Applied Physics breakthrough and its measured controls."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import original_audio_monitor as monitor
from ui import workshop_control_audio_original as audio
from ui import workshop_research_auto_design_original as research


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-research-voice.json"
PREFIX = UI / "observations/smacx-gog-2.0-design-workshop-research-auto-design.json"
START = research.START
ALL_SWITCHES = {"MAIN", "VOICE", "SFX", "MUSIC"}
STATE_FIELDS = ("world", "prototypes", "queue", "draft", "picker", "screen")
PREPARATION = (
    ("stock-auto-settings", "ctrl+p", "preferences", 1, None),
    ("pause-for-turns", (428, 292), "preferences", 1, None),
    ("disable-tutorials", (428, 172), "preferences", 1, None),
    ("accept-settings", (300, 496), "map", 1, None),
    ("research-goals", "shift+r", "goals", 1, 0),
    ("choose-physics", (627, 507), "map", 1, None),
)


def fingerprint():
    digest = sha256(research.stock.fingerprint().encode())
    dependencies = (monitor, audio, audio.preferences, research, research.geometry, research.production,
                    research.preferences, research.obsolete)
    for path in (Path(__file__), CASES, PREFIX, research.CASES, *(Path(m.__file__) for m in dependencies)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sample(directory, env, phase, seconds, action=None):
    path = directory / f"{phase}.pcm"
    if action is None:
        stats = monitor.record(path, env, seconds)
    else:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(monitor.record, path, env, seconds)
            time.sleep(.65)
            action()
            stats = future.result()
    streams = audio.original_streams(env)
    (directory / f"{phase}-audio.json").write_text(json.dumps({"metrics": stats, "streams": streams}, indent=2) + "\n")
    if len(streams) != 1:
        raise ProtocolError(f"Expected one isolated original playback stream at {phase}")
    if stats["peak"] == 0:
        audible = "silence"
    elif stats["peak"] >= 128 and stats["signal_samples"] >= 1024:
        audible = "signal"
    else:
        raise ProtocolError(f"Original virtual output at {phase} is outside the measured classes")
    return {"pcm": audible, "seconds_requested": seconds, "original_streams": len(streams),
            "sample_rate": monitor.RATE, "channels": monitor.CHANNELS, "format": monitor.FORMAT}


def require(sampled, category, phase):
    if sampled["pcm"] != category:
        raise ProtocolError(f"Expected {category} in the measured original {phase} sample, saw {sampled['pcm']}")
    return sampled


def quiescent(directory, env, phase):
    for attempt in range(12):
        measured = sample(directory, env, f"{phase}-quiet-window-{attempt}", 2.7)
        if measured["pcm"] == "silence":
            return measured
    raise ProtocolError(f"The original {phase} did not settle to silence inside the bounded wait")


def paint_locations(locations):
    elements = []
    for source in locations["elements"]:
        item = dict(source)
        if item["id"].startswith("quotation-line-"):
            item["label"] = "Quotation line"
        if item["id"] == "quote-audio":
            item["label"] = "Left quote-area control"
        elements.append(item)
    return {**locations, "elements": elements}


def center(locations, identity):
    item, = [element for element in locations["elements"] if element["id"] == identity]
    left, top, right, bottom = item["bounds"]
    return [(left + right) // 2, (top + bottom) // 2]


def acquire_record(driver, vision, directory, env, expected, config):
    trace = []

    def measure(identity, screen, year, variant=None, expected_id=None, pointer=None):
        observed = research.observe(driver, vision, directory / f"{identity}.png", screen, year, variant)
        original = expected[expected_id or identity]
        if any(canonical(observed[key]) != canonical(original[key]) for key in STATE_FIELDS):
            raise ProtocolError(f"Original gameplay state differed from the frozen research route at {identity}")
        point = {"id": identity, "locations": paint_locations(observed["locations"]), "world": observed["world"]}
        if pointer:
            point["input_viewport_point"] = list(pointer)
        trace.append(point)
        return point

    initial = START.native(driver)
    enabled = bool(config["voice_enabled"])
    turn_off = ("SFX", "MUSIC") if enabled else ("SFX", "MUSIC", "VOICE")
    committed = ("MAIN", "VOICE") if enabled else ()
    switches = audio.configure(driver, vision, directory, initial,
                               {"turn_off": turn_off, "committed_on": committed}, ALL_SWITCHES)
    trace.append({"id": "audio-settings-committed", "locations": switches, "world": initial})
    for phase, action, screen, year, variant in PREPARATION:
        if isinstance(action, str):
            START.base.raw_key(driver, action)
            pointer = None
        else:
            driver.click(*action)
            pointer = action
        measure(phase, screen, year, variant, pointer=pointer)
    START.base.raw_key(driver, "h")
    turn_button = (890, 584)
    for year in (2, 3, 4):
        driver.click(*turn_button)
        measure(f"end-turn-to-{year}", "map", year, pointer=turn_button)
    trace[-1]["audio"] = quiescent(directory, env, "stationary-map")

    discovery = sample(directory, env, "breakthrough-onset", 7.0, lambda: driver.click(*turn_button))
    breakthrough = measure("physics-breakthrough", "breakthrough", 5, 0, pointer=turn_button)
    breakthrough["audio"] = require(discovery, "signal" if enabled else "silence", "breakthrough")
    if config["capture"] == "early-confirm":
        next_point = center(breakthrough["locations"], "breakthrough-ok")
        driver.click(*next_point)
        chooser = measure("next-goals", "goals", 5, 1, pointer=next_point)
        chooser["audio"] = require(sample(directory, env, "visible-chooser", 2.7), "signal", "visible chooser")
        return trace
    quiet = quiescent(directory, env, "breakthrough")
    unchanged = measure("quiet-breakthrough", "breakthrough", 5, 0, expected_id="physics-breakthrough")
    unchanged["audio"] = quiet
    quote_point = center(unchanged["locations"], "quote-audio")
    selected = sample(directory, env, "quote-area-click", 7.0, lambda: driver.click(*quote_point))
    after = measure("quote-area-click", "breakthrough", 5, 0, expected_id="physics-breakthrough", pointer=quote_point)
    after["audio"] = require(selected, "silence", "settled quote-area control click")
    next_point = center(after["locations"], "breakthrough-ok")
    driver.click(*next_point)
    measure("next-goals", "goals", 5, 1, pointer=next_point)
    return trace


def capture(args, case, folder, source_case, expected, reference):
    config = case["input"]
    if config["viewport"] != [1024, 768] or config["capture"] not in ("quiet-control", "early-confirm"):
        raise ProtocolError("Expected the declared original research audio route")
    with ExitStack() as close:
        env = close.enter_context(monitor.private_sink(folder))
        observer = START.base.FactionVision()
        close.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        close.callback(vision.vision.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, folder)
        close.callback(driver.close)
        driver.env.update({key: env[key] for key in ("PULSE_SERVER", "PIPEWIRE_RUNTIME_DIR")})
        source = research.install_fixture(driver, source_case["input"])
        if any(source[key] != reference[key] for key in source):
            raise ProtocolError("Original research audio fixture bytes differ from the earlier capture")
        research.setup(driver, observer, vision, folder, source_case["input"]["seed"])
        result = acquire_record(driver, vision, folder, env, expected, config)
        metadata = dict(driver.metadata, contract=case["algorithm"], **source,
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
    return metadata, {"space": research.spatial.VIEWPORT_SPACE, "size": config["viewport"],
                      "source_case": source_case["id"], "voice_enabled": config["voice_enabled"],
                      "audio_source": "isolated-virtual-sink-monitor", "trace": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original research audio cases")
    prior_suite = read_json(research.CASES)
    source_case, = prior_suite["cases"]
    prior = read_json(PREFIX)
    previous = validate_observations(prior, prior_suite)[source_case["id"]]
    expected = {row["action"]: row for row in previous["trace"]}
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    observations = []
    reference = None
    for case in request["cases"]:
        folder = Path(tempfile.mkdtemp(prefix=f'{case["id"]}-', dir=args.artifacts))
        metadata, output = capture(args, case, folder, source_case, expected, prior["reference"])
        if reference is not None and reference != metadata:
            raise ProtocolError("Original research audio branches used different runtimes")
        reference = metadata
        observations.append({"id": case["id"], "status": "ok", "output": output})
    if initial != fingerprint():
        raise ProtocolError("Original research audio recorder changed during capture")
    write_response(dict(reference, adapter_sha256=initial), observations)


if __name__ == "__main__":
    main()
