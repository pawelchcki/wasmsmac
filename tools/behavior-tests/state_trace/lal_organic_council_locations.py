"""Location rows for the normalized original Brother Lal Council election."""

import json
from pathlib import Path

from state_trace.garden_riot_locations import EXECUTABLE, actors, pointer, rectangle


SOURCE = Path("state_trace/lal-organic-council-observations/citizen-gaian-lal-governor.json")
STAGES = ("lal-convenes", "ballot", "candidate-picker", "deirdre-selected", "election-result", "map-after-ok")


def geometry(stage, path, metadata):
    observed = stage["observed"]
    path = (*path, "observed")
    if "native_window" in observed:
        window = observed["native_window"]
        yield rectangle(metadata, (*path, "native_window", "viewport_bounds"), window["id"],
                        window["viewport_bounds"], element_state={
                            "local_visible": window["local_visible"], "subtree_visible": window["subtree_visible"],
                        })
        if "paint" not in observed:
            return
        paint, path = observed["paint"], (*path, "paint")
        for index, seat in enumerate(paint["seats"]):
            seat_path = (*path, "seats", index)
            yield rectangle(metadata, (*seat_path, "bounds"), f"Council seat {seat['seat_index'] + 1}", seat["bounds"])
            for name in ("weight", "gaian-choice", "lal-choice"):
                if name in seat:
                    glyph = seat[name]
                    yield rectangle(metadata, (*seat_path, name, "bounds"), glyph["text"], glyph["bounds"])
        motion = paint["motion"]
        yield rectangle(metadata, (*path, "motion", "glyph_bounds"), motion["text"], motion["glyph_bounds"])
        yield rectangle(metadata, (*path, "footer"), "Council footer", paint["footer"])
        for name in ("deirdre", "lal", "result_lal"):
            if name in paint:
                glyph = paint[name]
                yield rectangle(metadata, (*path, name, "bounds"), glyph["text"], glyph["bounds"])
    elif "rows" in observed:
        title = observed["title"]
        yield rectangle(metadata, (*path, "title", "glyph_bounds"), title["text"], title["glyph_bounds"])
        for index, row in enumerate(observed["rows"]):
            state = {"highlighted": row["highlighted"]}
            for field in ("bounds", "glyph_bounds"):
                yield rectangle(metadata, (*path, "rows", index, field), row["label"], row[field],
                                element_state=state)
        for label, bounds in observed["buttons"].items():
            yield rectangle(metadata, (*path, "buttons", label), label.upper(), bounds)
    else:
        for key in ("caption", "body1", "body3", "agenda", "ok"):
            glyph = observed[key]
            yield rectangle(metadata, (*path, key, "bounds"), glyph["text"], glyph["bounds"])
        yield rectangle(metadata, (*path, "ok", "control_bounds"), observed["ok"]["text"],
                        observed["ok"]["control_bounds"])


def lal_organic_council_locations(directory, kinds=("rectangle",)):
    """Yield the six election stages and the separate later Governor readback."""
    source = directory / SOURCE
    if not source.is_file():
        return
    document = json.loads(source.read_text())
    provenance = document["session_provenance"]
    if (document["version"] != 1 or document["mode"] != "one native original campaign"
            or provenance["executable_sha256"] != EXECUTABLE or provenance["viewport"] != [1024, 768]
            or document["native_coordinates"] != "staggered tile x,y"
            or document["viewport_coordinates"] != "top-left half-open client pixels"
            or tuple(stage["id"] for stage in document["primary"]) != STAGES
            or document["later_governor_readback"]["id"] != "governor-retained"):
        raise ValueError("Unsupported Lal Council campaign location schema")
    stages = [(("primary", index), stage) for index, stage in enumerate(document["primary"])]
    stages.append((("later_governor_readback",), document["later_governor_readback"]))
    for path, stage in stages:
        observed = stage["observed"]
        metadata = dict(source=SOURCE.as_posix(), edition="alien-crossfire", executable_sha256=EXECUTABLE,
                        case=source.stem, observation_mode="one-consecutive-original-campaign",
                        branch="primary" if path[0] == "primary" else "later-governor-readback",
                        checkpoint=stage["id"], checkpoint_pointer=pointer(path),
                        viewport_sha256=stage["viewport_frame_sha256"])
        if "actual_session" in observed:
            if (observed["frame_sha256"] != stage["viewport_frame_sha256"]
                    or observed["world_sha256"] != stage["world_checkpoint_sha256"]
                    or observed["native_turn"] != stage["native_turn"]):
                raise ValueError(f"{stage['id']}: Council receipt does not match the checkpoint")
            metadata.update(governor_slot=observed["actual_session"]["governor"],
                            governor_pointer=pointer((*path, "observed", "actual_session", "governor")))
        if "point" in kinds:
            yield from actors(document, stage, metadata)
        if "rectangle" in kinds:
            yield from geometry(stage, path, dict(metadata, viewport_size=provenance["viewport"]))
