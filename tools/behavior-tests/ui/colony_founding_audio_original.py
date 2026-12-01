"""Record bounded original Crossfire playback around one real Colony Pod founding."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import FunctionType

from compare import read_json
from protocol import ProtocolError, load_request, write_response
from ui import colony_founding_audio_contract as contract
from ui import colony_founding_audio_measurement as measurement
from ui import original_audio_monitor as monitor
from ui.vision import VisionError


HERE = Path(__file__).resolve().parent
FOUNDING_ARCHIVE = HERE / "observations/smacx-gog-2.0-colony-found-menu.json"
SIZE = (1024, 768)
BUTTON_PAINT = {(103, 91, 181), (28, 80, 99), (104, 140, 196), (120, 164, 212)}


class Recording:
    def __init__(self, driver, folder, environment, enabled, founding, audio):
        from ui import workshop_two_base_upgrade_original as world_reader

        self.driver, self.folder, self.environment, self.enabled = driver, folder, environment, enabled
        self.founding, self.audio = founding, audio
        self.world_reader = world_reader
        self.windows = []

    def census(self):
        state, _ = self.world_reader.all_native(self.driver, {"screen": "map"})
        return {key: state[key] for key in ("world", "cities", "camera", "modal_state", "map_selection")}

    def frame(self, name):
        result = self.folder / f"{name}.png"
        self.driver.snapshot(result)
        return result

    def image(self, path):
        with self.vision.vision.Image.open(path) as src:
            image = src.convert("RGB")
        contract.require(image.size == SIZE, "Original founding requires the unscaled 1024×768 viewport")
        return image

    def move(self, point):
        self.audio.tips.move(self.driver, point)
        contract.require(self.audio.tips.input_position(self.driver) == list(point),
                         "Physical original pointer did not reach the measured target")

    def sample(self, name, action=None):
        if action is not None and "point" in action:
            x, y = action["point"]
            l, t, r, b = action["bounds"]
            contract.require(0 <= l <= x < r <= 1024 and 0 <= t <= y < b <= 768,
                             f"{name}: original input would miss its measured target")
        before = self.census()
        frame_before = self.frame(f"{name}-before")
        streams_before = self.audio.original_streams(self.environment)
        path = self.folder / f"{name}.pcm"
        host_action = None
        with ThreadPoolExecutor(max_workers=1) as pool:
            started = time.monotonic()
            future = pool.submit(monitor.record, path, self.environment, measurement.WINDOW_MS / 1000)
            if action is not None:
                time.sleep(measurement.ACTION_DELAY_MS / 1000)
                host_action = round((time.monotonic() - started) * 1000)
                if "key" in action:
                    self.founding.base.raw_key(self.driver, action["key"])
                else:
                    subprocess.run(["xdotool", "mousedown", "1", "sleep", ".18", "mouseup", "1"],
                                   env=self.driver.env, check=True, timeout=8)
            future.result()
        frame_after = self.frame(f"{name}-after")
        after = self.census()
        streams_after = self.audio.original_streams(self.environment)
        self.image(frame_before)
        self.image(frame_after)
        measured = measurement.measure_pcm(path.read_bytes(), require_quiet_edges=False)
        (self.folder / f"{name}-measurement.json").write_text(json.dumps({
            "host_action_ms": host_action, "pcm": measured, "streams_before": streams_before,
            "streams_after": streams_after, "before": before, "after": after,
        }, indent=2) + "\n")
        if action is None:
            contract.require(before == after, f"No-input window changed the original native view at {name}")
        self.windows.append({"id": name, "action": action, "before": before, "after": after,
                             "original_playback_streams": len(streams_after), "pcm": contract.normalize(measured)})

    def configure(self):
        audio, vision = self.audio, self.vision
        world = audio.preferences.STARTUP.native(self.driver)
        actions = [{"key": "Ctrl+I"}]
        self.founding.base.raw_key(self.driver, "ctrl+i")
        panel = audio.read_preferences(self.driver, vision, self.folder, "prefs-initial", True, world)

        def click(label, checkpoint, opened=True):
            bounds = panel["buttons"][label]["painted_bounds"]
            actions.append({"label": label, "bounds": bounds,
                            "point": [(bounds[0] + bounds[2]) // 2, (bounds[1] + bounds[3]) // 2]})
            audio.preferences.click_center(self.driver, bounds)
            return audio.read_preferences(self.driver, vision, self.folder, checkpoint, opened, world)

        for label in ("MUSIC", "VOICE", "SFX"):
            wanted = self.enabled if label == "SFX" else False
            if panel["buttons"][label]["selected"] != wanted:
                panel = click(label, f"prefs-{label.lower()}-changed")
            contract.require(panel["buttons"][label]["selected"] == wanted, f"Original {label} toggle did not settle")
        click("OK", "prefs-applied", False)
        self.founding.base.raw_key(self.driver, "ctrl+i")
        actions.append({"key": "Ctrl+I"})
        panel = audio.read_preferences(self.driver, vision, self.folder, "prefs-reopened", True, world)
        elements = [{"label": label, "bounds": panel["buttons"][label]["painted_bounds"],
                     "selected": panel["buttons"][label]["selected"]} for label in audio.SWITCHES]
        expected = {"MAIN", "SFX"} if self.enabled else set()
        contract.require(audio.switch_states(panel) == expected, "Original committed channel states differ on reopen")
        click("OK", "prefs-closed", False)
        return {"actions": actions, "elements": elements}

    def prepare(self, observer, vision, spec):
        from state_trace import original
        from ui import unit_selection_original as selection

        def seeded_setup(driver, observer, vision, path, timeout):
            world = original.setup(driver, observer, vision, path, spec["seed"])
            self.startup = self.census()
            observed = self.startup["world"]
            # The full census independently adds home-base IDs to the setup reader's unit rows.
            shared_units = [{key: value for key, value in unit.items() if key != "home_base_id"}
                            for unit in observed["units"]]
            contract.require(dict(observed, units=shared_units) == world,
                             "Fresh original startup changed during readback")
            prepared = selection.native(driver)
            starting, = (row for row in prepared["units"] if row["role"] == "colony")
            native = contract.find_pod(self.startup, starting["index"])
            contract.require([native["x"], native["y"]] == [starting["x"], starting["y"]],
                             "Fresh starting Pod native position disagrees")
            self.pod_slot = native["runtime_id"]
            return prepared

        prepare = FunctionType(selection.prepare.__code__, dict(selection.prepare.__globals__, setup=seeded_setup))
        current, origin = prepare(self.driver, observer, vision, {"input": {"profile": "spread"}}, self.folder, 25)

        def step(action):
            nonlocal current
            current = selection.act(self.driver, vision, current, action,
                                    self.folder / f"pod-prep-{len(self.preparation):02d}-{action}.png", 25)
            self.preparation.append({"action": action, "native": current})

        self.preparation = [{"action": "fresh-spread", "native": current}]
        for _ in range(4):
            if current["selected"] == "colony":
                break
            step("tab")
        contract.require(current["selected"] == "colony", "Fresh original Pod is not selected")
        step("southwest")
        for _ in range(8):
            ready = [row for row in current["units"] if row["order"] == "none" and row["movement_spent"] < 3]
            if not ready:
                break
            step("tab" if current["selected"] is None else "hold")
        else:
            raise ProtocolError("Fresh original companions did not finish their moves")
        step("advance")
        for _ in range(4):
            if current["selected"] == "colony":
                break
            step("tab")
        pod = contract.guard_ready(self.census(), self.pod_slot)
        contract.require(current["selected"] == "colony"
                         and ((pod["x"] - origin[0] + 20) % 40 - 20, pod["y"] - origin[1]) == (-2, 2),
                         "Original Pod did not reach the guarded two-step southwest site")
        self.base_ready = self.census()
        self.startup_geometry = self.map_geometry("fresh-pod-ready")
        return pod

    def map_geometry(self, name):
        from ui.spatial import measure_bounds

        image = self.image(self.frame(name))
        region = (10, 637, 135, 653)
        label = self.vision.line_at(image, region)
        contract.require(label == "COLONY POD", "Original map did not visibly select the prepared Pod")
        # This is the visible name glyph envelope, never a projection from x/y.
        def visible(pixel):
            r, g, b = pixel
            return g > 85 and g > r * 1.2 and g > b * 1.2 or r > 100 and r > g * 1.5 and r > b * 1.5

        box = measure_bounds(image, region, visible)
        return {"label": label, "bounds": box, "space": "viewport-pixels-top-left", "size": list(SIZE)}

    def observe_dialog(self, name, reader, path=None, expected_name=None):
        deadline = time.monotonic() + 16
        error = None
        while time.monotonic() < deadline:
            try:
                image = self.image(path or self.frame(name))
                if not reader.present(image):
                    raise VisionError("Original naming modal paint is absent")
                dialog = reader.read(self.driver, image)
                contract.guard_dialog(dialog, expected_name)
                return image, dialog
            except (VisionError, ProtocolError, self.founding.RenameCaretVisible) as failure:
                error = failure
                if path is not None:
                    break
                time.sleep(.25)
        raise ProtocolError(f"{name}: {error}. Private original frame retained.")

    def open_naming(self, phase, trigger):
        if trigger == "shift-b":
            self.sample(phase, {"key": "shift+b", "label": "Shift+B"})
            return
        from ui import ingame_menu_locations_original as menus

        menu = menus.glyphs.IngameMenuVision()
        try:
            panel = menus.observe(self.image(self.frame(f"{phase}-menu-before")), menu)
            # Original Cancel restores the menu root, while the initial map has it closed.
            if not panel["headers"]:
                self.founding.transport.click(self.driver, 60, 539)
                panel = menus.observe(self.image(self.frame(f"{phase}-menu")), menu)
            action_headers = [row for row in panel["headers"] if row["label"] == "ACTION"]
            contract.require(len(action_headers) == 1, "Original Action menu header is absent")
            header = action_headers[0]
            left, top, right, bottom = header["bounds"]
            self.founding.transport.click(self.driver, (left + right) // 2, (top + bottom) // 2)
            panel = menus.observe(self.image(self.frame(f"{phase}-action")), menu)
            child = panel["child"]
            label = self.founding.previous.contract.presentation.normalize(
                self.founding.inputs.source_label("synthetic").replace("&", ""))
            contract.require(child is not None and child["parent_index"] == 4, "Original Action submenu is absent")
            row, = (item for item in child["rows"] if item.get("label") == label)
            left, top, right, bottom = row["bounds"]
            point = [left + min(40, (right - left) // 2), (top + bottom) // 2]
            self.move(point)
            time.sleep(1.5)
            self.sample(phase, {"label": row["label"], "bounds": row["bounds"], "point": point})
        finally:
            menu.close()

    def edit(self, name):
        self.founding.click_control(self.driver, 400, 306)
        subprocess.run(["xdotool", "key", "--clearmodifiers", "--repeat", "80", "--delay", "2", "BackSpace"],
                       env=self.driver.env, check=True, timeout=10)
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "12", name],
                       env=self.driver.env, check=True, timeout=10)

    def control(self, name, label, reader, expected):
        from ui.save_load_locations_original import bounds

        point, region, button_index = {
            "cancel": ([630, 345], (516, 333, 751, 357), 1),
            "founding-confirm": ([385, 345], (270, 333, 512, 357), 0),
        }[name]
        image, dialog = self.observe_dialog(f"{name}-target", reader, expected_name=expected)
        contract.require(dialog["buttons"][button_index] == label, "Original naming button is absent")
        box = bounds(image, region, BUTTON_PAINT)
        self.move(point)
        time.sleep(1.5)
        self.sample("cancel-quiet" if name == "cancel" else "confirm-quiet")
        self.sample(name, {"label": label, "bounds": box, "point": point})
        self.move((10, 10))
        return dialog

    def run(self, observer, vision, spec):
        self.vision = vision
        prepared = self.prepare(observer, vision, spec)
        self.settings = self.configure()
        self.move((10, 10))
        time.sleep(1.5)
        contract.require(self.census()["world"] == self.base_ready["world"],
                         "Original Audio/Visual setup changed the ready world")
        self.sample("map-quiet")
        reader = self.founding.NamingVision(vision.vision)
        naming, trace = [], []
        for phase, draft, click, label in (
            ("naming-open", "Birch Gate", "cancel", "CANCEL"),
            ("naming-reopen", "Cedar Reach", "founding-confirm", "OK"),
        ):
            contract.guard_ready(self.census(), self.pod_slot)
            self.map_geometry(f"{phase}-ready")
            self.open_naming(phase, spec["trigger"])
            image, opened = self.observe_dialog(f"{phase}-settled", reader)
            naming.append(self.naming_geometry(phase, opened, image, reader))
            self.edit(draft)
            edited = self.control(click, label, reader, draft)
            if click == "cancel":
                cancel = self.windows[-1]
                contract.require(cancel["before"]["world"] == cancel["after"]["world"] == self.base_ready["world"],
                                 "Original Cancel changed world or consumed the Pod")
                contract.guard_ready(cancel["after"], self.pod_slot)
                self.map_geometry("cancelled-map")
            trace.append({"id": phase, "opened": opened, "edited": edited, "close_action": click})
        confirmed = self.windows[-1]
        contract.validate_founding(confirmed["before"], confirmed["after"], self.pod_slot, "Cedar Reach")
        time.sleep(1.5)
        self.sample("post-confirm-quiet")
        output = {"viewport_size": list(SIZE), "trigger": spec["trigger"], "settings": self.settings, "windows": self.windows,
                  "naming_geometry": naming, "prepared_map_geometry": self.startup_geometry,
                  "startup": self.startup, "preparation": self.preparation, "prepared_pod": prepared,
                  "pod_slot": self.pod_slot, "founding_trace": trace, "confirmed_name": "Cedar Reach",
                  "monitor": {"format": monitor.FORMAT, "sample_rate": monitor.RATE, "channels": monitor.CHANNELS,
                              "requested_window_ms": measurement.WINDOW_MS,
                              "planned_input_delay_ms": measurement.ACTION_DELAY_MS}}
        contract.validate_output(output, self.enabled, spec["trigger"])
        return output

    def naming_geometry(self, phase, dialog, image, reader):
        from ui.spatial import measure_bounds


        def light(pixel):
            return pixel[0] > 80 and pixel[1] > 110 and pixel[2] > 140

        rows = [("caption", dialog["caption"], (264, 259, 755, 283), light),
                ("field-label", dialog["label"], (270, 292, reader.field_left - 1, 318), light),
                ("selected-draft", dialog["value"], (270, 292, 751, 317), lambda p: p == (100, 81, 63)),
                ("ok", dialog["buttons"][0], (270, 333, 512, 357), BUTTON_PAINT.__contains__),
                ("cancel", dialog["buttons"][1], (516, 333, 751, 357), BUTTON_PAINT.__contains__)]
        return {"checkpoint": phase, "space": "viewport-pixels-top-left", "size": list(SIZE),
                "elements": [{"id": name, "label": label, "bounds": measure_bounds(image, region, predicate)}
                             for name, label, region, predicate in rows]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    parser.add_argument("--allow-private-capture", action="store_true")
    parser.add_argument("--demo-branch", choices=("sfx-only", "sfx-off"))
    parser.add_argument("--demo-trigger", choices=("shift-b", "action-menu"), default="action-menu")
    args = parser.parse_args()
    if not args.allow_private_capture:
        parser.error("Explicit --allow-private-capture is required for private original PCM and frame capture")
    if os.environ.get("SMAC_UI_SAVED_FIXTURE_ROOT"):
        parser.error("Unset SMAC_UI_SAVED_FIXTURE_ROOT for this fresh-game route")
    if not os.environ.get("SMAC_UI_WINDOWS_PYTHON_ROOT"):
        parser.error("SMAC_UI_WINDOWS_PYTHON_ROOT must name the existing Windows Python helper runtime")
    if args.demo_branch:
        declared = read_json(contract.CASES)["cases"]
        cases = [dict(case, input=dict(case["input"], trigger=args.demo_trigger)) for case in declared
                 if case["id"] == f"colony-founding-audio-{args.demo_branch}"]
    else:
        if args.demo_trigger != "action-menu":
            parser.error("--demo-trigger is only for a separate --demo-branch")
        cases = contract.validate_request(load_request())
    from ui import colony_found_menu_original as founding
    from ui import workshop_control_audio_original as audio

    archive = read_json(FOUNDING_ARCHIVE)
    contract.require(archive["repeat"] >= 2, "Founding source lacks repeated original observations")
    profiles = founding.profiles(args.assets.resolve())
    terrain = founding.base.arid_map()
    reference = archive["reference"]
    source_digest = sha256(terrain)
    for profile, files in profiles.items():
        source_digest.update(profile.encode())
        for name, contents in sorted(files.items()):
            source_digest.update(name.encode() + b"\0" + contents)
    contract.require(source_digest.hexdigest() == reference["source_profiles_sha256"],
                     "Installed founding input profiles differ from the accepted original")
    args.artifacts.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="colony-founding-audio-", dir=args.artifacts))
    print(f"Private founding audio and frames: {root}", file=sys.stderr, flush=True)
    results = []
    for case in cases:
        spec = case["input"]
        branch = root / case["id"]
        branch.mkdir(mode=0o700)
        with ExitStack() as stack:
            environment = stack.enter_context(monitor.private_sink(branch))
            observer, vision = founding.base.FactionVision(), founding.shared.shared.TerraformVision()
            stack.callback(observer.vision.close)
            stack.callback(vision.vision.close)
            driver = founding.transport.base.ContextDriver(args.assets.resolve(), str(args.wine.resolve()), branch)
            stack.callback(driver.close)
            contract.require(all(driver.metadata[key] == reference[key] for key in
                                 ("executable_sha256", "assets_sha256", "engine_version")),
                             "Original executable, installed assets or Wine differ from the accepted branch")
            for name in ("PULSE_SERVER", "PIPEWIRE_RUNTIME_DIR"):
                driver.env[name] = environment[name]
            maps = driver.work / "game/maps"
            for path in maps.glob("*"):
                if path.is_file() and path.suffix.casefold() == ".mp":
                    path.unlink()
            (maps / "PLANET.MP").write_bytes(terrain)
            for name, contents in profiles["synthetic"].items():
                target = driver.work / "game" / name
                if target.is_symlink():
                    target.unlink()
                target.write_bytes(contents)
            recorder = Recording(driver, branch, environment, spec["sfx_enabled"], founding, audio)
            output = recorder.run(observer, vision, spec)
            results.append({"id": case["id"], "status": "ok", "output": output})
            metadata = dict(driver.metadata)
    if args.demo_branch:
        demo = {"trigger": args.demo_trigger, "metadata": metadata, "result": results[0]}
        (root / "demo-summary.json").write_text(json.dumps(demo, indent=2) + "\n")
        return
    left, right = (row["output"] for row in results)
    for field in ("startup", "preparation", "prepared_pod", "prepared_map_geometry", "naming_geometry", "founding_trace"):
        contract.require(left[field] == right[field], f"Original branches differ in {field}")
    for a, b in zip(left["windows"], right["windows"], strict=True):
        contract.require(all(a[key] == b[key] for key in ("id", "action", "before", "after")),
                         f"Original SFX branches differ in controls or native census at {a['id']}")
    from state_trace import original
    from ui import unit_selection_original as selection

    digest = sha256((founding.fingerprint() + original.fingerprint() + selection.fingerprint()
                     + reference["adapter_sha256"]).encode())
    for path in (Path(__file__), Path(contract.__file__), Path(measurement.__file__), Path(audio.__file__),
                 Path(monitor.__file__), contract.CASES, FOUNDING_ARCHIVE):
        digest.update(path.read_bytes())
    metadata.update(contract=cases[0]["algorithm"], adapter_sha256=digest.hexdigest(),
                    source_profile_reference_sha256=sha256(FOUNDING_ARCHIVE.read_bytes()).hexdigest(),
                    fixture_transport="fresh-seeded-original-Load-Map",
                    source_profiles_sha256=source_digest.hexdigest(), map_sha256=sha256(terrain).hexdigest(),
                    observation="Isolated original software-monitor playback; no asset-request tracing")
    write_response(metadata, results)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as failure:
        print(f"Original founding audio capture stopped: {failure}", file=sys.stderr)
        raise SystemExit(1) from failure
