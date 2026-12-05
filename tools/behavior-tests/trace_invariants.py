#!/usr/bin/env python3
"""Check reference provenance, output schemas and Classic/SMAX shared-input invariants.

Schema comparisons use top-level output keys and wire types. State-trace
checkpoint and domain structures also pass the existing state-trace validators.
Cross-edition comparisons use the entire typed input and output trees. Each
active Classic observation contributes one comparison or one unpaired case.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from typing import NamedTuple

from protocol import ProtocolError, fingerprint
import trace_audit


WIRE_TYPE = {dict: "object", list: "array", str: "string", bool: "boolean",
             int: "integer", float: "float", type(None): "null"}
# These public contracts have observed optional or nullable output fields.
# Report every literal schema variant even when its contract permits it.
SCHEMA_SOURCES = {
    "combat.artillery_strengths.v1": "combat/combat-artillery-contract.md",
    "game.setup_roster_resolution.v1": "state_trace/setup-controls/contract-v1.md",
    "game.state_trace.v1": "state_trace/schema.py",
    "reference.workshop_heavy_transport.v1": "state_trace/design-workshop-heavy-transport.md",
    "ui.classic_dogpile_home_slots.v1": "ui/classic-dogpile-home-slots.md",
    "ui.custom_planet.v1": "ui/README.md",
    "ui.planetary_council_locations.v1": "ui/planetary-council-locations.md",
}
HURRY = "economy.base_hurry.v1"
HURRY_RECORDS = {"classic": "observations/smac-gog-classic-economy.json",
                 "alien-crossfire": "observations/smacx-gog-2.0-economy-hurry.json"}
# classic_smac/edition-diff.md and test_classic_smac_edition_matrix_original.py
# verify 102 full-output differences on raw item -68. This order-independent
# projection binds the sorted (input, Classic output, SMAX output) SHA-256
# triples for those 102 observations, including repeated equivalent inputs.
HURRY_DIFFERENCES_SHA256 = "ac544e564bb783de454ef3cf5481cdeef4b94d8bb1ade14aa4b344cf2da78673"


def contract_shape(algorithm, inputs, output, shape):
    """Validate contract-specific variations, returning the common field shape."""
    fields = dict(shape)

    def consume(field, *allowed):
        actual = fields.pop(field, "absent")
        if actual not in allowed:
            raise ProtocolError(f"{field} is {actual}, expected {' or '.join(allowed)}")

    if algorithm == "combat.artillery_strengths.v1":
        consume("terrain_label", "null", "string")
    elif algorithm == "game.setup_roster_resolution.v1":
        consume("leader_prompt_confirmed", "boolean")
        consume("leader_initial_value", "null", "string")
        consume("leader_prompt", "object" if output["leader_prompt_confirmed"] else "null")
    elif algorithm == "game.state_trace.v1":
        consume("diagnostics", "absent", "object")
    elif algorithm == "reference.workshop_heavy_transport.v1":
        if "ship_prototype" not in inputs:
            raise ProtocolError("missing ship_prototype input for workshop output shape")
        for key in ("editor_warnings", "navigation", "placements", "trace"):
            kind = "object" if key == "placements" else "array"
            consume(key, "absent" if inputs["ship_prototype"] is None else kind)
    elif algorithm == "ui.classic_dogpile_home_slots.v1":
        consume("seed_readback", "object" if "seed" in inputs else "absent")
    elif algorithm == "ui.custom_planet.v1":
        if output.get("status") not in ("waiting", "canceled", "confirmed"):
            raise ProtocolError("unknown custom planet selection status")
        consume("parameters", "array" if output["status"] == "confirmed" else "null")
    elif algorithm == "ui.planetary_council_locations.v1":
        actions = inputs.get("actions")
        if not isinstance(actions, list):
            raise ProtocolError("expected Council action list for ballot_state")
        consume("ballot_state", "object" if "open-ballot" in actions else "null")
    return tuple(sorted(fields.items()))


class Sample(NamedTuple):
    record: str
    case: str
    digest: str


def _edition_report(samples, hurry_records, problems):
    # Derive exceptions only from the two published, fingerprinted editions.
    # Require the known values as well as the known set of differing inputs.
    accepted = set()
    baseline_present = set(HURRY_RECORDS.values()) <= hurry_records.keys()
    if baseline_present:
        smax = dict(hurry_records[HURRY_RECORDS["alien-crossfire"]])
        triples = sorted((key, classic, smax[key])
                         for key, classic in hurry_records[HURRY_RECORDS["classic"]]
                         if key in smax and classic != smax[key])
        if fingerprint(triples) == HURRY_DIFFERENCES_SHA256:
            accepted = set(triples)
        else:
            problems("edition_baseline", "Classic/SMAX hurry differences changed",
                     source="classic_smac/edition-diff.md", differing_classic_cases=len(triples))

    by_contract = defaultdict(Counter)
    totals = Counter()
    for (algorithm, key), sides in sorted(samples.items()):
        classic, expansion = sides.get("classic", []), sides.get("alien-crossfire", [])
        counts = by_contract[algorithm]
        if not classic or not expansion:
            counts["classic_unpaired" if classic else "smax_unpaired"] += len(classic or expansion)
            continue
        counts["shared_inputs"] += 1
        counts["paired_classic_cases"] += len(classic)
        if any(len({s.digest for s in rows}) != 1 for rows in (classic, expansion)):
            counts["ambiguous"] += len(classic)
            conflicting = next(rows for rows in (classic, expansion) if any(s.digest != rows[0].digest for s in rows))
            other = next(s for s in conflicting if s.digest != conflicting[0].digest)
            problems("edition_pair", "same edition has conflicting outputs on a shared input",
                     algorithm=algorithm, input_sha256=key, first=conflicting[0]._asdict(), other=other._asdict())
        elif classic[0].digest == expansion[0].digest:
            counts["equal"] += len(classic)
        elif algorithm == HURRY and (key, classic[0].digest, expansion[0].digest) in accepted:
            counts["documented_differences"] += len(classic)
        else:
            counts["unexpected_differences"] += len(classic)
            problems("edition_pair", "unexpected difference on a shared input",
                     algorithm=algorithm, input_sha256=key, classic=classic[0]._asdict(),
                     smax=expansion[0]._asdict())

    for counts in by_contract.values():
        totals.update(counts)
    keys = ("shared_inputs", "paired_classic_cases", "equal", "documented_differences",
            "unexpected_differences", "ambiguous", "classic_unpaired", "smax_unpaired")
    return {"summary": {key: totals[key] for key in keys},
            "contracts": {a: dict(sorted(c.items())) for a, c in sorted(by_contract.items())},
            "hurry_baseline_present": baseline_present, "hurry_baseline_verified": bool(accepted)}


def verify(root=trace_audit.ROOT, *, strict_uniform=False, additional_pins=()):
    raw_shapes = defaultdict(Counter)
    common_shapes = {}
    samples = defaultdict(lambda: defaultdict(list))
    hurry_records = {}
    issues = Counter()
    examples = []
    checked = Counter()

    def problem(check, reason, **context):
        issues[check] += 1
        if issues[check] <= 12:
            examples.append(dict(check=check, reason=reason, **context))

    def observe(row, suite, _evidence, outputs):
        path, edition = row["record"], row["edition"]
        excluded = bool(row["excluded"])
        checked["record_files"] += 1
        if not excluded and HURRY_RECORDS.get(edition) == path:
            hurry_records[path] = []
        for case in suite["cases"]:
            ident, algorithm, inputs = case["id"], case["algorithm"], case["input"]
            output = outputs[ident]
            checked["excluded_cases" if excluded else "active_cases"] += 1
            raw = tuple(sorted((k, WIRE_TYPE[type(v)]) for k, v in output.items()))
            raw_shapes[algorithm][raw] += 1
            try:
                shape = contract_shape(algorithm, inputs, output, raw) if algorithm in SCHEMA_SOURCES else raw
                expected, source = common_shapes.setdefault(algorithm, (shape, (path, ident)))
                if shape != expected:
                    problem("schema", "different top-level output fields or types", algorithm=algorithm,
                            record=path, case=ident, expected_from=source, expected=dict(expected), actual=dict(shape))
            except ProtocolError as error:
                problem("schema", str(error), algorithm=algorithm, record=path, case=ident)
            if excluded or edition not in HURRY_RECORDS:
                continue
            key, digest = fingerprint(inputs), fingerprint(output)
            samples[algorithm, key][edition].append(Sample(path, ident, digest))
            if path in hurry_records and algorithm == HURRY and inputs.get("item") == -68:
                hurry_records[path].append((key, digest))

    inventory = None
    try:
        inventory = trace_audit.audit(Path(root), on_record=observe, additional_pins=additional_pins)
        if not checked["record_files"]:
            problem("provenance_or_structure", "no repeat-bound reference records found")
    except (OSError, ValueError) as error:
        problem("provenance_or_structure", str(error))

    editions = _edition_report(samples, hurry_records, problem) if inventory is not None else None
    variants = {alg: {"contract_source": SCHEMA_SOURCES.get(alg),
                      "shapes": [{"fields": dict(shape), "cases": n} for shape, n in sorted(shapes.items())]}
                for alg, shapes in sorted(raw_shapes.items()) if len(shapes) > 1}
    if strict_uniform:
        for algorithm in variants:
            problem("literal_schema", "multiple literal output shapes", algorithm=algorithm)
    return {"version": 1, "candidate_executed": False, "passed": not issues,
            "strict_uniform": strict_uniform,
            "scan_complete": inventory is not None, "record_files_checked": checked["record_files"],
            "active_cases_checked": checked["active_cases"], "excluded_cases_checked": checked["excluded_cases"],
            "unbound_archived_runs": inventory["unbound_archived_runs"] if inventory else None,
            "unbound_diagnostics": inventory["unbound_diagnostics"] if inventory else None,
            "contracts_checked": len(raw_shapes), "literal_schema_uniformity": (not variants if inventory is not None else None),
            "schema_variants": variants, "cross_edition": editions,
            "violations": dict(sorted(issues.items())), "examples": examples}


def markdown(report):
    result = "passed" if report["passed"] else "failed"
    lines = ["# Reference invariants", "",
             f"Verification {result}. Checked {report['record_files_checked']} bound records, "
             f"{report['active_cases_checked']} active and {report['excluded_cases_checked']} "
             f"archived, draft or rejected cases across {report['contracts_checked']} contracts."]
    if report["scan_complete"]:
        lines += ["", f"The inventory also contains {len(report['unbound_archived_runs'])} unbound archive runs "
                  f"and {len(report['unbound_diagnostics'])} unbound diagnostics."]
    else:
        lines += ["", "Reference scan incomplete."]
    if report["schema_variants"]:
        lines += ["", "## Contracts with multiple literal output schemas", "",
                  "| Algorithm | Observed field layouts | Contract |", "| --- | ---: | --- |"]
        for algorithm, row in report["schema_variants"].items():
            source = row["contract_source"]
            citation = f"[{source}]({source})" if source else "undeclared"
            lines.append(f"| {algorithm} | {len(row['shapes'])} | {citation} |")
    if report["cross_edition"]:
        result = report["cross_edition"]
        counts = result["summary"]
        lines += ["", "## Classic and Alien Crossfire", "",
                  f"The two editions share {counts['shared_inputs']} distinct contract/input pairs. "
                  "Counts below use one comparison per Classic observation.", "",
                  "| Equal | Documented differences | Unexpected differences | Ambiguous | Classic unpaired | SMAX unpaired |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: |",
                  "| " + " | ".join(str(counts[k]) for k in ("equal", "documented_differences", "unexpected_differences",
                                                            "ambiguous", "classic_unpaired", "smax_unpaired")) + " |"]
        if result["hurry_baseline_verified"]:
            lines += ["", "The complete hurry output differences for item −68 agree with the "
                      "[published edition comparison](classic_smac/edition-diff.md)."]
    if report["violations"]:
        lines += ["", "## Violations", ""]
        lines.extend(f"- {k}: {n}" for k, n in report["violations"].items())
        lines += ["", "Examples (up to twelve per check)", "", "```json",
                  json.dumps(report["examples"], indent=2, sort_keys=True), "```"]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=trace_audit.ROOT)
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--strict-uniform", action="store_true",
                        help="fail on every literal schema variant, including declared optional or nullable fields")
    parser.add_argument("--pin-executable", action="append", default=[], metavar="SHA256",
                        help="include an additional explicitly pinned original executable")
    args = parser.parse_args(argv)
    report = verify(args.root, strict_uniform=args.strict_uniform, additional_pins=args.pin_executable)
    print(json.dumps(report, indent=2, sort_keys=True) if args.format == "json" else markdown(report))
    return int(not report["passed"])


if __name__ == "__main__":
    sys.exit(main())
