#!/usr/bin/env python3
"""Observe Classic 800×600 Workshop component hover and action tooltips."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_workshop_compact_stock_commit_original as stock
from ui import workshop_tooltips_original as tips

CASES = Path(__file__).with_name("cases") / "classic-workshop-compact-tooltips.json"
paint = stock.paint
city = stock.city


def image_at(ocr, frame):
    with ocr.Image.open(frame) as source:
        image = source.convert("RGB")
    if image.size != city.viewport.SIZE:
        raise ProtocolError(f"Original Classic tooltip viewport changed to {image.size}")
    return image


def controls_by_id(location):
    return {item["id"]: item for item in location["elements"]}


def require_point(bounds, point, identity):
    left, top, right, bottom = bounds
    x, y = point
    if not (left <= x < right and top <= y < bottom):
        raise ProtocolError(f"Actual pointer target is outside the original control at {identity}")


def observe_hover(driver, ocr, directory, baseline, location, step, plan):
    identity, point = step["id"], step["pointer"]
    elements = controls_by_id(location)
    target = elements.get(step.get("target"))
    if target:
        require_point(target["bounds"], point, identity)
    if step.get("click_in_place"):
        if tips.input_position(driver) != point:
            raise ProtocolError("Original pointer moved before in-place Workshop Cancel")
        subprocess.run(["xdotool", "click", "1"], env=driver.env, check=True, timeout=8)
    else:
        tips.move(driver, point)

    marker_ids = ("city-name", "project-name") if step.get("click_in_place") else ("title", "status")
    marker_boxes = [elements[key]["bounds"] for key in marker_ids]
    markers = [baseline.crop(box).tobytes() for box in marker_boxes]
    records = []
    time.sleep(plan["initial_wait_ms"] / 1000)
    for index in range(plan["count"]):
        frame = directory / f"{identity}-{index}.png"
        driver.snapshot(frame)
        image = image_at(ocr, frame)
        if [image.crop(box).tobytes() for box in marker_boxes] != markers:
            raise paint.vision.VisionError(f"Original Classic stable caption changed at {identity}")
        frames = list(tips.tooltip_frames(image, baseline))
        records.append((image, frames))
        if index + 1 < plan["count"]:
            time.sleep(plan["between_samples_ms"] / 1000)
    if tips.input_position(driver) != point:
        raise ProtocolError(f"Original Classic pointer position diverged at {identity}")

    latest, frames = records[-1]
    tooltip = step.get("tooltip")
    observed = []
    if target:
        availability = {"available": target["available"]} if "available" in target else {}
        observed.append(paint.paint.element("hover-target", target["role"], target["label"], target["bounds"],
                                           "baseline-painted-target", source_id=target["id"], **availability))
    if tooltip is None:
        if any(visible for _, visible in records):
            raise paint.vision.VisionError(f"Original Classic unexpected tooltip during {identity}")
    else:
        previous, earlier_frames = records[-2]
        if len(frames) != 1 or frames != earlier_frames:
            raise paint.vision.VisionError(f"Original Classic tooltip frame did not settle at {identity}")
        frame, = frames
        if latest.crop(frame).tobytes() != previous.crop(frame).tobytes():
            raise paint.vision.VisionError(f"Original Classic tooltip glyphs did not settle at {identity}")
        controls = {key: item for key, item in elements.items() if item["role"] in ("option", "button")}
        tip_elements = tips.tooltip_elements(latest, ocr, frame, controls, target["id"])
        if tip_elements[0]["label"] != tooltip:
            raise paint.vision.VisionError(f"Original Classic hovered tooltip read {tip_elements[0]['label']!r}")
        observed.extend(tip_elements)

    if target:
        focus = tips.hover_geometry(latest, baseline, target)
        if focus:
            observed.append(focus)

    if step["baseline"] == "weapon-picker":
        highlighted = [f"weapon-{row}-{column}" for row in range(4) for column in range(5)
                       if latest.getpixel((139 + 108 * column, 20 + 94 * row)) in paint.HIGHLIGHT]
        if highlighted != [target["id"]]:
            raise paint.vision.VisionError(f"Original Classic Weapon hover focus differs at {identity}: {highlighted}")
        bounds = paint.paint.bounds(latest, target["bounds"], paint.HIGHLIGHT)
        observed.append(paint.paint.element("weapon-hover-fill", "selection-highlight", target["label"], bounds,
                                           "painted-hover-fill", "hover-target", highlighted=True))
    elif step.get("click_in_place"):
        chooser = stock.read_view(latest, ocr, {"view": "picker", "focus": 0})
        observed.extend(chooser["elements"])
        if [card["label"] for card in chooser["cards"]] != [card["label"] for card in location["cards"]]:
            raise ProtocolError("Original Classic post-Cancel chooser options changed")
        sampled_chooser = {"selected_index": chooser["selected_index"], "project": chooser["project"],
                           "turns": chooser["turns"]}
    hover = {"samples": plan["count"], "tooltip_visible": bool(frames),
             "stable_markers": list(marker_ids), "baseline_checkpoint": step["baseline"]}
    if step["baseline"] == "weapon-picker":
        hover["highlighted_cell"] = highlighted[0]
    if step.get("click_in_place"):
        hover["chooser"] = sampled_chooser
    return {"pointer_viewport_point": point, "hover": hover,
            "locations": {"space": paint.spatial.VIEWPORT_SPACE, "size": list(latest.size), "elements": observed}}


def capture(args, folder, spec):
    source_folder, target_folder = folder / "source", folder / "target"
    source_folder.mkdir()
    target_folder.mkdir()
    with ExitStack() as stack:
        ocr = paint.vision.MenuVision()
        stack.callback(ocr.close)
        source, origin, launch_count, source_meta = city.source_save.source_capture(args, ocr, source_folder, spec)
        fingerprint = sha256(source.read_bytes()).digest()
        original_world = origin[-1]["world"]
        driver = city.viewport.classic_800(args.assets, args.wine, target_folder)
        stack.callback(driver.close)
        copy, prefix = stock.load_copy(driver, ocr, target_folder, source)
        trace, surfaces = [], {}
        active = None
        for step in spec["steps"]:
            identity = step["id"]
            if "view" in step:
                action = step["action"]
                if "target" in step:
                    require_point(stock.clicked_element(active, step["target"]), action, identity)
                city.saved.press(driver, [action], stock.original_map.FILE)
                if step.get("park"):
                    tips.move(driver, spec["neutral"])
                frame = target_folder / f"{identity}.png"
                locations = stock.layout.settle(driver, ocr, frame,
                                                lambda image: stock.read_view(image, ocr, step))
                active = locations
                surfaces[identity] = (frame, locations)
                result = {"locations": locations}
            else:
                frame, baseline_locations = surfaces[step["baseline"]]
                result = observe_hover(driver, ocr, target_folder, image_at(ocr, frame),
                                       baseline_locations, step, spec["samples"])
                if step.get("click_in_place"):
                    active = baseline_locations
            world = city.saved.scenario.state(driver)
            if world != original_world:
                raise ProtocolError(f"Original Classic hover changed its native source world at {identity}")
            trace.append({"id": identity, **result, "world": world})
        if any(sha256(path.read_bytes()).digest() != fingerprint for path in (source, copy)):
            raise ProtocolError("Original Classic hover changed its private source save or load copy")
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
        source_info = {"case": spec["source_case"], "executable_sha256": source_meta["executable_sha256"],
                       "launch_checkpoints": launch_count, "save_checkpoints": len(origin), "bytes_preserved": True}
        return metadata, {"space": paint.spatial.VIEWPORT_SPACE, "size": list(city.viewport.SIZE),
                          "source": source_info, "prefix": prefix, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True, type=Path)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared Classic compact Workshop tooltip case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-workshop-tooltips-800-", dir=args.artifacts))
    print(f"Private original Classic Workshop tooltip frames: {folder}", file=sys.stderr, flush=True)
    dependencies = (stock, city, stock.layout, stock.original_map, stock.stock_apply, city.viewport,
                    city.viewport.classic, city.source_save, city.saved, city.saved.scenario, paint,
                    paint.spatial, paint.vision, tips)
    inputs = (Path(__file__), CASES, stock.CASES, city.source_save.SOURCE_SAVE,
              *(Path(module.__file__) for module in dependencies))
    fingerprint = sha256(b"".join(path.read_bytes() for path in inputs)).hexdigest()
    metadata, result = capture(args, folder, case["input"])
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
