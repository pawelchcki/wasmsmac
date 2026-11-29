#!/usr/bin/env python3
"""Measure the original compact Classic human Hotseat negotiation."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

from compare import read_json
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_hotseat_password_viewport_original as opening
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / "cases/classic-commlink-viewport.json"
BASE = opening.PREFIX
compact, Paint = opening.compact, opening.Paint
HIVE = (0, 97, 235)
SPARTANS = (137, 166, 166)
BELIEVERS = (224, 156, 28)
RED = (255, 0, 0)
GREEN = (88, 140, 44)
WHITE = (255, 255, 255)
LIGHT = (120, 164, 212)
PANEL = {compact.editor.OUTLINE, (35, 59, 34)}


def fingerprint():
    digest = sha256(opening.observation_fingerprint().encode("ascii"))
    for path in (Path(__file__), CASES, BASE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def commlink(image, ocr):
    p = Paint(image, ocr)
    p.frame("commlink", "Classic Commlink contact list", (660, 204, 798, 357), colors={(14, 34, 67)})
    for index, (identity, leader, ink) in enumerate((
        ("santiago", "1. SANTIAGO", SPARTANS), ("miriam", "2. MIRIAM", BELIEVERS),
    )):
        y = 211 + index * 18
        name = p.text(identity + "-name", leader, (669, y, 735, y + 15), ink, "commlink")
        relation = p.text(identity + "-relation", "VENDETTA", (735, y, 796, y + 15), ink, "commlink")
        p.put(identity, "option", leader, compact.paint.union([name["bounds"], relation["bounds"]]),
              "painted-contact-row", "commlink", relation="Vendetta")
    p.add("council", "button", "Council", (667, 319, 794, 338), {(51, 19, 7), (57, 50, 18)},
          "painted-control", "commlink")
    p.text("council-label", "COUNCIL", (704, 320, 761, 337), compact.hud.ORANGE_TEXT, "council")
    p.text("votes", "VOTES: 42", (695, 341, 768, 355), WHITE, "commlink")
    p.text("year", "MISSION YEAR 2251", (560, 558, 676, 573), compact.hud.TEAL_TEXT)
    p.text("energy", "ENERGY: 449", (560, 573, 676, 589), compact.hud.TEAL_TEXT)
    return p.location()


def headers(p, offered, declined):
    p.frame("link", "Communications Link", (21, 3, 780, 260), colors=PANEL)
    p.frame("link-header", "Communications Link heading", (26, 8, 775, 33), "link", PANEL)
    p.text("link-caption", "COMMUNICATIONS LINK (STATUS:", (260, 11, 450, 30), GREEN, "link-header")
    p.text("status", "VENDETTA", (453, 11, 529, 30), RED, "link-header")
    for side, leader, ink, header, label_box, portrait, offer, state_box in (
        ("hive", "CHAIRMAN YANG", HIVE, (27, 31, 400, 57), (135, 34, 289, 53),
         (29, 58, 195, 255), (195, 56, 399, 258), (60, 234, 161, 252)),
        ("spartans", "COLONEL SANTIAGO", SPARTANS, (400, 31, 775, 57), (501, 34, 675, 53),
         (606, 58, 772, 255), (400, 56, 605, 258), (634, 234, 741, 252)),
    ):
        p.frame(side + "-header", leader, header, "link", PANEL)
        p.text(side + "-name", leader, label_box, ink, side + "-header")
        p.frame(side + "-offer", f"{leader} offer pane", offer, "link", PANEL)
        picture = {color for color in p.image.crop(portrait).getdata()} - PANEL - {
            (0, 0, 0), (13, 23, 36), (12, 12, 16),
        }
        p.add(side + "-portrait", "image", leader + " portrait", portrait, picture, "painted-image", "link")
        text = "DECLINE" if side == "hive" and declined else "NEGOTIATING"
        p.text(side + "-decision", text, state_box, RED if text == "DECLINE" else ink, side + "-portrait")
        if side == "hive":
            area = (235, 59, 355, 75)
        else:
            area = (449, 59, 558, 75)
        offering = side == "hive" and offered
        p.text(side + "-offer-caption", "- OFFERS -" if offering else "- NO OFFERS -",
               area, ink, side + "-offer")
        if offering:
            p.text("energy-offer", "10 ENERGY", (238, 76, 355, 93), ink, side + "-offer")


def lower_panes(p):
    for key, label, bounds in (
        ("left-pane", "Communications lower left pane", (4, 398, 246, 596)),
        ("middle-pane", "Communications lower middle pane", (256, 406, 545, 591)),
        ("right-pane", "Communications lower right pane", (554, 398, 798, 596)),
        ("message-entry", "Communications message entry", (264, 549, 538, 577)),
    ):
        p.frame(key, label, bounds, colors=PANEL)


def trade_board(image, ocr, offered=False, declined=False):
    p = Paint(image, ocr)
    headers(p, offered, declined)
    lower_panes(p)
    for side, label, box, ink in (
        ("trade", "TRADE", (27, 264, 399, 334), (183, 267, 238, 284)),
        ("diplomacy", "DIPLOMACY", (400, 264, 775, 334), (532, 267, 650, 284)),
    ):
        p.frame(side, label, box, colors=PANEL)
        p.text(side + "-label", label, ink, GREEN, side)
    for key, label, left, top, right, parent in (
        ("share-tech", "SHARE TECH", 29, 289, 212, "trade"),
        ("give-energy", "GIVE ENERGY", 214, 289, 397, "trade"),
        ("offer-all-tech", "OFFER ALL TECH", 29, 311, 212, "trade"),
        ("attack-enemy", "ATTACK MY ENEMY", 214, 311, 397, "trade"),
        ("pledge-truce", "PLEDGE TRUCE", 402, 289, 586, "diplomacy"),
        ("make-treaty", "MAKE TREATY", 588, 289, 772, "diplomacy"),
        ("speak-pact", "SPEAK PACT", 402, 311, 586, "diplomacy"),
        ("end-pact", "END PACT", 588, 311, 772, "diplomacy"),
        ("accept", "ACCEPT OFFER", 134, 340, 308, "link"),
        ("decline", "DECLINE OFFER", 310, 340, 488, "link"),
        ("end", "END TRANSMISSION", 490, 340, 665, "link"),
    ):
        p.button(key, label, (left, top, right, top + 22), parent)
    return {**p.location(), "pending_hive_energy": 10 if offered else 0,
            "hive_decision": "decline" if declined else "negotiating"}


def energy_dialog(image, ocr, draft):
    p = Paint(image, ocr)
    # The compact popup covers the offer-pane bottoms and the negotiating badges.
    p.frame("link-header", "Communications Link heading", (26, 8, 775, 33), colors=PANEL)
    p.text("status", "VENDETTA", (453, 11, 529, 30), RED, "link-header")
    p.text("hive-name", "CHAIRMAN YANG", (135, 34, 289, 53), HIVE)
    p.text("spartans-name", "COLONEL SANTIAGO", (501, 34, 675, 53), SPARTANS)
    p.text("hive-offer-caption", "- NO OFFERS -", (235, 59, 355, 75), HIVE)
    p.text("spartans-offer-caption", "- NO OFFERS -", (449, 59, 558, 75), SPARTANS)
    lower_panes(p)
    p.frame("give-energy", "Designate Energy to Offer", (169, 245, 631, 355), colors=PANEL)
    p.text("title", "DESIGNATE ENERGY TO OFFER", (277, 256, 526, 278), parent="give-energy")
    p.frame("field", "Energy offer field", (176, 285, 623, 315), "give-energy", PANEL)
    p.text("prompt", "OFFER ENERGY:", (181, 289, 264, 309), LIGHT, "field")
    value = "10" if draft else "0"
    digit_x, digit_y = 268, 293
    p.text("amount", value, (digit_x, digit_y, digit_x + len(value) * 7, digit_y + 11),
           LIGHT if draft else compact.BLACK, "field", alternates=("O",) if not draft else ())
    selection = (268, 288, 291, 309)
    selected = compact.TEXT_FOCUS in set(image.crop(selection).getdata())
    if selected == draft:
        raise VisionError("Original Give Energy amount selection differs")
    if selected:
        p.add("amount-selection", "selection", "Selected offer amount", selection, {compact.TEXT_FOCUS},
              "painted-selection", "field", selected=True)
    p.button("ok", "OK", (178, 322, 398, 344), "give-energy")
    p.button("cancel", "CANCEL", (400, 322, 620, 344), "give-energy")
    return {**p.location(), "rendered_amount": value, "amount_selected": selected}


def observe_route(driver, ocr, folder, expected):
    trace = []
    reference = {point["id"]: point for point in expected["trace"]}
    baseline = reference["hive-map-ready"]["world"]

    def original_world(stage):
        _, actual = compact.world_readback(driver)
        if actual != baseline:
            raise ProtocolError(f"Original Classic Commlink changed measured map or actors at {stage}")
        return actual

    def observe(stage, reader, *args):
        locations = opening.settle(driver, ocr, folder, stage, reader, *args)
        actual = original_world(stage)
        point = {"id": stage, "locations": locations}
        if stage == "hive-map-ready":
            point["world"] = actual
        else:
            point["world_reference"] = "hive-map-ready"
        trace.append(point)
        return locations

    def map_ready(stage):
        current = observe(stage, compact.active, False)
        if current != reference["hive-map-ready"]["locations"]:
            raise ProtocolError(f"Original Classic Commlink returned to a different Hive map at {stage}")
        return current

    handoff, prefix_ids = opening.frozen_prefix(driver, ocr, folder, expected)
    original_world("covered-hive")
    opening.click(driver, handoff, "ok")
    overlays = opening.settle(driver, ocr, folder, "prefix-vendetta-and-guide", compact.guides, True, True)
    if overlays != reference["hive-vendetta-and-guide"]["locations"]:
        raise ProtocolError("Original Classic opening Vendetta notice differs")
    original_world("hive-vendetta-and-guide")
    opening.click(driver, overlays, "vendetta-ok")
    guide = opening.settle(driver, ocr, folder, "prefix-probe-guide", compact.guides, True)
    if guide != reference["hive-probe-guide"]["locations"]:
        raise ProtocolError("Original Classic opening Probe Team guide differs")
    original_world("hive-probe-guide")
    opening.click(driver, guide, "close")
    active = map_ready("hive-map-ready")
    prefix_ids.extend(("hive-vendetta-and-guide", "hive-probe-guide", "hive-map-ready"))

    opening.click(driver, active, "commlink")
    contacts = observe("commlink-open", commlink)
    opening.click(driver, contacts, "santiago-name")
    first = observe("negotiation-open", trade_board)
    opening.click(driver, first, "give-energy")
    empty = observe("energy-empty", energy_dialog, False)
    opening.key(driver, "1")
    opening.key(driver, "0")
    draft = observe("energy-cancel-draft", energy_dialog, True)
    opening.click(driver, draft, "cancel")
    canceled = observe("energy-canceled", trade_board)
    if canceled != first:
        raise ProtocolError("Original Classic energy Cancel altered the empty offer panes")
    opening.click(driver, canceled, "give-energy")
    reopened = observe("energy-reopened", energy_dialog, False)
    if reopened != empty:
        raise ProtocolError("Original Classic energy popup did not restore its initial zero amount")
    opening.key(driver, "1")
    opening.key(driver, "0")
    commit = observe("energy-confirm-draft", energy_dialog, True)
    if commit != draft:
        raise ProtocolError("Original Classic verified draft differs on its confirmation branch")
    opening.click(driver, commit, "ok")
    offer = observe("energy-pending", trade_board, True, False)
    opening.click(driver, offer, "decline")
    declined = observe("hive-declined", trade_board, True, True)
    opening.click(driver, declined, "end")
    returned = map_ready("first-map-return")
    opening.click(driver, returned, "commlink")
    contacts_again = observe("commlink-reopened", commlink)
    if contacts_again != contacts:
        raise ProtocolError("Original Classic Commlink changed its rendered contacts or relations")
    opening.click(driver, contacts_again, "santiago-name")
    reopened_offer = observe("negotiation-reopened", trade_board, True, True)
    if reopened_offer != declined:
        raise ProtocolError("Original Classic negotiation did not preserve the pending offer and local decision")
    opening.click(driver, reopened_offer, "end")
    map_ready("final-map-return")
    return trace, prefix_ids


def capture(driver, ocr, folder, config):
    expected = opening.reference(BASE, compact.CASES)
    source = read_json(compact.CASES)["cases"][0]["input"]
    scenario = driver.executable.parent / "scenarios" / source["scenario"]
    if sha256(scenario.read_bytes()).hexdigest() != source["scenario_sha256"]:
        raise ProtocolError("Unsupported shipped Classic Dogpile scenario")
    display = subprocess.check_output(["xrandr", "--current"], env=driver.env, text=True, timeout=10).splitlines()[0]
    if "current 800 x 600, maximum 800 x 600" not in display:
        raise ProtocolError(f"Original Classic Commlink requires an 800×600 display: {display}")
    compact.small.start(driver)
    trace, prefix_ids = observe_route(driver, ocr, folder, expected)
    return {
        "space": compact.spatial.VIEWPORT_SPACE,
        "size": config["viewport"],
        "prefix": {"observation_sha256": sha256(BASE.read_bytes()).hexdigest(), "checkpoints": prefix_ids},
        "scenario_sha256": source["scenario_sha256"],
        "trace": trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--wine", required=True)
    parser.add_argument("--artifacts", required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError("Expected the declared original compact Classic Commlink case")
    case, = request["cases"]
    args.artifacts.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="classic-commlink-800-", dir=args.artifacts))
    with ExitStack() as close:
        ocr = compact.MenuVision()
        close.callback(ocr.close)
        driver = compact.small.classic_800(args.assets, args.wine, folder)
        close.callback(driver.close)
        output = capture(driver, ocr, folder, case["input"])
        (folder / "normalized-observations.json").write_text(canonical(output) + "\n")
        metadata = dict(driver.metadata, contract=case["algorithm"], adapter_sha256=fingerprint(),
                        ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    write_response(metadata, [{"id": case["id"], "status": "ok", "output": output}])


if __name__ == "__main__":
    main()
