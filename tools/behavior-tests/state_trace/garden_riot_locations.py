"""Location rows for the normalized Garden of Paradise campaign and save replay."""

import json
from pathlib import Path

from ui.spatial import VIEWPORT_SPACE


SOURCE = Path("state_trace/garden-riot-campaign-observations/citizen-gaian-garden-doctor.json")
EXECUTABLE = "01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf"
MAP_TILE = "original-map-tile"
CAMERA_PIXEL = "original-map-camera-pixel-origin"


def pointer(path):
    return "/" + "/".join(str(part).replace("~", "~0").replace("/", "~1") for part in path)


def actors(document, stage, metadata):
    world = document["worlds"][stage["world"]]
    for series, kind in (("units", "unit"), ("bases", "base")):
        native = {actor["runtime_id"]: actor for actor in world["native"][series]}
        locations = world["entity_locations"][series]
        if sorted(row["native_slot"] for row in locations) != sorted(native):
            raise ValueError(f"{stage['id']}: incomplete or duplicate native {kind} positions")
        for index, row in enumerate(locations):
            slot, owner = row["native_slot"], row["owner"]
            original = native[slot]
            if owner != original["owner"] or row["tile"] != [original["x"], original["y"]]:
                raise ValueError(f"{stage['id']}: native and projected {kind} position disagree for slot {slot}")
            actor = {"kind": kind, "owner_slot": owner, "native_slot": slot}
            label = f"Faction {owner} {kind} {slot}"
            if kind == "unit":
                label = actor["prototype_name"] = original["prototype_name"]
            yield dict(metadata, pointer=pointer(("worlds", stage["world"], "entity_locations",
                                                  series, index, "tile")),
                       kind="point", space=MAP_TILE, label=label, point=row["tile"], actor=actor)


def rectangle(metadata, path, label, bounds, **extra):
    return dict(metadata, pointer=pointer(path), kind="rectangle", space=VIEWPORT_SPACE,
                label=label, bounds=bounds, **extra)


def widgets(paint, path, metadata):
    observed = paint["observed"]
    path = (*path, "observed")
    if "camera" not in observed:
        # These two paint objects contain actual control faces and glyphs.
        def walk(node, location, label=None):
            if isinstance(node, dict):
                label = node.get("text", node.get("label", node.get("primary", {}).get("text",
                                        node.get("visible", {}).get("text", label))))
                for key, value in node.items():
                    if key in ("bounds", "control_bounds"):
                        yield rectangle(metadata, (*location, key), label, value)
                    else:
                        yield from walk(value, (*location, key), label)
            elif isinstance(node, list):
                for index, item in enumerate(node):
                    yield from walk(item, (*location, index), label)

        yield from walk(observed, path)
        return

    hud_path = (*path, "painted_hud")
    hud = observed["painted_hud"]
    painted_controls = hud["painted_controls"]
    for name, bounds in painted_controls.items():
        yield rectangle(metadata, (*hud_path, "painted_controls", name), name, bounds)
    for key in ("surface_paint", "turn_complete_paint"):
        row = hud[key]
        yield rectangle(metadata, (*hud_path, key, "bounds"), row.get("text", row.get("id")), row["bounds"])
    for tree in ("map_gui_tree", "hud_gui_tree"):
        for index, row in enumerate(observed[tree]):
            if row["id"] not in painted_controls:
                # The local bounds are another projection of this same widget.
                yield rectangle(metadata, (*path, tree, index, "viewport_bounds"), row["id"],
                                row["viewport_bounds"], element_state={
                                    "local_visible": row["local_visible"], "subtree_visible": row["subtree_visible"],
                                })


def camera_points(camera, path, metadata):
    tile_origin = "top_left_tile" if "top_left_tile" in camera else "origin_tile"
    for key, label, space in (
        ("target_tile", "Camera target tile", MAP_TILE),
        (tile_origin, "Camera top left tile", MAP_TILE),
        ("pixel_origin", "Camera pixel origin", CAMERA_PIXEL),
    ):
        yield dict(metadata, pointer=pointer((*path, key)), kind="point", space=space,
                   label=label, point=camera[key])


def garden_riot_locations(directory, kinds=("rectangle",)):
    """Yield campaign-index rows rooted at the directory containing state_trace."""
    source = directory / SOURCE
    if not source.is_file():
        return
    document = json.loads(source.read_text())
    provenance = document["session_provenance"]
    if (document["version"] != 1 or provenance["executable_sha256"] != EXECUTABLE
            or document["native_coordinate_space"] != "staggered tile x,y"
            or document["viewport_coordinate_space"] != "top-left half-open client pixels"):
        raise ValueError("Unsupported Garden campaign location schema")
    replay = document["separate_save_replay"]
    for branch, mode, path, stages in (
        ("primary", "one-consecutive-original-campaign", ("primary",), document["primary"]),
        ("fresh-save-replay", "fresh-save-replay", ("separate_save_replay", "stages"), replay["stages"]),
    ):
        for index, stage in enumerate(stages):
            stage_path = (*path, index)
            metadata = dict(source=SOURCE.as_posix(), edition="alien-crossfire", executable_sha256=EXECUTABLE,
                            case=source.stem, observation_mode=mode, branch=branch, checkpoint=stage["id"],
                            checkpoint_pointer=pointer(stage_path), viewport_sha256=stage["viewport_sha256"])
            paint = stage["paint"]
            if "point" in kinds:
                yield from actors(document, stage, metadata)
                if paint and "camera" in paint["observed"]:
                    if paint["observed"]["frame_sha256"] != stage["viewport_sha256"]:
                        raise ValueError("Primary camera frame does not match the recorded checkpoint")
                    yield from camera_points(paint["observed"]["camera"],
                                             (*stage_path, "paint", "observed", "camera"), metadata)
                if branch == "fresh-save-replay" and stage["id"] == "riots-ended":
                    if replay["viewport_sha256"] != stage["viewport_sha256"]:
                        raise ValueError("Replay camera frame does not match the recorded checkpoint")
                    yield from camera_points(replay["native_camera"], ("separate_save_replay", "native_camera"),
                                             metadata)
            if "rectangle" in kinds:
                metadata = dict(metadata, viewport_size=provenance["viewport"])
                if paint:
                    yield from widgets(paint, (*stage_path, "paint"), metadata)
                if stage["id"] == "riots-ended":
                    measured = document["painted_ended"][branch]
                    if measured["viewport_frame_sha256"] != stage["viewport_sha256"]:
                        raise ValueError("Riots-ended message frame does not match the recorded checkpoint")
                    notice = measured["notice"]
                    yield rectangle(metadata, ("painted_ended", branch, "notice", "bounds"),
                                    notice["text"], notice["bounds"])
