"""Original-only founding audio case and normalized measurement boundaries."""

from collections import Counter
from pathlib import Path

from compare import read_json
from protocol import ProtocolError, canonical, probe_request
from ui.original_audio_monitor import RATE


CASES = Path(__file__).with_name("cases") / "colony-founding-audio.json"
WINDOWS = (
    "map-quiet", "naming-open", "cancel-quiet", "cancel", "naming-reopen",
    "confirm-quiet", "founding-confirm", "post-confirm-quiet",
)


def require(condition, message):
    if not condition:
        raise ProtocolError(message)


def validate_request(request):
    require(request == probe_request(read_json(CASES)), "Expected both declared founding audio branches")
    return request["cases"]


def band_ms(frames):
    if frames is None:
        return None
    floor = frames * 1000 // (RATE * 250) * 250
    return [floor, floor + 250]


def normalize(measured):
    first, last = measured["first_nonzero_frame"], measured["last_nonzero_frame"]
    qfirst, qlast = measured["first_qualified_frame"], measured["last_qualified_frame"]
    peak = measured["peak"]
    peak_band = [0, 0]
    if peak:
        low = 1 << (peak.bit_length() - 1)
        peak_band = [low, min(2 * low - 1, 32768)]
    return {
        "classification": measured["classification"],
        "capture_ms_band": band_ms(measured["frames"]),
        "nonzero_onset_ms_band": band_ms(first),
        "nonzero_span_ms_band": band_ms(None if first is None else last - first + 1),
        "qualified_onset_ms_band": band_ms(qfirst),
        "qualified_span_ms_band": band_ms(None if qfirst is None else qlast - qfirst + 1),
        "leading_zero_ms_band": band_ms(measured["leading_zero_frames"]),
        "trailing_zero_ms_band": band_ms(measured["trailing_zero_frames"]),
        "peak_band": peak_band,
        "quiet_edges": measured["quiet_edges"],
    }


def find_pod(state, slot):
    matches = [row for row in state["world"]["units"] if row["runtime_id"] == slot]
    require(len(matches) == 1 and matches[0]["owner"] == 1
            and matches[0]["prototype_id"] == 0 and matches[0]["prototype_name"] == "Colony Pod",
            "Original actor is not the intrinsic Gaian Colony Pod in the recorded slot")
    return matches[0]


def guard_ready(state, slot, expected_modal=0):
    pod = find_pod(state, slot)
    world = state["world"]
    location = (pod["x"], pod["y"])
    require(pod["movement_spent"] == pod["damage"] == pod["order_code"] == 0
            and state["modal_state"] == expected_modal
            and state["map_selection"] == {"mode": 1, "unit_runtime_id": slot}
            and all((row["x"], row["y"]) != location for row in world["bases"])
            and all((row["x"], row["y"]) != location for row in world["units"] if row is not pod),
            "Original selected Pod is not ready on a free tile")
    return pod


def guard_dialog(dialog, expected_name=None):
    require(dialog["caption"] == "NAME YOUR SETTLEMENT." and dialog["label"] == "NAME:"
            and dialog["buttons"] == ["OK", "CANCEL"] and bool(dialog["value"]),
            "Original naming caption, field or controls differ from the declared source profile")
    if expected_name is not None:
        require(dialog["value"] == expected_name.upper(), "Original measured draft differs from the typed name")


def validate_founding(before, after, pod_slot, name):
    old, new = before["world"], after["world"]
    require(old["turn"] == new["turn"] and old["players"] == new["players"] and old["map"] == new["map"],
            "Founding changed the turn, original faction census, or map dimensions")
    pod = find_pod(before, pod_slot)
    require(pod["movement_spent"] == 0, "Original founding target was spent before confirmation")
    expected = [row for row in old["units"] if row is not pod]
    # Keep physical actors exact even if the native array compacts its slots.
    def actors(rows):
        return Counter(canonical({key: value for key, value in row.items() if key != "runtime_id"}) for row in rows)

    require(actors(expected) == actors(new["units"]), "Original founding did not consume exactly the prepared Pod")
    prior = {row["runtime_id"]: row for row in old["bases"]}
    remaining = {row["runtime_id"]: row for row in new["bases"] if row["runtime_id"] in prior}
    added = [row for row in new["bases"] if row["runtime_id"] not in prior]
    require(prior == remaining and len(added) == 1 and len(new["bases"]) == len(old["bases"]) + 1,
            "Original founding did not preserve the old bases and add exactly one")
    city = added[0]
    require((city["owner"], city["x"], city["y"], city["population"]) == (1, pod["x"], pod["y"], 1)
            and any(row["id"] == city["runtime_id"] and row["name"] == name for row in after["cities"]),
            "Original new city does not match the confirmed name and Pod site")


def validate_output(output, sfx_enabled, trigger="action-menu"):
    require([row["id"] for row in output["windows"]] == list(WINDOWS), "Incomplete founding audio window sequence")
    require(output["viewport_size"] == [1024, 768] and output["trigger"] == trigger,
            "Original founding viewport or declared trigger differs")
    settings = {row["label"].upper(): row["selected"] for row in output["settings"]["elements"] if "selected" in row}
    require(settings == {"MAIN": sfx_enabled, "SFX": sfx_enabled, "MUSIC": False, "VOICE": False},
            "Original committed audio settings differ")
    for row in output["windows"]:
        require(row["pcm"]["classification"] in ("silence", "subthreshold", "qualified-signal")
                and row["original_playback_streams"] == 1, "Invalid original playback measurement")
        action = row["action"]
        if row["id"] in ("naming-open", "naming-reopen"):
            require(action is not None and ("key" in action) == (trigger == "shift-b"),
                    "Original naming action differs from the declared trigger")
        if action is None:
            require(row["id"].endswith("-quiet"), "Missing original control action")
        elif "key" in action:
            require(action == {"key": "shift+b", "label": "Shift+B"}
                    and row["id"] in ("naming-open", "naming-reopen"), "Unexpected original naming key")
        else:
            x, y = action["point"]
            l, t, r, b = action["bounds"]
            require(0 <= l <= x < r <= 1024 and 0 <= t <= y < b <= 768,
                    "Original trigger is outside its measured control")
    windows = {row["id"]: row for row in output["windows"]}
    pod_slot = output["pod_slot"]
    for phase in ("naming-open", "naming-reopen"):
        guard_ready(windows[phase]["before"], pod_slot, expected_modal=int(trigger == "action-menu"))
        require(windows[phase]["before"]["world"] == windows[phase]["after"]["world"],
                "Opening original naming changed the native world")
    cancel = windows["cancel"]
    guard_ready(cancel["after"], pod_slot)
    require(cancel["before"]["world"] == cancel["after"]["world"], "Original Cancel changed world or consumed the Pod")
    found = windows["founding-confirm"]
    require([row["id"] for row in output["founding_trace"]] == ["naming-open", "naming-reopen"],
            "Missing actual naming stages")
    require(output["confirmed_name"] == "Cedar Reach", "Unexpected original confirmation scope")
    for step, expected in zip(output["founding_trace"], ("Birch Gate", output["confirmed_name"]), strict=True):
        guard_dialog(step["opened"])
        guard_dialog(step["edited"], expected)
    validate_founding(found["before"], found["after"], output["pod_slot"], output["confirmed_name"])
