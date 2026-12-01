"""Pack or validate an append-only continuation of the accepted original T280 campaign."""

import argparse
import json
import os
from pathlib import Path

from protocol import canonical
from state_trace.original_campaign_extract import SHA256, extract, require_settled_hud, validate, world_hash
from state_trace.original_campaign_verify import read, require


BASE = Path(__file__).with_name("original-campaign-observations") / "citizen-gaian-farm-turn-280.json"
BASE_TURN = 280
BASE_SHA256 = "20de042c37659c64308c31ba477256297474cc901aa280e9ea904dbba390459b"
MODE = "one-consecutive-original-campaign-tail"
LIST_FIELDS = ("settled_turns", "save_receipts", "human_measured_geometry", "human_native_checkpoints")
REGISTRIES = "prototype_registries_by_sha256"
TAIL_FIELDS = {"schema_version", "observation_mode", "base", "completed_turns", "hud_receipt_sha256",
               *LIST_FIELDS, REGISTRIES}


def checked_base(base):
    require(base["completed_turns"] == BASE_TURN and world_hash(base) == BASE_SHA256,
            "Base must be the exact accepted T280 normalized campaign")
    validate(base)
    return {"completed_turns": BASE_TURN, "canonical_sha256": BASE_SHA256}


def measured_hud(turn, viewport):
    year = turn["year"]
    require("settled_hud" in turn and isinstance(turn["settled_hud"], list)
            and all(isinstance(item, dict) and {"id", "bounds", "painted_label", "agrees_with_expected"} <= item.keys()
                    for item in turn["settled_hud"]), f"Missing or incomplete measured HUD at MY{year}")
    require_settled_hud(turn, viewport)
    for item in turn["settled_hud"]:
        require(item["bounds"] is not None and isinstance(item["painted_label"], str) and item["painted_label"].strip(),
                f"Missing measured HUD glyph or bounds for {item['id']} at MY{year}")


def session_identity(provenance):
    return {key: value for key, value in provenance.items() if key != "hud_receipt_sha256"}


def appended_list(base, expanded, field):
    earlier = base[field]
    require(canonical(expanded[field][:len(earlier)]) == canonical(earlier),
            f"Original T0–T280 prefix changed in {field}")
    return expanded[field][len(earlier):]


def build_tail(base, expanded):
    anchor = checked_base(base)
    require(expanded["completed_turns"] > BASE_TURN, "Original continuation must reach at least T281")
    require(canonical(session_identity(expanded["provenance"])) == canonical(session_identity(base["provenance"]))
            and canonical(expanded["map_dimensions"]) == canonical(base["map_dimensions"]),
            "Original continuation session, source or map differs from T280")
    additions = {field: appended_list(base, expanded, field) for field in LIST_FIELDS}
    for key, registry in base[REGISTRIES].items():
        require(key in expanded[REGISTRIES] and canonical(expanded[REGISTRIES][key]) == canonical(registry),
                f"Original T280 prototype registry changed: {key}")
    tail = {
        "schema_version": 1, "observation_mode": MODE, "base": anchor,
        "completed_turns": expanded["completed_turns"],
        "hud_receipt_sha256": expanded["provenance"]["hud_receipt_sha256"],
        **additions,
        REGISTRIES: {key: value for key, value in expanded[REGISTRIES].items() if key not in base[REGISTRIES]},
    }
    joined = materialize(base, tail)
    require(canonical(joined) == canonical(expanded),
            "Original tail round trip differs from the expanded normalized campaign")
    return tail


def materialize(base, tail):
    anchor = checked_base(base)
    require(set(tail) == TAIL_FIELDS and type(tail["schema_version"]) is int and tail["schema_version"] == 1
            and tail["observation_mode"] == MODE and canonical(tail["base"]) == canonical(anchor),
            "Invalid original campaign tail schema or T280 anchor")
    complete = tail["completed_turns"]
    require(type(complete) is int and complete > BASE_TURN, "Original tail must end after T280")
    turns = tail["settled_turns"]
    require([turn["completed_turns"] for turn in turns] == list(range(BASE_TURN + 1, complete + 1)),
            "Original tail turn sequence must begin at T281 and remain contiguous")
    require([receipt["completed_turns"] for receipt in tail["save_receipts"]]
            == list(range(BASE_TURN + 10, complete + 1, 10)), "Original tail is missing or duplicates a Save Game milestone")
    for turn in turns:
        measured_hud(turn, base["provenance"]["viewport"])
    registries = tail[REGISTRIES]
    require(not (base[REGISTRIES].keys() & registries.keys())
            and registries.keys() == {turn["prototype_registry_sha256"] for turn in turns} - base[REGISTRIES].keys(),
            "Original tail prototype registries are duplicate, incomplete or unreferenced")
    for field in ("human_measured_geometry", "human_native_checkpoints"):
        checkpoints = [row["checkpoint"] for row in base[field] + tail[field]]
        require(len(checkpoints) == len(set(checkpoints)), f"Original tail duplicates a {field} checkpoint")
    require(all(BASE_TURN + 1 < row["native_turn"] <= complete + 1 for row in tail["human_native_checkpoints"]),
            "Original tail manual native checkpoint is outside the appended interval")
    expanded = dict(base, completed_turns=complete,
                    provenance=dict(base["provenance"], hud_receipt_sha256=tail["hud_receipt_sha256"]))
    expanded.update({field: base[field] + tail[field] for field in LIST_FIELDS})
    expanded[REGISTRIES] = base[REGISTRIES] | registries
    validate(expanded)
    return expanded


def require_sources(campaign, saves, through, viewport):
    require(through > 2101 + BASE_TURN, "Original continuation must reach at least MY2382 (T281)")
    for directory in (campaign, saves):
        require(directory.is_dir() and directory.stat().st_uid == os.geteuid()
                and not directory.stat().st_mode & 0o077, "Original source requires owner-only campaign and saves directories")
    for name in ("session.private.json", "actions.private.jsonl", f"hud-through-{through}.private.json"):
        require((campaign / name).is_file(), f"Missing original source receipt: {name}")
    hud = read(campaign / f"hud-through-{through}.private.json")
    require(hud.get("through") == through and hud.get("size") == viewport
            and hud.get("space") == "viewport-pixels-top-left", "Original HUD receipt scope differs")
    frames = hud.get("frames")
    require(isinstance(frames, list) and all(isinstance(frame, dict) and type(frame.get("year")) is int
                                             for frame in frames), "Original HUD receipt lacks a valid settled frame list")
    by_year = {frame["year"]: frame for frame in frames}
    require(len(by_year) == len(frames) and all(2101 <= year <= through for year in by_year),
            "Original HUD receipt contains duplicate or out-of-scope years")
    for year in range(2101, through + 1):
        for name in (f"my{year}.private.json", f"my{year}-map.png"):
            require((campaign / name).is_file(), f"Missing original source: {name}")
        require(year in by_year, f"Missing original measured HUD frame receipt at MY{year}")
        frame = by_year[year]
        digest = frame.get("sha256")
        require(frame.get("source") == f"my{year}-map.png" and isinstance(digest, str) and SHA256.fullmatch(digest),
                f"Missing or mismatched original HUD frame source or digest at MY{year}")
        measured_hud({"year": year, "settled_hud": frame.get("elements")}, viewport)
        completed = year - 2101
        if completed % 10 == 0:
            name = f"save-{completed:03d}.private.json"
            require((campaign / name).is_file(), f"Missing original Save Game receipt: {name}")


def produce(base, campaign, saves, through):
    checked_base(base)
    require_sources(campaign, saves, through, base["provenance"]["viewport"])
    return build_tail(base, extract(campaign, saves, through))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=BASE, help="exact accepted T280 archive")
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("extract", help="use the owner's sealed source and HUD receipts offline")
    capture.add_argument("--campaign", type=Path, required=True)
    capture.add_argument("--saves", type=Path, required=True)
    capture.add_argument("--through", type=int, required=True, help="last native year inclusive, e.g. 2571 for T470")
    capture.add_argument("--out", type=Path, required=True)
    pack = commands.add_parser("pack", help="pack an existing full normalized continuation")
    pack.add_argument("expanded", type=Path)
    pack.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("validate", help="validate a tail against the exact T280 base")
    check.add_argument("tail", type=Path)
    args = parser.parse_args(argv)
    try:
        base = read(args.base)
        if args.command == "validate":
            tail = read(args.tail)
            materialize(base, tail)
        else:
            tail = (produce(base, args.campaign, args.saves, args.through)
                    if args.command == "extract" else build_tail(base, read(args.expanded)))
            # Do not silently overwrite an accepted observation.
            with args.out.open("x", encoding="utf-8") as file:
                file.write(json.dumps(tail, indent=2) + "\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Original campaign tail rejected: {error}\n")
    print(f"Validated original tail T281–T{tail['completed_turns']} ({len(tail['settled_turns'])} settlements)")


if __name__ == "__main__":
    main()
