#!/usr/bin/env python3
"""Observe no-input Classic Workshop preview paint in the original at 800×600."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import classic_workshop_compact_stock_commit_original as stock

CASES = Path(__file__).with_name("cases") / "classic-workshop-preview-locations.json"
paint = stock.paint
# The five extra shades occur on the same observed orbit strokes in both views.
ORBIT_SHADES = {(27, 33, 31), (13, 18, 15), (4, 4, 4), (16, 35, 20), (18, 40, 31)}
BACKGROUND = paint.FILL | paint.FRAME | paint.PREVIEW_ORBIT | ORBIT_SHADES
ANCHORS = ("draft-name", "draft-quote", "preview-stats", "weapon-title-0", "status", "roster-5-name")


def collect_frames(driver, grab, search, anchors, pause, duration):
    frames = []
    anchor_pixels = None
    previous = None
    polls = 0
    start = time.monotonic()
    while time.monotonic() - start < duration:
        elapsed = time.monotonic() - start
        image = grab(xdisplay=driver.env["DISPLAY"])
        if image.size != stock.city.viewport.SIZE:
            raise ProtocolError(f"Original Workshop grab has unexpected viewport {image.size}")
        paint_signature = tuple(image.crop(box).tobytes() for box in anchors)
        if anchor_pixels is None:
            anchor_pixels = paint_signature
        if paint_signature != anchor_pixels:
            raise ProtocolError("Original Workshop draft text or status changed during a no-input window")
        cropped = image.crop(search)
        signature = sha256(cropped.tobytes()).digest()
        if signature != previous:
            frames.append((round(elapsed * 1000), cropped))
        previous = signature
        polls += 1
        time.sleep(pause)
    return polls, frames


def measure_pose(image, search):
    mask = image.convert("L")
    mask.putdata([0 if pixel in BACKGROUND else 255 for pixel in image.getdata()])
    bounds = mask.getbbox()
    if bounds is None or any(edge == limit for edge, limit in zip(bounds, (0, 0, *image.size), strict=True)):
        raise ProtocolError("Original Workshop preview paint is absent or reaches the foreground search boundary")
    viewport = [edge + search[index % 2] for index, edge in enumerate(bounds)]
    return sha256(mask.tobytes()).hexdigest(), viewport


def observe_motion(driver, grab, folder, spec, step, location):
    timing = step["sampling"]
    search = spec["foreground_search"]
    elements = {item["id"]: item for item in location["elements"]}
    orbit = elements["preview-orbit"]["bounds"]
    center = [(orbit[0] + orbit[2]) // 2, (orbit[1] + orbit[3]) // 2]
    anchors = [elements[key]["bounds"] for key in ANCHORS]
    duration = timing["window_ms"] / 1000
    time.sleep(timing["quiet_before_ms"] / 1000)
    polls, frames = collect_frames(driver, grab, search, anchors, spec["poll_pause_ms"] / 1000, duration)

    folder.mkdir()
    measured = []
    for index, (elapsed, frame) in enumerate(frames):
        name = f"{index:04d}.png"
        frame.save(folder / name)
        signature, bounds = measure_pose(frame, search)
        measured.append({"elapsed_ms": elapsed, "silhouette_sha256": signature,
                         "raw_frame": name, "bounds": bounds})
    (folder / "private-motion.json").write_text(json.dumps({"polls": polls, "changes": measured}, indent=2) + "\n")

    if polls < spec["minimum_polls_per_second"] * duration:
        raise ProtocolError(f"Original Workshop motion window was undersampled at {polls} polls")
    if not measured:
        raise ProtocolError("Original Workshop motion window produced no frames")
    all_boxes = [item["bounds"] for item in measured]
    if any(not (orbit[0] <= left <= center[0] < right <= orbit[2]
                and orbit[1] <= top <= center[1] < bottom <= orbit[3])
           for left, top, right, bottom in all_boxes):
        raise ProtocolError("Original Workshop preview foreground no longer covers the measured orbit center")

    motion = {"window_ms": timing["window_ms"], "quiet_before_ms": timing["quiet_before_ms"],
              "all_sampled_bounds_cover_orbit_center": True, "orbit_center_viewport_point": center}
    if "require_static_tail_ms" in timing:
        tail = timing["require_static_tail_ms"]
        tail_start = timing["window_ms"] - tail
        if any(item["elapsed_ms"] >= tail_start for item in measured[1:]):
            raise ProtocolError(f"Original Workshop preview changed during its last {tail} ms at {step['id']}")
        motion["stationary_tail_ms"] = tail
    if "witness_bounds" in timing:
        wanted = timing["witness_bounds"]
        observed = []
        for item in measured:
            if item["bounds"] == wanted[len(observed)]:
                observed.append(item["bounds"])
                if len(observed) == len(wanted):
                    break
        if len(observed) != len(wanted):
            raise ProtocolError(f"Original Workshop preview did not show the ordered whole-pose bounds at {step['id']}")
        recipe = location["draft"]["name"]
        motion["elements"] = [
            paint.paint.element(f"observed-preview-pose-{index}", "image", f"{recipe} preview pose {index}",
                                bounds, "sampled-painted-foreground", "preview")
            for index, bounds in enumerate(observed, 1)
        ]
    return motion


def capture(args, folder, spec):
    from PIL import ImageGrab

    source_folder, target_folder = folder / "source", folder / "target"
    source_folder.mkdir()
    target_folder.mkdir()
    city = stock.city
    with ExitStack() as stack:
        ocr = paint.vision.MenuVision()
        stack.callback(ocr.close)
        source, origin, launch_count, source_meta = city.source_save.source_capture(args, ocr, source_folder, spec)
        fingerprint = sha256(source.read_bytes()).digest()
        expected = origin[-1]["world"]
        driver = city.viewport.classic_800(args.assets, args.wine, target_folder)
        stack.callback(driver.close)
        copy, prefix = stock.load_copy(driver, ocr, target_folder, source)
        trace = []
        for step in spec["steps"]:
            identity, action = step["id"], step["action"]
            if "target" in step:
                left, top, right, bottom = stock.clicked_element(trace[-1]["locations"], step["target"])
                x, y = action
                if not (left <= x < right and top <= y < bottom):
                    raise ProtocolError(f"Original preview input lies outside its measured control at {identity}")
            city.saved.press(driver, [action], stock.original_map.FILE)
            if "park_pointer" in step:
                paint.action(driver, ["move", *step["park_pointer"]])
            locations = stock.layout.settle(driver, ocr, target_folder / f"{identity}.png",
                                            lambda image: stock.read_view(image, ocr, step))
            world = city.saved.scenario.state(driver)
            if world != expected:
                raise ProtocolError(f"Original Classic preview path changed its native world at {identity}")
            result = {"id": identity, "locations": locations, "world": world}
            if "sampling" in step:
                result["motion"] = observe_motion(driver, ImageGrab.grab, target_folder / f"{identity}-samples",
                                                  spec, step, locations)
                after = stock.layout.settle(driver, ocr, target_folder / f"{identity}-after.png",
                                            lambda image: stock.read_view(image, ocr, step))
                if after != locations or city.saved.scenario.state(driver) != world:
                    raise ProtocolError(f"Original Classic preview changed its painted draft or native world at {identity}")
            trace.append(result)
        if any(sha256(path.read_bytes()).digest() != fingerprint for path in (source, copy)):
            raise ProtocolError("Original Classic preview path changed its private source save or load copy")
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
        raise ProtocolError("Expected the declared Classic Workshop preview coordinates case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-workshop-preview-800-", dir=args.artifacts))
    print(f"Private original Classic Workshop preview samples: {folder}", file=sys.stderr, flush=True)
    dependencies = (stock, stock.city, stock.layout, stock.original_map, stock.city.viewport,
                    stock.city.viewport.classic, stock.city.source_save, stock.city.saved,
                    stock.city.saved.scenario, stock.stock_apply, paint, paint.spatial, paint.vision)
    inputs = (Path(__file__), CASES, stock.CASES, stock.city.source_save.SOURCE_SAVE,
              *(Path(module.__file__) for module in dependencies))
    fingerprint = sha256(b"".join(path.read_bytes() for path in inputs)).hexdigest()
    metadata, result = capture(args, folder, case["input"])
    write_response(dict(metadata, contract=case["algorithm"], adapter_sha256=fingerprint),
                   [{"id": case["id"], "status": "ok", "output": result}])


if __name__ == "__main__":
    main()
