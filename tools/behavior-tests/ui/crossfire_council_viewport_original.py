#!/usr/bin/env python3
"""Measure original compact Council agenda and election with a known seven-faction vote."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from ui import crossfire_commlink_viewport_original as compact
from ui import planetary_governor_vote_original as vote
from ui import spatial
from ui.save_load_locations_original import element
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/crossfire-council-viewport.json"
WIDE_VOTE = UI / "observations/smacx-gog-2.0-planetary-governor-vote.json"
COMMLINK = UI / "observations/smacx-gog-2.0-crossfire-commlink-viewport.json"
CONTRACT = "ui.crossfire_council_viewport.v1"
original, editor, setup = compact.ORIGINAL, compact.compact, compact.setup
council, live = vote.council, vote.LIVE
BALLOT_PHASES = {"open-ballot", "open-vote", "select-deirdre", "cast-vote", "close-result"}
CHOOSER_PHASES = {"open-vote", "select-deirdre"}
MAP_PHASES = {"before-contact-setup", "initial", "open-commlink", "close-result"}
TITLES = dict(zip(council.contract.LEADERS, ("LADY", "CHAIRMAN", "PROVOST", "CEO", "COLONEL", "SISTER", "BROTHER"),
                  strict=True))
FACTION_INK = dict(zip(council.contract.LEADERS, ((16, 228, 0), *council.CONTACT_INK), strict=True))
OUTCOME_INK = {(164, 176, 232)}
CYAN = compact.PANE_INK
FRAME = {(35, 59, 34)}
EMBLEM_FRAME = {(30, 53, 30), (26, 47, 27)}
ART_BACKGROUND = {(0, 0, 0), (13, 23, 36), (12, 12, 16), (35, 59, 34), (49, 78, 44)}


def fingerprint():
    digest = sha256((compact.fingerprint() + vote.fingerprint()).encode())
    for source in (Path(__file__), CASES, vote.PRIOR_RECORD, WIDE_VOTE, COMMLINK):
        digest.update(source.read_bytes())
    return digest.hexdigest()


def caption(image, vision, identity, label, box, palette, parent=None, alternate=None):
    return editor.caption(image, vision, identity, label, box, palette, parent, alternate)


def button(image, vision, identity, label, box, glyph_box, parent=None):
    return [
        element(identity, "button", label, compact.bounds(image, tuple(box), spatial.CONTROL_FILL),
                "painted-control", parent),
        caption(image, vision, f"{identity}-label", label, glyph_box, editor.BLACK, identity),
    ]


def contacts_paint(image, vision, nodes, active):
    contact, council_button = nodes
    button_bounds = compact.bounds(image, (666, 313, 798, 341), council.ORANGE_FACES)
    if button_bounds != council_button["viewport_bounds"]:
        raise VisionError("Original compact Council paint disagrees with its contact child")
    items = [
        compact.panel(image, "contact-panel", "Commlink contacts", tuple(contact["viewport_bounds"]), {(14, 34, 67)}),
        element("council", "button", "COUNCIL", button_bounds, "painted-control", "contact-panel", selected=active),
        caption(image, vision, "council-label", "COUNCIL", (708, 319, 757, 337),
                editor.BLACK if active else setup.HUD_TEXT, "council"),
        caption(image, vision, "votes", "VOTES: 1", (697, 339, 767, 358), {(255, 255, 255)}, "contact-panel"),
    ]
    for index, (name, ink) in enumerate(zip(council.contract.CONTACTS, council.CONTACT_INK, strict=True)):
        y = 209 + 18 * index
        items.append(caption(image, vision, f"contact-{name}", f"{index + 1}. {name.upper()}",
                             (668, y, 788, y + 21), {ink}, "contact-panel"))
    return items


def map_paint(image, vision, phase, tree):
    opened = phase in ("open-commlink", "close-result")
    if bool(tree["commlink_widgets"]) != opened:
        raise VisionError("Original compact Council contact panel visibility has not settled")
    x1, y1, x2, y2 = tree["native_commlink_button"]
    face = compact.bounds(image, (x1 - 3, y1 - 4, x2 + 3, y2 + 4), council.dip.ORANGE_FACES)
    if face != tree["native_commlink_button"]:
        raise VisionError("Original compact Council Commlink button differs from registration")
    items = [element("commlink", "button", "COMMLINK", face, "painted-control")]
    if opened:
        items.extend(contacts_paint(image, vision, tree["commlink_widgets"], False))
    return {"hud": compact.map_view.read_hud(image, vision, overlay_possible=opened), "elements": items}


def chair_agenda(image, vision, tree):
    nodes = {item["id"]: item for item in tree["popup_widgets"]}
    if tree["native_list"] != {"count": 1, "selected": 0}:
        raise VisionError("Original compact Governor agenda did not select its single motion")
    area = tuple(nodes["agenda-list"]["viewport_bounds"])
    motion = compact.bounds(image, area, spatial.CONTROL_FILL)
    if image.getpixel((630, 255)) not in council.dip.SELECTION_FACE:
        raise VisionError("Original compact Governor agenda motion is not visibly focused")
    items = [
        compact.panel(image, "agenda-title-frame", "Council agenda title frame", (143, 88, 657, 116), editor.FRAME),
        compact.panel(image, "agenda-emblem", "Council agenda emblem inset", (146, 119, 348, 240), EMBLEM_FRAME),
        compact.panel(image, "agenda-message", "Council agenda prompt frame", (349, 118, 655, 165), editor.FRAME),
        caption(image, vision, "agenda-title", "PROTOCOL DIRECTOR", (309, 94, 488, 113), editor.BLUE, "agenda-title-frame"),
        element("governor-motion", "choice", "ELECT PLANETARY GOVERNOR", motion, "painted-control", selected=True),
        caption(image, vision, "motion-label", "ELECT PLANETARY GOVERNOR", (153, 251, 397, 270),
                editor.BLACK, "governor-motion"),
        caption(image, vision, "motion-effect", "NEW GOVERNOR APPOINTED", (480, 251, 643, 270),
                editor.BLACK, "governor-motion"),
        *button(image, vision, "ok", "OK", nodes["ok"]["viewport_bounds"], (261, 280, 292, 296)),
        *button(image, vision, "cancel", "CANCEL", nodes["cancel"]["viewport_bounds"], (481, 280, 561, 296)),
    ]
    lines = setup.paint.color_bands(image, (351, 123, 651, 161), compact.BODY_INK, gap=0)
    samples = [compact.ink_readings(image, vision, tuple(area), compact.BODY_INK)[1] for area in lines]
    compact.require_phrases(["".join(sample) for sample in zip(*samples, strict=True)],
                            ("SELECT A MOTION", "PLANETARY COUNCIL"))
    for index, line in enumerate(lines, 1):
        items.append(element(f"agenda-line-{index}", "text", f"Council agenda line {index}",
                             line, "glyph-pixels", "agenda-message"))
    items.extend(contacts_paint(image, vision, tree["commlink_widgets"], True))
    return items


def candidate_picker(image, vision, selected):
    items = [
        compact.panel(image, "candidates-title-frame", "Candidate selector title frame", (142, 115, 654, 145), editor.FRAME),
        compact.panel(image, "candidates-emblem", "Candidate selector emblem inset", (146, 146, 350, 267), EMBLEM_FRAME),
        compact.panel(image, "candidates-message", "Candidate selector message frame", (350, 145, 651, 272), editor.FRAME),
        caption(image, vision, "candidates-title", "ELIGIBLE CANDIDATES", (310, 120, 490, 136),
                editor.BLUE, "candidates-title-frame"),
    ]
    for index, name in enumerate(vote.contract.CANDIDATES):
        y = 272 + 22 * index
        focused = image.getpixel((630, y + 9)) in council.dip.SELECTION_FACE
        if focused != (selected == index):
            raise VisionError("Original compact candidate highlight differs")
        face = compact.bounds(image, (153, y, 645, y + 21), spatial.CONTROL_FILL)
        items.extend((
            element(f"candidate-{name}", "choice", name.upper(), face, "painted-control",
                    index=index, selected=focused),
            caption(image, vision, f"candidate-{name}-label", name.upper(), (154, y + 2, 297, y + 20),
                    editor.BLACK, f"candidate-{name}"),
        ))
    items.extend(button(image, vision, "ok", "OK", (153, 458, 398, 480), (262, 460, 291, 476)))
    items.extend(button(image, vision, "cancel", "CANCEL", (400, 458, 646, 480), (479, 460, 561, 476)))
    return items


def seat_searches(result):
    if not result:
        return [(41 + index * 103, 28, 141 + index * 103, 312) for index in range(7)]
    return [(39, 52, 139, 335), (139, 44, 239, 327), (239, 36, 339, 319),
            (339, 28, 461, 352), (461, 36, 561, 319), (561, 44, 661, 327), (661, 52, 761, 335)]


def seat_name(image, vision, identity, name, box, palette, parent):
    if name != "miriam":
        return caption(image, vision, identity, name.upper(), box, palette, parent)
    # These are the original small Miriam glyphs with two recurring OCR readings.
    glyph, readings = compact.ink_readings(image, vision, box, palette)
    if sum(value in {"MIRIAM", "MINIAM", "MINAM"} for value in readings) < 2:
        raise VisionError(f"Original compact Miriam seat glyph differs: {readings!r}")
    return element(identity, "text", "MIRIAM", glyph, "glyph-pixels", parent)


def seat_paint(image, vision, name, box, result):
    left, top, right, bottom = box
    elevated = result and name == "lal"
    title_y = top + (146 if elevated else 118)
    votes_y = top + (280 if elevated else 238)
    weight = 2 if name == "lal" else 1
    identity = f"seat-{name}"
    portrait_area = (left + 2, top + 1, right - 2, title_y)
    art = lambda region: spatial.measure_bounds(image, region, lambda rgb: rgb not in ART_BACKGROUND)
    records = [
        compact.panel(image, identity, f"{name.capitalize()} seat", box, FRAME),
        element(f"{identity}-portrait", "graphic", f"{name.capitalize()} portrait area",
                art(portrait_area), "measured-color-pixels", identity),
        caption(image, vision, f"{identity}-title", TITLES[name], (left + 5, title_y, right - 5, title_y + 15),
                CYAN, identity, alternate="CHAINNAN" if name == "yang" else None),
        seat_name(image, vision, f"{identity}-name", name, (left + 5, title_y + 15, right - 5, title_y + 30),
                  CYAN, identity),
        element(f"{identity}-emblem", "graphic", f"{name.capitalize()} emblem area",
                art((left + 5, title_y + 34, right - 5, votes_y - 3)), "measured-color-pixels", identity),
        caption(image, vision, f"{identity}-weight", "2 VOTES" if weight == 2 else "1 VOTE",
                (left + 5, votes_y, right - 5, votes_y + 18), CYAN, identity),
    ]
    marker = (left + 5, votes_y + 18, right - 5, bottom - 2)
    ink = {FACTION_INK[name]}
    if result or name != "deirdre":
        records.append(seat_name(image, vision, f"{identity}-vote", name, marker, ink, identity))
    elif editor.compact.optional_bounds(image, marker, ink):
        raise VisionError("Original compact uncast ballot painted a Gaian vote")
    return records


def council_board(image, vision, result):
    names = vote.contract.RESULT_SEATS if result else council.contract.LEADERS
    items = [
        compact.panel(image, "board-top-stroke", "Council board top stroke", (10, 0, 800, 1), {spatial.FRAME_GREEN}),
        compact.panel(image, "proposal-pane", "Council proposal pane", (261, 407, 539, 518), editor.FRAME),
        caption(image, vision, "proposal-heading", "PROPOSAL", (274, 412, 532, 430), CYAN, "proposal-pane"),
        caption(image, vision, "proposal", "ELECT PLANETARY GOVERNOR", (269, 433, 531, 455), CYAN, "proposal-pane"),
    ]
    for name, box in zip(names, seat_searches(result), strict=True):
        items.extend(seat_paint(image, vision, name, box, result))
    if result:
        items.append(compact.panel(image, "result-frame", "Governor result frame", (254, 354, 548, 377), FRAME))
        items.append(caption(image, vision, "result", "LAL ELECTED", (318, 352, 483, 378), OUTCOME_INK, "result-frame"))
    identity = "ok" if result else "vote"
    items.extend(button(image, vision, identity, identity.upper(), (267, 485, 535, 512), (375, 489, 424, 506)))
    return items


def world_reference(spec):
    opening_suite = read_json(council.CASES)
    name = "original-council-all-gaian-contacts-agenda"
    opening_record = read_json(vote.PRIOR_RECORD)
    prior = validate_observations(opening_record, opening_suite)[name]
    selected = next(case for case in opening_suite["cases"] if case["id"] == name)
    if spec["gaian_known_contacts"] != selected["input"]["gaian_known_contacts"]:
        raise ProtocolError("Original compact Council differs from the proved contact fixture")
    results, = validate_observations(read_json(WIDE_VOTE), read_json(vote.CASES)).values()
    expected = {point["id"]: point for point in (*prior["trace"], *results["trace"])}
    setup_contact = [{"from": a, "to": b, "prior_status": 0, "initial_status": 8}
                     for rival in spec["gaian_known_contacts"] for a, b in ((1, rival), (rival, 1))]
    before = deepcopy(prior["baseline"])
    for direction in setup_contact:
        before["diplomacy"]["relationships"][f"player:{direction['from']}"]["status"][direction["to"]] = 0
    pre_contact = read_json(COMMLINK)["observations"][0]["output"]["trace"][0]
    if council.contract.stamp(before) != pre_contact["state_sha256"]:
        raise ProtocolError("Original compact Council before-contact source differs from the compact Commlink baseline")
    expected["before-contact-setup"] = {"state_sha256": pre_contact["state_sha256"],
                                       "council_fields": prior["trace"][0]["council_fields"]}
    return expected, setup_contact


def board_viewport(root, viewport):
    x1, y1, x2, y2 = root["viewport_bounds"]
    width, height = viewport
    edges = [name for name, outside in (("left", x1 < 0), ("top", y1 < 0), ("right", x2 > width),
                                        ("bottom", y2 > height)) if outside]
    return {"viewport_bounds": [max(0, x1), max(0, y1), min(width, x2), min(height, y2)], "overflow_edges": edges}


def observe(driver, image, vision, phase, expected, opening, identities, camera):
    raw = original.native(driver)
    if raw != opening:
        raise ProtocolError("Original compact Council changed the guarded world or actor positions")
    world = compact.comparison_world(driver, raw, identities)
    digest = council.contract.stamp(world)
    if digest != expected["state_sha256"]:
        raise VisionError(f"Original compact Council native checkpoint differs at {phase}")
    _, _, _, current_camera = editor.city.actors.native_scene(driver, raw, identities.state(raw, "core"))
    if current_camera != camera:
        raise ProtocolError("Original compact Council moved the camera")
    if phase in BALLOT_PHASES:
        root, election = vote.council_state(driver)
        expected_election = expected["election"] if "election" in expected else vote.contract.election_state(False)
        if election != expected_election or root["subtree_visible"] is not (phase != "close-result"):
            raise VisionError("Original compact Governor fields or Council window have not settled")
        native = {"council_window": root, "election": election}
        if phase in CHOOSER_PHASES:
            paint = {"elements": candidate_picker(image, vision, int(phase == "select-deirdre"))}
        elif phase == "close-result":
            tree = council.dip.read_trees(driver)
            native.update(commlink_widgets=tree["commlink_widgets"], focused_widget=tree["focused_widget"])
            paint = map_paint(image, vision, phase, tree)
        else:
            result = phase == "cast-vote"
            elements = council_board(image, vision, result)
            target, = [item["bounds"] for item in elements if item["id"] == ("ok" if result else "vote")]
            mounted = council.read_native(driver, "open-ballot", True, target)
            native.update(council_button=dict(mounted["vote_widget"], id="ok" if result else "vote"),
                          native_focus=mounted["native_focus"])
            paint = {"elements": elements}
        if phase != "close-result":
            native["council_viewport_intersection"] = board_viewport(root, image.size)
    else:
        mode = "open-council" if phase == "open-council" else "initial"
        native = council.read_native(driver, mode, True, None)
        if native["council_fields"] != expected["council_fields"] or native["council_window"]["subtree_visible"]:
            raise VisionError("Original compact Governor pre-ballot fields have not settled")
        paint = {"elements": chair_agenda(image, vision, native)} if phase not in MAP_PHASES else map_paint(
            image, vision, phase, council.dip.read_trees(driver))
    return {"state_sha256": digest, "diplomacy": world["diplomacy"], "camera": current_camera, "native": native, "paint": paint}


def perform(driver, step, previous, contact):
    if step.get("fixture") == "full-gaian-contacts":
        live.stage_contact(driver, contact)
        return {"fixture": "full-gaian-contacts"}
    return compact.perform(driver, step, previous, contact)


def capture(args, case, folder):
    spec = case["input"]
    if spec["viewport"] != list(setup.SIZE):
        raise ProtocolError("Original compact Council needs a physical 800×600 X display")
    expected, contact = world_reference(spec)
    if [step["id"] for step in spec["steps"]] != ["before-contact-setup", *[key for key in expected if key != "before-contact-setup"]]:
        raise ProtocolError("Original compact Council differs from the eight known wide checkpoints")
    if spec["seed"] != read_json(live.CASES)["cases"][0]["input"]["fixture"]["reference_rng_seed"]:
        raise ProtocolError("Original compact Council differs from the proven world seed")
    with ExitStack() as close:
        sink = close.enter_context(editor.sink.private_sink(folder))
        driver = editor.small.start_small(args, folder)
        close.callback(driver.close)
        driver.env["PULSE_SERVER"] = sink["PULSE_SERVER"]
        driver.env["PULSE_SINK"] = editor.sink.SINK
        vision = setup.MenuVision()
        close.callback(vision.close)
        display = editor.small.device(driver)
        maps = driver.work / "game/maps"
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == ".mp":
                path.unlink()
        terrain = original.base.arid_map()
        (maps / "PLANET.MP").write_bytes(terrain)
        editor.small.launch_original(driver, spec["video_mode"])
        setup.start_world(driver, vision, folder, spec["seed"])
        editor.compact.move_pointer(driver, editor.compact.NEUTRAL)
        opening = original.native(driver)
        ids = original.Identity(opening)
        _, _, _, camera = editor.city.actors.native_scene(driver, opening, ids.state(opening, "core"))
        trace = []
        for step in spec["steps"]:
            phase = step["id"]
            action = perform(driver, step, trace[-1], contact) if trace else None
            frame = folder / f"{phase}.png"
            point = setup.settle(driver, vision, frame, lambda image: observe(
                driver, image, vision, phase, expected[phase], opening, ids, camera))
            trace.append({"id": phase, "action": action, **point})
            print(f"Original compact Council checkpoint {phase}", file=sys.stderr, flush=True)
        if editor.small.device(driver) != display:
            raise ProtocolError("Original physical display changed during the compact Council route")
        metadata = dict(driver.metadata, contract=CONTRACT, adapter_sha256=fingerprint(),
                        map_sha256=sha256(terrain).hexdigest(),
                        wide_council_sha256=sha256(vote.PRIOR_RECORD.read_bytes()).hexdigest(),
                        wide_vote_sha256=sha256(WIDE_VOTE.read_bytes()).hexdigest(),
                        compact_commlink_sha256=sha256(COMMLINK.read_bytes()).hexdigest(),
                        ocr_version=vision.version, ocr_model_sha256=vision.model_sha256)
    return metadata, {"space": spatial.VIEWPORT_SPACE, "size": list(setup.SIZE), "desktop": display,
                      "audio_route": "private-null-sink", "matched_wide_checkpoints": len(expected) - 1,
                      "world": opening, "contact_fixture": contact, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Council case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="crossfire-council-800-", dir=args.artifacts))
    print(f"Private original compact Council captures: {folder}", file=sys.stderr, flush=True)
    initial = fingerprint()
    metadata, output = capture(args, case, folder)
    if initial != metadata["adapter_sha256"] or initial != fingerprint():
        raise ProtocolError("Original compact Council recorder changed during capture")
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ProtocolError, VisionError) as error:
        sys.exit(f"Original 800px Council capture failed: {error}")
