"""Original-only contracts for the fresh denial replay and eligible extension."""

from hashlib import sha256
from pathlib import Path

from compare import read_json, validate_observations
from protocol import ProtocolError, probe_request

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "ui/cases/crossfire-nerve-staple-eligible.json"
DENIAL = "crossfire-drone-riot-staple-denial"
POLICE = 5
LOYALTY = 43
PHASES = (
    "denial-closed", "technology-row", "technology-selected", "loyalty-breakthrough", "loyalty-discovered",
    "police-before", "police-draft", "second-turn-ready", "second-turn-confirmation", "second-turn-yes",
    "second-nutrient-warning", "second-riot", "eligible-psych", "staple-tooltip",
    "staple-default-no", "staple-cancelled", "staple-reopened", "staple-yes", "staple-confirmed",
)


def require(condition, message):
    if not condition:
        raise ProtocolError(message)


def approved_inputs(root, spec):
    archive = root / f"ui/observations/smacx-gog-2.0-{DENIAL}.json"
    require(sha256(archive.read_bytes()).hexdigest() == spec["denial_archive_sha256"], "Denial archive pin differs")
    record = read_json(archive)
    suite_path = root / f"ui/cases/{DENIAL}.json"
    suite = read_json(suite_path)
    case, = suite["cases"]
    expected = validate_observations(record, suite)[case["id"]]
    reference = record["reference"]
    require(record["repeat"] >= 2 and reference["contract"] == case["algorithm"]
            and reference["adapter_sha256"] == spec["denial_adapter_sha256"]
            and expected["trace"][-1]["id"] == spec["through"], "Denial acceptance boundary differs")
    prefix_archive = root / "ui/observations/smacx-gog-2.0-design-workshop-police-city-effect.json"
    require(sha256(prefix_archive.read_bytes()).hexdigest() == reference["prefix_archive_sha256"],
            "Policing source archive differs")
    module = DENIAL.replace("-", "_")
    digest = sha256(read_json(prefix_archive)["reference"]["adapter_sha256"].encode("ascii"))
    for role in ("original", "contract"):
        path = root / f"ui/{module}_{role}.py"
        source = path.read_bytes()
        require(sha256(source).hexdigest() == spec["denial_source_sha256"][role],
                f"Approved denial {role} source pin differs")
        digest.update(source)
    for path in (suite_path, prefix_archive):
        digest.update(path.read_bytes())
    require(digest.hexdigest() == reference["adapter_sha256"], "Approved denial adapter fingerprint differs")
    return case, expected, reference


def validate_request(request):
    require(request == probe_request(read_json(CASES)), "Expected the exact original eligible case")
    case, = request["cases"]
    return case


def validate_phase(row):
    phase = row["id"]
    state = row["native"]
    turn = state["world"]["turn"]
    after_turn = PHASES.index(phase) >= PHASES.index("second-nutrient-warning")
    require(turn == (3 if after_turn else 2), f"{phase}: unexpected original turn")
    require(type(state["modal_state"]) is int and not state["workshop_open"], f"{phase}: invalid native modal state")
    if phase in ("eligible-psych", "staple-tooltip", "staple-cancelled", "denial-closed", "second-turn-ready"):
        require(state["modal_state"] == 0, f"{phase}: unexpected open modal")
    if phase in ("staple-default-no", "staple-reopened", "staple-yes", "staple-confirmed"):
        require(state["modal_state"] == 1, f"{phase}: expected original Staple modal")
    city, = (city for city in state["world"]["bases"] if city["owner"] == 1)
    require((city["runtime_id"], city["x"], city["y"], city["population"]) == (0, 19, 67, 8)
            and state["garrison"] == [] and [p["id"] for p in state["world"]["players"]] == list(range(1, 8)),
            f"{phase}: unexpected city identity or roster")
    gaian = state["social"]["1"]
    require(gaian["ratings"][POLICE] == (1 if after_turn else -1), f"{phase}: wrong active Police rating")
    if phase == "second-turn-ready":
        require(gaian["pending_ratings"][POLICE] == 1 and gaian["pending_models"][0] == 1,
                "Police State was not committed as a pending policy")
    if after_turn:
        require(gaian["models"][0] == 1, f"{phase}: original Police State is not active")
    if phase in ("police-before", "police-draft"):
        draft = row["paint"]["draft"]
        require(draft["models"][0] == (1 if phase == "police-draft" else 0)
                and draft["ratings"][POLICE] == (1 if phase == "police-draft" else -1),
                "Native Social Engineering draft differs")
    owned = state["world"]["players"][0]["owned_tech_ids"]
    if PHASES.index(phase) >= PHASES.index("loyalty-discovered"):
        require(LOYALTY in owned, f"{phase}: no native Doctrine: Loyalty acquisition")
    elif phase in ("denial-closed", "technology-row", "technology-selected"):
        require(LOYALTY not in owned, f"{phase}: Doctrine: Loyalty was already owned")
    editor = phase in ("technology-row", "technology-selected", "loyalty-breakthrough", "loyalty-discovered")
    require(state["editor"] == {"active": editor, "used": True}, f"{phase}: invalid editor state")
    require(row["viewport_size"] == [1024, 768], f"{phase}: unexpected viewport")
    for item in row["locations"]:
        box = item["bounds"]
        require(len(box) == 4 and all(type(value) is int for value in box)
                and 0 <= box[0] < box[2] <= 1024 and 0 <= box[1] < box[3] <= 768,
                f"{phase}: invalid viewport bounds")


def validate_output(output):
    trace = output["trace"]
    require([row["id"] for row in trace] == list(PHASES), "Incomplete eligible original trace")
    for row in trace:
        validate_phase(row)
        terrain = row["terrain"]
        require(terrain["native_tile_count"] == 1600 and terrain["native_half_width"] == 20
                and terrain["tile_record_bytes"] == 44 and len(terrain["tiles"]) == 1600,
                "Incomplete original tile census")
        for index, tile in enumerate(terrain["tiles"]):
            y, col = divmod(index, 20)
            require(len(tile) == 11 and tile[:3] == [44 * index, 2 * col + y % 2, y],
                    "Malformed original tile coordinates")
    rows = {row["id"]: row for row in trace}
    before, cancelled = (rows[phase] for phase in ("eligible-psych", "staple-cancelled"))
    validate_cancel(before, cancelled)
    require(rows["staple-default-no"]["paint"]["selected"] == rows["staple-reopened"]["paint"]["selected"] == "no"
            and rows["staple-yes"]["paint"]["selected"] == "yes"
            and rows["staple-confirmed"]["paint"]["result"] == "original-confirmation-alert",
            "Incomplete original choices or acceptance evidence")


def validate_cancel(before, cancelled):
    for key in ("world", "cities", "social", "garrison"):
        require(before["native"][key] == cancelled["native"][key], f"Cancel changed the {key} census")
    require(before["terrain"] == cancelled["terrain"] and before["paint"] == cancelled["paint"],
            "Cancel changed the tiles or measured Psych and icon pixels")
