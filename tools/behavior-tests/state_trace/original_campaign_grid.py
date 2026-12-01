"""List native tile locations from a verified owner-only original campaign.

From tools/behavior-tests:
  python3 -m state_trace.original_campaign_grid --root /owner/capture --checkpoint MY2253 --xy 19 67
  python3 -m state_trace.original_campaign_grid --root /owner/capture --through 2341 --summary

Default output is JSONL, one row per native tile in every settled year. The verifier
hashes the original Save Game receipts in scope. No frames are opened.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE
from state_trace.original_campaign_verify import TURN_FILE, read, require, verify


# The packed row schema emitted by world_locations_original.tiles_at_checkpoint.
# This offline reader deliberately does not import the original runtime adapter.
TILE_COLUMNS = [
    "address_offset_bytes", "x", "y", "climate", "contour", "region", "visibility_mask",
    "territory_owner_slot", "occupant_slot", "items", "landmarks",
]
SIZE = (40, 80)
HALF_WIDTH = 20
STRIDE = 44
SPACE = "original-map-tile"


def owner_path(path, *, directory=False, private=False):
    info = path.lstat()
    right_kind = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    require(right_kind and info.st_uid == os.geteuid() and (not private or not info.st_mode & 0o077),
            f"Expected an owner-controlled {'directory' if directory else 'file'}: {path.name}")
    return info


def signature(path):
    info = owner_path(path)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def verify_scope(root, through=None):
    campaign, saves = root / "campaign", root / "saves"
    for folder in (root, campaign, saves):
        owner_path(folder, directory=True, private=True)
    session_path = campaign / "session.private.json"
    initial = {session_path: signature(session_path)}
    session = read(session_path)
    require(all(session.get(key) == value for key, value in CAMPAIGN_PROVENANCE.items())
            and hashlib.sha256(ORIGINAL_SOURCE.read_bytes()).hexdigest() == CAMPAIGN_PROVENANCE["source_sha256"]
            and session.get("kind") == "original-executable",
            "Original campaign session or recorder fingerprint differs")

    paths = {}
    for path in campaign.iterdir():
        match = TURN_FILE.fullmatch(path.name)
        if match and (through is None or int(match[1]) <= through):
            paths[int(match[1])] = path
            initial[path] = signature(path)
    require(paths, "Original campaign has no settled checkpoints")
    limit = max(paths) if through is None else through
    # Guard the verifier's input paths before it opens any Save Game bytes.
    for year in sorted(paths):
        completed = year - 2101
        if completed >= 0 and completed % 10 == 0:
            receipt = campaign / f"save-{completed:03d}.private.json"
            initial[receipt] = signature(receipt)
            saved = Path(read(receipt)["path"])
            require(saved.is_absolute() and saved.parent.resolve() == saves.resolve()
                    and saved.suffix.casefold() == ".sav",
                    f"Save receipt at MY{year} does not name a local Save Game")
            owner_path(saved, private=True)
            initial[saved] = signature(saved)
    checked = verify(campaign, saves, limit)
    require(checked["years"] == sorted(paths), "Original campaign scope changed during verification")
    for path, before in initial.items():
        require(signature(path) == before, f"Original input changed during verification: {path.name}")
    return [(year, paths[year], initial[paths[year]]) for year in checked["years"]]


def native_tiles(entry):
    """Validate packed coordinates and return only the allowed observed fields."""
    state = entry["state"]
    grid = state["world_tiles"]
    require(state["native"]["map"] == {"width": SIZE[0], "height": SIZE[1]}
            and grid["tile_columns"] == TILE_COLUMNS and grid["tile_record_bytes"] == STRIDE
            and grid["native_half_width"] == HALF_WIDTH
            and grid["native_tile_count"] == SIZE[0] * SIZE[1] // 2
            and len(grid["tiles"]) == grid["native_tile_count"], "Original native tile columns or dimensions differ")
    for index, row in enumerate(grid["tiles"]):
        y, column = divmod(index, HALF_WIDTH)
        require(isinstance(row, list) and len(row) == len(TILE_COLUMNS) and all(type(value) is int for value in row)
                and row[:3] == [index * STRIDE, 2 * column + y % 2, y]
                and 0 <= row[6] <= 255 and -128 <= row[7] <= 127,
                f"Invalid native tile row at /state/world_tiles/tiles/{index}")
        yield index, row[1], row[2], row[6], row[7]


def scoped_tiles(root, through=None, checkpoint=None, xy=None):
    require(through is None or checkpoint is None, "Use --through or --checkpoint, not both")
    if xy is not None:
        x, y = xy
        require(0 <= x < SIZE[0] and 0 <= y < SIZE[1] and x % 2 == y % 2,
                "Requested coordinates are outside the native staggered 40×80 grid")
    scope = verify_scope(root, checkpoint if checkpoint is not None else through)
    selected = []
    for year, path, verified_signature in scope:
        entry = read(path)
        require(signature(path) == verified_signature, f"Original checkpoint changed before export: {path.name}")
        emit = checkpoint is None or checkpoint == year
        tiles = []
        for tile in native_tiles(entry):
            if emit and (xy is None or tuple(tile[1:3]) == tuple(xy)):
                tiles.append(tile)
        if emit:
            selected.append((year, path.name, tiles))
    return scope, selected


def location_rows(selected):
    for year, name, tiles in selected:
        for index, x, y, visibility, owner in tiles:
            yield {
                "source": f"campaign/{name}", "pointer": f"/state/world_tiles/tiles/{index}",
                "edition": "alien-crossfire", "executable_sha256": CAMPAIGN_PROVENANCE["executable_sha256"],
                "observation_mode": "one-consecutive-original-campaign", "checkpoint": f"MY{year}",
                "year": year, "native_turn": year - 2100, "kind": "point", "space": SPACE,
                "label": f"Tile ({x},{y})", "point": [x, y], "fields": [1, 2],
                "visibility_mask": visibility, "territory_owner_slot": owner,
            }


def native_year(value):
    match = re.fullmatch(r"(?:MY)?(\d{4})", value, re.IGNORECASE)
    if not match or int(match[1]) < 2101:
        raise argparse.ArgumentTypeError("Use an original year from MY2101 onward")
    return int(match[1])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True, help="owner-only root containing campaign and saves")
    span = parser.add_mutually_exclusive_group()
    span.add_argument("--through", type=native_year, help="last native year inclusive")
    span.add_argument("--checkpoint", type=native_year, help="emit one native year after checking the prefix")
    parser.add_argument("--xy", type=int, nargs=2, metavar=("X", "Y"), help="emit one staggered map position per year")
    parser.add_argument("--summary", action="store_true", help="print counts instead of tile rows")
    args = parser.parse_args(argv)
    try:
        scope, selected = scoped_tiles(args.root, args.through, args.checkpoint, args.xy)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as failure:
        parser.exit(1, f"Original private grid rejected: {failure}\n")
    if args.summary:
        print(json.dumps({"space": SPACE, "verified_first_year": scope[0][0], "verified_last_year": scope[-1][0],
                          "emitted_year_count": len(selected), "tile_rows": sum(len(tiles) for _, _, tiles in selected)}))
    else:
        for row in location_rows(selected):
            print(json.dumps(row, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
