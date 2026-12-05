#!/usr/bin/env python3
"""Inventory trace inputs and repeat-bound original records, without executing either game.

Catalogs bind their named pair. Unlisted records bind by canonical suite hash
within their collection. A case-only suite is an observation gap. Archive,
rejected and draft records retain integrity checks and receive no coverage
credit. Bare archived runs have no repeat or case bindings.

The domain table counts top-level payloads at validated game.state_trace.v1
checkpoints. An absent optional domain is unobserved, even if a different
contract in the repository covers part of that mechanic.
"""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import audit as reference_audit
from compare import read_json, validate_observations, validate_reference_metadata
from fast import load_catalog as load_regression_catalog
from protocol import ProtocolError, fingerprint, probe_request
from state_trace.domain_schemas import DOMAIN_NAMES
from state_trace.schema import ALGORITHM, validate_input, validate_reference_output
from unicorn_runtime import EXECUTABLE_EDITIONS


ROOT = Path(__file__).resolve().parent
EXCLUDED = {"reference-archives", "reference-drafts", "rejected"}


def _documents(root):
    # Skip private environments, build products and candidate replay reports.
    for directory, subdirs, names in os.walk(root):
        path = Path(directory)
        subdirs[:] = sorted(d for d in subdirs if not d.startswith(".")
                            and d not in {"__pycache__", "build", "node_modules"})
        for name in sorted(names):
            if name.endswith(".json") and not name.startswith("."):
                yield (path / name).relative_to(root)


def _collection(path):
    if path.parent.name in ("observations", "cases"):
        return path.parent.parent
    return path.parent


def _file_role(path):
    """Conventional locations bind a file's role even when its envelope is damaged."""
    for parent in path.parents:
        if parent.name in ("cases", "observations"):
            return parent.name
    if path.name == "cases.json" or path.name.endswith("-cases.json"):
        return "cases"
    if (path.name == "observations.json" or path.name.endswith("-observations.json")
            or path.name.startswith(("smac-gog-", "smacx-gog-"))):
        return "observations"
    return None


def _named_inputs(path):
    name = re.sub(r"^(smacx-gog-[0-9.]+-|smac-gog-)", "", path.name)
    if path.parent.name == "observations":
        return [path.parent.parent / "cases" / name]
    names = [Path(name).stem + "-cases.json"]
    if re.search(r"(^|-)observations(?=-|\.)", name):
        names.append(re.sub(r"(^|-)observations(?=-|\.)", r"\1cases", name))
    return [path.parent / name for name in names]


def _edition(reference, path, cases):
    digest = reference["executable_sha256"]
    if digest not in EXECUTABLE_EDITIONS:
        raise ProtocolError(f"unrecognized executable SHA-256 {digest}")
    edition = EXECUTABLE_EDITIONS[digest]
    # Reference adapters name their edition independently of the hash. Some
    # contracts additionally declare an executable as a fixture input.
    for value, label in ((reference["name"], "adapter name"), (path.name, "filename")):
        for prefix, expected in (("smacx-", "alien-crossfire"), ("smac-classic-", "classic"),
                                 ("smac-gog-classic-", "classic")):
            if value.startswith(prefix) and edition != expected:
                raise ProtocolError(f"{label} {value!r} conflicts with executable SHA-256")
    def check_identity(source, label):
        if not isinstance(source, dict):
            return
        if "executable" in source:
            expected = {"terran.exe": "classic", "terranx.exe": "alien-crossfire"}
            if not isinstance(source["executable"], str) or expected.get(source["executable"]) != edition:
                raise ProtocolError(f"{label} executable conflicts with recorded SHA-256")
        if "edition" in source and source["edition"] != edition:
            raise ProtocolError(f"{label} edition conflicts with recorded SHA-256")

    check_identity(reference, "reference")
    for case in cases:
        check_identity(case["input"], case["id"])
        check_identity(case["input"].get("fixture"), case["id"])
    return edition


def _catalog(root, path, value):
    directory = value.get("directory", ".")
    if not isinstance(directory, str) or (directory != "." and not re.fullmatch(r"[a-z0-9_-]+", directory)):
        raise ProtocolError("invalid catalog directory")
    base = path.parent / directory
    if "suites" in value:
        load_regression_catalog(root / path)
    for row in reference_audit.load_references(root / path, allow_empty=(path == Path("ui/pending-catalog.json"))):
        yield base / row["cases"], base / row["observations"]


def _archived_run(value, path):
    shared = {"version", "kind", "source_artifact_directory", "observations"}
    if set(value) == shared | {"reference"}:
        validate_reference_metadata(value["reference"])
        _edition(value["reference"], path, [])
    elif set(value) == shared | {"executable_sha256", "adapter_sha256"}:
        digest = value["executable_sha256"]
        if not isinstance(digest, str) or digest not in EXECUTABLE_EDITIONS:
            raise ProtocolError(f"unrecognized archived executable SHA-256 {digest}")
    else:
        raise ProtocolError("invalid unbound archive fields")
    if (type(value["version"]) is not int or value["version"] != 1
            or not isinstance(value["observations"], list)
            or any(not isinstance(row, dict) or set(row) != {"id", "output"}
                   for row in value["observations"])):
        raise ProtocolError("invalid unbound archive rows or version")


def _frozen_json(root, path, value):
    """Check exact bytes of public JSON artifacts named by a reference manifest."""
    files = value.get("files")
    if type(value.get("version")) is not int or value["version"] != 1 or not isinstance(files, dict) or not files:
        raise ProtocolError("invalid frozen reference manifest")
    bindings = list(files.items())
    if "frozen_original_dependency_manifest" in value:
        dependency = value["frozen_original_dependency_manifest"]
        if not isinstance(dependency, dict) or not isinstance(dependency.get("path"), str):
            raise ProtocolError("invalid frozen dependency manifest")
        bindings.append((dependency["path"], dependency.get("sha256")))
    base = (root / path.parent).resolve()
    checked = 0
    for name, digest in bindings:
        relative = Path(name)
        if (relative.is_absolute() or ".." in relative.parts or relative.as_posix() != name
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise ProtocolError(f"invalid frozen file binding {name!r}")
        if relative.suffix != ".json":
            continue
        target = (base / relative).resolve()
        if not target.is_relative_to(base) or not target.is_file():
            raise ProtocolError(f"missing or external frozen JSON file {name}")
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ProtocolError(f"frozen JSON SHA-256 mismatch for {name}")
        checked += 1
    if not checked:
        raise ProtocolError("reference manifest binds no JSON files")
    return checked


def _scan(root):
    suites, records, catalogs, manifests, raw_runs, diagnostics = {}, {}, {}, {}, [], []
    for path in _documents(root):
        try:
            value = read_json(root / path)
            role = _file_role(path)
            if not isinstance(value, dict):
                if role is not None or path.name.endswith(("catalog.json", "reference-manifest.json")):
                    raise ProtocolError("expected a JSON object")
                continue
            if role is None and path.name.endswith("reference-manifest.json"):
                manifests[path] = _frozen_json(root, path, value)
            elif role is None and (path.name.endswith("catalog.json") or "references" in value):
                catalogs[path] = list(_catalog(root, path, value))
            elif role == "cases" or (role is None and "cases" in value):
                request = probe_request(value)
                for case in request["cases"]:
                    if case["algorithm"] == ALGORITHM and "rejected" not in path.parts:
                        validate_input(case["input"])
                suites[path] = request
            elif ("reference-archives" in path.parts and "suite_sha256" not in value and
                  value.get("kind") == "actual-original-context-archive"):
                _archived_run(value, path)
                raw_runs.append(str(path))
            elif role == "observations" or "suite_sha256" in value or isinstance(value.get("observations"), list):
                digest = value.get("suite_sha256")
                if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                    raise ProtocolError("missing or invalid suite_sha256")
                records[path] = digest
            elif "reference-drafts" in path.parts and "observations" in path.stem:
                diagnostics.append(str(path))
        except (OSError, ValueError) as error:
            raise ProtocolError(f"{path}: {error}") from error
    if not suites:
        raise ProtocolError("no case suites found")
    return suites, records, catalogs, manifests, sorted(raw_runs), sorted(diagnostics)


def _archived_catalogs(root, catalogs):
    lanes = root / "lanes.json"
    if not lanes.exists():
        return set()
    value = read_json(lanes)
    if not isinstance(value, dict) or not isinstance(value.get("archived"), list):
        raise ProtocolError("lanes.json: expected archived catalog array")
    result = set()
    for entry in value["archived"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("catalog"), str):
            raise ProtocolError("lanes.json: invalid archived catalog")
        path = Path(entry["catalog"])
        if path not in catalogs or path in result:
            raise ProtocolError(f"lanes.json: missing or duplicate archived catalog {path}")
        result.add(path)
    return result


def audit(root=ROOT):
    """Return a JSON-serializable inventory or raise ProtocolError on invalid evidence."""
    root = Path(root)
    suites, records, catalogs, manifests, raw_runs, diagnostics = _scan(root)
    by_hash = defaultdict(list)
    for path, suite in suites.items():
        by_hash[fingerprint(suite)].append(path)

    declared = {}
    archived_records = set()
    archived_catalogs = _archived_catalogs(root, catalogs)
    for catalog, pairs in catalogs.items():
        for suite, record in pairs:
            if suite not in suites or record not in records:
                raise ProtocolError(f"{catalog}: missing case suite {suite} or observation {record}")
            if suite not in by_hash[records[record]]:
                raise ProtocolError(f"{catalog}: {record} suite_sha256 conflicts with {suite}")
            if record in declared and declared[record] != suite:
                raise ProtocolError(f"{catalog}: conflicting suite for {record}")
            declared[record] = suite
            if catalog in archived_catalogs:
                archived_records.add(record)

    bound = defaultdict(list)
    editions = Counter()
    checkpoints = 0
    observed_domains = Counter()
    versioned_domains = Counter()
    inventory = []
    for path, digest in sorted(records.items()):
        try:
            candidates = by_hash[digest]
            if path in declared:
                candidates = [declared[path]]
            else:
                local = [p for p in candidates if _collection(p) == _collection(path)]
                for named in _named_inputs(path):
                    if named in suites and named not in local:
                        raise ProtocolError(f"suite_sha256 conflicts with named case file {named}")
                # Rejected fixture assembly may retain a run against inputs
                # now kept in the active collection.
                candidates = local or (candidates if "rejected" in path.parts else [])
            if len(candidates) != 1:
                raise ProtocolError("missing or ambiguous case suite for observed suite_sha256")
            suite_path, = candidates
            suite = suites[suite_path]
            record = read_json(root / path)
            outputs = validate_observations(record, suite)
            edition = _edition(record["reference"], path, suite["cases"])
            excluded = next((name for name in path.parts if name in EXCLUDED), None)
            if path in archived_records:
                excluded = "archived-catalog"
            for case in suite["cases"]:
                if case["algorithm"] == ALGORITHM:
                    points = validate_reference_output(outputs[case["id"]], case["input"])
                    if not excluded:
                        checkpoints += len(points)
                        for point in points:
                            for name in DOMAIN_NAMES:
                                if name in point["state"]:
                                    observed_domains[name] += 1
                                    if point["state"][name].get("schema") == f"{name}.v1":
                                        versioned_domains[name] += 1
            bound[suite_path].append(excluded)
            editions[edition] += 1
            inventory.append({"record": str(path), "suite": str(suite_path), "edition": edition,
                              "suite_sha256": digest, "executable_sha256": record["reference"]["executable_sha256"],
                              "repeat": record["repeat"], "cases": len(suite["cases"]), "excluded": excluded})
        except (ValueError, OSError) as error:
            raise ProtocolError(f"{path}: {error}") from error

    families = defaultdict(Counter)
    gaps = []
    for path, suite in sorted(suites.items()):
        # Count each case once per input suite, including when several adapters
        # recorded that same suite. Retained archive copies have their own column.
        scopes = bound[path]
        if set(path.parts) & EXCLUDED or (scopes and None not in scopes):
            status = "excluded"
        elif not scopes:
            status = "unobserved"
        else:
            status = "observed"
        if not scopes:
            gaps.append({"suite": str(path), "cases": len(suite["cases"]), "status": status})
        for case in suite["cases"]:
            family, dot, _ = case["algorithm"].partition(".")
            families[family if dot else "unqualified"][status] += 1

    return {
        "version": 1, "candidate_executed": False, "case_suites": len(suites),
        "catalogs": {str(path): len(entries) for path, entries in sorted(catalogs.items())},
        "reference_manifest_json_bindings": {str(path): count for path, count in sorted(manifests.items())},
        "observation_files": len(records), "observation_files_by_edition": dict(sorted(editions.items())),
        "records": inventory, "unbound_case_suites": gaps, "unbound_archived_runs": raw_runs,
        "unbound_diagnostics": diagnostics,
        "algorithm_families": {family: {key: counts[key] for key in ("observed", "unobserved", "excluded")}
                               for family, counts in sorted(families.items())},
        "state_trace_checkpoints": checkpoints,
        "domains": {name: {"observed_checkpoints": observed_domains[name],
                           "v1_profile_checkpoints": versioned_domains[name],
                           "unobserved_checkpoints": checkpoints - observed_domains[name]}
                    for name in DOMAIN_NAMES},
    }


def markdown(report):
    """Render a concise table of validated evidence and unobserved domains."""
    lines = [f"Audited {report['case_suites']} case suites, {len(report['catalogs'])} catalogs "
             f"and {report['observation_files']} original records. No candidate execution.",
             "", "| Algorithm family | Cases in bound suites | Cases in unbound suites | Excluded cases |",
             "| --- | ---: | ---: | ---: |"]
    for name, row in report["algorithm_families"].items():
        lines.append(f"| {name} | {row['observed']} | {row['unobserved']} | {row['excluded']} |")
    lines.extend(["", "| State domain | With payload | With full v1 profile | Without payload |",
                  "| --- | ---: | ---: | ---: |"])
    for name, row in report["domains"].items():
        lines.append(f"| {name} | {row['observed_checkpoints']} | {row['v1_profile_checkpoints']} "
                     f"| {row['unobserved_checkpoints']} |")
    if report["unbound_case_suites"]:
        lines.extend(["", "| Suite without a bound record | Cases | Status |", "| --- | ---: | --- |"])
        for row in report["unbound_case_suites"]:
            lines.append(f"| {row['suite']} | {row['cases']} | {row['status']} |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="behavior-tests directory")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    args = parser.parse_args(argv)
    try:
        report = audit(args.root)
    except (ValueError, OSError) as error:
        print(f"Trace audit failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2) if args.format == "json" else markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
