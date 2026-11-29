#!/usr/bin/env python3
"""Measure original Workshop openings, pointer entry and isolated button clicks."""

import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import audio_visual_locations_original as preferences
from ui import original_audio_monitor as monitor
from ui import workshop_tooltips_original as tips
from ui.save_load_locations_original import element

CASES = Path(__file__).with_name("cases") / "workshop-control-audio.json"
START = tips.START
workshop = tips.workshop
SWITCHES = ("MAIN", "SFX", "VOICE", "MUSIC")


def original_streams(environment):
    streams = monitor.list_devices("sink-inputs", environment)
    if len(streams) != 1 or not any(
        streams[0].get("properties", {}).get(key, "").casefold() == "terranx.exe"
        for key in ("application.name", "application.process.binary", "node.name")
    ):
        raise ProtocolError("Workshop audio monitor requires one original terranx.exe playback stream")
    return streams


def sample_audio(directory, environment, identity, plan, expected, action=None):
    initial = original_streams(environment)
    path = directory / f"{identity}.pcm"
    before_input_ms = None
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=1) as workers:
        sample = workers.submit(monitor.record, path, environment, plan["window_ms"] / 1000)
        if action is not None:
            time.sleep(plan["input_delay_ms"] / 1000)
            before_input_ms = round((time.monotonic() - start) * 1000)
            action()
        stats = sample.result()
    final = original_streams(environment)
    pcm = array("h", path.read_bytes())
    if sys.byteorder != "little":
        pcm.byteswap()
    qualified = [index for index, value in enumerate(pcm) if abs(value) >= 32]
    span = None
    if qualified:
        span = [round(index // monitor.CHANNELS * 1000 / monitor.RATE)
                for index in (qualified[0], qualified[-1])]
    (directory / f"{identity}-audio.json").write_text(json.dumps({
        "actual_input_host_ms": before_input_ms, "qualified_pcm_span_ms": span,
        "stats": stats, "streams_before": initial, "streams_after": final,
    }, indent=2) + "\n")

    result = {"pcm": "silence" if stats["peak"] == 0 else "burst", "original_playback_streams": len(final)}
    if expected == "silence":
        if result["pcm"] != "silence":
            raise ProtocolError(f"Original Workshop quiet window had nonzero PCM at {identity}: {stats}")
        return result
    kind = "opening" if expected == "opening-burst" else "hover"
    duration = plan[f"{kind}_span_ms"]
    lead = monitor.RATE * monitor.CHANNELS * plan["quiet_lead_ms"] // 1000
    tail = monitor.RATE * monitor.CHANNELS * plan["quiet_tail_ms"] // 1000
    if (action is None or span is None or stats["peak"] < 128 or stats["signal_samples"] < monitor.RATE // 20
            or not duration[0] <= span[1] - span[0] <= duration[1]
            or any(pcm[:lead]) or any(pcm[-tail:])):
        raise ProtocolError(f"Original Workshop {kind} window differed at {identity}: {span}, {stats}")
    return {**result, "pcm": expected, "qualified_span_band_ms": duration,
            "quiet_lead_ms": plan["quiet_lead_ms"], "quiet_tail_ms": plan["quiet_tail_ms"]}


def read_preferences(driver, vision, directory, identity, opened, world):
    checkpoint = preferences.observe(driver, directory / f"{identity}.png", vision,
                                     "open" if opened else "cancel", world)
    return checkpoint["panel"]


def switch_states(panel):
    return {key for key in SWITCHES if panel["buttons"][key]["selected"]}


def configure(driver, vision, directory, world, branch, before):
    START.base.raw_key(driver, "ctrl+i")
    panel = read_preferences(driver, vision, directory, "preferences-before", True, world)
    if switch_states(panel) != before:
        raise ProtocolError("Original audio controls did not start at the verified toggle states")
    for key in branch["turn_off"]:
        button = panel["buttons"][key]
        if not button["selected"]:
            raise ProtocolError(f"Original {key} was already off before the actual input")
        preferences.click_center(driver, button["painted_bounds"])
        panel = read_preferences(driver, vision, directory, f"preferences-{key.lower()}-off", True, world)
        if panel["buttons"][key]["selected"]:
            raise ProtocolError(f"Original {key} did not turn off")
    preferences.click_center(driver, panel["buttons"]["OK"]["painted_bounds"])
    read_preferences(driver, vision, directory, "preferences-accepted", False, world)
    START.base.raw_key(driver, "ctrl+i")
    panel = read_preferences(driver, vision, directory, "preferences-reopened", True, world)
    if switch_states(panel) != set(branch["committed_on"]):
        raise ProtocolError("Original committed audio settings differ on reopen")
    elements = []
    for key in SWITCHES:
        row = panel["buttons"][key]
        elements.append(element(key.lower(), "audio-toggle", row["label"], row["painted_bounds"],
                                "native-state-and-painted-control", selected=row["selected"]))
    ok = panel["buttons"]["OK"]["painted_bounds"]
    elements.append(element("ok", "button", "OK", ok, "painted-control"))
    preferences.click_center(driver, ok)
    read_preferences(driver, vision, directory, "preferences-reopen-closed", False, world)
    return {"space": workshop.spatial.VIEWPORT_SPACE, "size": [1024, 768], "elements": elements}


def state_summary(point):
    return {key: point[key] for key in ("draft", "queue", "picker")}


def check_world(point, world, prototypes, queue, identity):
    if point["world"] != world or point["prototypes"] != prototypes or point["queue"] != queue:
        raise ProtocolError(f"Original Workshop audio changed world, prototype table or city queue at {identity}")


def perform_input(driver, command, point):
    if command == "u":
        START.base.raw_key(driver, "u")
    elif command == "hover":
        tips.move(driver, point)
    elif command == "click":
        if tips.input_position(driver) != point:
            raise ProtocolError("Original pointer moved before a held Workshop button click")
        subprocess.run(["xdotool", "click", "1"], env=driver.env, check=True, timeout=8)


def perform_route(driver, vision, directory, environment, spec, branch, world, prototypes, queue):
    enabled = "SFX" in branch["committed_on"]
    plan = spec["sample"]
    tips.move(driver, spec["neutral"])
    current = workshop.observe(driver, vision, directory / "ready-map.png", "map", world["turn"], None)
    check_world(current, world, prototypes, queue, "ready-map")
    time.sleep(plan["map_washout_ms"] / 1000)
    points, playback = [], []
    for step in spec["steps"]:
        identity, command, target = step["id"], step["input"], step.get("target")
        before = current["screen"]
        point, control = None, None
        if target is not None:
            control = next(item for item in current["locations"]["elements"] if item["id"] == target)
            point = tips.center(control["bounds"])
            if command != "hover" and tips.input_position(driver) != point:
                raise ProtocolError(f"Original pointer left the measured button before {identity}")
        expected = step.get("sfx_on", "silence") if enabled else "silence"
        action = (lambda: perform_input(driver, command, point)) if command != "idle" else None
        audio = sample_audio(directory, environment, identity, plan, expected, action)
        if point is not None and tips.input_position(driver) != point:
            raise ProtocolError(f"Original pointer did not remain on the measured button at {identity}")
        row = {"id": identity, "input": command, "screen_before": before}
        if control is not None:
            row["control"] = control
            row["pointer_viewport_point"] = point
        if "screen_after" in step:
            tips.move(driver, spec["neutral"])
            current = workshop.observe(driver, vision, directory / f"{identity}-after.png",
                                       step["screen_after"], world["turn"], None)
            point_after = current
            row["locations"] = current["locations"]
            row["workshop_quote"] = current["workshop_quote"]
        else:
            point_after = workshop.current_state(driver, before)
            if state_summary(point_after) != state_summary(current):
                raise ProtocolError(f"Original Workshop pointer/idle changed the live draft at {identity}")
        check_world(point_after, world, prototypes, queue, identity)
        row.update(screen_after=current["screen"], native=state_summary(point_after))
        points.append(row)
        playback.append({"id": identity, **audio})
    return points, playback


def capture(args, folder, spec):
    terrain = START.base.arid_map()
    with ExitStack() as stack:
        environment = stack.enter_context(monitor.private_sink(folder))
        observer = START.base.FactionVision()
        stack.callback(observer.vision.close)
        vision = START.transport.base.ContextVision()
        stack.callback(vision.vision.close)
        driver = START.transport.base.ContextDriver(args.assets, args.wine, folder)
        stack.callback(driver.close)
        for key in ("PULSE_SERVER", "PIPEWIRE_RUNTIME_DIR"):
            driver.env[key] = environment[key]
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.lower() == ".mp":
                path.unlink()
        (maps / "PLANET.MP").write_bytes(terrain)
        world = START.setup(driver, observer, vision, folder, spec["seed"])
        original = workshop.current_state(driver, "map")
        prototypes, queue = original["prototypes"], original["queue"]
        check_world(original, world, prototypes, queue, "startup")

        trace, settings, recordings = None, [], []
        prior = set(SWITCHES)
        for branch in spec["branches"]:
            directory = folder / branch["id"]
            directory.mkdir()
            controls = configure(driver, vision, directory, world, branch, prior)
            route, playback = perform_route(driver, vision, directory, environment, spec, branch,
                                             world, prototypes, queue)
            if trace is not None and trace != route:
                raise ProtocolError("Original Workshop SFX branches diverged in geometry or native UI/world state")
            trace = route
            settings.append({"id": branch["id"], "locations": controls})
            recordings.append({"id": branch["id"], "trace": playback})
            prior = set(branch["committed_on"])
        metadata = dict(driver.metadata, map_sha256=sha256(terrain).hexdigest(),
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)

    output = {"space": workshop.spatial.VIEWPORT_SPACE, "size": spec["viewport"], "world": world,
              "prototype_table": prototypes, "settings": settings, "trace": trace,
              "audio": {"source": "isolated-virtual-sink-monitor", "sample_rate": monitor.RATE,
                        "channels": monitor.CHANNELS, "format": monitor.FORMAT, "branches": recordings}}
    return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original Workshop control audio case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="workshop-control-audio-", dir=args.artifacts))
    print(f"Private original Workshop control audio: {folder}", file=sys.stderr, flush=True)
    digest = sha256(START.fingerprint().encode("ascii") + preferences.fingerprint().encode("ascii")
                    + workshop.geometry.fingerprint().encode("ascii"))
    dependencies = (Path(__file__), CASES, *(Path(module.__file__) for module in (monitor, tips, workshop)))
    for path in dependencies:
        digest.update(path.read_bytes())
    metadata, result = capture(args, folder, case["input"])
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=digest.hexdigest()),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
