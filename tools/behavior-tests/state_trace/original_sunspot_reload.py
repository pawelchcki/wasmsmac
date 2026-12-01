"""Private T380 original Load Game and measured Lal Commlink pilot."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import time
from types import FunctionType, SimpleNamespace

from protocol import canonical, load_request, probe_request, write_response
from state_trace.original_campaign_grid import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, owner_path, require, verify_scope
from state_trace.original_campaign_verify import read


YEAR = 2481
NATIVE_TURN = 381
COMPLETED_TURNS = 380
SAVE_SHA256 = "a9bf215f37327bc6f441c92495933f8566aa824420fd9844a16e822ac455c434"
LOADER_SHA256 = "8df7330306a6ea80323bc87ca6e58d6a373a02afc00c9ddc7f5670e2dcd60d8e"
LAL_SLOT = 7
VIEWPORT = [1024, 768]
PHRASE = re.compile(r"(\d+)\.\s*([A-Z]+)")


CASES = Path(__file__).with_name("cases") / "original-sunspot-reload-t380.json"
ALGORITHM = "game.original_sunspot_reload.v1"
ROWS = (
    ("1. YANG", "YANG", 2, [897, 369, 932, 378]),
    ("2. MORGAN", "MORGAN", 4, [897, 387, 943, 396]),
    ("3. SANTIAGO", "SANTIAGO", 5, [896, 405, 951, 414]),
    ("4. MIRIAM", "MIRIAM", 6, [896, 423, 940, 430]),
    ("5. LAL", "LAL", 7, [897, 441, 922, 448]),
)
NO_SESSION = "list-open-and-no-session-at-sampled-boundaries"


def authorized_case(request):
    require(canonical(request) == canonical(probe_request(read(CASES))),
            "Expected the exact authorized T380 original case")
    case, = request["cases"]
    require(case["algorithm"] == ALGORITHM and canonical(case["input"]) == canonical({
        "completed_turns": COMPLETED_TURNS, "year": YEAR, "native_turn": NATIVE_TURN,
        "save_file": "TRACE380.SAV", "save_sha256": SAVE_SHA256, "peer_slot": LAL_SLOT,
        "lal_clicks": 1, "post_click_samples": 5, "viewport": VIEWPORT,
    }), "Declared original replay is outside the authorized boundary")
    return case


def complete_rect(box):
    return (len(box) == 4 and all(type(value) is int for value in box)
            and 0 <= box[0] < box[2] <= VIEWPORT[0] and 0 <= box[1] < box[3] <= VIEWPORT[1])


def checked_ui(stage, visible):
    native = stage["native"]
    require(set(native) == {"commlink", "modal", "session", "peer_slot"}
            and all(type(value) is int for value in native.values())
            and native["modal"] == native["session"] == 0,
            "Original Commlink session or modal differs")
    window = stage["commlink_window"]
    require(window["visible"] is visible and complete_rect(window["bounds"]),
            "Original Commlink window visibility or bounds differ")
    return native


def validate_open(opened):
    checked_ui(opened, True)
    paint = opened["paint"]
    rows = paint["rows"]
    require(tuple((row["label"], row["leader"], row["owner_slot"], row["glyph_bounds"]) for row in rows) == ROWS,
            "Original measured T380 contacts do not match the authorized five rows")
    require(paint["council"]["label"] == "COUNCIL" and paint["votes"]["text"] == "VOTES: 14"
            and complete_rect(paint["council"]["bounds"]) and complete_rect(paint["votes"]["bounds"]),
            "Original Council or vote control is missing")
    target = opened["target"]
    require(target == dict(rows[-1], point=[909, 444])
            and inside(target["glyph_bounds"], target["point"])
            and inside(opened["commlink_window"]["bounds"], target["point"]),
            "Original measured Lal target differs from the authorized hit")


def normalized(output):
    require(output["year"] == YEAR and output["native_turn"] == NATIVE_TURN
            and output["viewport_size"] == VIEWPORT and output["outcome"] == NO_SESSION,
            "Original capture did not complete the bounded T380 route")
    reload = output["reload"]
    require((reload["year"], reload["native_turn"], reload["save_sha256"]) == (YEAR, NATIVE_TURN, SAVE_SHA256)
            and reload["fresh_process"] is True and reload["fresh_native_turn"] == 1
            and reload["original_summary_year"] == f"MISSION YEAR {YEAR}"
            and reload["executable_sha256"] == CAMPAIGN_PROVENANCE["executable_sha256"]
            and reload["exact_native_fields"] == {key: True for key in ("turn", "map", "players", "bases", "units")}
            and all(reload["exact_extended_fields"][key] is True for key in
                    ("queues", "prototype_registry", "world_tiles", "entity_locations")),
            "Original T380 reload or full native equality is incomplete")
    before = checked_ui(output["before"], False)
    peer_pair = reload["dialog_peer_slot_before_after"]
    require(len(peer_pair) == 2 and all(type(value) is int for value in peer_pair)
            and peer_pair[0] != peer_pair[1] == before["peer_slot"] == 0
            and reload["exact_diplomacy_fields"]["peer_slot"] is False,
            "Original reload peer-slot reset is not observed")
    button = output["open_input"]
    require(button["label"] == "COMMLINK" and complete_rect(button["bounds"])
            and inside(button["bounds"], button["point"]), "Missing original closed-map Commlink hit")
    opened = output["open"]
    validate_open(opened)
    click = output["click"]
    require(click == {"point": opened["target"]["point"], "owner_slot": LAL_SLOT, "count": 1},
            "Expected one actual click on measured Lal")
    samples = output["after"]
    require([row["index"] for row in samples] == list(range(5)), "Expected five actual post-click samples")
    for row in samples:
        native = checked_ui(row, True)
        require(native == dict(commlink=0, modal=0, session=0, peer_slot=0)
                and row["exact_native_world"] is True,
                "Original post-click list state or native world differs")
    reload_keys = ("year", "native_turn", "save_sha256", "executable_sha256", "fresh_process",
                   "exact_native_fields", "exact_extended_fields", "exact_diplomacy_fields",
                   "dialog_peer_slot_before_after", "load_controls", "summary_controls",
                   "original_summary_year", "fresh_native_turn")
    return {"year": output["year"], "native_turn": output["native_turn"], "viewport_size": output["viewport_size"],
            "reload": {key: reload[key] for key in reload_keys}, "before": output["before"],
            "open_input": button, "open": opened, "click": click, "outcome": output["outcome"],
            "after": [{key: row[key] for key in ("index", "native", "commlink_window", "exact_native_world")}
                      for row in samples]}


def protocol_metadata(driver, vision, loader):
    metadata = driver.metadata
    require(all(metadata[key] == CAMPAIGN_PROVENANCE[key] for key in
                ("executable_sha256", "assets_sha256", "engine_version"))
            and metadata["kind"] == "original-executable", "Original runtime metadata differs from campaign")
    digest = sha256()
    ui = CASES.parents[1].parent / "ui"
    for path in (Path(__file__), CASES, Path(loader.__file__), ORIGINAL_SOURCE,
                 ORIGINAL_SOURCE.with_name("original_campaign_grid.py"),
                 ORIGINAL_SOURCE.with_name("original_campaign_verify.py"),
                 ORIGINAL_SOURCE.with_name("diplomacy_live_original.py"),
                 ui / "hive_diplomacy_locations_original.py", ui / "planetary_council_locations_original.py",
                 ui / "native_widget_tree.py", ui / "map_hud_locations_original.py", ui / "vision.py"):
        digest.update(path.read_bytes())
    return dict({key: metadata[key] for key in ("name", "kind", "adapter_version", "engine", "engine_version",
                                               "executable_sha256", "assets_sha256")},
                contract=ALGORITHM, adapter_sha256=digest.hexdigest(), reload_adapter_sha256=LOADER_SHA256,
                campaign_source_sha256=sha256(ORIGINAL_SOURCE.read_bytes()).hexdigest(),
                ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)


def scope(root):
    verified = verify_scope(root, YEAR)
    campaign, saves = root / "campaign", root / "saves"
    receipt_path = campaign / "save-380.private.json"
    receipt = read(receipt_path)
    saved = Path(receipt["path"])
    require((receipt["year"], receipt["native_turn"], receipt["completed_turns"], receipt["sha256"])
            == (YEAR, NATIVE_TURN, COMPLETED_TURNS, SAVE_SHA256)
            and saved.name == "TRACE380.SAV" and saved.parent.resolve() == saves.resolve(),
            "Expected the exact owner-verified TRACE380.SAV boundary")
    owner_path(saved, private=True)
    require(sha256(saved.read_bytes()).hexdigest() == SAVE_SHA256, "Pinned T380 Save Game bytes differ")
    world_path = verified[-1][1]
    require(world_path.name == "my2481.private.json", "T380 settled world receipt differs")
    return receipt_path, world_path


def inside(box, point):
    left, top, right, bottom = box
    return (0 <= left <= point[0] < right <= VIEWPORT[0]
            and 0 <= top <= point[1] < bottom <= VIEWPORT[1])


def choose_lal(rows, world):
    players = {row["id"]: row for row in world["players"]}
    require(LAL_SLOT in players and players[LAL_SLOT]["alive"]
            and players[LAL_SLOT]["identity"]["leader_name"].upper() == "LAL",
            "The loaded native Lal seat is not alive or does not agree with the recorded identity")
    matches = [row for row in rows if row["leader"] == "LAL"]
    require(len(matches) == 1 and matches[0]["owner_slot"] == LAL_SLOT,
            "Could not uniquely measure a live row belonging to native Lal")
    selected = matches[0]
    left, top, right, bottom = selected["glyph_bounds"]
    point = [(left + right) // 2, (top + bottom) // 2]
    require(inside(selected["glyph_bounds"], point), "Lal input is outside its original viewport glyph")
    return dict(selected, owner_slot=LAL_SLOT, point=point)


def describe(samples):
    if any(row["native"]["session"] and row["native"]["peer_slot"] == LAL_SLOT for row in samples):
        return "lal-session-observed"
    if all(row["native"]["session"] == row["native"]["modal"] == 0
           and row["commlink_window"]["visible"] for row in samples):
        return NO_SESSION
    return "other-observed-native-state"


def run_loaded(loader, loader_args, continuation):
    """Continue inside the unchanged loader's private driver lifetime."""
    active = {}

    class BoundParser(argparse.ArgumentParser):
        def parse_args(self, args=None, namespace=None):
            return super().parse_args(loader_args, namespace)

    def bind_campaign(driver, vision, path, saves):
        active.update(driver=driver, vision=vision, path=path)
        return loader.Campaign(driver, vision, path, saves)

    def after_verified_reload(encoded, **_):
        # The accepted source prints its one receipt only after the load's
        # exact native comparison and both post-load save byte checks.
        require(active and "report" not in active, "Accepted reload source lifecycle differs")
        report = json.loads(encoded)
        active["report"] = report
        continuation(active["driver"], active["vision"], active["path"], report)

    bound = FunctionType(loader.main.__code__, dict(loader.main.__globals__,
                         argparse=SimpleNamespace(ArgumentParser=BoundParser),
                         Campaign=bind_campaign, print=after_verified_reload))
    bound()
    require("report" in active, "Accepted reload did not reach its live endpoint")


class Pilot:
    def __init__(self, driver, vision, directory):
        from state_trace import diplomacy_live_original as live
        from ui import hive_diplomacy_locations_original as wide
        from ui import native_widget_tree as widgets
        from ui import planetary_council_locations_original as council

        self.driver, self.vision, self.directory = driver, vision, directory
        self.live, self.wide, self.widgets, self.council = live, wide, widgets, council
        self.ocr = vision.vision

    def window(self):
        # Same class, parent and rectangle fields as the original Commlink
        # readers. Reading the window directly avoids assuming map HUD focus.
        wide, widget = self.wide, self.widgets
        memory = self.live.original.NativeMemory(self.driver)
        try:
            address = memory.address(wide.COMMLINK_LIST)
            require(memory.word(address) == memory.address(wide.COMMLINK_LIST_CLASS)
                    and memory.word(address + widget.WIN_PARENT) == memory.address(wide.lower.HUD_ROOT),
                    "Original Commlink class or lower HUD owner differs")
            return {"visible": bool(memory.word(address + widget.WIN_VISIBLE) & 1),
                    "bounds": list(struct.unpack("<4i", memory.read(address + widget.WIN_RECT, 16)))}
        finally:
            memory.close()

    def frame(self, name):
        path = self.directory / f"{name}.png"
        self.driver.snapshot(path)
        with self.ocr.Image.open(path) as raw:
            image = raw.convert("RGB")
        require(list(image.size) == VIEWPORT, "Original pilot viewport must be 1024×768")
        return image

    def native_ui(self):
        native = self.live.native_diplomacy(self.driver)
        return {key: native[key] for key in ("commlink", "modal", "session", "peer_slot")}

    def button(self, image):
        from ui.vision import VisionError

        bounds = self.wide.map_paint(image, self.ocr, "map")["commlink_button"]
        label = self.live.text(image, self.ocr, (907, 532, 1012, 548), orange=True)
        if label != "COMMLINK":
            raise VisionError("Could not verify original Commlink button text")
        return {"label": label, "bounds": bounds}

    def contact_rows(self, image, world):
        from ui.vision import VisionError

        alive = {row["identity"]["leader_name"].upper(): row["id"] for row in world["players"]
                 if row["alive"] and not row["is_human"]}
        palette = set(self.council.CONTACT_INK)
        rows = []
        # The public wide contact reader measures 18-pixel row spacing.
        # Read each visible glyph independently before choosing the target.
        for index in range(6):
            top = 364 + 18 * index
            # The adjacent relationship column begins within the older
            # x985 crop. x970 isolates the measured late-game name column.
            region = (893, top, 970, top + 17)
            ink = palette.intersection(image.crop(region).getdata())
            if not ink:
                continue
            if len(ink) != 1:
                raise VisionError("Original contact row has an unexpected ink palette")
            color, = ink
            label = self.wide.lower.hud.text(image, region, color, self.ocr)
            match = PHRASE.fullmatch(label)
            if not match or int(match[1]) != index + 1 or match[2] not in alive:
                raise VisionError(f"Original visible contact row could not be tied to a living native seat: {label!r}")
            rows.append({"label": label, "leader": match[2], "owner_slot": alive[match[2]],
                         "glyph_bounds": self.council.locate(image, region, {color})})
        if not rows or len({row["owner_slot"] for row in rows}) != len(rows):
            raise VisionError("Original contact list is empty or ambiguous")
        return rows

    def contact_paint(self, image, world):
        from ui.vision import VisionError

        region = (892, 470, 1019, 494)
        if self.live.text(image, self.ocr, region, orange=True) != "COUNCIL":
            raise VisionError("Could not verify original Council button text")
        votes_region = (918, 495, 1005, 510)
        votes = self.wide.lower.hud.text(image, votes_region, (255, 255, 255), self.ocr)
        if not re.fullmatch(r"VOTES:\s*[0-9]+", votes):
            raise VisionError("Could not verify original Commlink votes text")
        # The verified closed-map button is already recorded in open_input.
        # A genuine tooltip can obscure other HUD fields while this list is open.
        return {"rows": self.contact_rows(image, world),
                "council": {"label": "COUNCIL",
                            "bounds": self.council.locate(image, region, self.council.ORANGE_FACES)},
                "votes": {"text": votes, "bounds": self.council.locate(image, votes_region, {(255, 255, 255)})}}

    def open_list(self, world):
        from ui.vision import VisionError

        deadline = time.monotonic() + 14
        diagnostic = "Original Commlink list has not settled"
        while time.monotonic() < deadline:
            image = self.frame("commlink-open")
            try:
                native, window = self.native_ui(), self.window()
                if not window["visible"] or native["modal"] or native["session"]:
                    raise VisionError("Original Commlink list is closed or overlaid")
                paint = self.contact_paint(image, world)
                target = choose_lal(paint["rows"], world)
                if not inside(window["bounds"], target["point"]):
                    raise VisionError("Measured Lal glyph is outside the actual Commlink window")
                return {"native": native, "commlink_window": window, "paint": paint, "target": target}
            except (VisionError, ValueError) as error:
                diagnostic = str(error)
                time.sleep(.25)
        raise ValueError(f"{diagnostic}. Last original frame retained as commlink-open.png")

    def capture(self, report, checkpoint, *, formal=False):
        require(report["native_turn"] == NATIVE_TURN and report["year"] == YEAR
                and report["save_sha256"] == SAVE_SHA256 and report["fresh_process"]
                and all(report["exact_native_fields"].values()), "Original reload no longer matches pinned T380")
        required = ("queues", "prototype_registry", "world_tiles", "entity_locations")
        require(all(report["exact_extended_fields"][field] for field in required),
                "Original reload changed the settled queues, designs, tiles or actor positions")
        require(all(self.driver.metadata[key] == CAMPAIGN_PROVENANCE[key] for key in
                    ("executable_sha256", "assets_sha256", "engine_version")),
                "Original running executable, installed assets or Wine differ from campaign")
        baseline = checkpoint["state"]["native"]
        require(self.live.original.native(self.driver) == baseline, "Original world changed before Commlink work")
        native, window = self.native_ui(), self.window()
        initial = self.frame("before-commlink")
        report = {key: value for key, value in report.items() if key != "save_path"}
        output = {"year": YEAR, "native_turn": NATIVE_TURN, "viewport_size": VIEWPORT,
                  "reload": report, "before": {"native": native, "commlink_window": window}}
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
            opened = self.open_list(baseline)
        except (ValueError, self.live.VisionError) as error:
            return dict(output, outcome="input-guard-unresolved", guard=str(error),
                        observed_native=self.native_ui(), observed_commlink_window=self.window())
        require(self.live.original.native(self.driver) == baseline, "Original Commlink opening changed the settled native world")
        output["open"] = opened
        if formal:
            try:
                validate_open(opened)
            except ValueError as error:
                return dict(output, outcome="input-guard-unresolved", guard=str(error))
        self.driver.click(*opened["target"]["point"])
        output["click"] = {"point": opened["target"]["point"], "owner_slot": opened["target"]["owner_slot"], "count": 1}
        samples = []
        # Relative sleeps are sampling delays, not claimed game-response latencies.
        for index, pause in enumerate((0, .35, .65, 1, 2)):
            time.sleep(pause)
            image = self.frame(f"after-lal-{index}")
            world = self.live.original.native(self.driver)
            require(world["turn"] == NATIVE_TURN, "The original advanced beyond the requested saved boundary")
            native, window = self.native_ui(), self.window()
            row = {"index": index, "native": native, "commlink_window": window,
                   "exact_native_world": world == baseline}
            if window["visible"] and native["modal"] == native["session"] == 0:
                try:
                    row["paint"] = self.contact_paint(image, world)
                except (ValueError, self.live.VisionError) as error:
                    row["paint_guard"] = str(error)
            samples.append(row)
        return dict(output, after=samples, outcome=describe(samples))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="owner-only campaign and saves root")
    parser.add_argument("--artifacts", type=Path, required=True, help="existing owner-only output parent outside input root")
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--protocol", action="store_true", help="read the exact one-case request and emit a normalized result")
    args = parser.parse_args(argv)
    try:
        case = authorized_case(load_request()) if args.protocol else None
        response = {}
        owner_path(args.artifacts, directory=True, private=True)
        require(not args.artifacts.resolve().is_relative_to(args.root.resolve()),
                "Pilot output must be outside the read-only original source root")
        receipt_path, world_path = scope(args.root)
        checkpoint = read(world_path)
        from state_trace import original_campaign_reload as loader

        require(sha256(Path(loader.__file__).read_bytes()).hexdigest() == LOADER_SHA256,
                "Accepted original reload adapter source differs")
        folder = Path(tempfile.mkdtemp(prefix="sunspot-t380-reload-", dir=args.artifacts))
        print(f"Private T380 replay artifacts: {folder}", file=sys.stderr, flush=True)

        def continue_pilot(driver, vision, path, report):
            output = Pilot(driver, vision, path).capture(report, checkpoint, formal=case is not None)
            (path / "sunspot-reload-observation.private.json").write_text(json.dumps(output, indent=2) + "\n")
            if case is None:
                print(output["outcome"], flush=True)
            else:
                response["result"] = {"id": case["id"], "status": "ok", "output": normalized(output)}
                response["metadata"] = protocol_metadata(driver, vision, loader)

        run_loaded(loader, ["--assets", str(args.assets), "--wine", args.wine, "--save-receipt", str(receipt_path),
                            "--world-receipt", str(world_path), "--artifacts", str(folder)], continue_pilot)
        if case is not None:
            write_response(response["metadata"], [response["result"]])
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Original T380 pilot stopped: {error}\n")


if __name__ == "__main__":
    main()
