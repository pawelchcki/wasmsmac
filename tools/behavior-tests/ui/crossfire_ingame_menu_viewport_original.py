#!/usr/bin/env python3
"""Record all original compact in-game menu cascades without activating child commands."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import original
from ui import crossfire_map_zoom_original as compact
from ui import original_audio_monitor as sink
from ui import spatial
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-ingame-menu-viewport.json"
PREVIOUS = UI / "observations/smacx-gog-2.0-crossfire-map-zoom.json"
LARGE = UI / "observations/smacx-gog-2.0-ingame-menu-locations.json"
CONTRACT = "ui.crossfire_ingame_menu_viewport.v1"
setup, small = compact.setup, compact.small
root_map = compact.compact
HEADINGS = compact.compact_original.HEADERS
CHILD_FILL = compact.menu.CHILD_BACKGROUND
HIGHLIGHT = {(120, 164, 212), (104, 140, 196)}
ROW_FILL = CHILD_FILL | HIGHLIGHT
INK = {"light": setup.MENU_TEXT, "dark": {(0, 0, 0)}, "highlight": {(53, 61, 115)}}
LARGER_LABEL_CORRECTIONS = {
    ("map", 10): "TOGGLE MAP GRID",
    ("action", 19): 'PLACE UNIT "ON ALERT"',
    ("terraform", 12): "FARM+SOLAR+ROAD",
}


def fingerprint():
    digest = sha256(compact.fingerprint().encode())
    for source in (Path(__file__), CASES, PREVIOUS, LARGE):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def root_headers(image, selected):
    rows = []
    for index, label in enumerate(HEADINGS):
        identity = label.lower().replace(" ", "-")
        top = 181 + 18 * index
        area = (4, top, 134, top + 18)
        active = image.getpixel((120, top + 6)) in compact.ACTIVE_HEADER
        ink = compact.menu.HEADER_INK["active" if active else "normal"]
        rows.append({"id": identity, "index": index, "label": label, "selected": active,
                     "bounds": compact.bounds(image, area, compact.menu.HEADER_BACKGROUND),
                     "glyph_bounds": compact.bounds(image, (7, top + 3, 110, top + 16), {ink})})
    if [row["id"] for row in rows if row["selected"]] != ([selected] if selected else []):
        raise VisionError("original compact root heading focus differs")
    return rows


def child_surface(image):
    """Find rows from continuous painted fill near the actual cascade origin."""
    pixels = image.load()
    left = 139
    spans = []
    for y in range(image.height):
        right = left
        while right < image.width and pixels[right, y] in ROW_FILL:
            right += 1
        if right - left >= 80:
            spans.append((y, right))
    if not spans:
        return None
    right = Counter(edge for _, edge in spans).most_common(1)[0][0]
    top = min(y for y, edge in spans if edge == right)
    bottom = top
    while bottom < image.height and pixels[left, bottom] in ROW_FILL:
        bottom += 1
    if any(y >= bottom for y, _ in spans) or (bottom - top) % 14:
        raise VisionError("original compact cascade fill is disconnected or lacks whole rows")
    return [left, top, right, bottom]


def glyph(image, area, colors):
    """Fingerprint only the shape of an observed caption in its own paint palette."""
    box = compact.bounds(image, area, colors)
    x1, y1, x2, y2 = box
    mask = bytes(image.getpixel((x, y)) in colors for y in range(y1, y2) for x in range(x1, x2))
    return box, sha256(mask).hexdigest()


def glyph_regions(image, area, colors, shortcut):
    if shortcut is None:
        return area, None
    left, top, right, bottom = area
    pixels = image.load()
    columns = [x for x in range(left, right) if any(pixels[x, y] in colors for y in range(top, bottom))]
    gap, split = max(((b - a, b) for a, b in zip(columns, columns[1:])), default=(0, 0))
    if gap < 10:
        raise VisionError("original compact row lacks a distinct shortcut column")
    return (left, top, split - gap + 1, bottom), (split, top, right, bottom)


def child_rows(image, surface, transcript, hovered):
    left, top, right, bottom = surface
    if (bottom - top) // 14 != len(transcript):
        raise VisionError("original compact cascade does not paint the transcribed row count")
    rows = []
    for index, text in enumerate(transcript):
        y = top + 14 * index
        row = (left, y, right, y + 14)
        active = image.getpixel((right - 2, y + 7)) in HIGHLIGHT
        face = compact.bounds(image, row, ROW_FILL)
        if text is None:
            rows.append({"index": index, "separator": True, "bounds": face})
            continue
        extra = text.get("shortcut_bleed_rows", 0)
        region = (left + 9, y + 2, right - 2, y + 14 + extra)
        colors = INK["highlight"] if active else None
        if colors is None:
            tones = [tone for tone in ("light", "dark")
                     if root_map.optional_bounds(image, region, INK[tone])]
            if len(tones) != 1:
                raise VisionError(f"original compact command {text['label']} has ambiguous glyph paint")
            tone = tones[0]
            colors = INK[tone]
        else:
            tone = "highlight"
        caption_region, shortcut_region = glyph_regions(image, region, colors, text["shortcut"])
        caption_bounds, caption_sha = glyph(image, caption_region, colors)
        shortcut_bounds = shortcut_sha = None
        if shortcut_region:
            shortcut_bounds, shortcut_sha = glyph(image, shortcut_region, colors)
        if "caption_sha256" in text and (caption_sha, shortcut_sha) != (text["caption_sha256"], text["shortcut_sha256"]):
            raise VisionError(f"original compact command {text['label']} glyph shape differs from the pilot")
        rows.append({"index": index, "label": text["label"], "shortcut": text["shortcut"], "tone": tone,
                     "selected": active, "bounds": face, "glyph_bounds": caption_bounds,
                     "caption_sha256": caption_sha, "shortcut_bounds": shortcut_bounds, "shortcut_sha256": shortcut_sha,
                     "shortcut_overflows_row": bool(shortcut_bounds and shortcut_bounds[3] > row[3])})
    if [row["index"] for row in rows if row.get("selected")] != ([hovered] if hovered is not None else []):
        raise VisionError("original compact child row highlight has not settled")
    return rows


def child_panel(image, identity, surface, text, hovered):
    left, top, right, bottom = surface
    height, width = image.height, image.width
    if top < 1 or bottom >= height:
        raise VisionError("original compact cascade border is outside the viewport")
    # The original body is bordered by one broad painted stroke on either end.
    # Nearby HUD pixels can otherwise extend a palette bounding box.
    pixels = image.load()
    if any(sum(pixels[x, y] in ROW_FILL for x in range(left, right)) < right - left - 4
           for y in (top - 1, bottom)):
        raise VisionError("original compact cascade border strokes have not settled")
    frame = [left, top - 1, right, bottom + 1]
    edges = [edge for edge, value, screen_edge in zip(("left", "top", "right", "bottom"), frame,
                                                      (0, 0, width, height), strict=True) if value == screen_edge]
    rows = child_rows(image, surface, text, hovered)
    return {"heading": identity, "bounds": surface, "frame_bounds": frame, "viewport_edges": edges,
            "row_pitch_pixels": 14, "rows": rows}


def paint(image, vision, step, transcript):
    menu_area = image.crop((4, 181, 133, 345))
    colors = menu_area.getcolors(menu_area.width * menu_area.height)
    has_root = sum(count for count, pixel in colors if pixel in compact.menu.HEADER_BACKGROUND) > 2000
    child = child_surface(image)
    if has_root != step["root"] or bool(child) != ("cascade" in step):
        raise VisionError("original compact parent or child visibility has not settled")
    hud = setup.read_map(image, vision)
    if not has_root:
        return {"hud": hud, "menu": None}
    root = {"bounds": compact.bounds(image, (0, 174, 138, 352), compact.menu.HEADER_BACKGROUND),
            "headers": root_headers(image, step.get("heading")), "cascade": None}
    if child:
        heading = step["cascade"]
        root["cascade"] = child_panel(image, heading, child, transcript[heading], step.get("row"))
    return {"hud": hud, "menu": root}


def choose(driver, step, prior):
    action = step["input"]
    if action == "escape":
        original.base.raw_key(driver, "Escape")
        return {"key": "Escape"}
    if action == "leave":
        point = root_map.NEUTRAL
        root_map.move_pointer(driver, point)
        return {"input_viewport_point": point, "target": "outside-menu", "kind": "move"}
    if action == "menu":
        box = prior["hud"]["menu"]["bounds"]
        target = "menu"
    elif action == "header":
        target = step["heading"]
        row, = [row for row in prior["menu"]["headers"] if row["id"] == target]
        box = row["glyph_bounds"]
    else:
        row = prior["menu"]["cascade"]["rows"][step["row"]]
        target, box = row["label"], row["glyph_bounds"]
    left, top, right, bottom = box
    point = [(left + right) // 2, (top + bottom) // 2]
    if action == "hover":
        root_map.move_pointer(driver, point)
        return {"input_viewport_point": point, "target": target, "kind": "move"}
    driver.click(*point)
    root_map.move_pointer(driver, root_map.NEUTRAL)
    return {"input_viewport_point": point, "target": target, "kind": "click"}


def observe(driver, image, vision, step, world, ids, original_camera, transcript):
    state = root_map.registry.hud.map_state(driver)
    if state["world"] != world:
        raise ProtocolError("original compact menu changed observed world state")
    native = {"mode": state["active_mode"], "unit_runtime_id": state["active_unit_runtime_id"],
              "modal_state": state["modal_state"]}
    if native != {"mode": 1, "unit_runtime_id": 0, "modal_state": int("cascade" in step)}:
        raise VisionError("original compact menu native selection has not settled")
    _, _, _, camera = compact.large_zoom.anchor.native_scene(driver, world, ids.state(world, "core"))
    if camera != original_camera:
        raise ProtocolError("original compact menu unexpectedly moved the camera")
    return {"native_selection": native, "camera": camera, **paint(image, vision, step, transcript)}


def validate_transcript(transcript, large):
    comparison = {}
    for point in large["trace"]:
        child = point["child"]
        if child:
            name, actual = point["id"], transcript[point["id"]]
            labels = [row.get("label") for row in child["rows"]]
            corrected = [LARGER_LABEL_CORRECTIONS.get((name, i), label) for i, label in enumerate(labels)]
            if corrected != [row["label"] if row else None for row in actual]:
                raise ProtocolError(f"original compact caption order differs from the 1024px reference at {name}")
            if any(row and ("caption_sha256" not in row or "shortcut_sha256" not in row) for row in actual):
                raise ProtocolError("original compact transcript requires independently verified glyph shapes")
            comparison[name] = {"bounds": child["bounds"], "row_pitch_pixels": 20, "row_count": len(labels)}
    return comparison


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("original compact menu requires a physical 800×600 X display")
    previous, = read_json(PREVIOUS)["observations"]
    wide, = read_json(LARGE)["observations"]
    baseline = previous["output"]
    original_camera = baseline["trace"][0]["camera"]
    comparison = validate_transcript(spec["transcript"], wide["output"])
    with ExitStack() as close:
        audio = close.enter_context(sink.private_sink(folder))
        driver = small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = audio["PULSE_SERVER"]
        driver.env["PULSE_SINK"] = sink.SINK
        vision = setup.MenuVision()
        close.callback(vision.close)
        display = small.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        small.launch_original(driver, spec["video_mode"])
        setup.start_world(driver, vision, folder, spec["seed"])
        root_map.move_pointer(driver, root_map.NEUTRAL)
        world = original.native(driver)
        treasuries = root_map.energy.read_savings(driver)
        if (world != baseline["world"] or world != wide["output"]["world"]
                or treasuries != baseline["energy_reserves"]):
            raise ProtocolError("original compact menu world differs from its frozen opening")
        trace, ids = [], original.Identity(world)
        for step in spec["steps"]:
            action = choose(driver, step, trace[-1]) if trace else None
            identity = step["id"]
            point = setup.settle(driver, vision, folder / f"{identity}.png",
                                 lambda image: observe(driver, image, vision, step, world, ids, original_camera,
                                                       spec["transcript"]))
            if root_map.energy.read_savings(driver) != treasuries:
                raise ProtocolError(f"original compact menu changed a guarded treasury at {identity}")
            trace.append({"id": identity, "action": action, **point})
        if small.device(driver) != display:
            raise ProtocolError("original display changed during compact menu navigation")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(), ocr_version=vision.version,
                        ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "world": world, "energy_reserves": treasuries,
                      "larger_viewport_reference": {"size": wide["output"]["size"], "space": spatial.VIEWPORT_SPACE,
                                                     "cascade_paints": comparison},
                      "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("expected the declared original compact all-menu case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-ingame-menu-viewport-800-", dir=args.artifacts))
    print(f"Private original compact menu captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("original compact menu recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px in-game menu capture failed: {error}")
