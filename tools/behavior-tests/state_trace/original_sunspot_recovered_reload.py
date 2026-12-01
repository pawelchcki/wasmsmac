"""Private T400 original Load Game and Lal first-response pilot."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

from protocol import canonical, load_request, probe_request, write_response
from state_trace.original_campaign_grid import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, owner_path, require, verify_scope
from state_trace.original_campaign_verify import read
from state_trace.original_sunspot_reload import (
    LAL_SLOT, LOADER_SHA256, VIEWPORT, Pilot as CommlinkPilot, checked_ui, complete_rect, inside, run_loaded,
)
from ui.vision import VisionError


YEAR = 2501
NATIVE_TURN = 401
COMPLETED_TURNS = 400
SAVE_SHA256 = "a5d278fc1d16495d641a3474fc124f7300ae76beae65f45f696f6fa3726c6b49"
SPACE = "viewport-pixels-top-left"


CASES = Path(__file__).with_name("cases") / "original-sunspot-reload-t400.json"
ALGORITHM = "game.original_sunspot_recovered_reload.v1"
COMMLINK_SOURCE = Path(__file__).with_name("original_sunspot_reload.py")
COMMLINK_SHA256 = "f8c6c39190b11079f13cd9a732bd442d8b20bfddf8818038ffb225adcf24155e"
LAL_GLYPH = [897, 441, 922, 448]
LAL_HIT = [909, 444]
HEADING = "PEACEKEEPERS - BELLIGERENT"
FIRST_OK = [211, 505, 811, 525]
DIALOG_OUTCOME = "lal-session-and-dialog-heading-observed"


def authorized_case(request):
    require(canonical(request) == canonical(probe_request(read(CASES))),
            "Expected the exact authorized T400 original case")
    case, = request["cases"]
    expected = {"completed_turns": COMPLETED_TURNS, "year": YEAR, "native_turn": NATIVE_TURN,
                "save_file": "TRACE400.SAV", "save_sha256": SAVE_SHA256,
                "executable_sha256": CAMPAIGN_PROVENANCE["executable_sha256"],
                "reload_adapter_sha256": LOADER_SHA256, "commlink_source_sha256": COMMLINK_SHA256,
                "peer_slot": LAL_SLOT, "lal_clicks": 1, "post_click_samples": 5, "viewport": VIEWPORT}
    require(case["algorithm"] == ALGORITHM and canonical(case["input"]) == canonical(expected),
            "Declared original replay is outside the authorized T400 boundary")
    return case


def validate_open(opened):
    checked_ui(opened, True)
    paint = opened["paint"]
    rows = paint["rows"]
    peers = {row["owner_slot"] for row in rows}
    require(len(peers) == len(rows) and all(complete_rect(row["glyph_bounds"]) for row in rows),
            "Malformed original T400 visible contact rows")
    require(paint["council"]["label"] == "COUNCIL" and complete_rect(paint["council"]["bounds"])
            and complete_rect(paint["votes"]["bounds"]), "Invalid original T400 Commlink controls")
    lal = [row for row in rows if row["leader"] == "LAL" and row["owner_slot"] == LAL_SLOT]
    require(len(lal) == 1 and lal[0]["glyph_bounds"] == LAL_GLYPH
            and opened["target"] == dict(lal[0], point=LAL_HIT)
            and inside(lal[0]["glyph_bounds"], LAL_HIT) and inside(opened["commlink_window"]["bounds"], LAL_HIT),
            "Original measured T400 Lal target differs from the authorized hit")


def normalized(output):
    require(output["year"] == YEAR and output["native_turn"] == NATIVE_TURN
            and output["viewport_size"] == VIEWPORT and output["first_visible_dialog_sample"] == 0
            and output["outcome"] == DIALOG_OUTCOME, "Original capture lacks the first T400 response")
    reload = output["reload"]
    require((reload["year"], reload["native_turn"], reload["save_sha256"]) == (YEAR, NATIVE_TURN, SAVE_SHA256)
            and reload["executable_sha256"] == CAMPAIGN_PROVENANCE["executable_sha256"]
            and reload["fresh_process"] is True and reload["fresh_native_turn"] == 1
            and reload["original_summary_year"] == f"MISSION YEAR {YEAR}"
            and reload["exact_native_fields"] == {key: True for key in ("turn", "map", "players", "bases", "units")}
            and all(reload["exact_extended_fields"][key] is True for key in
                    ("queues", "prototype_registry", "world_tiles", "entity_locations")),
            "Original T400 reload or full native equality is incomplete")
    before = checked_ui(output["before"], False)
    require(before["peer_slot"] == 0 and reload["dialog_peer_slot_before_after"] == [7, 0]
            and reload["exact_diplomacy_fields"]["peer_slot"] is False,
            "Original T400 peer-slot reset is not observed")
    button = output["open_input"]
    require(button["label"] == "COMMLINK" and complete_rect(button["bounds"])
            and inside(button["bounds"], button["point"]), "Missing original closed-map Commlink hit")
    opened = output["open"]
    validate_open(opened)
    click = output["click"]
    require(click == {"point": opened["target"]["point"], "owner_slot": LAL_SLOT, "count": 1},
            "Expected one actual click on measured Lal")
    samples = output["after"]
    require([row["index"] for row in samples] == list(range(5)), "Expected five actual T400 post-click samples")
    for row in samples:
        require(row["native_turn"] == NATIVE_TURN and row["exact_native_world"] is True
                and row["native"] == {"commlink": 0, "modal": 1, "session": 1, "peer_slot": LAL_SLOT}
                and row["portrait_visible"] is True and row["dialog_visible"] is True
                and complete_rect(row["commlink_window"]["bounds"]),
                "Original post-click Lal state or native world differs")
        widgets = row["portrait_widgets"]
        require(widgets and widgets[0]["kind"] == "portrait-popup" and widgets[0]["subtree_visible"] is True
                and any(node["kind"] == "modal-dialog" and node["subtree_visible"] is True for node in widgets),
                "Original portrait or dialog registry is incomplete")
        for node in widgets:
            require(all(len(node[key]) == 4 and all(type(value) is int for value in node[key])
                        for key in ("local_bounds", "viewport_bounds")), "Missing native portrait geometry")
    paint = samples[0]["paint"]
    require(paint["space"] == SPACE and paint["size"] == VIEWPORT and paint["heading"]["text"] == HEADING
            and complete_rect(paint["heading"]["glyph_bounds"]) and paint["body"]
            and all(item["text"] and complete_rect(item["glyph_bounds"]) for item in paint["body"])
            and any(item["label"] == "OK" and item["bounds"] == FIRST_OK for item in paint["controls"])
            and all(complete_rect(item["bounds"]) for item in paint["controls"]),
            "Original first-dialog heading, body or OK paint is incomplete")
    reload_keys = ("year", "native_turn", "save_sha256", "executable_sha256", "fresh_process",
                   "exact_native_fields", "exact_extended_fields", "exact_diplomacy_fields",
                   "dialog_peer_slot_before_after", "load_controls", "summary_controls",
                   "original_summary_year", "fresh_native_turn")
    return {"year": output["year"], "native_turn": output["native_turn"], "viewport_size": output["viewport_size"],
            "reload": {key: reload[key] for key in reload_keys}, "before": output["before"],
            "open_input": button, "open": opened, "click": click, "outcome": output["outcome"],
            "after": [{key: row[key] for key in ("index", "native_turn", "native", "commlink_window",
                                                "exact_native_world", "portrait_visible", "dialog_visible",
                                                "portrait_widgets")} for row in samples],
            "first_visible_dialog_sample": output["first_visible_dialog_sample"],
            "first_dialog_paint": {key: paint[key] for key in ("space", "size", "heading", "body", "controls")}}


def protocol_metadata(driver, vision, loader):
    metadata = driver.metadata
    require(all(metadata[key] == CAMPAIGN_PROVENANCE[key] for key in
                ("executable_sha256", "assets_sha256", "engine_version"))
            and metadata["kind"] == "original-executable", "Original runtime metadata differs from campaign")
    digest = sha256()
    ui = CASES.parents[1].parent / "ui"
    for path in (Path(__file__), CASES, COMMLINK_SOURCE, Path(loader.__file__), ORIGINAL_SOURCE,
                 ORIGINAL_SOURCE.with_name("original_campaign_grid.py"),
                 ORIGINAL_SOURCE.with_name("original_campaign_verify.py"),
                 ORIGINAL_SOURCE.with_name("diplomacy_live_original.py"),
                 ui / "hive_diplomacy_locations_original.py", ui / "planetary_council_locations_original.py",
                 ui / "native_widget_tree.py", ui / "map_hud_locations_original.py", ui / "vision.py"):
        digest.update(path.read_bytes())
    return dict({key: metadata[key] for key in ("name", "kind", "adapter_version", "engine", "engine_version",
                                               "executable_sha256", "assets_sha256")},
                contract=ALGORITHM, adapter_sha256=digest.hexdigest(), reload_adapter_sha256=LOADER_SHA256,
                commlink_source_sha256=sha256(COMMLINK_SOURCE.read_bytes()).hexdigest(),
                campaign_source_sha256=sha256(ORIGINAL_SOURCE.read_bytes()).hexdigest(),
                ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)


def scope(root):
    verified = verify_scope(root, YEAR)
    receipt_path = root / "campaign" / "save-400.private.json"
    receipt = read(receipt_path)
    saved = Path(receipt["path"])
    require((receipt["year"], receipt["native_turn"], receipt["completed_turns"], receipt["sha256"])
            == (YEAR, NATIVE_TURN, COMPLETED_TURNS, SAVE_SHA256)
            and saved.name == "TRACE400.SAV" and saved.parent.resolve() == (root / "saves").resolve(),
            "Expected the exact owner-verified TRACE400.SAV boundary")
    owner_path(saved, private=True)
    require(sha256(saved.read_bytes()).hexdigest() == SAVE_SHA256, "Pinned T400 Save Game bytes differ")
    world_path = verified[-1][1]
    require(world_path.name == "my2501.private.json", "T400 settled world receipt differs")
    return receipt_path, world_path


def outcome(samples):
    if any(row["native"]["session"] and row["native"]["peer_slot"] == LAL_SLOT
           and row["native"]["modal"] and row.get("dialog_visible") is True
           and row.get("paint", {}).get("heading") for row in samples):
        return DIALOG_OUTCOME
    if any(row["native"]["session"] and row["native"]["peer_slot"] == LAL_SLOT for row in samples):
        return "lal-session-observed-dialog-paint-incomplete"
    if samples and all(row["native"]["session"] == row["native"]["modal"] == 0
                       and row["commlink_window"]["visible"] for row in samples):
        return "list-open-and-no-session-at-sampled-boundaries"
    return "other-observed-native-state"


class RecoveredPilot(CommlinkPilot):
    def portrait_tree(self):
        wide, widget = self.wide, self.widgets
        memory = self.live.original.NativeMemory(self.driver)
        try:
            root = memory.address(wide.PORTRAIT_POPUP)
            require(memory.word(root) == memory.address(wide.PORTRAIT_CLASS)
                    and memory.word(root + widget.WIN_PARENT) == memory.address(wide.map_gui.MAP_ROOT),
                    "Original portrait popup class or map ownership differs")
            if not memory.word(root + widget.WIN_VISIBLE) & 1:
                return []
            flat = memory.address(wide.lower.FLAT_BUTTON_CLASS)
            dialog = memory.address(wide.DIALOG_CLASS)

            def role(address, parent, index):
                if address == root:
                    return "portrait-popup", "portrait-popup"
                kind = memory.word(address)
                if kind == dialog:
                    return f"{parent}/dialog-{index}", "modal-dialog"
                if kind == flat:
                    return f"{parent}/button-{index}", "flat-button"
                return None

            return widget.collect(memory, root, role)
        finally:
            memory.close()

    def first_dialog_paint(self, image, tree):
        from ui.spatial import CONTROL_FILL, measure_bounds

        def line(region):
            text = self.live.text(image, self.ocr, region)
            if not text:
                return None
            glyph = measure_bounds(image, region, lambda pixel: pixel[2] > 80 and pixel[2] > pixel[0] + 20)
            return {"text": text, "glyph_bounds": glyph}

        paint = {"space": SPACE, "size": VIEWPORT, "body": [], "controls": []}
        # Wide original diplomacy header and message lanes. Read the actual
        # wording and attitude without choosing an expected Lal response.
        try:
            heading = line((350, 109, 680, 130))
            if heading:
                paint["heading"] = heading
        except VisionError as error:
            paint["heading_guard"] = str(error)
        for top in range(138, 238, 20):
            try:
                item = line((345, top, 815, top + 20))
                if item:
                    paint["body"].append(item)
            except VisionError:
                continue
        for node in tree:
            if node["kind"] != "flat-button" or not node["subtree_visible"]:
                continue
            left, top, right, bottom = node["viewport_bounds"]
            if not (0 <= left < right <= VIEWPORT[0] and 0 <= top < bottom <= VIEWPORT[1]):
                continue
            try:
                bounds = measure_bounds(image, (left, top, right, bottom), CONTROL_FILL.__contains__)
                masked = self.wide.black_label(image, bounds, self.ocr)
                if masked is not None:
                    label = self.wide.labels.read_label(masked, self.ocr)
                    paint["controls"].append({"id": node["id"], "label": label, "bounds": bounds})
            except VisionError:
                continue
        return paint

    def post_click(self, baseline):
        samples = []
        first_dialog = None
        for index, pause in enumerate((0, .35, .65, 1, 2)):
            time.sleep(pause)
            name = f"t400-after-lal-{index}"
            image = self.frame(name)
            native_world = self.live.original.native(self.driver)
            native, window = self.native_ui(), self.window()
            row = {"index": index, "frame": f"{name}.png", "native_turn": native_world["turn"],
                   "native": native, "commlink_window": window, "exact_native_world": native_world == baseline}
            try:
                tree = self.portrait_tree()
                row["portrait_visible"] = bool(tree and tree[0]["subtree_visible"])
                row["dialog_visible"] = bool(native["modal"] and any(
                    node["kind"] == "modal-dialog" and node["subtree_visible"] for node in tree))
                if row["portrait_visible"]:
                    row["portrait_widgets"] = tree
                    if row["dialog_visible"] and first_dialog is None:
                        first_dialog = index
                    if native["modal"]:
                        row["paint"] = self.first_dialog_paint(image, tree)
            except (ValueError, VisionError) as error:
                row["portrait_guard"] = str(error)
            samples.append(row)
            if native_world["turn"] != NATIVE_TURN:
                break
        return samples, first_dialog

    def capture(self, report, checkpoint, *, formal=False):
        require((report["native_turn"], report["year"], report["save_sha256"]) == (NATIVE_TURN, YEAR, SAVE_SHA256)
                and report["fresh_process"] is True and report["fresh_native_turn"] == 1
                and report["exact_native_fields"] == {key: True for key in ("turn", "map", "players", "bases", "units")},
                "Original reload no longer matches pinned T400")
        require(all(self.driver.metadata[key] == CAMPAIGN_PROVENANCE[key] for key in
                    ("executable_sha256", "assets_sha256", "engine_version")),
                "Original running executable, installed assets or Wine differ from campaign")
        baseline = checkpoint["state"]["native"]
        require(self.live.original.native(self.driver) == baseline, "Original world changed before Commlink work")
        native, window = self.native_ui(), self.window()
        initial = self.frame("t400-before-commlink")
        output = {"year": YEAR, "native_turn": NATIVE_TURN, "viewport_size": VIEWPORT,
                  "reload": {key: value for key, value in report.items() if key != "save_path"},
                  "before": {"native": native, "commlink_window": window}}
        required = ("queues", "prototype_registry", "world_tiles", "entity_locations")
        if not all(report["exact_extended_fields"][field] for field in required):
            return dict(output, outcome="extended-reload-guard-unresolved")
        if native["modal"] or native["session"] or window["visible"]:
            return dict(output, outcome="unexpected-pre-input-native-ui")
        try:
            button = self.button(initial)
            bounds = button["bounds"]
            left, top, right, bottom = bounds
            point = [(left + right) // 2, (top + bottom) // 2]
            require(inside(bounds, point), "Original Commlink hit falls outside the measured button")
            output["open_input"] = dict(button, point=point)
            self.driver.click(*point)
            output["open"] = self.open_list(baseline)
            target = output["open"]["target"]
            require(target["owner_slot"] == LAL_SLOT and target["leader"] == "LAL"
                    and inside(target["glyph_bounds"], target["point"])
                    and inside(output["open"]["commlink_window"]["bounds"], target["point"]),
                    "Original Lal hit does not belong to the measured native list")
            require(self.live.original.native(self.driver) == baseline,
                    "Original Commlink opening changed the settled native world")
            if formal:
                validate_open(output["open"])
        except (ValueError, VisionError) as error:
            return dict(output, outcome="input-guard-unresolved", guard=str(error),
                        observed_native=self.native_ui(), observed_commlink_window=self.window())
        self.driver.click(*target["point"])
        output["click"] = {"owner_slot": target["owner_slot"], "point": target["point"], "count": 1}
        samples, first_dialog = self.post_click(baseline)
        return dict(output, after=samples, first_visible_dialog_sample=first_dialog, outcome=outcome(samples))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="owner-only campaign and saves root")
    parser.add_argument("--artifacts", type=Path, required=True, help="existing owner-only output parent outside input root")
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--protocol", action="store_true", help="accept the exact T400 case and emit normalized results")
    args = parser.parse_args(argv)
    try:
        case = authorized_case(load_request()) if args.protocol else None
        response = {}
        if case is not None:
            require(sha256(COMMLINK_SOURCE.read_bytes()).hexdigest() == COMMLINK_SHA256,
                    "Accepted T380 Commlink adapter source differs")
        owner_path(args.artifacts, directory=True, private=True)
        require(not args.artifacts.resolve().is_relative_to(args.root.resolve()),
                "Pilot output must be outside the read-only original source root")
        receipt_path, world_path = scope(args.root)
        checkpoint = read(world_path)
        from state_trace import original_campaign_reload as loader

        require(sha256(Path(loader.__file__).read_bytes()).hexdigest() == LOADER_SHA256,
                "Accepted original reload adapter source differs")
        folder = Path(tempfile.mkdtemp(prefix="sunspot-t400-reload-", dir=args.artifacts))
        print(f"Private T400 replay artifacts: {folder}", file=sys.stderr, flush=True)

        def continue_pilot(driver, vision, path, report):
            output = RecoveredPilot(driver, vision, path).capture(report, checkpoint, formal=case is not None)
            (path / "sunspot-t400-observation.private.json").write_text(json.dumps(output, indent=2) + "\n")
            if case is None:
                print(output["outcome"], flush=True)
            else:
                response["result"] = {"id": case["id"], "status": "ok", "output": normalized(output)}
                response["metadata"] = protocol_metadata(driver, vision, loader)

        run_loaded(loader, ["--assets", str(args.assets), "--wine", args.wine, "--save-receipt", str(receipt_path),
                            "--world-receipt", str(world_path), "--artifacts", str(folder)], continue_pilot)
        if case is not None:
            write_response(response["metadata"], [response["result"]])
    except (OSError, ValueError, VisionError, KeyError, TypeError) as error:
        parser.exit(1, f"Original T400 pilot stopped: {error}\n")


if __name__ == "__main__":
    main()
