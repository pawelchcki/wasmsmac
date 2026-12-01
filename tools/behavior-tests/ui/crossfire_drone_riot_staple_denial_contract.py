"""Boundaries for the original Crossfire riot and denied command."""

from pathlib import Path

from protocol import ProtocolError, probe_request

CASES = Path(__file__).with_name("cases") / "crossfire-drone-riot-staple-denial.json"
SIZE = [1024, 768]
PHASES = (
    "empty-garrison", "turn-ready", "turn-confirmation", "turn-yes",
    "nutrient-warning", "drone-riot", "riot-psych", "staple-tooltip",
    "staple-denied", "denial-closed",
)
CONTROLS = {
    "turn-ready": ((890, 584),),
    "turn-confirmation": ((370, 373),),
    "turn-yes": ((510, 402),),
    "nutrient-warning": ((675, 481),),
    "drone-riot": ((510, 432),),
    "staple-tooltip": ((732, 650),),
    "staple-denied": ((510, 465),),
}


def require(condition, message):
    if not condition:
        raise ProtocolError(message)


def validate_request(request, suite):
    require(request == probe_request(suite), "Only the declared original denial case is supported")
    case, = request["cases"]
    require(case["input"] == {
        "prefix": "workshop-nonlethal-methods-actual-city-policing", "through": "empty-garrison",
        "viewport": SIZE, "reserve": 20, "phases": list(PHASES),
    }, "Original denial case input differs from its guarded route")
    return case


def contains(bounds, point):
    left, top, right, bottom = bounds
    return left <= point[0] < right and top <= point[1] < bottom


def validate_phase(row):
    phase = row["id"]
    state = row["native"]
    world = state["world"]
    # Notices can appear during the transition. Preserve their actual native
    # counter and modal word until the operator calibrates those phases.
    index = PHASES.index(phase)
    years = (1,) if index < 4 else (1, 2) if index < 6 else (2,)
    require(type(world["turn"]) is int and world["turn"] in years
            and type(state["modal_state"]) is int and not state["workshop_open"]
            and state["editor"] == {"active": False, "used": True}, f"{phase}: native phase differs")
    require([player["id"] for player in world["players"]] == list(range(1, 8))
            and world["map"] == {"width": 40, "height": 80}, f"{phase}: incomplete native world")
    require(len(state["social"]["1"]["ratings"]) == 11 and state["social"]["1"]["ratings"][5] == -1,
            f"{phase}: original Gaian Police rating differs from −1")
    cities = [city for city in world["bases"] if city["owner"] == 1]
    require(len(cities) == 1 and tuple(cities[0][key] for key in ("runtime_id", "x", "y", "population"))
            == (0, 19, 67, 8) and state["garrison"] == [], f"{phase}: unexpected original city or garrison")
    if phase == "turn-ready":
        require(state["modal_state"] == 0 and state["map_selection"] == {"mode": 0, "unit_runtime_id": 7}
                and cities[0]["raw_nutrients"] == 20, "Turn readiness does not match the observed setup")
        food = row["paint"]["food"]
        require(food["before"] != food["after"] == food["requested"] == 20
                and food["consumption"] == 16 and food["intake"] - food["consumption"] == food["net"]
                and food["after"] > max(0, -food["net"])
                and food["psych"]["inhabitants"] == ["worker"] * 6 + ["drone"] * 2,
                "Original nutrient or Psych readback is incomplete")
    if phase in ("empty-garrison", "riot-psych", "staple-tooltip", "denial-closed"):
        require(state["modal_state"] == 0, f"{phase}: an original modal is still open")
    require(row["viewport_size"] == SIZE, f"{phase}: unexpected viewport")
    for element in row["locations"]:
        box = element["bounds"]
        require(len(box) == 4 and all(type(value) is int for value in box)
                and 0 <= box[0] < box[2] <= SIZE[0] and 0 <= box[1] < box[3] <= SIZE[1],
                f"{phase}: invalid viewport bounds")
    require([tuple(control["point"]) for control in row["controls"]] == list(CONTROLS.get(phase, ())),
            f"{phase}: unexpected next control")
    for control in row["controls"]:
        require(any(element["id"] == control["target"] and contains(element["bounds"], control["point"])
                    for element in row["locations"]), f"{phase}: control does not hit its measured target")


def validate_output(output):
    trace = output["trace"]
    require([row["id"] for row in trace] == list(PHASES), "Incomplete original denial trace")
    for row in trace:
        validate_phase(row)
        terrain = row["terrain"]
        require(terrain["native_half_width"] == 20 and terrain["native_tile_count"] == 1600
                and terrain["tile_record_bytes"] == 44
                and terrain["tile_columns"][:3] == ["address_offset_bytes", "x", "y"]
                and len(terrain["tile_columns"]) == 11 and len(terrain["tiles"]) == 1600,
                "Incomplete original tile census")
        for index, tile in enumerate(terrain["tiles"]):
            y, col = divmod(index, 20)
            require(len(tile) == 11 and all(type(value) is int for value in tile)
                    and tile[:3] == [44 * index, 2 * col + y % 2, y], "Malformed original tile row")
    before, denied, closed = trace[6], trace[8], trace[9]
    for field in ("world", "cities", "social", "garrison"):
        require(before["native"][field] == denied["native"][field] == closed["native"][field],
                f"Denial or dismissal changed the {field} census")
    require(before["terrain"] == denied["terrain"] == closed["terrain"], "Denial changed the terrain census")
