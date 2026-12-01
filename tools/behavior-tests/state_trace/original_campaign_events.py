"""Look up observed changes between consecutive private original campaign receipts.

From tools/behavior-tests:
  python3 -B -m state_trace.original_campaign_events --root /owner/capture --checkpoint MY2445
  python3 -B -m state_trace.original_campaign_events --root /owner/capture --through MY2461 --summary
  python3 -B -m state_trace.original_campaign_events --root /owner/capture --event raw-design-slot-change
  python3 -B -m state_trace.original_campaign_events --root /owner/capture --event faction-research-progress-changed

MY2101 supplies the baseline. Events report what differs at settlement.
They do not assign an action, cause, or individual identity to a native slot.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

from state_trace.original_campaign_grid import (
    CAMPAIGN_PROVENANCE, SPACE, native_tiles, native_year, require, signature, verify_scope,
)
from state_trace.original_campaign_verify import read


ACTOR_EVENT = "raw-actor-slot-change"
DESIGN_EVENT = "raw-design-slot-change"
RESEARCH_PROGRESS_EVENT = "faction-research-progress-changed"
EVENTS = (
    "city-first-seen", "city-reappeared", "city-absent", "city-owner-changed",
    "city-project-changed", "city-waiting-changed", "faction-research-ownership-changed",
    "faction-research-target-changed", "faction-alive-changed", ACTOR_EVENT, DESIGN_EVENT, RESEARCH_PROGRESS_EVENT,
)
BASES = ("state", "native", "bases")
UNITS = ("state", "native", "units")
PLAYERS = ("state", "native", "players")
QUEUES = ("state", "queues")
DESIGNS = ("state", "prototype_registry")
DESIGN_BLOCK_SIZE = 64
DESIGN_SLOT_COUNT = DESIGN_BLOCK_SIZE * 8
DESIGN_RECIPE_FIELDS = {"chassis", "weapon", "armor", "reactor", "capacity", "cost", "abilities"}
DESIGN_STATUS_FIELDS = {"obsolete", "flags", "prototyped"}


def snapshot(source, path, value):
    return {"source": source, "pointer": "/" + "/".join(map(str, path)), "value": value}


def indexed(rows, key):
    result = {key(row): (index, row) for index, row in enumerate(rows)}
    require(len(result) == len(rows), "Original event input has duplicate snapshot keys")
    return result


def event(kind, year, before, after, **fields):
    return {
        "event": kind, "edition": "alien-crossfire", "executable_sha256": CAMPAIGN_PROVENANCE["executable_sha256"],
        "observation_mode": "one-consecutive-original-campaign", "checkpoint": f"MY{year}", "year": year,
        "native_turn": year - 2100, "source": after["source"], "pointer": after["pointer"],
        "before": before, "after": after, **fields,
    }


def actor_snapshot(source, path, indexed_row, fields):
    if indexed_row is None:
        # The pointer identifies the complete observed collection where the
        # key is absent. A null value describes the lookup, not a JSON null.
        return snapshot(source, path, None)
    index, row = indexed_row
    return snapshot(source, (*path, index), {field: row[field] for field in fields})


def field_snapshot(source, path, indexed_row, field):
    index, row = indexed_row
    return snapshot(source, (*path, index, field), row[field])


def city_changes(before, after, sources, year, seen):
    names = ("runtime_id", "owner", "x", "y")
    for tile in sorted(before.keys() | after.keys()):
        old, new = before.get(tile), after.get(tile)
        if old is None:
            kind = "city-reappeared" if tile in seen else "city-first-seen"
        elif new is None:
            kind = "city-absent"
        elif old[1]["owner"] != new[1]["owner"]:
            kind = "city-owner-changed"
        else:
            continue
        yield event(kind, year, actor_snapshot(sources[0], BASES, old, names),
                    actor_snapshot(sources[1], BASES, new, names), space=SPACE, tile=list(tile))


def design_registry(state, source):
    rows = state.get("prototype_registry")
    require(isinstance(rows, list), f"Missing or invalid original prototype_registry: {source}")
    require(all(isinstance(row, dict) and type(row.get("slot")) is int
                and 0 <= row["slot"] < DESIGN_SLOT_COUNT for row in rows),
            f"Invalid original prototype_registry slot: {source}")
    return indexed(rows, lambda row: row["slot"])


def design_snapshot(source, indexed_row):
    if indexed_row is None:
        # Absence points to the observed collection, not an imaginary slot row.
        return snapshot(source, DESIGNS, None)
    index, row = indexed_row
    return snapshot(source, (*DESIGNS, index), row)


def design_changes(old, new, sources, year):
    before, after = (design_registry(state, source) for state, source in zip((old, new), sources, strict=True))
    for slot in sorted(before.keys() | after.keys()):
        prior = design_snapshot(sources[0], before.get(slot))
        current = design_snapshot(sources[1], after.get(slot))
        left, right = prior["value"], current["value"]
        if left == right:
            continue
        old_fields, new_fields = left or {}, right or {}
        fields = sorted(field for field in (old_fields.keys() | new_fields.keys()) - {"slot"}
                        if field not in old_fields or field not in new_fields or old_fields[field] != new_fields[field])
        change = "appeared" if left is None else "disappeared" if right is None else "changed"
        yield event(DESIGN_EVENT, year, prior, current, native_slot=slot, owner_slot=slot // DESIGN_BLOCK_SIZE,
                    identity_scope="raw-slot-observation", change=change, changed_fields=fields,
                    recipe_changed_fields=[field for field in fields if field in DESIGN_RECIPE_FIELDS],
                    status_changed_fields=[field for field in fields if field in DESIGN_STATUS_FIELDS])


def changes(before, after, sources, seen, actor_slots=False, design_slots=False, *, research_progress=False):
    """Compare two settled entries without assigning causes or actor identity."""
    year = after["year"]
    require(before["year"] + 1 == year, "Settled event endpoints must be consecutive")
    old, new = before["state"], after["state"]
    old_native, new_native = old["native"], new["native"]
    city_key = lambda city: (city["x"], city["y"])
    yield from city_changes(indexed(old_native["bases"], city_key), indexed(new_native["bases"], city_key),
                            sources, year, seen)

    old_queues, new_queues = (indexed(state["queues"], lambda queue: tuple(queue["tile"])) for state in (old, new))
    for tile in sorted(old_queues.keys() & new_queues.keys()):
        for field in ("project", "waiting"):
            prior, current = old_queues[tile], new_queues[tile]
            if prior[1][field] != current[1][field]:
                yield event(f"city-{field}-changed", year,
                            field_snapshot(sources[0], QUEUES, prior, field),
                            field_snapshot(sources[1], QUEUES, current, field),
                            space=SPACE, tile=list(tile), owner_before=prior[1]["owner"],
                            owner_after=current[1]["owner"])

    old_factions, new_factions = (indexed(native["players"], lambda row: row["id"])
                                  for native in (old_native, new_native))
    require(old_factions.keys() == new_factions.keys(), "Original faction slots differ between receipts")
    faction_fields = [
        ("owned_tech_ids", "faction-research-ownership-changed"),
        ("research_target", "faction-research-target-changed"),
        ("alive", "faction-alive-changed"),
    ]
    if research_progress:
        faction_fields.append(("research_accumulated", RESEARCH_PROGRESS_EVENT))
    for owner in sorted(old_factions):
        prior, current = old_factions[owner], new_factions[owner]
        for field, event_kind in faction_fields:
            left, right = prior[1][field], current[1][field]
            extra = {}
            if field == "owned_tech_ids":
                added, removed = sorted(set(right) - set(left)), sorted(set(left) - set(right))
                if not added and not removed:
                    continue
                extra = {"added_technology_ids": added, "removed_technology_ids": removed}
            elif left == right:
                continue
            if event_kind == RESEARCH_PROGRESS_EVENT:
                extra = {
                    "is_human": current[1]["is_human"],
                    "target_before": prior[1]["research_target"],
                    "target_after": current[1]["research_target"],
                }
            yield event(event_kind, year, field_snapshot(sources[0], PLAYERS, prior, field),
                        field_snapshot(sources[1], PLAYERS, current, field), owner_slot=owner, **extra)

    if actor_slots:
        old_units, new_units = (indexed(native["units"], lambda row: row["runtime_id"])
                                for native in (old_native, new_native))
        fields = ("runtime_id", "owner", "prototype_id", "x", "y")
        for slot in sorted(old_units.keys() | new_units.keys()):
            prior = actor_snapshot(sources[0], UNITS, old_units.get(slot), fields)
            current = actor_snapshot(sources[1], UNITS, new_units.get(slot), fields)
            if prior["value"] != current["value"]:
                yield event(ACTOR_EVENT, year, prior, current, space=SPACE, native_slot=slot,
                            identity_scope="raw-slot-observation")

    if design_slots:
        yield from design_changes(old, new, sources, year)


def lookup(root, through=None, checkpoint=None, event_types=(), actor_slots=False, design_slots=False):
    require(through is None or checkpoint is None, "Use --through or --checkpoint, not both")
    scope = verify_scope(root, checkpoint if checkpoint is not None else through)
    actor_slots = actor_slots or ACTOR_EVENT in event_types
    design_slots = design_slots or DESIGN_EVENT in event_types
    research_progress = RESEARCH_PROGRESS_EVENT in event_types
    prior, prior_source = None, None
    seen = set()
    rows = []
    for year, path, verified_signature in scope:
        current = read(path)
        require(signature(path) == verified_signature, f"Original checkpoint changed before lookup: {path.name}")
        # Independently validate the exact staggered grid shape used by the
        # position index. Iterate only, keeping no terrain payload.
        for _ in native_tiles(current):
            pass
        source = f"campaign/{path.name}"
        if design_slots:
            design_registry(current["state"], source)
        if prior is not None and (checkpoint is None or year == checkpoint):
            for row in changes(prior, current, (prior_source, source), seen, actor_slots, design_slots,
                               research_progress=research_progress):
                if not event_types or row["event"] in event_types:
                    rows.append(row)
        seen.update((row["x"], row["y"]) for row in current["state"]["native"]["bases"])
        prior, prior_source = current, source
    return scope, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True, help="owner-only root containing campaign and saves")
    span = parser.add_mutually_exclusive_group()
    span.add_argument("--through", type=native_year, help="last native year inclusive")
    span.add_argument("--checkpoint", type=native_year, help="emit changes ending at exactly this native year")
    parser.add_argument("--event", action="append", choices=EVENTS, default=[], help="filter by event type, repeatable")
    parser.add_argument("--include-actor-slots", action="store_true", help="include raw actor slot changes")
    parser.add_argument("--include-design-slots", action="store_true", help="include raw original design slot changes")
    parser.add_argument("--summary", action="store_true", help="print counts instead of event rows")
    args = parser.parse_args(argv)
    try:
        scope, rows = lookup(args.root, args.through, args.checkpoint, args.event, args.include_actor_slots,
                             args.include_design_slots)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as failure:
        parser.exit(1, f"Original private event lookup rejected: {failure}\n")
    if args.summary:
        print(json.dumps({"verified_first_year": scope[0][0], "verified_last_year": scope[-1][0],
                          "checkpoint": args.checkpoint, "events": len(rows),
                          "counts": dict(sorted(Counter(row["event"] for row in rows).items()))}))
    else:
        for row in rows:
            print(json.dumps(row, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
