#!/usr/bin/env python3
"""Measure the original Classic compact local Hotseat password lifecycle."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import time

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_conquer_save_resume_original as file_ui
from ui import classic_hotseat_dogpile_viewport_original as compact
from ui import classic_map_viewport_original as load_ui
from ui import classic_hotseat_save_resume_original as wide
from ui.vision import VisionError


HERE = Path(__file__).resolve().parent
CASES = HERE / "cases/classic-hotseat-password-viewport.json"
PREFIX = HERE / "observations/smac-gog-classic-hotseat-dogpile-viewport.json"
WIDE = HERE / "observations/smac-gog-classic-hotseat-save-resume.json"
Paint = compact.Paint


def click(driver, geometry, key, double=False):
    entry, = (item for item in geometry["elements"] if item["id"] == key)
    compact.stock.click(driver, entry["bounds"], compact.stock.center(entry["bounds"]), double=double)


def menu_click(driver, geometry, label):
    button, = (item for item in geometry["buttons"] if item["label"] == label)
    compact.stock.click(driver, button["plate_bounds"], compact.stock.center(button["plate_bounds"]))


def key(driver, command):
    subprocess.run(["xdotool", "key", "--clearmodifiers", command], env=driver.env, check=True, timeout=10)


def type_fixture(driver, value):
    try:
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "75", "--", value],
                       env=driver.env, check=True, timeout=10)
    except subprocess.SubprocessError:
        raise ProtocolError("Classic private fixture input failed") from None


def settle(driver, ocr, folder, stage, reader, *args):
    return compact.settling.settle(
        driver, ocr, folder / f"{stage}.png", lambda image: reader(image, ocr, *args))


def reference(path, cases):
    result, = validate_observations(read_json(path), read_json(cases)).values()
    return result


def frozen_prefix(driver, ocr, folder, expected):
    steps = (
        ("title-menu", compact.title, ("main",), "MULTIPLAYER"),
        ("transport-default", compact.transport, (False,), "transport-4"),
        ("transport-hotseat", compact.transport, (True,), "ok"),
        ("hotseat-menu", compact.title, ("session",), "MULTIPLAYER SCENARIO"),
        ("scenario-root", compact.selector, ("root",), "row-1"),
        ("scenario-folders", compact.selector, ("folders",), "MP--2 PLAYERA"),
        ("dogpile-selected", compact.selector, ("scenario",), "ok"),
        ("difficulty", compact.title, ("difficulty",), "CITIZEN"),
        ("spartan-roster", compact.roster, (False,), "ok"),
        ("spartan-name", compact.name, (False,), "ok"),
        ("one-human", compact.participants, (1, False), "add-yes"),
        ("add-human", compact.participants, (1, True), "ok"),
        ("second-roster", compact.roster, (False,), "faction-0"),
        ("hive-roster", compact.roster, (True,), "ok"),
        ("hive-name", compact.name, (True,), "ok"),
        ("two-humans", compact.participants, (2, False), "ok"),
        ("briefing", compact.briefing, (), "ok"),
        ("covered-hive", compact.covered, (False,), None),
    )
    trace = expected["trace"][:len(steps)]
    for (stage, reader, arguments, next_control), recorded in zip(steps, trace, strict=True):
        observed = settle(driver, ocr, folder, f"prefix-{stage}", reader, *arguments)
        if stage in ("scenario-folders", "dogpile-selected"):
            filename = "1EXPLORE" if stage == "scenario-folders" else compact.wide.setup.FILENAME
            compact.measure_filename_phases(driver, ocr, folder, stage, filename, observed)
        if stage == "covered-hive":
            compact.measure_password_focus(driver, ocr, folder / "prefix-covered-hive-focus.png", observed)
        if {"id": stage, "locations": observed} != {key: recorded[key] for key in ("id", "locations")}:
            raise ProtocolError(f"Original Classic password opening differs from compact Dogpile at {stage}")
        if next_control is None:
            return observed, [item["id"] for item in trace]
        if reader == compact.title:
            menu_click(driver, observed, next_control)
        elif stage == "scenario-folders":
            row, = (entry for entry in observed["elements"]
                    if entry["role"] == "option" and entry["label"] == next_control)
            click(driver, observed, row["id"], double=True)
        else:
            click(driver, observed, next_control, double=(stage == "scenario-root"))
    raise ProtocolError("The original Dogpile opening did not reach the Hive handoff")


MASK_LENGTH = 8
MASK_WIDTH = 5
CARET_HEIGHT = 17
BLACK_FIELDS = ([0, 0, 800, 86], [0, 86, 146, 342], [654, 86, 800, 342])


def protected_privacy(p):
    if any(p.image.crop(bounds).getbbox() for bounds in BLACK_FIELDS):
        raise VisionError("Original password form exposes map paint")
    if compact.hud.TEAL_TEXT in set(p.image.crop((562, 559, 676, 590)).getdata()):
        raise VisionError("Original password form exposes the campaign readout")
    for index, bounds in enumerate(BLACK_FIELDS):
        p.put(f"mask-sample-{index}", "region", "Black map cover sample", bounds, "black-pixel-region")
    compact.hud_geometry(p, covered=True)


def masked_input(p, origin, top, mode, parent):
    image = p.image
    filled = mode in ("masked", "selected")
    selected = mode == "selected"
    black, ink = compact.BLACK, compact.PROMPT
    end = origin + int(filled) * MASK_LENGTH * MASK_WIDTH
    field = (origin, top - 1, 620, top + CARET_HEIGHT + 2)
    p.add("password", "field", "Password entry", field, {black, compact.TEXT_FOCUS},
          "painted-field", parent, entered=filled, selected=selected)
    glyph_box = (origin, top + 3, origin + MASK_LENGTH * MASK_WIDTH, top + 8)
    area = image.crop(glyph_box)
    if (compact.TEXT_FOCUS in set(area.getdata())) != selected:
        raise VisionError("Original password selection paint differs")

    if filled:
        foreground = black if selected else ink
        cells = []
        for index in range(MASK_LENGTH):
            left = origin + index * MASK_WIDTH
            right = left + MASK_WIDTH
            cells.append(tuple(pixel == foreground for pixel in
                               image.crop((left, glyph_box[1], right, glyph_box[3])).getdata()))
        if not any(cells[0]) or all(cells[0]) or any(cell != cells[0] for cell in cells):
            raise VisionError("Original password did not show eight matching mask glyphs")
        glyphs = []
        for index in range(MASK_LENGTH):
            left = origin + index * MASK_WIDTH
            glyphs.append(compact.paint.bounds(image, (left, glyph_box[1], left + MASK_WIDTH, glyph_box[3]),
                                               {foreground}))
        p.put("mask", "text", "Eight password mask glyphs", compact.paint.union(glyphs),
              "masked-glyph-pixels", "password", glyph_count=MASK_LENGTH)
        if selected:
            p.add("selection", "selection", "Selected mask", (origin, top, end, top + CARET_HEIGHT),
                  {compact.TEXT_FOCUS}, "painted-selection", "password", selected=True)
    caret = [(x, y) for y in range(top, top + CARET_HEIGHT) for x in range(end, field[2])
             if image.getpixel((x, y)) == ink]
    if caret and ({x for x, _ in caret} != {end} or len(caret) != CARET_HEIGHT):
        raise VisionError("Original password field showed unexpected glyph paint")
    return (end, top, end + 1, top + CARET_HEIGHT)


def measure_focus(driver, ocr, path, view):
    field = next(item for item in view["elements"] if item["id"] == "password")
    caret = view["expected_caret_region"]
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        driver.snapshot(path)
        with ocr.Image.open(path) as source:
            sample = source.convert("RGB").crop(caret)
        if all(pixel == compact.PROMPT for pixel in sample.getdata()):
            view["elements"].append(compact.paint.element(
                "password-caret", "caret", "Password caret", list(caret), "glyph-pixels", "password"))
            field["focused"] = True
            del view["expected_caret_region"]
            return
        time.sleep(.12)
    raise ProtocolError("Expected original password caret did not appear")


def password_form(image, ocr, form, mode):
    p = Paint(image, ocr)
    verify = form == "verify"
    protected = form == "protected"
    if verify:
        p.frame("form", "Password verification", (168, 86, 631, 173))
        p.text("title", "PASSWORD", (350, 90, 451, 115), parent="form")
        p.text("heading", "PLEASE VERIFY NEW PASSWORD", (177, 120, 371, 142), parent="form")
        p.text("prompt", "PASSWORD:", (180, 146, 247, 165), compact.PROMPT, "form")
        caret = masked_input(p, 250, 147, mode, "form")
        p.button("ok", "OK", (178, 175, 397, 197), "form")
        p.button("cancel", "CANCEL", (400, 175, 620, 197), "form")
    else:
        p.frame("form", "Next Player Turn", (168, 86, 631, 274))
        p.text("title", "HOTSEAT/EMAIL MULTIPLAYER", (278, 91, 524, 113), parent="form")
        p.text("heading", "NEXT PLAYER TURN", (313, 137, 482, 160), parent="form")
        p.text("leader", compact.wide.setup.LEADERS[1], (285, 171, 511, 196), parent="form")
        p.text("year", "MISSION YEAR 0", (340, 205, 460, 228), parent="form")
        if protected:
            p.text("prompt", "ENTER PASSWORD:", (179, 248, 283, 269), compact.PROMPT, "form")
            caret = masked_input(p, 286, 249, mode, "form")
        else:
            p.text("prompt", "SET PASSWORD OR PRESS ENTER:", (179, 248, 373, 269), compact.PROMPT, "form")
            caret = masked_input(p, 377, 249, mode, "form")
        p.button("save-exit", "SAVE AND EXIT", (178, 277, 397, 299), "form")
        p.button("ok", "OK", (400, 277, 620, 299), "form")
    protected_privacy(p)
    return {
        **p.location(),
        "form": form,
        "campaign_values_hidden": True,
        "expected_caret_region": list(caret),
    }


FILENAME = load_ui.FILE


def save_picker(image, ocr, view):
    p = Paint(image, ocr)
    frame = p.frame("save", "Visible Save selector", (241, 0, 557, 375))
    if frame["bounds"][1] != 0:
        raise VisionError("Original compact in-game save panel has unexpected top edge")
    frame["clipped"] = True
    frame["clip_reason"] = "Viewport top"
    p.frame("list", "Directory list", (244, 0, 555, 289), "save", {compact.stock.files.LIST_DARK})
    root = view == "root"
    for index, label in enumerate(file_ui.ROOT_ROWS if root else ("..", "AUTO")):
        y = index * 22 + 4
        selected = index == (0 if root else 1)
        if (image.getpixel((511, y + 5)) in compact.editor.SELECTED) != selected:
            raise VisionError(f"Original compact save row {label} has unexpected focus")
        row = f"row-{index}"
        icon = p.add(row + "-icon", "image", label, (249, y, 270, y + 17),
                     compact.stock.files.ICONS, "painted-icon", "list")
        glyph = p.text(row + "-label", label, (270, y + 1, 487, y + 15),
                       compact.stock.NAVY if selected else compact.BLUE, "list", verify=bool(index) and label != "FX")
        if selected:
            p.add(row, "option", label, (247, y, 553, y + 17), compact.editor.SELECTED,
                  "painted-selection", "list", selected=True)
        else:
            p.put(row, "option", label, compact.paint.union([icon["bounds"], glyph["bounds"]]),
                  "painted-icon-and-glyph", "list", selected=False)
    if root:
        for which, bounds in (("up", (570, 0, 595, 17)), ("thumb", (570, 18, 595, 43)),
                              ("down", (570, 282, 595, 309))):
            p.add(f"scroll-{which}", "button", f"Scroll {which}", bounds, file_ui.SCROLL, "painted-control", "list")
    p.add("filename", "field", "Save filename", (246, 292, 552, 315), {compact.BLUE},
          "painted-outline", "save", selected=view != "named")
    if view == "named":
        p.text("filename-value", FILENAME, (252, 298, 320, 311), compact.BLUE, "filename")
    p.button("ok", "OK", (250, 319, 399, 341), "save")
    p.button("cancel", "CANCEL", (400, 319, 550, 341), "save")
    compact.campaign(p, 449)
    return p.location()


def observation_fingerprint():
    checksum = sha256(compact.fingerprint().encode("ascii") + wide.fingerprint().encode("ascii"))
    paths = (Path(__file__), CASES, PREFIX, WIDE, Path(file_ui.__file__), Path(load_ui.__file__))
    for path in paths:
        checksum.update(path.read_bytes())
    return checksum.hexdigest()


def capture(driver, ocr, folder, config):
    expected = reference(PREFIX, compact.CASES)
    wide_record = reference(WIDE, wide.CASES)
    wide_wrong, = (point for point in wide_record["trace"] if point["id"] == "wrong-password-reselected")
    if not wide_wrong["paint"]["password"]["selected"]:
        raise ProtocolError("Expected the independently observed wide original rejection")
    source = read_json(compact.CASES)["cases"][0]["input"]
    if sha256((driver.executable.parent / "scenarios" / source["scenario"]).read_bytes()).hexdigest() != source["scenario_sha256"]:
        raise ProtocolError("Unsupported original shipped Dogpile scenario fingerprint")
    display = subprocess.check_output(["xrandr", "--current"], env=driver.env, text=True, timeout=10).splitlines()[0]
    if "current 800 x 600, maximum 800 x 600" not in display:
        raise ProtocolError(f"Expected a physical Classic 800×600 display, got {display}")
    password = secrets.token_hex(MASK_LENGTH // 2)
    wrong = ("0" if password[0] != "0" else "1") + password[1:]
    target = driver.executable.parent / "saves" / FILENAME
    if target.exists():
        raise ProtocolError("Private Classic fixture save already exists")
    compact.small.start(driver)
    handoff, prefix_ids = frozen_prefix(driver, ocr, folder, expected)
    baseline = next(point["world"] for point in expected["trace"] if point["id"] == "hive-map-ready")
    trace = []

    def guard(stage):
        _, state = compact.world_readback(driver)
        if state != baseline:
            raise ProtocolError(f"Original world changed through the Hive password route at {stage}")

    def observe(stage, reader, *args, world=True, focus=False):
        locations = settle(driver, ocr, folder, stage, reader, *args)
        if focus:
            measure_focus(driver, ocr, folder / f"{stage}-caret.png", locations)
        trace.append({"id": stage, "locations": locations})
        if world:
            guard(stage)
            trace[-1]["world_reference"] = "hive-map-ready"
        return locations

    guard("covered-hive")
    type_fixture(driver, password)
    draft = observe("setup-draft", password_form, "setup", "masked", focus=True)
    click(driver, draft, "ok")
    observe("verify-empty", password_form, "verify", "empty", focus=True)
    type_fixture(driver, wrong)
    bad = observe("verify-wrong", password_form, "verify", "masked", focus=True)
    click(driver, bad, "ok")
    observe("setup-reselected", password_form, "setup", "selected", focus=True)
    type_fixture(driver, password)
    draft = observe("setup-retyped", password_form, "setup", "masked", focus=True)
    click(driver, draft, "ok")
    observe("verify-reopened", password_form, "verify", "empty", focus=True)
    type_fixture(driver, password)
    verify = observe("verify-matching", password_form, "verify", "masked", focus=True)
    click(driver, verify, "ok")

    vendetta = observe("hive-vendetta-and-guide", compact.guides, True, True)
    click(driver, vendetta, "vendetta-ok")
    guide = observe("hive-probe-guide", compact.guides, True)
    click(driver, guide, "close")
    active = observe("hive-map-ready", compact.active, False)
    trace[-1]["world"] = baseline
    del trace[-1]["world_reference"]

    key(driver, "ctrl+s")
    save = observe("save-root", save_picker, "root")
    saves, = (entry["id"] for entry in save["elements"]
              if entry["role"] == "option" and entry["label"] == "SAVES")
    click(driver, save, saves, double=True)
    observe("save-folder", save_picker, "folder")
    type_fixture(driver, FILENAME)
    named = observe("save-named", save_picker, "named")
    sender = driver.process
    click(driver, named, "ok")
    status = sender.wait(timeout=35)
    if status != 1 or not target.is_file() or not target.stat().st_size:
        raise ProtocolError("Original Classic Hotseat did not save and exit as observed")
    private_bytes = sha256(target.read_bytes()).digest()
    shutil.copyfile(target, folder / FILENAME)
    compact.small.start(driver)
    if driver.process.pid == sender.pid:
        raise ProtocolError("Original Classic receiver did not start as a fresh process")
    title = observe("restart-title", compact.title, "main", world=False)
    menu_click(driver, title, "MULTIPLAYER")
    prompt = observe("restart-transport", compact.transport, False, world=False)
    click(driver, prompt, "transport-4")
    prompt = observe("restart-hotseat", compact.transport, True, world=False)
    click(driver, prompt, "ok")
    menu = observe("restart-session", compact.title, "session", world=False)
    menu_click(driver, menu, "LOAD MULTIPLAYER GAME")
    load = observe("load-selected", load_ui.read_selector, world=False)
    click(driver, load, "ok")
    observe("protected-empty", password_form, "protected", "empty", focus=True)

    type_fixture(driver, wrong)
    challenge = observe("protected-wrong", password_form, "protected", "masked", focus=True)
    click(driver, challenge, "ok")
    observe("protected-reselected", password_form, "protected", "selected", focus=True)
    type_fixture(driver, password)
    response = observe("protected-retyped", password_form, "protected", "masked", focus=True)
    click(driver, response, "ok")
    loaded = observe("authenticated-hive", compact.active, False)
    if active != loaded:
        raise ProtocolError("Original authentication restored a different painted Hive map")
    if private_bytes != sha256(target.read_bytes()).digest():
        raise ProtocolError("Original compact save bytes changed during the private reload")
    return {
        "space": compact.spatial.VIEWPORT_SPACE,
        "size": config["viewport"],
        "prefix": {"checkpoints": prefix_ids, "observation_sha256": sha256(PREFIX.read_bytes()).hexdigest()},
        "wide": {"checkpoint": wide_wrong["id"], "observation_sha256": sha256(WIDE.read_bytes()).hexdigest()},
        "save_receipt": {"filename": FILENAME, "fresh_process": True, "original_exit_status": status,
                         "file_preserved_on_load": True},
        "scenario_sha256": source["scenario_sha256"],
        "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Classic password case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-hotseat-password-800-", dir=args.artifacts))
    with ExitStack() as close:
        ocr = compact.MenuVision()
        close.callback(ocr.close)
        driver = compact.small.classic_800(args.assets, args.wine, folder)
        close.callback(driver.close)
        output = capture(driver, ocr, folder, case["input"])
        (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
        metadata = dict(driver.metadata, contract=case["algorithm"], adapter_sha256=observation_fingerprint(),
                        ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
